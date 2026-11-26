"""
Raising the Ceiling: Full 3-Language Audio & Video Master Generator (`ceiling/generate_multilang_tracks.py`)
- Generates full 10-shot narrations in:
  1. Amharic (`am-ET`, `outputs/narration/shot_01..10.wav` — already cached with Orus voice)
  2. Afaan Oromo (`om-ET`, `outputs/narration/oromo/shot_01..10.wav` — locked Orus deep male voice)
  3. Tigrinya (`ti-ET`, `outputs/narration/tigrinya/shot_01..10.wav` — locked Orus deep male voice)
- Re-assembles `outputs/exports/heritage_16x9.mp4` and `outputs/exports/heritage_9x16.mp4` with
  Dual Bilingual Burned-in Subtitles (Amharic in Gold + English in White).
- Masters 3 time-synced, sidechain-ducked, -14.0 LUFS audio tracks (`audio_amharic.mp3`,
  `audio_oromo.mp3`, `audio_tigrinya.mp3`) for instant mid-playback language switching on the
  Vercel website, plus standalone Oromo and Tigrinya 16:9 MP4 exports.
"""

import importlib.util
import subprocess
import sys
import time
import wave
from pathlib import Path
from typing import Dict, List

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from pipeline.utils import (
    ROOT_DIR,
    check_cache,
    compute_input_hash,
    get_ffmpeg_exe,
    load_and_validate_storyboard,
    log_run,
    record_cache,
)

spec2 = importlib.util.spec_from_file_location("stage_02", str(ROOT_DIR / "pipeline" / "02_narration.py"))
s2 = importlib.util.module_from_spec(spec2)  # type: ignore[arg-type]
spec2.loader.exec_module(s2)  # type: ignore[union-attr]

spec6 = importlib.util.spec_from_file_location("stage_06", str(ROOT_DIR / "pipeline" / "06_assemble.py"))
s6 = importlib.util.module_from_spec(spec6)  # type: ignore[arg-type]
spec6.loader.exec_module(s6)  # type: ignore[union-attr]


def generate_language_shots(
    sb: Dict,
    lang_key: str,
    text_field: str,
    lang_code: str,
    out_subdir: Path,
) -> None:
    out_subdir.mkdir(parents=True, exist_ok=True)
    shots = sb["shots"]
    for idx, shot in enumerate(shots):
        shot_id = shot["shot_id"]
        text = shot[text_field]
        out_wav = out_subdir / f"{shot_id}.wav"

        h_payload = {
            "lang": lang_key,
            "shot_id": shot_id,
            "text": text,
            "voice": "Orus",
        }
        in_hash = compute_input_hash(h_payload)
        cache_stage = f"02_narration_{lang_key}"

        if check_cache(cache_stage, shot_id, in_hash, out_wav):
            print(f"  [CACHE HIT] {lang_key}:{shot_id} unchanged (hash={in_hash})")
            continue

        t0 = time.perf_counter()
        try:
            wav_bytes, model_used, note = s2.call_gemini_tts(
                narration_text=text,
                tts_style=shot["tts_style"],
                tts_voice="Orus",
                preferred_model_idx=idx,
            )
            status = "success"
        except Exception as exc:
            print(f"  [WARN] {lang_key}:{shot_id} cloud TTS fallback ({exc})")
            wav_bytes = s2.synthesize_fallback_speech_envelope(text, shot["duration_sec"])
            model_used = "local-prosody-fallback"
            note = f"Fallback: {str(exc)[:80]}"
            status = "fallback"

        dt_ms = (time.perf_counter() - t0) * 1000
        with open(out_wav, "wb") as f:
            f.write(wav_bytes)
        dur = s2.get_wav_duration(out_wav)
        record_cache(cache_stage, shot_id, in_hash, out_wav, {"model": model_used, "dur": round(dur, 2)})
        log_run(
            stage=cache_stage,
            provider="google_ai_studio" if status == "success" else "local_fallback",
            model=model_used,
            item_id=shot_id,
            parameters={"voice": "Orus", "language": lang_code, "char_count": len(text)},
            seed=shot["seed"],
            latency_ms=dt_ms,
            cost_usd_actual=0.0,
            cost_usd_list_equivalent=0.0012 if status == "success" else 0.0,
            status=status,
            output_path=str(out_wav.relative_to(ROOT_DIR)).replace("\\", "/"),
            input_hash=in_hash,
            cache_hit=False,
            notes=f"{note} (dur={dur:.2f}s)",
        )
        print(f"  [GENERATED] {lang_key}/{shot_id}.wav via {model_used} in {dt_ms:.0f} ms ({dur:.2f}s)")
        if status == "success":
            time.sleep(1.3)


def build_language_master_audio(
    sb: Dict,
    lang_key: str,
    narration_dir: Path,
    total_dur: float,
) -> Path:
    ffmpeg = get_ffmpeg_exe()
    tmp_dir = ROOT_DIR / "outputs" / "tmp" / lang_key
    tmp_dir.mkdir(parents=True, exist_ok=True)
    aligned_files: List[Path] = []

    for shot in sb["shots"]:
        shot_id = shot["shot_id"]
        raw_wav = narration_dir / f"{shot_id}.wav"
        aligned_wav = tmp_dir / f"aligned_{shot_id}.wav"
        dur = float(shot["duration_sec"])
        raw_dur = dur
        try:
            with wave.open(str(raw_wav), "rb") as wf:
                raw_dur = wf.getnframes() / float(wf.getframerate())
        except Exception:
            raw_dur = dur

        target_window = max(1.0, dur - 0.25)
        if raw_dur > target_window:
            tempo = min(1.55, max(1.02, raw_dur / target_window))
            af_chain = f"atempo={tempo:.3f},aresample=44100,apad=whole_dur={dur:.3f}"
        else:
            af_chain = f"aresample=44100,apad=whole_dur={dur:.3f}"

        subprocess.run(
            [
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
            ],
            check=True,
            capture_output=True,
        )
        aligned_files.append(aligned_wav)

    concat_list = tmp_dir / "concat.txt"
    with open(concat_list, "w", encoding="utf-8") as f:
        for p in aligned_files:
            f.write(f"file '{p.as_posix()}'\n")

    full_vo = tmp_dir / "vo_full.wav"
    subprocess.run(
        [
            ffmpeg,
            "-y",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(concat_list),
            "-af",
            f"apad=whole_dur={total_dur:.3f}",
            "-t",
            f"{total_dur:.3f}",
            "-ac",
            "2",
            "-ar",
            "44100",
            str(full_vo),
        ],
        check=True,
        capture_output=True,
    )

    music_wav = ROOT_DIR / "outputs" / "music" / "chosen_score.wav"
    master_wav = s6.mix_and_master_audio(full_vo, music_wav, sb["audio_mastering"], total_dur)
    out_mp3 = ROOT_DIR / "outputs" / "exports" / f"audio_{lang_key}.mp3"
    subprocess.run(
        [
            ffmpeg,
            "-y",
            "-i",
            str(master_wav),
            "-c:a",
            "libmp3lame",
            "-b:a",
            "192k",
            str(out_mp3),
        ],
        check=True,
        capture_output=True,
    )
    print(f"  [MASTERED] outputs/exports/audio_{lang_key}.mp3 (-14.0 LUFS, sidechain ducked)")
    return out_mp3


def mux_alternate_language_mp4(base_mp4: Path, audio_mp3: Path, out_mp4: Path) -> None:
    ffmpeg = get_ffmpeg_exe()
    subprocess.run(
        [
            ffmpeg,
            "-y",
            "-i",
            str(base_mp4),
            "-i",
            str(audio_mp3),
            "-map",
            "0:v:0",
            "-map",
            "1:a:0",
            "-c:v",
            "copy",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-movflags",
            "+faststart",
            "-shortest",
            str(out_mp4),
        ],
        check=True,
        capture_output=True,
    )
    print(f"  [EXPORTED] {out_mp4.relative_to(ROOT_DIR)}")


def main() -> None:
    print("=== Building Full 3-Language (Amharic, Afaan Oromo, Tigrinya) + Bilingual Subtitle Masters ===")
    sb = load_and_validate_storyboard()
    total_dur = sum(float(s["duration_sec"]) for s in sb["shots"]) + float(sb["end_card"]["duration_sec"])

    # 1. Re-run Stage 6 assembly first so heritage_16x9.mp4 and heritage_9x16.mp4 have Dual Bilingual (Amharic + English) burned-in subtitles
    s6.run_stage(mode="all")

    # 2. Export Amharic master audio MP3
    build_language_master_audio(sb, "amharic", ROOT_DIR / "outputs" / "narration", total_dur)

    # 3. Generate & master Afaan Oromo 10-shot narration
    print("\n--- Generating 10-Shot Afaan Oromo Narration (Orus Deep Male Voice) ---")
    oromo_dir = ROOT_DIR / "outputs" / "narration" / "oromo"
    generate_language_shots(sb, "oromo", "narration_oromo", "om-ET", oromo_dir)
    oromo_mp3 = build_language_master_audio(sb, "oromo", oromo_dir, total_dur)

    # 4. Generate & master Tigrinya 10-shot narration
    print("\n--- Generating 10-Shot Tigrinya Narration (Orus Deep Male Voice) ---")
    tigrinya_dir = ROOT_DIR / "outputs" / "narration" / "tigrinya"
    generate_language_shots(sb, "tigrinya", "narration_tigrinya", "ti-ET", tigrinya_dir)
    tigrinya_mp3 = build_language_master_audio(sb, "tigrinya", tigrinya_dir, total_dur)

    # 5. Fast-mux standalone Oromo and Tigrinya 16:9 and 9:16 MP4 files
    base_16x9 = ROOT_DIR / "outputs" / "exports" / "heritage_16x9.mp4"
    base_9x16 = ROOT_DIR / "outputs" / "exports" / "heritage_9x16.mp4"
    mux_alternate_language_mp4(base_16x9, oromo_mp3, ROOT_DIR / "outputs" / "exports" / "heritage_16x9_oromo.mp4")
    mux_alternate_language_mp4(base_9x16, oromo_mp3, ROOT_DIR / "outputs" / "exports" / "heritage_9x16_oromo.mp4")
    mux_alternate_language_mp4(base_16x9, tigrinya_mp3, ROOT_DIR / "outputs" / "exports" / "heritage_16x9_tigrinya.mp4")
    mux_alternate_language_mp4(base_9x16, tigrinya_mp3, ROOT_DIR / "outputs" / "exports" / "heritage_9x16_tigrinya.mp4")


if __name__ == "__main__":
    main()
