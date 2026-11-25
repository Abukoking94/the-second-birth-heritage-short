"""
Shared utilities for The Heritage Short pipeline:
- Environment & secret loading (.env)
- JSON Schema validation for storyboard.json
- Deterministic SHA-256 input-hash caching (so re-runs regenerate only changed shots)
- Structured telemetry logging to runs.jsonl
- Exponential backoff retries
- Portable FFmpeg discovery
"""

import hashlib
import json
import os
import shutil
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, Optional

import jsonschema
from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parent.parent
SCHEMA_PATH = ROOT_DIR / "schema" / "storyboard.schema.json"
STORYBOARD_PATH = ROOT_DIR / "storyboard.json"
RUNS_LOG_PATH = ROOT_DIR / "runs.jsonl"
CACHE_MANIFEST_PATH = ROOT_DIR / "outputs" / "cache_manifest.json"

load_dotenv(ROOT_DIR / ".env")


def get_ffmpeg_exe() -> str:
    """Locate system ffmpeg or fallback to imageio_ffmpeg portable binary."""
    sys_ffmpeg = shutil.which("ffmpeg")
    if sys_ffmpeg:
        return sys_ffmpeg
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception as exc:
        raise RuntimeError(
            "FFmpeg binary not found. Install ffmpeg or run `pip install imageio-ffmpeg`."
        ) from exc


def load_and_validate_storyboard(
    storyboard_path: Path = STORYBOARD_PATH,
    schema_path: Path = SCHEMA_PATH,
) -> Dict[str, Any]:
    """Load storyboard.json and validate it strictly against schema/storyboard.schema.json."""
    if not storyboard_path.exists():
        raise FileNotFoundError(f"Storyboard not found at {storyboard_path}")
    if not schema_path.exists():
        raise FileNotFoundError(f"Schema not found at {schema_path}")

    with open(storyboard_path, "r", encoding="utf-8") as f:
        storyboard = json.load(f)
    with open(schema_path, "r", encoding="utf-8") as f:
        schema = json.load(f)

    jsonschema.validate(instance=storyboard, schema=schema)
    return storyboard


def compute_input_hash(payload: Dict[str, Any]) -> str:
    """Compute a deterministic SHA-256 hash of a stage/shot input payload."""
    canonical = json.dumps(payload, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:16]


def load_cache_manifest() -> Dict[str, Any]:
    if CACHE_MANIFEST_PATH.exists():
        try:
            with open(CACHE_MANIFEST_PATH, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}


def save_cache_manifest(manifest: Dict[str, Any]) -> None:
    CACHE_MANIFEST_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(CACHE_MANIFEST_PATH, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)


def check_cache(stage: str, item_id: str, input_hash: str, output_path: Path) -> bool:
    """Return True if output exists on disk and its recorded input hash matches."""
    if not output_path.exists() or output_path.stat().st_size == 0:
        return False
    manifest = load_cache_manifest()
    key = f"{stage}:{item_id}"
    entry = manifest.get(key)
    if not entry:
        return False
    return entry.get("input_hash") == input_hash


def record_cache(
    stage: str,
    item_id: str,
    input_hash: str,
    output_path: Path,
    metadata: Optional[Dict[str, Any]] = None,
) -> None:
    manifest = load_cache_manifest()
    key = f"{stage}:{item_id}"
    manifest[key] = {
        "input_hash": input_hash,
        "output_path": str(output_path.relative_to(ROOT_DIR)).replace("\\", "/"),
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "metadata": metadata or {},
    }
    save_cache_manifest(manifest)


def log_run(
    stage: str,
    provider: str,
    model: str,
    item_id: str,
    parameters: Dict[str, Any],
    seed: Optional[int],
    latency_ms: float,
    cost_usd_actual: float,
    cost_usd_list_equivalent: float,
    status: str,
    output_path: Optional[str] = None,
    input_hash: Optional[str] = None,
    cache_hit: bool = False,
    gpu_seconds: float = 0.0,
    notes: str = "",
) -> Dict[str, Any]:
    """Append one structured telemetry record to runs.jsonl."""
    entry = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "stage": stage,
        "item_id": item_id,
        "provider": provider,
        "model": model,
        "parameters": parameters,
        "seed": seed,
        "input_hash": input_hash,
        "cache_hit": cache_hit,
        "latency_ms": round(latency_ms, 1),
        "gpu_seconds": round(gpu_seconds, 2),
        "cost_usd_actual": round(cost_usd_actual, 6),
        "cost_usd_list_equivalent": round(cost_usd_list_equivalent, 6),
        "status": status,
        "output_path": output_path,
        "notes": notes,
    }
    with open(RUNS_LOG_PATH, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return entry


def with_retries(
    fn: Callable[[], Any],
    max_attempts: int = 3,
    base_delay_sec: float = 2.0,
    on_error_note: str = "",
) -> Any:
    """Execute `fn` with exponential backoff retries."""
    last_err = None
    for attempt in range(1, max_attempts + 1):
        try:
            return fn()
        except Exception as exc:
            last_err = exc
            if attempt < max_attempts:
                sleep_s = base_delay_sec * (2 ** (attempt - 1))
                print(
                    f"  [retry {attempt}/{max_attempts}] {on_error_note} failed ({exc}). "
                    f"Retrying in {sleep_s:.1f}s..."
                )
                time.sleep(sleep_s)
    raise last_err  # type: ignore[misc]
