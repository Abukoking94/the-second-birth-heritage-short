# ARCHITECTURE.md — Pipeline Design, Stage Contracts, SHA-256 Caching & Failure Recovery

---

## 1. Architectural Philosophy: One Contract, Six Deterministic Stages

The pipeline is built as a modular software studio where **`storyboard.json`** is the single source of truth between every stage. No prompt, seed, shot duration, voice style, or mastering target is hardcoded inside Python logic. Every stage script reads `storyboard.json`, validates it against **`schema/storyboard.schema.json`**, computes a deterministic **SHA-256 input hash** for each work unit, executes only what changed, writes its output to `outputs/`, and appends a structured telemetry line to **`runs.jsonl`**.

```mermaid
flowchart TD
    ENV[".env\n(Secrets Isolated)"] -.-> S1 & S2 & S3
    SB["storyboard.json\n(Master Contract)"] --> VAL["schema/storyboard.schema.json\n(jsonschema Draft 2020-12)"]
    VAL --> S1["Stage 1: pipeline/01_script.py\nGemini Flash Script & Pacing Audit"]
    VAL --> S2["Stage 2: pipeline/02_narration.py\nGemini 3.8 Flash TTS (Amharic WAVs + SRT)"]
    VAL --> S3["Stage 3: pipeline/03_keyframes.py\nCloudflare Workers AI FLUX.1/2 (Ref Sheet + 10 Keyframes)"]
    S3 --> S4["Stage 4: pipeline/04_shots.py\nKaggle Wan 2.2 TI2V-5B Sync + FFmpeg 24fps Ken Burns Engine"]
    VAL --> S5["Stage 5: pipeline/05_music.py\nKaggle ACE-Step 1.5 Sync + Ethiopian Tizita Minor Score"]
    S2 & S4 & S5 --> S6["Stage 6: pipeline/06_assemble.py\nFFmpeg Mastering: Sidechain Ducking + -14 LUFS + Subtitles + AI End Card"]
    S6 --> EXP1["outputs/exports/radio_cut.mp4\n(Phase 1 Prototype)"]
    S6 --> EXP2["outputs/exports/heritage_16x9.mp4\n(Final Horizontal 16:9)"]
    S6 --> EXP3["outputs/exports/heritage_9x16.mp4\n(Final Vertical 9:16)"]
    S1 & S2 & S3 & S4 & S5 & S6 --> LOG["runs.jsonl\n(Append-Only Telemetry Log)"]
```

---

## 2. Stage Boundaries & Input/Output Contracts

| Stage Script | Input Contract (`storyboard.json` fields) | Model / Engine | Output Artifacts |
| :--- | :--- | :--- | :--- |
| **`pipeline/01_script.py`** | `title`, `language`, `shots[*].{shot_id, duration_sec, narration_text, subtitle_en}` | `gemini-3.5-flash-lite` / `gemini-flash-lite-latest` | `outputs/script_audit.json` |
| **`pipeline/02_narration.py`** | `language_code`, `shots[*].{shot_id, narration_text, tts_voice, tts_style, subtitle_en, duration_sec}` | `gemini-3.8-flash-tts` (rotating fallback across 4 Gemini TTS endpoints) | `outputs/narration/shot_01.wav` ... `shot_10.wav`<br>`outputs/narration/subtitles.srt` |
| **`pipeline/03_keyframes.py`** | `style_block`, `character_sheet`, `shots[*].{shot_id, keyframe_prompt, use_character_ref, seed}` | `@cf/black-forest-labs/flux-1-schnell` / `flux-2-klein-4b` (Cloudflare Workers AI) | `outputs/refs/character_sheet.png`<br>`outputs/keyframes/shot_01.png` ... `shot_10.png` |
| **`pipeline/04_shots.py`** | `shots[*].{shot_id, motion_prompt, camera_movement, ken_burns_direction, duration_sec, seed}` + Stage 3 PNGs | `Wan2.2-TI2V-5B` (Kaggle 2×T4 GPU sync) + `FFmpeg zoompan` (24fps deterministic local engine) | `outputs/shots/shot_01.mp4` ... `shot_10.mp4` |
| **`pipeline/05_music.py`** | `music_cue.{cue_id, caption, bpm, key, duration_sec, seeds, chosen_seed}` | `ACE-Step-1.5` (Kaggle GPU sync) + Ethiopian Tizita Minor Acoustic Krar/Washint Synth | `outputs/music/candidate_101.wav`, `202.wav`, `303.wav`<br>`outputs/music/chosen_score.wav` |
| **`pipeline/06_assemble.py`** | `audio_mastering`, `end_card`, `aspect_ratios`, `shots[*]` + Stage 2, 4, 5 outputs | `FFmpeg v9.0` (`sidechaincompress`, `loudnorm`, `overlay`, `libx264`, `aac`) | `outputs/exports/radio_cut.mp4`<br>`outputs/exports/heritage_16x9.mp4`<br>`outputs/exports/heritage_9x16.mp4` |

---

## 3. Fine-Grained SHA-256 Input-Hash Caching (`outputs/cache_manifest.json`)

A core engineering requirement of the challenge is that **modifying one shot in `storyboard.json` and re-running the pipeline must regenerate only that shot**.

### How Our Caching Engine Works (`pipeline/utils.py`)
1. **Scoped Canonical Payload Hashing:**
   Instead of hashing the entire `storyboard.json` file (which would invalidate all 10 shots whenever 1 character changes), each stage hashes **only the specific dictionary slice affecting that individual item**:
   - **Stage 2 (`02_narration:shot_05`):** Hashes `{"shot_id": "shot_05", "narration_text": ..., "tts_voice": ..., "tts_style": ..., "language_code": ...}`.
   - **Stage 3 (`03_keyframes:shot_05`):** Hashes `{"shot_id": "shot_05", "composed_prompt": ..., "seed": ..., "character_ref_seed": ...}`.
   - **Stage 4 (`04_shots:shot_05`):** Hashes `{"shot_id": "shot_05", "keyframe_mtime_size": ..., "motion_prompt": ..., "camera_movement": ..., "ken_burns_direction": ..., "duration_sec": ..., "seed": ..., "has_wan_clip": ...}`.
2. **Verification Before Execution:**
   `check_cache(stage, item_id, input_hash, output_path)` checks two invariants:
   - Does `output_path` exist on disk with non-zero byte size?
   - Does `outputs/cache_manifest.json[f"{stage}:{item_id}"]["input_hash"]` equal the freshly computed 16-char SHA-256 digest?
3. **Selective Regeneration & Upstream Propagation:**
   - If you edit `shot_05.narration_text` in `storyboard.json` and run `python run_pipeline.py`, Stages 1, 3, 4, and 5 hit 100% cache (`0` image/video regenerations), Stage 2 skips `shot_01`–`shot_04` and `shot_06`–`shot_10`, makes **exactly 1 cloud API call** to `gemini-3.8-flash-tts` for `shot_05`, and Stage 6 re-muxes the final MP4s.
   - If you edit `shot_05.keyframe_prompt`, Stage 3 regenerates **only `outputs/keyframes/shot_05.png`**, Stage 4 detects the updated keyframe byte signature and re-animates **only `outputs/shots/shot_05.mp4`**, and all other 9 shots remain cached.

---

## 4. Resilience, Retries & Multi-Tier Failure Handling

Every external model dependency is wrapped in a three-layer defence pyramid so a quota wall, network blip, or GPU queue never leaves the pipeline broken:

```mermaid
flowchart LR
    CALL["Stage Model Call"] --> L1["Layer 1: Exponential Backoff Retries\n(with_retries: 2s -> 4s -> 8s)"]
    L1 -- "HTTP 429 / 503 / Timeout" --> L2["Layer 2: Cross-Model Endpoint Rotation\n(e.g. gemini-3.8-flash-tts -> 3.8-flash-lite-tts -> 2.5-flash-preview-tts)"]
    L2 -- "Quota Exhausted / Offline" --> L3["Layer 3: Deterministic Local Fallback\n(FFmpeg Ken Burns zoompan / Tizita Synth / PIL Slate)"]
```

1. **Layer 1 — Exponential Backoff Retries (`with_retries` in `pipeline/utils.py`):**
   Transient network timeouts or Cloudflare/Google edge 502/503 responses are automatically retried up to 3 times with exponential backoff (`2.0s → 4.0s → 8.0s`).
2. **Layer 2 — Cross-Model Pool Rotation:**
   - **Text/Script Stage:** Automatically rotates across `gemini-3.5-flash-lite` → `gemini-flash-lite-latest` → `gemini-3.1-flash-lite` when `gemini-3.8-flash` experiences preview capacity 503s.
   - **TTS Stage:** Automatically rotates across 4 distinct Gemini TTS model families (`gemini-3.8-flash-tts`, `gemini-3.8-flash-lite-tts`, `gemini-2.5-flash-preview-tts`, `gemini-3.1-flash-tts-preview`) to multiply effective free-tier RPM throughput by 4×.
3. **Layer 3 — Deterministic Local Fallbacks (Zero-Failure Guarantee):**
   - **Video (`04_shots.py`):** seamlessly blends pre-rendered Kaggle **Wan 2.2 TI2V-5B** clips (`outputs/shots/wan22/shot_XX.mp4`) with our local **24fps 720p FFmpeg `zoompan` Ken Burns engine**, ensuring every shot has smooth camera movement (`zoom_in`, `zoom_out`, `pan_right`, `pan_left`, `pan_up`) even when offline or out of GPU quota.
   - **Music (`05_music.py`):** syncs Kaggle **ACE-Step 1.5** outputs (`outputs/music/acestep/`) and includes a zero-dependency **Ethiopian Tizita Minor polyphonic acoustic krar & washint synthesizer** that generates all 3 candidate seeds (`101`, `202`, `303`) locally on any machine.

---

## 5. Audio Mastering & Dual Aspect-Ratio Framing (`06_assemble.py`)

1. **Sample-Accurate Voice-to-Picture Lock:**
   Each shot's narration WAV (`outputs/narration/shot_XX.wav`) is resampled to 44.1 kHz and time-aligned (`apad=whole_dur=...`) to match `shot["duration_sec"]` in `storyboard.json` so narration never drifts across shot boundaries.
2. **Sidechain Compression (Audio Ducking):**
   We split the narration stem into `[vo_main]` and `[vo_sc]`, feeding `[vo_sc]` as the sidechain trigger into FFmpeg's `sidechaincompress` filter on the score:
   ```text
   sidechaincompress=threshold=0.02:ratio=6.0:attack=300:release=1500
   ```
   When the Amharic narrator speaks, the score ducks smoothly by ~8–10 dB within 300 ms and blooms back gently over 1500 ms during pauses.
3. **EBU R128 / Platform Loudness Normalisation:**
   The combined mix passes through `loudnorm=I=-14.0:TP=-1.0:LRA=11`, delivering the exact `-14 LUFS` integrated loudness and `-1.0 dB` true-peak ceiling expected by YouTube, TikTok, and Meta.
4. **Dual Aspect Ratio (`16:9` & `9:16`) Safe-Area Subtitling:**
   - All keyframe prompts specify `"centered composition"` so the protagonist sits inside the central 50% horizontal corridor.
   - `heritage_16x9.mp4` renders at `1280×720` (24fps) with subtitles placed at an 8% bottom margin.
   - `heritage_9x16.mp4` center-crops and scales to `720×1280` (24fps) and elevates burned-in English subtitles to a **20% bottom safe margin** so platform UI overlays never obscure the text.
