"""
Stage 6: Deterministic Multi-Aspect Assembly & Mastering (`pipeline/06_assemble.py`)
- Reads `storyboard.json` and validates against schema.
- Builds three checkpoints / deliverables:
  1. `outputs/exports/radio_cut.mp4` (Phase 1 Checkpoint: Amharic narration + placeholder underscore
     on black/title screen with burned-in English subtitles).
  2. `outputs/exports/heritage_16x9.mp4` (Final Horizontal 16:9 Deliverable, 1280x720, 24fps).
  3. `outputs/exports/heritage_9x16.mp4` (Final Vertical 9:16 Deliverable, 720x1280, 24fps).
- Implements all required post-production engineering steps in code:
  - Per-shot narration timing alignment & concatenation.
  - Safe-area burned-in English subtitles (max 2 lines, ~40 chars/line, positioned above bottom UI zone in 9:16).
  - FFmpeg `sidechaincompress` audio ducking (threshold=0.02, ratio=6, attack=300ms, release=1500ms).
  - EBU R128 / YouTube loudness normalisation (`loudnorm=I=-14:TP=-1.0:LRA=11`).
  - Visible 3-second AI Disclosure End Card listing the models used and consent verification.
- Logs assembly runs to `runs.jsonl`.
"""

import argparse
import subprocess
import sys
import time
from pathlib import Path
from typing import Dict, List, Tuple

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from pipeline.utils import (
    ROOT_DIR,
    get_ffmpeg_exe,
    load_and_validate_storyboard,
    log_run,
)

NARRATION_DIR = ROOT_DIR / "outputs" / "narration"
SHOTS_DIR = ROOT_DIR / "outputs" / "shots"
MUSIC_DIR = ROOT_DIR / "outputs" / "music"
EXPORTS_DIR = ROOT_DIR / "outputs" / "exports"
TMP_DIR = ROOT_DIR / "outputs" / "tmp"


def load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = (
        [
            "C:/Windows/Fonts/ebrimabd.ttf",
            "C:/Windows/Fonts/segoeuib.ttf",
            "C:/Windows/Fonts/arialbd.ttf",
        ]
        if bold
        else [
            "C:/Windows/Fonts/ebrima.ttf",
            "C:/Windows/Fonts/nyala.ttf",
            "C:/Windows/Fonts/segoeui.ttf",
        ]
    )
    for path in candidates:
        if Path(path).exists():
            try:
                return ImageFont.truetype(path, size=size)
            except Exception:
                pass
    return ImageFont.load_default()


def wrap_text_lines(text: str, max_chars: int = 46) -> List[str]:
    words = text.strip().replace("\n", " ").split()
    lines: List[str] = []
    cur = ""
    for w in words:
        if not cur:
            cur = w
        elif len(cur) + 1 + len(w) <= max_chars:
            cur += " " + w
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines[:2]


def create_subtitle_overlay_png(
    subtitle_en: str,
    width: int,
    height: int,
    is_vertical: bool,
    out_png: Path,
    subtitle_native: str = "",
) -> None:
    """
    Render a transparent RGBA PNG containing Dual Bilingual Subtitles:
    - Top lines (Warm Gold, Ethiopic Ebrima Bold): Amharic narration_text
    - Bottom lines (Crisp White, Ebrima Bold): English subtitle_en
    Positioned inside the platform safe area (above the bottom 19% UI overlay zone on vertical 9:16).
    """
    img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    en_font_size = 23 if not is_vertical else 21
    am_font_size = 22 if not is_vertical else 20
    en_font = load_font(en_font_size, bold=True)
    am_font = load_font(am_font_size, bold=True)

    am_lines = wrap_text_lines(subtitle_native, max_chars=44 if not is_vertical else 36) if subtitle_native else []
    en_lines = [ln.strip() for ln in subtitle_en.strip().split("\n") if ln.strip()]

    am_lh = am_font_size + 7
    en_lh = en_font_size + 7
    divider_gap = 8 if am_lines else 0
    block_h = len(am_lines) * am_lh + len(en_lines) * en_lh + divider_gap + 22

    bottom_margin = int(height * 0.19) if is_vertical else int(height * 0.06)
    y_top = height - bottom_margin - block_h

    max_w = 0
    for ln in am_lines:
        bbox = draw.textbbox((0, 0), ln, font=am_font)
        max_w = max(max_w, bbox[2] - bbox[0])
    for ln in en_lines:
        bbox = draw.textbbox((0, 0), ln, font=en_font)
        max_w = max(max_w, bbox[2] - bbox[0])

    pad_x = 24
    box_x0 = max(16, (width - max_w) // 2 - pad_x)
    box_x1 = min(width - 16, (width + max_w) // 2 + pad_x)
    draw.rounded_rectangle(
        [box_x0, y_top, box_x1, y_top + block_h],
        radius=12,
        fill=(12, 10, 8, 195),
        outline=(235, 185, 98, 145),
        width=1,
    )

    y_cursor = y_top + 10
    # 1. Render Amharic (Ethiopic) Subtitle Lines in Warm Gold
    for ln in am_lines:
        bbox = draw.textbbox((0, 0), ln, font=am_font)
        lw = bbox[2] - bbox[0]
        x = (width - lw) // 2
        for dx, dy in [(-1, -1), (1, -1), (-1, 1), (1, 1)]:
            draw.text((x + dx, y_cursor + dy), ln, font=am_font, fill=(0, 0, 0, 240))
        draw.text((x, y_cursor), ln, font=am_font, fill=(247, 202, 108, 255))
        y_cursor += am_lh

    if am_lines:
        div_y = y_cursor + 2
        draw.line([(box_x0 + 24, div_y), (box_x1 - 24, div_y)], fill=(235, 185, 98, 70), width=1)
        y_cursor += divider_gap

    # 2. Render English Subtitle Lines in Crisp White
    for ln in en_lines:
        bbox = draw.textbbox((0, 0), ln, font=en_font)
        lw = bbox[2] - bbox[0]
        x = (width - lw) // 2
        for dx, dy in [(-1, -1), (1, -1), (-1, 1), (1, 1)]:
            draw.text((x + dx, y_cursor + dy), ln, font=en_font, fill=(0, 0, 0, 240))
        draw.text((x, y_cursor), ln, font=en_font, fill=(255, 250, 240, 255))
        y_cursor += en_lh

    out_png.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_png, format="PNG")


def create_radio_cut_card_png(
    shot: Dict,
    width: int,
    height: int,
    out_png: Path,
) -> None:
    """Render a minimal black-screen animatic/radio-cut slate with burned-in English subtitles."""
    img = Image.new("RGB", (width, height), (10, 10, 12))
    draw = ImageDraw.Draw(img)
    title_font = load_font(24, bold=True)
    sub_font = load_font(30, bold=True)

    header = f"RADIO CUT PROTOTYPE  |  {shot['shot_id'].upper()}: {shot['title']}"
    draw.text((60, 50), header, font=title_font, fill=(170, 145, 110))
    draw.line([(60, 90), (width - 60, 90)], fill=(70, 60, 50), width=1)

    lines = [ln.strip() for ln in shot["subtitle_en"].split("\n") if ln.strip()]
    y = height // 2 - (len(lines) * 42) // 2
    for ln in lines:
        bbox = draw.textbbox((0, 0), ln, font=sub_font)
        lw = bbox[2] - bbox[0]
        draw.text(((width - lw) // 2, y), ln, font=sub_font, fill=(245, 240, 230))
        y += 44

    out_png.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_png, format="PNG")


def create_end_card_mp4(
    end_card_cfg: Dict,
    width: int,
    height: int,
    out_mp4: Path,
) -> None:
    """Render the mandatory visible AI Disclosure End Card clip (3 seconds, 24fps)."""
    img = Image.new("RGB", (width, height), (18, 14, 12))
    draw = ImageDraw.Draw(img)
    is_vert = height > width

    h1_font = load_font(32 if not is_vert else 26, bold=True)
    h2_font = load_font(20 if not is_vert else 18, bold=False)
    body_font = load_font(18 if not is_vert else 16, bold=False)

    margin = 45 if is_vert else 80
    draw.rectangle(
        [margin, margin, width - margin, height - margin],
        outline=(212, 165, 95),
        width=2,
    )

    y = int(height * 0.22)
    badge = "AI-GENERATED HERITAGE FILM DISCLOSURE"
    bbox = draw.textbbox((0, 0), badge, font=h2_font)
    bw = bbox[2] - bbox[0]
    draw.text(((width - bw) // 2, y), badge, font=h2_font, fill=(212, 165, 95))
    y += 50

    headline = "THE SECOND BIRTH — Made with AI"
    bbox = draw.textbbox((0, 0), headline, font=h1_font)
    hw = bbox[2] - bbox[0]
    draw.text(((width - hw) // 2, y), headline, font=h1_font, fill=(250, 242, 228))
    y += 45

    subtext = end_card_cfg["subtext"]
    bbox = draw.textbbox((0, 0), subtext, font=h2_font)
    sw = bbox[2] - bbox[0]
    draw.text(((width - sw) // 2, y), subtext, font=h2_font, fill=(195, 185, 170))
    y += 55

    for item in end_card_cfg["models_disclosed"]:
        line = f"• {item}"
        bbox = draw.textbbox((0, 0), line, font=body_font)
        lw = bbox[2] - bbox[0]
        draw.text(((width - lw) // 2, y), line, font=body_font, fill=(220, 212, 198))
        y += 34

    png_path = TMP_DIR / f"end_card_{width}x{height}.png"
    png_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(png_path, format="PNG")

    ffmpeg = get_ffmpeg_exe()
    dur = float(end_card_cfg["duration_sec"])
    cmd = [
        ffmpeg,
        "-y",
        "-loop",
        "1",
        "-i",
        str(png_path),
        "-vf",
        f"fade=t=in:st=0:d=0.5,fade=t=out:st={dur - 0.6:.2f}:d=0.6,format=yuv420p",
        "-t",
        f"{dur:.2f}",
        "-r",
        "24",
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-crf",
        "19",
        str(out_mp4),
    ]
    subprocess.run(cmd, check=True, capture_output=True)


def build_aligned_narration_track(shots: List[Dict], total_film_dur: float) -> Path:
    """
    Pad or trim each shot's narration WAV to match its exact shot duration_sec,
    and append silence for the 3-second end card so the voice stem aligns 1:1 with picture.
    """
    ffmpeg = get_ffmpeg_exe()
    TMP_DIR.mkdir(parents=True, exist_ok=True)
    aligned_files: List[Path] = []

    for shot in shots:
        shot_id = shot["shot_id"]
        raw_wav = NARRATION_DIR / f"{shot_id}.wav"
        if not raw_wav.exists():
            raise FileNotFoundError(f"Missing narration {raw_wav}. Run Stage 2 first.")
        aligned_wav = TMP_DIR / f"aligned_{shot_id}.wav"
        dur = float(shot["duration_sec"])

        # Measure raw WAV duration so we never clip the end of an Amharic sentence
        import wave
        raw_dur = dur
        try:
            with wave.open(str(raw_wav), "rb") as wf:
                raw_dur = wf.getnframes() / float(wf.getframerate())
        except Exception:
            raw_dur = dur

        target_speech_window = max(1.0, dur - 0.25)
        if raw_dur > target_speech_window:
            tempo_factor = min(1.55, max(1.02, raw_dur / target_speech_window))
            af_chain = f"atempo={tempo_factor:.3f},aresample=44100,apad=whole_dur={dur:.3f}"
        else:
            af_chain = f"aresample=44100,apad=whole_dur={dur:.3f}"

        cmd = [
            ffmpeg,
            "-y",
            "-i",
            str(raw_wav),
            "-af",
            af_chain,
            "-t",
            f"{dur:.3f}",
            "-ac",
            "1",
            "-ar",
            "44100",
            str(aligned_wav),
        ]
        subprocess.run(cmd, check=True, capture_output=True)
        aligned_files.append(aligned_wav)

    concat_list = TMP_DIR / "narration_concat.txt"
    with open(concat_list, "w", encoding="utf-8") as f:
        for p in aligned_files:
            f.write(f"file '{p.as_posix()}'\n")

    full_narration = TMP_DIR / "narration_full.wav"
    cmd_concat = [
        ffmpeg,
        "-y",
        "-f",
        "concat",
        "-safe",
        "0",
        "-i",
        str(concat_list),
        "-af",
        f"apad=whole_dur={total_film_dur:.3f}",
        "-t",
        f"{total_film_dur:.3f}",
        "-ac",
        "2",
        "-ar",
        "44100",
        str(full_narration),
    ]
    subprocess.run(cmd_concat, check=True, capture_output=True)
    return full_narration


def mix_and_master_audio(
    narration_wav: Path,
    music_wav: Path,
    mastering_cfg: Dict,
    total_dur: float,
) -> Path:
    """
    Mix narration and original score using FFmpeg `sidechaincompress` ducking
    and EBU R128 `-14 LUFS` / `-1 dB` true peak loudness normalisation (`loudnorm`).
    """
    ffmpeg = get_ffmpeg_exe()
    duck = mastering_cfg["ducking"]
    target_lufs = mastering_cfg["target_lufs"]
    true_peak = mastering_cfg["true_peak_db"]

    mastered_wav = TMP_DIR / "master_audio_mix.wav"
    filter_complex = (
        f"[0:a]aformat=sample_fmts=fltp:sample_rates=44100:channel_layouts=stereo,"
        f"volume=1.15,asplit=2[vo_main][vo_sc];"
        f"[1:a]aformat=sample_fmts=fltp:sample_rates=44100:channel_layouts=stereo,"
        f"volume=0.55,afade=t=in:st=0:d=1.5,afade=t=out:st={total_dur - 2.5:.2f}:d=2.5[mus];"
        f"[mus][vo_sc]sidechaincompress="
        f"threshold={duck['threshold']}:ratio={duck['ratio']}:"
        f"attack={duck['attack_ms']}:release={duck['release_ms']}[ducked_mus];"
        f"[vo_main][ducked_mus]amix=inputs=2:duration=first:dropout_transition=0,"
        f"loudnorm=I={target_lufs}:TP={true_peak}:LRA=11[outa]"
    )
    cmd = [
        ffmpeg,
        "-y",
        "-i",
        str(narration_wav),
        "-i",
        str(music_wav),
        "-filter_complex",
        filter_complex,
        "-map",
        "[outa]",
        "-t",
        f"{total_dur:.3f}",
        "-ar",
        "44100",
        "-ac",
        "2",
        str(mastered_wav),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"Audio ducking/loudnorm failed: {proc.stderr[-400:]}")
    return mastered_wav


def assemble_radio_cut(sb: Dict) -> Path:
    """Assemble Phase 1 Checkpoint: `outputs/exports/radio_cut.mp4`."""
    print("  -> Building Phase 1 Checkpoint: outputs/exports/radio_cut.mp4 ...")
    ffmpeg = get_ffmpeg_exe()
    EXPORTS_DIR.mkdir(parents=True, exist_ok=True)
    TMP_DIR.mkdir(parents=True, exist_ok=True)

    shots = sb["shots"]
    shots_dur = sum(float(s["duration_sec"]) for s in shots)
    narration_wav = build_aligned_narration_track(shots, shots_dur)
    music_wav = MUSIC_DIR / "chosen_score.wav"
    if not music_wav.exists():
        raise FileNotFoundError("Music track missing. Run Stage 5 first.")

    master_audio = mix_and_master_audio(narration_wav, music_wav, sb["audio_mastering"], shots_dur)

    clip_paths: List[Path] = []
    for shot in shots:
        shot_id = shot["shot_id"]
        card_png = TMP_DIR / f"radio_card_{shot_id}.png"
        create_radio_cut_card_png(shot, 1280, 720, card_png)
        clip_mp4 = TMP_DIR / f"radio_clip_{shot_id}.mp4"
        cmd = [
            ffmpeg,
            "-y",
            "-loop",
            "1",
            "-i",
            str(card_png),
            "-t",
            f"{shot['duration_sec']:.2f}",
            "-r",
            "24",
            "-c:v",
            "libx264",
            "-preset",
            "ultrafast",
            "-pix_fmt",
            "yuv420p",
            str(clip_mp4),
        ]
        subprocess.run(cmd, check=True, capture_output=True)
        clip_paths.append(clip_mp4)

    concat_txt = TMP_DIR / "radio_concat.txt"
    with open(concat_txt, "w", encoding="utf-8") as f:
        for p in clip_paths:
            f.write(f"file '{p.as_posix()}'\n")

    out_mp4 = EXPORTS_DIR / "radio_cut.mp4"
    cmd_mux = [
        ffmpeg,
        "-y",
        "-f",
        "concat",
        "-safe",
        "0",
        "-i",
        str(concat_txt),
        "-i",
        str(master_audio),
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-crf",
        "21",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-shortest",
        str(out_mp4),
    ]
    subprocess.run(cmd_mux, check=True, capture_output=True)
    return out_mp4


def assemble_aspect_ratio_export(
    sb: Dict,
    master_audio: Path,
    aspect: str,
    width: int,
    height: int,
    out_filename: str,
) -> Path:
    """Assemble a full subtitled, ducked, loudness-normalised MP4 with AI End Card in 16:9 or 9:16."""
    ffmpeg = get_ffmpeg_exe()
    is_vertical = height > width
    shots = sb["shots"]

    subtitled_clips: List[Path] = []
    for idx, shot in enumerate(shots):
        shot_id = shot["shot_id"]
        src_mp4 = SHOTS_DIR / f"{shot_id}.mp4"
        if not src_mp4.exists():
            raise FileNotFoundError(f"Shot clip missing: {src_mp4}. Run Stage 4 first.")

        sub_png = TMP_DIR / f"sub_{aspect.replace(':', 'x')}_{shot_id}.png"
        create_subtitle_overlay_png(
            shot["subtitle_en"],
            width,
            height,
            is_vertical,
            sub_png,
            subtitle_native=shot.get("narration_text", ""),
        )

        dest_clip = TMP_DIR / f"graded_{aspect.replace(':', 'x')}_{shot_id}.mp4"
        dur = float(shot["duration_sec"])
        fade_clause = f",fade=t=out:st={dur - 0.6:.2f}:d=0.6" if idx == len(shots) - 1 else ""
        filter_complex = (
            f"[0:v]scale={width}:{height}:force_original_aspect_ratio=increase,"
            f"crop={width}:{height},fps=24[bg];"
            f"[bg][1:v]overlay=0:0{fade_clause},format=yuv420p[outv]"
        )
        cmd = [
            ffmpeg,
            "-y",
            "-i",
            str(src_mp4),
            "-i",
            str(sub_png),
            "-filter_complex",
            filter_complex,
            "-map",
            "[outv]",
            "-t",
            f"{dur:.2f}",
            "-r",
            "24",
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "19",
            str(dest_clip),
        ]
        subprocess.run(cmd, check=True, capture_output=True)
        subtitled_clips.append(dest_clip)

    # Append 3-second AI disclosure end card
    end_card_mp4 = TMP_DIR / f"end_card_{aspect.replace(':', 'x')}.mp4"
    create_end_card_mp4(sb["end_card"], width, height, end_card_mp4)
    subtitled_clips.append(end_card_mp4)

    concat_txt = TMP_DIR / f"concat_{aspect.replace(':', 'x')}.txt"
    with open(concat_txt, "w", encoding="utf-8") as f:
        for p in subtitled_clips:
            f.write(f"file '{p.as_posix()}'\n")

    EXPORTS_DIR.mkdir(parents=True, exist_ok=True)
    final_mp4 = EXPORTS_DIR / out_filename
    cmd_final = [
        ffmpeg,
        "-y",
        "-f",
        "concat",
        "-safe",
        "0",
        "-i",
        str(concat_txt),
        "-i",
        str(master_audio),
        "-c:v",
        "libx264",
        "-preset",
        "fast",
        "-crf",
        "19",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-metadata",
        f"title={sb['title']} ({sb['title_native']})",
        "-metadata",
        "comment=Made with AI - 10 Academy Heritage Short (Models: Gemini 3.8 TTS, FLUX, Wan 2.2, ACE-Step 1.5)",
        "-movflags",
        "+faststart",
        "-shortest",
        str(final_mp4),
    ]
    subprocess.run(cmd_final, check=True, capture_output=True)
    return final_mp4


def run_stage(mode: str = "all") -> None:
    print(f"\n=== Stage 6: FFmpeg Assembly, Audio Ducking, -14 LUFS Mastering & Exports (mode={mode}) ===")
    sb = load_and_validate_storyboard()

    t0 = time.perf_counter()
    radio_path = assemble_radio_cut(sb)
    dt_radio = (time.perf_counter() - t0) * 1000
    log_run(
        stage="06_assemble",
        provider="local_ffmpeg",
        model="ffmpeg-radio-cut",
        item_id="radio_cut",
        parameters={"resolution": "1280x720", "lufs": sb["audio_mastering"]["target_lufs"]},
        seed=None,
        latency_ms=dt_radio,
        cost_usd_actual=0.0,
        cost_usd_list_equivalent=0.0,
        status="success",
        output_path="outputs/exports/radio_cut.mp4",
        notes="Assembled Phase 1 Radio Cut prototype (Amharic narration + ducked score + subtitles).",
    )
    print(f"  [GENERATED] outputs/exports/radio_cut.mp4 in {dt_radio:.0f} ms")

    if mode == "radio-cut":
        return

    shots = sb["shots"]
    total_dur = sum(float(s["duration_sec"]) for s in shots) + float(sb["end_card"]["duration_sec"])
    narration_wav = build_aligned_narration_track(shots, total_dur)
    music_wav = MUSIC_DIR / "chosen_score.wav"
    master_audio = mix_and_master_audio(narration_wav, music_wav, sb["audio_mastering"], total_dur)

    exports: List[Tuple[str, int, int, str]] = [
        ("16:9", 1280, 720, "heritage_16x9.mp4"),
        ("9:16", 720, 1280, "heritage_9x16.mp4"),
    ]
    for aspect, w, h, fname in exports:
        t_exp = time.perf_counter()
        out_path = assemble_aspect_ratio_export(sb, master_audio, aspect, w, h, fname)
        dt_exp = (time.perf_counter() - t_exp) * 1000
        size_mb = out_path.stat().st_size / (1024 * 1024)
        log_run(
            stage="06_assemble",
            provider="local_ffmpeg",
            model="ffmpeg-sidechain-loudnorm-subtitles",
            item_id=f"export_{aspect.replace(':', 'x')}",
            parameters={
                "aspect_ratio": aspect,
                "resolution": f"{w}x{h}",
                "target_lufs": sb["audio_mastering"]["target_lufs"],
                "true_peak_db": sb["audio_mastering"]["true_peak_db"],
                "ducking": sb["audio_mastering"]["ducking"],
                "end_card_sec": sb["end_card"]["duration_sec"],
            },
            seed=None,
            latency_ms=dt_exp,
            cost_usd_actual=0.0,
            cost_usd_list_equivalent=0.0,
            status="success",
            output_path=f"outputs/exports/{fname}",
            notes=f"Exported final {aspect} MP4 ({total_dur:.1f}s, {size_mb:.2f} MB) with AI end card.",
        )
        print(
            f"  [GENERATED] outputs/exports/{fname} ({aspect}, {w}x{h}, {total_dur:.1f}s, "
            f"{size_mb:.2f} MB) in {dt_exp:.0f} ms"
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Stage 6: Final Video Assembly & Mastering")
    parser.add_argument(
        "--mode",
        choices=["all", "radio-cut"],
        default="all",
        help="Build only radio-cut or all final exports (16:9 and 9:16)",
    )
    args = parser.parse_args()
    run_stage(mode=args.mode)
