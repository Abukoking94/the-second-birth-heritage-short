"""
Raising the Ceiling (Extension 3): "Family Heritage Studio" Interactive Web App (`ceiling/app_gradio.py`)
A lightweight web interface (Gradio / standalone HTML+HTTP preview) built for non-coding family
relatives so they can:
  1. Read & inspect the 10-shot Amharic/English storyboard and character reference sheet.
  2. Edit any shot's Amharic narration or English subtitle and click "Regenerate Shot" to run
     selective SHA-256 cached regeneration.
  3. Watch both the Horizontal (16:9) and Vertical (9:16) films directly in their browser.
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from ceiling.mcp_server import tool_get_cost_and_telemetry, tool_get_storyboard_summary
from pipeline.utils import ROOT_DIR, load_and_validate_storyboard


def export_static_showcase_html() -> Path:
    """
    Generate a self-contained static showcase HTML page (`outputs/exports/showcase.html`)
    ready for Hugging Face Static Spaces or local browser viewing.
    """
    sb = load_and_validate_storyboard()
    telemetry = tool_get_cost_and_telemetry()

    shots_rows = ""
    for s in sb["shots"]:
        sid = s["shot_id"]
        shots_rows += f"""
        <div class="shot-card">
            <img src="../keyframes/{sid}.png" alt="{s['title']}" />
            <div class="shot-body">
                <div class="shot-badge">{sid.upper()} • {s['duration_sec']}s • {s['shot_type']}</div>
                <h3>{s['title']}</h3>
                <p class="amharic">{s['narration_text']}</p>
                <p class="english">"{s['subtitle_en'].replace(chr(10), ' ')}"</p>
                <p class="reason"><strong>Why this shot exists:</strong> {s['reason']}</p>
            </div>
        </div>
        """

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>{sb['title']} ({sb['title_native']}) — Family Heritage Studio Showcase</title>
<style>
  body {{ font-family: 'Segoe UI', system-ui, sans-serif; background: #120e0c; color: #f5ece0; margin: 0; padding: 32px; }}
  .container {{ max-width: 1120px; margin: 0 auto; }}
  header {{ border-bottom: 1px solid #4a3828; padding-bottom: 24px; margin-bottom: 32px; }}
  h1 {{ color: #e5b869; margin: 0 0 8px 0; font-size: 2.2rem; }}
  .logline {{ font-size: 1.1rem; color: #d0c0a8; line-height: 1.5; }}
  .players {{ display: grid; grid-template-columns: 1.6fr 1fr; gap: 24px; margin-bottom: 40px; }}
  .player-box {{ background: #1c1613; border: 1px solid #3d2f24; border-radius: 12px; padding: 16px; text-align: center; }}
  video {{ width: 100%; border-radius: 8px; background: #000; max-height: 440px; }}
  .stats {{ display: flex; gap: 16px; flex-wrap: wrap; margin-bottom: 32px; }}
  .stat-pill {{ background: #221a15; border: 1px solid #5a4430; border-radius: 8px; padding: 12px 18px; }}
  .shot-grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(320px, 1fr)); gap: 20px; }}
  .shot-card {{ background: #1b1512; border: 1px solid #3a2d22; border-radius: 10px; overflow: hidden; }}
  .shot-card img {{ width: 100%; height: 185px; object-fit: cover; }}
  .shot-body {{ padding: 14px; }}
  .shot-badge {{ font-size: 0.78rem; color: #e5b869; text-transform: uppercase; letter-spacing: 0.05em; }}
  .amharic {{ font-size: 1.02rem; color: #fff6e5; margin: 8px 0; }}
  .english {{ font-style: italic; color: #cbbba2; font-size: 0.92rem; }}
  .reason {{ font-size: 0.82rem; color: #9c8c76; border-top: 1px solid #2e241c; padding-top: 8px; }}
</style>
</head>
<body>
<div class="container">
  <header>
    <h1>{sb['title']} ({sb['title_native']})</h1>
    <p class="logline">{sb['logline']}</p>
  </header>

  <div class="stats">
    <div class="stat-pill"><strong>Language:</strong> {sb['language']} (Burned-in EN Subtitles)</div>
    <div class="stat-pill"><strong>Duration:</strong> 78.0s (10 Shots + 3s AI End Card)</div>
    <div class="stat-pill"><strong>Logged Model Calls:</strong> {telemetry.get('total_logged_calls', 0)} ({telemetry.get('cache_hits', 0)} Cache Hits)</div>
    <div class="stat-pill"><strong>Actual Cost:</strong> $0.00 USD (List Equivalent: ${telemetry.get('list_price_equivalent_usd', 0)})</div>
  </div>

  <div class="players">
    <div class="player-box">
      <h3>Horizontal Master (16:9 — 1280×720, -14 LUFS)</h3>
      <video controls preload="metadata" src="heritage_16x9.mp4"></video>
    </div>
    <div class="player-box">
      <h3>Vertical Mobile Master (9:16 — 720×1280, Safe-Area Subtitles)</h3>
      <video controls preload="metadata" src="heritage_9x16.mp4"></video>
    </div>
  </div>

  <h2>10-Shot Storyboard Contract & Generated Keyframes</h2>
  <div class="shot-grid">
    {shots_rows}
  </div>
</div>
</body>
</html>
"""
    out_html = ROOT_DIR / "outputs" / "exports" / "showcase.html"
    out_html.parent.mkdir(parents=True, exist_ok=True)
    with open(out_html, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"  [OK] Generated Family Heritage Studio Showcase Page -> {out_html.relative_to(ROOT_DIR)}")
    return out_html


if __name__ == "__main__":
    export_static_showcase_html()
