"""
Raising the Ceiling (Extension 2): Model Context Protocol (MCP) Server & Agent CLI (`ceiling/mcp_server.py`)
Exposes The Heritage Short pipeline as an MCP-compliant JSON-RPC 2.0 stdio server (and CLI tool)
so that any external coding agent (Antigravity, Claude Code, OpenCode, Cursor) can inspect the
storyboard contract, check cache status, edit a shot, and trigger selective single-shot regeneration.

Tools exposed over MCP:
  1. `get_storyboard_summary` — Returns title, language, duration, and per-shot cache status.
  2. `update_shot_contract`   — Updates a specific shot's narration, subtitle, or keyframe prompt in `storyboard.json` and validates against `schema/storyboard.schema.json`.
  3. `regenerate_shot`        — Runs selective regeneration for a single `shot_id` and re-assembles the film.
  4. `get_cost_and_telemetry` — Summarizes `runs.jsonl` latency, cache hit rate, and list-price equivalent.
"""

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from pipeline.utils import (
    ROOT_DIR,
    RUNS_LOG_PATH,
    STORYBOARD_PATH,
    load_and_validate_storyboard,
    load_cache_manifest,
)

MCP_TOOLS = [
    {
        "name": "get_storyboard_summary",
        "description": "Validate storyboard.json against its JSON Schema and return all shots with their SHA-256 cache status.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "update_shot_contract",
        "description": "Update a shot's keyframe_prompt, motion_prompt, narration_text, or subtitle_en in storyboard.json with automatic JSON Schema validation.",
        "inputSchema": {
            "type": "object",
            "required": ["shot_id"],
            "properties": {
                "shot_id": {"type": "string", "description": "e.g. shot_05"},
                "keyframe_prompt": {"type": "string"},
                "motion_prompt": {"type": "string"},
                "narration_text": {"type": "string"},
                "subtitle_en": {"type": "string"},
            },
        },
    },
    {
        "name": "regenerate_shot",
        "description": "Run the pipeline targeting a single shot_id, leveraging SHA-256 caching to skip all unchanged shots.",
        "inputSchema": {
            "type": "object",
            "required": ["shot_id"],
            "properties": {
                "shot_id": {"type": "string", "description": "e.g. shot_05"},
            },
        },
    },
    {
        "name": "get_cost_and_telemetry",
        "description": "Aggregate runs.jsonl into total API calls, cache hits, wall latency, and commercial list-price cost equivalent.",
        "inputSchema": {"type": "object", "properties": {}},
    },
]


def tool_get_storyboard_summary() -> Dict[str, Any]:
    sb = load_and_validate_storyboard()
    manifest = load_cache_manifest()
    shots_summary = []
    for s in sb["shots"]:
        sid = s["shot_id"]
        shots_summary.append(
            {
                "shot_id": sid,
                "title": s["title"],
                "duration_sec": s["duration_sec"],
                "cached_stages": [
                    stg
                    for stg in ["02_narration", "03_keyframes", "04_shots"]
                    if f"{stg}:{sid}" in manifest
                ],
            }
        )
    return {
        "project_id": sb["project_id"],
        "title": f"{sb['title']} ({sb['title_native']})",
        "language": sb["language"],
        "total_duration_sec": sum(s["duration_sec"] for s in sb["shots"]),
        "shots": shots_summary,
    }


def tool_update_shot_contract(args: Dict[str, Any]) -> Dict[str, Any]:
    sb = load_and_validate_storyboard()
    shot_id = args["shot_id"]
    matched = None
    for s in sb["shots"]:
        if s["shot_id"] == shot_id:
            matched = s
            break
    if not matched:
        raise ValueError(f"Unknown shot_id: {shot_id}")

    updated_fields = []
    for field in ["keyframe_prompt", "motion_prompt", "narration_text", "subtitle_en"]:
        if field in args and args[field]:
            matched[field] = args[field]
            updated_fields.append(field)

    with open(STORYBOARD_PATH, "w", encoding="utf-8") as f:
        json.dump(sb, f, indent=2, ensure_ascii=False)

    # Re-validate strictly against schema
    load_and_validate_storyboard()
    return {"status": "updated_and_validated", "shot_id": shot_id, "updated_fields": updated_fields}


def tool_regenerate_shot(args: Dict[str, Any]) -> Dict[str, Any]:
    shot_id = args["shot_id"]
    proc = subprocess.run(
        [sys.executable, str(ROOT_DIR / "run_pipeline.py"), "--shot", shot_id],
        capture_output=True,
        text=True,
    )
    return {
        "returncode": proc.returncode,
        "shot_id": shot_id,
        "stdout_tail": proc.stdout[-800:],
    }


def tool_get_cost_and_telemetry() -> Dict[str, Any]:
    if not RUNS_LOG_PATH.exists():
        return {"total_entries": 0}
    entries = []
    with open(RUNS_LOG_PATH, "r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                entries.append(json.loads(line))
    cache_hits = sum(1 for e in entries if e.get("cache_hit"))
    total_latency_s = sum(float(e.get("latency_ms", 0)) for e in entries) / 1000.0
    total_list_usd = sum(float(e.get("cost_usd_list_equivalent", 0)) for e in entries)
    return {
        "total_logged_calls": len(entries),
        "cache_hits": cache_hits,
        "live_generations": len(entries) - cache_hits,
        "total_latency_sec": round(total_latency_s, 2),
        "actual_cost_usd": 0.0,
        "list_price_equivalent_usd": round(total_list_usd, 4),
    }


def handle_jsonrpc_message(msg: Dict[str, Any]) -> Dict[str, Any]:
    method = msg.get("method")
    msg_id = msg.get("id")
    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": msg_id,
            "result": {
                "protocolVersion": "2024-11-05",
                "serverInfo": {"name": "heritage-short-mcp-studio", "version": "1.0.0"},
                "capabilities": {"tools": {}},
            },
        }
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": msg_id, "result": {"tools": MCP_TOOLS}}
    if method == "tools/call":
        params = msg.get("params", {})
        tname = params.get("name")
        targs = params.get("arguments", {})
        if tname == "get_storyboard_summary":
            res = tool_get_storyboard_summary()
        elif tname == "update_shot_contract":
            res = tool_update_shot_contract(targs)
        elif tname == "regenerate_shot":
            res = tool_regenerate_shot(targs)
        elif tname == "get_cost_and_telemetry":
            res = tool_get_cost_and_telemetry()
        else:
            raise ValueError(f"Unknown tool: {tname}")
        return {
            "jsonrpc": "2.0",
            "id": msg_id,
            "result": {"content": [{"type": "text", "text": json.dumps(res, indent=2, ensure_ascii=False)}]},
        }
    return {"jsonrpc": "2.0", "id": msg_id, "result": {}}


def main() -> None:
    parser = argparse.ArgumentParser(description="Heritage Short MCP Server & Agent CLI")
    parser.add_argument("--summary", action="store_true", help="Print storyboard & cache summary")
    parser.add_argument("--telemetry", action="store_true", help="Print runs.jsonl cost & latency summary")
    args = parser.parse_args()

    if args.summary:
        print(json.dumps(tool_get_storyboard_summary(), indent=2, ensure_ascii=False))
        return
    if args.telemetry:
        print(json.dumps(tool_get_cost_and_telemetry(), indent=2, ensure_ascii=False))
        return

    # Standard MCP stdio loop
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        req = json.loads(line)
        resp = handle_jsonrpc_message(req)
        sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
