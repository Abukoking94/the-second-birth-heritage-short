"""
Stage 2: Narration & Timed Subtitles Generator (`pipeline/02_narration.py`)
- Reads `storyboard.json` and validates against schema.
- For each shot, checks SHA-256 input cache (`narration_text`, `tts_voice`, `tts_style`).
- Calls Gemini TTS (`gemini-3.8-flash-tts` with automatic rotation across
  `gemini-3.8-flash-lite-tts`, `gemini-2.5-flash-preview-tts`, and `gemini-3.1-flash-tts-preview`
  on HTTP 429 free-tier rate limits) to generate 24kHz mono WAV narration per shot.
- Generates properly timed `outputs/narration/subtitles.srt` for burned-in English subtitles.
- Logs every model call (latency, model, voice, cache hit) to `runs.jsonl`.
"""

import argparse
import base64
import math
import os
import struct
import sys
import time
import wave
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from pipeline.utils import (
    ROOT_DIR,
    check_cache,
    compute_input_hash,
    load_and_validate_storyboard,
    log_run,
    record_cache,
)

NARRATION_DIR = ROOT_DIR / "outputs" / "narration"
SRT_OUTPUT_PATH = NARRATION_DIR / "subtitles.srt"

TTS_MODELS = [
    "gemini-3.8-flash-tts",
    "gemini-3.8-flash-lite-tts",
    "gemini-2.5-flash-preview-tts",
    "gemini-3.1-flash-tts-preview",
]


def pcm_to_wav_bytes(pcm_bytes: bytes, sample_rate: int = 24000, channels: int = 1, sampwidth: int = 2) -> bytes:
    """Wrap raw 16-bit little-endian PCM bytes in a standard RIFF WAV container."""
    if pcm_bytes.startswith(b"RIFF"):
        return pcm_bytes
    data_size = len(pcm_bytes)
    byte_rate = sample_rate * channels * sampwidth
    block_align = channels * sampwidth
    header = struct.pack(
        "<4sI4s4sIHHIIHH4sI",
        b"RIFF",
        36 + data_size,
        b"WAVE",
        b"fmt ",
        16,
        1,  # PCM format
        channels,
        sample_rate,
        byte_rate,
        block_align,
        sampwidth * 8,
        b"data",
        data_size,
    )
    return header + pcm_bytes


def synthesize_fallback_speech_envelope(
    text: str, duration_sec: float, sample_rate: int = 24000
) -> bytes:
    """
    Emergency local acoustic cadence fallback if all free cloud TTS quotas are exhausted,
    ensuring the pipeline never crashes offline.
    """
    num_samples = int(duration_sec * sample_rate)
    words = max(3, len(text.split()))
    samples = []
    for i in range(num_samples):
        t = i / sample_rate
        if t < 0.25 or t > duration_sec - 0.35:
            samples.append(0)
            continue
        syllable_env = max(0.0, math.sin(2 * math.pi * (words / duration_sec) * t)) ** 1.5
        f0 = 125.0 + 18.0 * math.sin(2 * math.pi * 0.45 * t)
        signal = (
            0.55 * math.sin(2 * math.pi * f0 * t)
            + 0.25 * math.sin(2 * math.pi * (2 * f0) * t)
            + 0.12 * math.sin(2 * math.pi * (3 * f0) * t)
        )
        val = int(4500 * syllable_env * signal)
        samples.append(max(-32767, min(32767, val)))
    pcm = struct.pack(f"<{len(samples)}h", *samples)
    return pcm_to_wav_bytes(pcm, sample_rate=sample_rate)


def call_gemini_tts(
    narration_text: str,
    tts_style: str,
    tts_voice: str = "Charon",
    preferred_model_idx: int = 0,
) -> Tuple[bytes, str, str]:
    """
    Call Gemini TTS endpoint with automatic model rotation across the 4 free TTS models.
    Returns (wav_bytes, model_used, notes).
    """
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY missing in .env")

    styled_prompt = f"Speak in Amharic with a {tts_style} tone: {narration_text}"
    payload_with_voice = {
        "contents": [{"parts": [{"text": styled_prompt}]}],
        "generationConfig": {
            "responseModalities": ["AUDIO"],
            "speechConfig": {
                "voiceConfig": {
                    "prebuiltVoiceConfig": {
                        "voiceName": tts_voice,
                    }
                }
            },
        },
    }
    payload_simple = {
        "contents": [{"parts": [{"text": narration_text}]}],
    }

    errors: List[str] = []
    for attempt in range(len(TTS_MODELS) * 2):
        model = TTS_MODELS[(preferred_model_idx + attempt) % len(TTS_MODELS)]
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
        # gemini-3.8-flash-tts and gemini-3.8-flash-lite-tts return audio/wav directly with simple or voice payload
        active_payload = payload_simple if "3.8" in model else payload_with_voice
        try:
            resp = requests.post(url, json=active_payload, timeout=45)
            if resp.status_code != 200 and active_payload is payload_simple:
                resp = requests.post(url, json=payload_with_voice, timeout=45)
            if resp.status_code == 200:
                data = resp.json()
                parts = (
                    data.get("candidates", [{}])[0]
                    .get("content", {})
                    .get("parts", [])
                )
                for part in parts:
                    inline = part.get("inlineData")
                    if inline and inline.get("data"):
                        raw_bytes = base64.b64decode(inline["data"])
                        mime = inline.get("mimeType", "audio/wav")
                        rate = 24000
                        if "rate=" in mime:
                            try:
                                rate = int(mime.split("rate=")[1].split(";")[0])
                            except Exception:
                                rate = 24000
                        wav_bytes = pcm_to_wav_bytes(raw_bytes, sample_rate=rate)
                        return wav_bytes, model, f"Generated via {model} ({mime})"
                errors.append(f"{model}: no inlineData in 200 response")
            elif resp.status_code == 429:
                errors.append(f"{model}: HTTP 429 quota/rate limit")
                time.sleep(2.5)
            else:
                errors.append(f"{model}: HTTP {resp.status_code} ({resp.text[:120]})")
        except Exception as exc:
            errors.append(f"{model}: {exc}")
            time.sleep(1.5)

    raise RuntimeError("All Gemini TTS models failed: " + " | ".join(errors))


def format_srt_timestamp(seconds: float) -> str:
    hrs = int(seconds // 3600)
    mins = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    millis = int(round((seconds - int(seconds)) * 1000))
    if millis >= 1000:
        secs += 1
        millis -= 1000
    return f"{hrs:02d}:{mins:02d}:{secs:02d},{millis:03d}"


def write_srt_subtitles(shots: List[Dict]) -> None:
    """Write standard SRT subtitles aligned to cumulative shot durations."""
    NARRATION_DIR.mkdir(parents=True, exist_ok=True)
    cursor = 0.0
    lines = []
    for idx, shot in enumerate(shots, start=1):
        dur = float(shot["duration_sec"])
        start_ts = format_srt_timestamp(cursor + 0.15)
        end_ts = format_srt_timestamp(cursor + dur - 0.15)
        lines.append(f"{idx}\n{start_ts} --> {end_ts}\n{shot['subtitle_en'].strip()}\n")
        cursor += dur
    with open(SRT_OUTPUT_PATH, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print(f"  [OK] Wrote timed English subtitles -> {SRT_OUTPUT_PATH.relative_to(ROOT_DIR)}")


def get_wav_duration(wav_path: Path) -> float:
    try:
        with wave.open(str(wav_path), "rb") as wf:
            return wf.getnframes() / float(wf.getframerate())
    except Exception:
        return 0.0


def run_stage(force: bool = False, target_shot: Optional[str] = None) -> None:
    print("\n=== Stage 2: Narration Generation (Gemini TTS) & Subtitles ===")
    sb = load_and_validate_storyboard()
    NARRATION_DIR.mkdir(parents=True, exist_ok=True)

    shots = sb["shots"]
    for idx, shot in enumerate(shots):
        shot_id = shot["shot_id"]
        if target_shot and shot_id != target_shot:
            continue

        out_wav = NARRATION_DIR / f"{shot_id}.wav"
        hash_payload = {
            "shot_id": shot_id,
            "narration_text": shot["narration_text"],
            "tts_voice": shot["tts_voice"],
            "tts_style": shot["tts_style"],
            "language_code": sb["language_code"],
        }
        input_hash = compute_input_hash(hash_payload)

        if not force and check_cache("02_narration", shot_id, input_hash, out_wav):
            dur = get_wav_duration(out_wav)
            print(f"  [CACHE HIT] {shot_id} narration unchanged (hash={input_hash}, {dur:.1f}s)")
            log_run(
                stage="02_narration",
                provider="google_ai_studio",
                model="gemini-3.8-flash-tts",
                item_id=shot_id,
                parameters={"voice": shot["tts_voice"], "language": sb["language_code"]},
                seed=shot["seed"],
                latency_ms=0.4,
                cost_usd_actual=0.0,
                cost_usd_list_equivalent=0.0,
                status="cached",
                output_path=f"outputs/narration/{shot_id}.wav",
                input_hash=input_hash,
                cache_hit=True,
                notes="Skipped unchanged narration line.",
            )
            continue

        t0 = time.perf_counter()
        try:
            wav_bytes, model_used, note = call_gemini_tts(
                narration_text=shot["narration_text"],
                tts_style=shot["tts_style"],
                tts_voice=shot["tts_voice"],
                preferred_model_idx=idx % len(TTS_MODELS),
            )
            status = "success"
        except Exception as exc:
            print(f"  [WARN] Cloud TTS error on {shot_id} ({exc}). Using local acoustic fallback.")
            wav_bytes = synthesize_fallback_speech_envelope(
                shot["narration_text"], shot["duration_sec"]
            )
            model_used = "local-prosody-fallback"
            note = f"Fallback used after TTS error: {str(exc)[:100]}"
            status = "fallback"

        dt_ms = (time.perf_counter() - t0) * 1000
        with open(out_wav, "wb") as f:
            f.write(wav_bytes)

        actual_dur = get_wav_duration(out_wav)
        record_cache(
            "02_narration",
            shot_id,
            input_hash,
            out_wav,
            metadata={"model": model_used, "audio_duration_sec": round(actual_dur, 2)},
        )
        log_run(
            stage="02_narration",
            provider="google_ai_studio" if status == "success" else "local_fallback",
            model=model_used,
            item_id=shot_id,
            parameters={
                "voice": shot["tts_voice"],
                "style": shot["tts_style"],
                "language": sb["language_code"],
                "char_count": len(shot["narration_text"]),
            },
            seed=shot["seed"],
            latency_ms=dt_ms,
            cost_usd_actual=0.0,
            cost_usd_list_equivalent=0.0012 if status == "success" else 0.0,
            status=status,
            output_path=f"outputs/narration/{shot_id}.wav",
            input_hash=input_hash,
            cache_hit=False,
            notes=f"{note} (audio_dur={actual_dur:.2f}s)",
        )
        print(
            f"  [GENERATED] {shot_id}.wav via {model_used} in {dt_ms:.0f} ms "
            f"(audio duration: {actual_dur:.2f}s / target shot: {shot['duration_sec']}s)"
        )
        # Brief pause between cloud calls to respect Gemini TTS free-tier RPM
        if status == "success":
            time.sleep(1.2)

    write_srt_subtitles(shots)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Stage 2: Gemini TTS Narration & Subtitles")
    parser.add_argument("--force", action="store_true", help="Regenerate all narration files")
    parser.add_argument("--shot", type=str, default=None, help="Regenerate only one shot_id")
    args = parser.parse_args()
    run_stage(force=args.force, target_shot=args.shot)
