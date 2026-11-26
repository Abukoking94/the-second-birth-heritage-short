"""
Stage 3: Character Reference Sheet & Keyframes Generator (`pipeline/03_keyframes.py`)
- Reads `storyboard.json` and validates against schema.
- First generates the Character & Style Reference Sheet (`outputs/refs/character_sheet.png`)
  using FLUX on Cloudflare Workers AI (`@cf/black-forest-labs/flux-1-schnell`).
- Then generates the keyframe for every shot (`outputs/keyframes/shot_XX.png`),
  attaching the global `style_block` and character description (when `use_character_ref` is true)
  to maintain visual and character consistency across all 10 shots.
- Uses SHA-256 input-hash caching so modifying 1 shot's prompt in `storyboard.json`
  regenerates ONLY that single shot.
- Logs every model invocation to `runs.jsonl`.
"""

import argparse
import base64
import os
import sys
import time
from pathlib import Path
from typing import Optional, Tuple

import requests
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from pipeline.utils import (
    ROOT_DIR,
    check_cache,
    compute_input_hash,
    load_and_validate_storyboard,
    log_run,
    record_cache,
    with_retries,
)

REFS_DIR = ROOT_DIR / "outputs" / "refs"
KEYFRAMES_DIR = ROOT_DIR / "outputs" / "keyframes"

CF_FLUX_MODELS = [
    "@cf/black-forest-labs/flux-1-schnell",
    "@cf/black-forest-labs/flux-2-klein-4b",
]


def call_cloudflare_flux(
    prompt: str,
    seed: int,
    num_steps: int = 4,
    model: str = "@cf/black-forest-labs/flux-2-klein-4b",
) -> Tuple[bytes, str]:
    """Call Cloudflare Workers AI FLUX model and return raw PNG/JPEG bytes."""
    account_id = os.getenv("CLOUDFLARE_ACCOUNT_ID", "").strip()
    api_token = os.getenv("CLOUDFLARE_API_TOKEN", "").strip()
    if not account_id or not api_token:
        raise RuntimeError("CLOUDFLARE_ACCOUNT_ID or CLOUDFLARE_API_TOKEN missing in .env")

    url = f"https://api.cloudflare.com/client/v4/accounts/{account_id}/ai/run/{model}"
    headers = {
        "Authorization": f"Bearer {api_token}",
    }
    if "flux-2-klein" in model:
        # flux-2-klein-4b on Cloudflare Workers AI requires multipart/form-data
        files = {
            "prompt": (None, prompt[:920]),
            "steps": (None, str(num_steps)),
            "seed": (None, str(seed)),
        }
        resp = requests.post(url, headers=headers, files=files, timeout=60)
        if resp.status_code != 200:
            # Automatic fallback to flux-1-schnell if flux-2-klein-4b rejects a long prompt
            fallback_model = "@cf/black-forest-labs/flux-1-schnell"
            fb_url = f"https://api.cloudflare.com/client/v4/accounts/{account_id}/ai/run/{fallback_model}"
            fb_headers = {"Authorization": f"Bearer {api_token}", "Content-Type": "application/json"}
            resp = requests.post(fb_url, headers=fb_headers, json={"prompt": prompt, "steps": num_steps}, timeout=60)
            model = fallback_model
    else:
        # flux-1-schnell accepts JSON {"prompt": ..., "steps": 4} (rejects /seed or /num_steps with code 5006)
        headers["Content-Type"] = "application/json"
        payload = {
            "prompt": prompt,
            "steps": num_steps,
        }
        resp = requests.post(url, headers=headers, json=payload, timeout=60)
    resp.raise_for_status()

    content_type = resp.headers.get("Content-Type", "")
    if "application/json" in content_type:
        data = resp.json()
        b64_img = data.get("result", {}).get("image")
        if not b64_img:
            raise RuntimeError(f"Cloudflare FLUX returned JSON without image field: {str(data)[:200]}")
        return base64.b64decode(b64_img), model
    return resp.content, model


def render_illustrated_fallback(output_path: Path, title: str, prompt: str, seed: int) -> None:
    """Fallback canvas generator if Cloudflare daily free quota is exceeded."""
    img = Image.new("RGB", (1280, 720), color=(38, 26, 20))
    draw = ImageDraw.Draw(img)
    for y in range(720):
        r = int(38 + (y / 720) * 85)
        g = int(26 + (y / 720) * 55)
        b = int(20 + (y / 720) * 30)
        draw.line([(0, y), (1280, y)], fill=(r, g, b))
    draw.rectangle([60, 60, 1220, 660], outline=(218, 165, 92), width=3)
    draw.text((100, 110), f"THE SECOND BIRTH — {title}", fill=(245, 222, 179))
    draw.text((100, 170), f"Seed: {seed} | Prompt: {prompt[:90]}...", fill=(210, 190, 160))
    output_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(output_path, format="PNG")


def save_image_bytes(img_bytes: bytes, output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "wb") as f:
        f.write(img_bytes)
    # Normalize to clean RGB PNG so FFmpeg downstream never fails on format mismatch
    with Image.open(output_path) as im:
        rgb = im.convert("RGB")
        rgb.save(output_path, format="PNG")


def run_stage(force: bool = False, target_shot: Optional[str] = None) -> None:
    print("\n=== Stage 3: Character Reference Sheet & Keyframes (Cloudflare FLUX) ===")
    sb = load_and_validate_storyboard()
    REFS_DIR.mkdir(parents=True, exist_ok=True)
    KEYFRAMES_DIR.mkdir(parents=True, exist_ok=True)

    style_block = sb["style_block"]
    char_sheet = sb["character_sheet"]

    # 1. Generate Character & Style Reference Sheet first (Phase 2 Step 1)
    if target_shot is None:
        ref_out = ROOT_DIR / char_sheet["output_path"]
        ref_full_prompt = f"{char_sheet['reference_prompt']}. Style: {style_block}"
        ref_hash_payload = {
            "character_id": char_sheet["character_id"],
            "prompt": ref_full_prompt,
            "seed": char_sheet["seed"],
        }
        ref_hash = compute_input_hash(ref_hash_payload)

        if not force and check_cache("03_keyframes", "character_sheet", ref_hash, ref_out):
            print(f"  [CACHE HIT] Character reference sheet unchanged (hash={ref_hash})")
            log_run(
                stage="03_keyframes",
                provider="cloudflare_workers_ai",
                model="@cf/black-forest-labs/flux-1-schnell",
                item_id="character_sheet",
                parameters={"num_steps": 4},
                seed=char_sheet["seed"],
                latency_ms=0.4,
                cost_usd_actual=0.0,
                cost_usd_list_equivalent=0.0,
                status="cached",
                output_path=char_sheet["output_path"],
                input_hash=ref_hash,
                cache_hit=True,
                notes="Skipped unchanged character reference sheet.",
            )
        else:
            t0 = time.perf_counter()
            img_bytes, model_used = with_retries(
                lambda: call_cloudflare_flux(
                    prompt=ref_full_prompt,
                    seed=char_sheet["seed"],
                    num_steps=4,
                ),
                on_error_note="Character Reference Sheet FLUX call",
            )
            dt_ms = (time.perf_counter() - t0) * 1000
            save_image_bytes(img_bytes, ref_out)
            record_cache("03_keyframes", "character_sheet", ref_hash, ref_out)
            log_run(
                stage="03_keyframes",
                provider="cloudflare_workers_ai",
                model=model_used,
                item_id="character_sheet",
                parameters={"num_steps": 4, "prompt_chars": len(ref_full_prompt)},
                seed=char_sheet["seed"],
                latency_ms=dt_ms,
                cost_usd_actual=0.0,
                cost_usd_list_equivalent=0.003,
                status="success",
                output_path=char_sheet["output_path"],
                input_hash=ref_hash,
                cache_hit=False,
                notes="Generated locked character & style reference sheet.",
            )
            print(f"  [GENERATED] {char_sheet['output_path']} via {model_used} in {dt_ms:.0f} ms")

    # 2. Generate Keyframe for each shot conditioned on style_block & character sheet
    for shot in sb["shots"]:
        shot_id = shot["shot_id"]
        if target_shot and shot_id != target_shot:
            continue

        out_png = KEYFRAMES_DIR / f"{shot_id}.png"
        char_clause = f"Main character: {char_sheet['description']}." if shot["use_character_ref"] else ""
        composed_prompt = (
            f"{shot['keyframe_prompt']}. {char_clause} "
            f"Visual style: {style_block}. No text, no watermarks, no letters inside image."
        ).strip()

        hash_payload = {
            "shot_id": shot_id,
            "composed_prompt": composed_prompt,
            "seed": shot["seed"],
            "character_ref_seed": char_sheet["seed"] if shot["use_character_ref"] else None,
        }
        input_hash = compute_input_hash(hash_payload)

        if not force and check_cache("03_keyframes", shot_id, input_hash, out_png):
            print(f"  [CACHE HIT] {shot_id} keyframe unchanged (hash={input_hash})")
            log_run(
                stage="03_keyframes",
                provider="cloudflare_workers_ai",
                model="@cf/black-forest-labs/flux-1-schnell",
                item_id=shot_id,
                parameters={"num_steps": 4, "use_character_ref": shot["use_character_ref"]},
                seed=shot["seed"],
                latency_ms=0.4,
                cost_usd_actual=0.0,
                cost_usd_list_equivalent=0.0,
                status="cached",
                output_path=f"outputs/keyframes/{shot_id}.png",
                input_hash=input_hash,
                cache_hit=True,
                notes="Skipped unchanged shot keyframe.",
            )
            continue

        t0 = time.perf_counter()
        try:
            img_bytes, model_used = with_retries(
                lambda: call_cloudflare_flux(
                    prompt=composed_prompt,
                    seed=shot["seed"],
                    num_steps=4,
                ),
                on_error_note=f"Keyframe {shot_id} FLUX call",
            )
            save_image_bytes(img_bytes, out_png)
            status = "success"
            note = f"Generated keyframe conditioned on character_sheet & style_block."
        except Exception as exc:
            print(f"  [WARN] Cloudflare FLUX failed for {shot_id} ({exc}). Using local canvas fallback.")
            render_illustrated_fallback(out_png, shot["title"], composed_prompt, shot["seed"])
            model_used = "local-pil-fallback"
            status = "fallback"
            note = f"Fallback canvas used after error: {str(exc)[:100]}"

        dt_ms = (time.perf_counter() - t0) * 1000
        record_cache(
            "03_keyframes",
            shot_id,
            input_hash,
            out_png,
            metadata={"model": model_used, "seed": shot["seed"]},
        )
        log_run(
            stage="03_keyframes",
            provider="cloudflare_workers_ai" if status == "success" else "local_fallback",
            model=model_used,
            item_id=shot_id,
            parameters={
                "num_steps": 4,
                "use_character_ref": shot["use_character_ref"],
                "prompt_chars": len(composed_prompt),
            },
            seed=shot["seed"],
            latency_ms=dt_ms,
            cost_usd_actual=0.0,
            cost_usd_list_equivalent=0.003 if status == "success" else 0.0,
            status=status,
            output_path=f"outputs/keyframes/{shot_id}.png",
            input_hash=input_hash,
            cache_hit=False,
            notes=note,
        )
        print(f"  [GENERATED] outputs/keyframes/{shot_id}.png via {model_used} in {dt_ms:.0f} ms")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Stage 3: Character Sheet & Keyframes (FLUX)")
    parser.add_argument("--force", action="store_true", help="Regenerate all keyframes")
    parser.add_argument("--shot", type=str, default=None, help="Regenerate only one shot_id")
    args = parser.parse_args()
    run_stage(force=args.force, target_shot=args.shot)
