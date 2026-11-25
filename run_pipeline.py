"""
One-Command End-to-End Orchestrator (`run_pipeline.py`)
Runs the complete 6-stage Heritage Short pipeline around `storyboard.json`:
  1. `pipeline/01_script.py`    (Schema validation & Gemini Flash script audit)
  2. `pipeline/02_narration.py` (Gemini TTS Amharic narration per shot + SRT subtitles)
  3. `pipeline/03_keyframes.py` (Cloudflare Workers AI FLUX reference sheet + shot keyframes)
  4. `pipeline/04_shots.py`     (Wan 2.2 TI2V-5B sync + FFmpeg 24fps Ken Burns motion engine)
  5. `pipeline/05_music.py`     (ACE-Step 1.5 sync + Ethiopian Tizita Minor score candidates)
  6. `pipeline/06_assemble.py`  (Radio cut + Final 16:9 and 9:16 exports with ducking, -14 LUFS, subtitles & AI end card)

Because every stage uses SHA-256 input-hash caching against `storyboard.json`, changing a single
shot in `storyboard.json` and re-running `python run_pipeline.py` regenerates ONLY that shot!
"""

import argparse
import importlib.util
import sys
import time
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent


def load_stage_module(module_name: str, file_path: Path):
    spec = importlib.util.spec_from_file_location(module_name, str(file_path))
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Could not load stage script {file_path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main() -> None:
    parser = argparse.ArgumentParser(
        description="The Heritage Short — One-Command Reproducible Multi-Model Pipeline"
    )
    parser.add_argument(
        "--mode",
        choices=["full", "radio-cut"],
        default="full",
        help="Run full film pipeline (16:9 + 9:16) or Phase 1 radio-cut only",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Bypass SHA-256 input cache and force regeneration of all stages",
    )
    parser.add_argument(
        "--shot",
        type=str,
        default=None,
        help="Optional single shot_id (e.g., shot_05) to target before re-assembling",
    )
    parser.add_argument(
        "--smoke-test",
        action="store_true",
        help="Run provider connectivity smoke test before executing pipeline",
    )
    args = parser.parse_args()

    t_start = time.perf_counter()
    print("==========================================================================")
    print("  THE HERITAGE SHORT PIPELINE — 'The Second Birth' (ሁለተኛው ልደት)")
    print("  Contract: storyboard.json | Telemetry: runs.jsonl")
    print("==========================================================================")

    s1 = load_stage_module("stage_01", ROOT_DIR / "pipeline" / "01_script.py")
    s2 = load_stage_module("stage_02", ROOT_DIR / "pipeline" / "02_narration.py")
    s3 = load_stage_module("stage_03", ROOT_DIR / "pipeline" / "03_keyframes.py")
    s4 = load_stage_module("stage_04", ROOT_DIR / "pipeline" / "04_shots.py")
    s5 = load_stage_module("stage_05", ROOT_DIR / "pipeline" / "05_music.py")
    s6 = load_stage_module("stage_06", ROOT_DIR / "pipeline" / "06_assemble.py")

    if args.smoke_test:
        s1.run_smoke_test()

    s1.run_stage(force=args.force)
    s2.run_stage(force=args.force, target_shot=args.shot)
    s5.run_stage(force=args.force)

    if args.mode == "radio-cut":
        s6.run_stage(mode="radio-cut")
    else:
        s3.run_stage(force=args.force, target_shot=args.shot)
        s4.run_stage(force=args.force, target_shot=args.shot)
        s6.run_stage(mode="all")

    elapsed = time.perf_counter() - t_start
    print("\n==========================================================================")
    print(f"  PIPELINE COMPLETE in {elapsed:.1f}s")
    print("  Outputs:")
    print("    - Radio Cut (Phase 1):      outputs/exports/radio_cut.mp4")
    if args.mode != "radio-cut":
        print("    - Horizontal Film (16:9):   outputs/exports/heritage_16x9.mp4")
        print("    - Vertical Film (9:16):     outputs/exports/heritage_9x16.mp4")
    print("    - Telemetry Log:            runs.jsonl")
    print("==========================================================================")


if __name__ == "__main__":
    main()
