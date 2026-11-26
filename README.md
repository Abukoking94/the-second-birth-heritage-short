# The Second Birth (ሁለተኛው ልደት) — AI Heritage Short & Reproducible Pipeline

> 🌐 **Live Interactive Multilingual Cinema Studio & Showcase:** **[https://abukoking94.github.io/the-second-birth-heritage-short/](https://abukoking94.github.io/the-second-birth-heritage-short/)**
> 📱 **Direct Vertical (9:16) MP4 (Zero-Login):** **[https://abukoking94.github.io/the-second-birth-heritage-short/outputs/exports/heritage_9x16.mp4](https://abukoking94.github.io/the-second-birth-heritage-short/outputs/exports/heritage_9x16.mp4)**
> 🎬 **Direct Horizontal (16:9) MP4 (Zero-Login):** **[https://abukoking94.github.io/the-second-birth-heritage-short/outputs/exports/heritage_16x9.mp4](https://abukoking94.github.io/the-second-birth-heritage-short/outputs/exports/heritage_16x9.mp4)**
> 📄 **Online Written Report:** **[https://abukoking94.github.io/the-second-birth-heritage-short/REPORT_PRINT.html](https://abukoking94.github.io/the-second-birth-heritage-short/REPORT_PRINT.html)**


> **10 Academy B2W0: AI-Content Generation — The Heritage Short**
> **Story:** How my father—a brilliant top student from a poor Ethiopian village—was drawn by friends into a student political group he did not understand, survived an underground prison beating only because the soldiers had exhausted their strength on the prisoner before him, and emerged with a "second birth" and three timeless life lessons: **Discernment**, **Deep Human Compassion**, and **Gratitude for Freedom**.
> **Language:** Narrated in **Amharic (አማርኛ)** with burned-in safe-area **English subtitles** and an original **Ethiopian Tizita Minor (Krar & Washint)** instrumental score.

---

## 1. One-Command Quickstart (Reproduce the Whole Film from a Clean Clone)

A stranger can clone this repository, configure `.env`, and run **one command** to validate `storyboard.json` against its JSON Schema and regenerate the entire film in both horizontal (`16:9`) and vertical (`9:16`) aspect ratios:

```bash
# 1. Install dependencies (includes portable FFmpeg v9.0.2 via imageio-ffmpeg)
pip install -r requirements.txt

# 2. Copy .env.example to .env and add your free API keys (Gemini + Cloudflare Workers AI)
cp .env.example .env

# 3. Run the entire 6-stage pipeline end-to-end with ONE command:
python run_pipeline.py --mode full
# (Or if using GNU Make: `make film`)
```

### Additional Commands &Selective Shot Regeneration
```bash
# Run Phase 1 multi-provider connectivity smoke test & storyboard schema audit:
python pipeline/01_script.py --smoke-test

# Build only the Phase 1 Radio Cut prototype (outputs/exports/radio_cut.mp4):
python run_pipeline.py --mode radio-cut

# Live Selective Regeneration Demo (edit 1 shot in storyboard.json, then run):
python run_pipeline.py --mode full
# -> SHA-256 input caching skips all 9 unchanged shots and regenerates ONLY the modified shot!

# Run "Raising the Ceiling" Multi-Language TTS Benchmark (Amharic vs. Tigrinya vs. Afaan Oromo):
python ceiling/multilang_benchmark.py

# Launch "Raising the Ceiling" Family Heritage Studio Web App (Gradio UI) or MCP Server:
python ceiling/app_gradio.py
python ceiling/mcp_server.py
```

---

## 2. What the Pipeline Does (The 6 Stages Around `storyboard.json`)

Every stage is an independent Python script in `pipeline/` that reads **`storyboard.json`** (validated before every run against **`schema/storyboard.schema.json`**), checks **`outputs/cache_manifest.json`** via a deterministic 16-character **SHA-256 input hash**, executes only when inputs change, and appends a structured telemetry line to **`runs.jsonl`**:

| Stage | Script | Model / Engine | Output Artifacts |
| :---: | :--- | :--- | :--- |
| **1. Script & Audit** | [`pipeline/01_script.py`](pipeline/01_script.py) | `gemini-3.5-flash-lite` (Google AI Studio) | Validates `storyboard.json` against JSON Schema; audits Amharic speech pacing & subtitle compliance → `outputs/script_audit.json` |
| **2. Narration** | [`pipeline/02_narration.py`](pipeline/02_narration.py) | `gemini-3.8-flash-tts` (4-model rotation pool) | Synthesizes 24 kHz Amharic narration per shot (`outputs/narration/shot_01.wav`..`shot_10.wav`) + timed captions (`outputs/narration/subtitles.srt`) |
| **3. Keyframes** | [`pipeline/03_keyframes.py`](pipeline/03_keyframes.py) | `@cf/black-forest-labs/flux-1-schnell` & `flux-2-klein-4b` (Cloudflare Workers AI) | Generates locked Character & Style Reference Sheet (`outputs/refs/character_sheet.png`) + 10 consistent shot keyframes (`outputs/keyframes/shot_01.png`..`shot_10.png`) |
| **4. Moving Shots** | [`pipeline/04_shots.py`](pipeline/04_shots.py) | `Wan2.2-TI2V-5B` (Kaggle 2×T4 sync) + `FFmpeg 24fps Ken Burns` | Syncs Kaggle `Wan 2.2` I2V clips (`outputs/shots/wan22/`) and renders 2× oversampled 24fps multi-directional camera motion (`outputs/shots/shot_01.mp4`..`shot_10.mp4`) |
| **5. Music Score** | [`pipeline/05_music.py`](pipeline/05_music.py) | `ACE-Step-1.5` (Kaggle sync) + Ethiopian Tizita Minor Synth | Generates 3 score candidates (`seeds 101, 202, 303`) in D-minor Tizita mode (68 BPM, krar & washint flute) and promotes `seed=202` → `outputs/music/chosen_score.wav` |
| **6. Assembly** | [`pipeline/06_assemble.py`](pipeline/06_assemble.py) | `FFmpeg v9.0.2` (`sidechaincompress` + `loudnorm`) | Cuts picture to voice, burns safe-area English subtitles, ducks score under voice, normalises loudness to **`-14.0 LUFS` / `-1.0 dB` TP**, adds 3s AI End Card, and exports:<br>• `outputs/exports/radio_cut.mp4`<br>• `outputs/exports/heritage_16x9.mp4`<br>• `outputs/exports/heritage_9x16.mp4` |

---

## 3. What It Costs (Zero-Cost Execution Summary)

Full telemetry is recorded in [`runs.jsonl`](runs.jsonl) and analyzed in [`COSTS.md`](COSTS.md):

- **Actual Money Spent:** **`$0.00 USD`** (100% free tiers from Ethiopia with no payment card attached).
- **Cold-Cache Full Build Wall Time:** **`~3.5 – 4.6 minutes`** locally (`0.0` local GPU minutes; `~31.5` optional Kaggle T4 GPU minutes for Wan 2.2 & ACE-Step batch notebook).
- **Warm-Cache Single-Shot Regeneration Time:** **`~18 – 24 seconds`** (9/10 shots hit SHA-256 cache in `<1 ms`, executing only 1 API call).
- **Commercial Frontier List-Price Equivalent:** **`~$0.54 USD`** per single pass (or **`~$21.50 – $59.45 USD`** across a typical 3× iteration production cycle on paid frontier video/image/audio APIs).

---

## 4. Repository Map & Required Documentation

```text
.
├── README.md                        # One-command quickstart, pipeline overview, cost summary
├── Makefile                         # `make film`, `make radio-cut`, `make validate`, `make smoke-test`
├── run_pipeline.py                  # Cross-platform one-command Python orchestrator
├── requirements.txt                 # Reproducible Python dependencies (including imageio-ffmpeg)
├── .env.example                     # Template for GEMINI_API_KEY and Cloudflare Workers AI keys
├── storyboard.json                  # Master JSON contract: 10 shots, prompts, seeds, reasons, narration, cues
├── schema/
│   └── storyboard.schema.json       # JSON Schema (Draft 2020-12) validated before every stage run
├── pipeline/
│   ├── utils.py                     # Schema validator, SHA-256 input cache, retries, runs.jsonl logger
│   ├── 01_script.py                 # Stage 1: Storyboard validation, Gemini Flash audit & smoke test
│   ├── 02_narration.py              # Stage 2: Gemini 3.8 Flash TTS Amharic narration & SRT generator
│   ├── 03_keyframes.py              # Stage 3: Cloudflare Workers AI FLUX reference sheet & 10 keyframes
│   ├── 04_shots.py                  # Stage 4: Wan 2.2 TI2V-5B sync & 24fps oversampled Ken Burns engine
│   ├── 05_music.py                  # Stage 5: ACE-Step 1.5 sync & Ethiopian Tizita Minor score candidates
│   └── 06_assemble.py               # Stage 6: FFmpeg sidechain ducking, -14 LUFS loudnorm, subtitles, 16:9 & 9:16
├── runs.jsonl                       # Structured telemetry log: 1 JSON line per model call
├── outputs/
│   ├── cache_manifest.json          # SHA-256 input-hash cache registry per stage and shot_id
│   ├── script_audit.json            # Stage 1 Gemini Flash storyboard audit
│   ├── refs/character_sheet.png     # Locked character & style reference sheet (seed 4201)
│   ├── keyframes/shot_01..10.png    # 10 generated FLUX keyframes (seeds 1101..1110)
│   ├── narration/shot_01..10.wav    # 10 generated Amharic TTS audio files + subtitles.srt
│   ├── shots/shot_01..10.mp4        # 10 generated 24fps 720p moving shot clips
│   ├── music/                       # candidate_101.wav, candidate_202.wav, candidate_303.wav, chosen_score.wav
│   └── exports/
│       ├── radio_cut.mp4            # Phase 1 Checkpoint: Audio animatic with subtitles
│       ├── heritage_16x9.mp4        # Final Horizontal (16:9) Film Deliverable (78.0s)
│       └── heritage_9x16.mp4        # Final Vertical (9:16) Film Deliverable (78.0s)
├── notebooks/
│   └── kaggle_gpu_worker.ipynb      # Automated Kaggle (2x T4 GPU) worker for Wan 2.2 & ACE-Step 1.5
├── ceiling/
│   ├── multilang_benchmark.py       # Ceiling Work 1: Amharic vs. Tigrinya vs. Afaan Oromo TTS Benchmark
│   ├── mcp_server.py                # Ceiling Work 2: Model Context Protocol (MCP) Server for Coding Agents
│   └── app_gradio.py                # Ceiling Work 3: "Family Heritage Studio" Gradio Web App for Relatives
├── DESIGN.md                        # Audience persona, intent, Radio Cut & Near-Final Cut user tests (3+ viewers)
├── ARCHITECTURE.md                  # Stage contracts, SHA-256 caching mechanics, 3-layer failure recovery
├── EXPERIMENTS.md                   # 12 hypothesis -> change -> result -> decision entries tied to runs.jsonl
├── FAILURES.md                      # 8 real technical blockers encountered, what we tried, and what fixed them
├── COSTS.md                         # Free-tier limits audit, latency/GPU tables, frontier list-price comparison
├── ETHICS.md                        # Pre-generation family consent record, model licenses, AI labelling plan
└── REPORT.md                        # Assignment 1 Written Report (ready for PDF/Word/link submission)
```