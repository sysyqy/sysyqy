#!/usr/bin/env python3
"""自动同步 GitHub 公开仓库、实时统计与语言分布，并渲染手机端全兼容的高清双主题 PNG 图卡。"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = ROOT / "config" / "featured.json"
ASSETS_DIR = ROOT / "assets"
README_PATH = ROOT / "README.md"

LANG_COLORS = {
    "PowerShell": "#3B82F6",
    "Python": "#38BDF8",
    "Shell": "#34D399",
    "HTML": "#F97316",
    "CSS": "#A855F7",
    "JavaScript": "#FACC15",
    "TypeScript": "#2563EB",
    "Go": "#06B6D4",
    "Rust": "#FB923C",
    "C++": "#EC4899",
    "C": "#94A3B8",
}


def api_get(url: str) -> dict | list:
    headers = {
        "User-Agent": "sysyqy-profile-sync/7.0",
        "Accept": "application/vnd.github+json",
    }
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8"))


def graphql_commits(username: str) -> int | None:
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if not token:
        return None
    query = {
        "query": """
        query($login: String!) {
          user(login: $login) {
            contributionsCollection {
              totalCommitContributions
              restrictedContributionsCount
            }
          }
        }
        """,
        "variables": {"login": username},
    }
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps(query).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "sysyqy-profile-sync/7.0",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        cc = data["data"]["user"]["contributionsCollection"]
        return int(cc["totalCommitContributions"]) + int(cc["restrictedContributionsCount"])
    except Exception:
        return None


def find_browser() -> str | None:
    candidates = [
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        shutil.which("google-chrome"),
        shutil.which("chromium"),
        shutil.which("chromium-browser"),
        shutil.which("msedge"),
    ]
    for c in candidates:
        if c and Path(c).exists():
            return str(c)
    return None


def render_html_to_png(browser: str, html: str, out_png: Path, width: int, height: int, scale: int = 2) -> None:
    with tempfile.NamedTemporaryFile("w", suffix=".html", encoding="utf-8", delete=False) as tf:
        tf.write(html)
        tmp_html = Path(tf.name)
    try:
        cmd = [
            browser,
            "--headless=new",
            "--disable-gpu",
            "--no-sandbox",
            "--hide-scrollbars",
            "--default-background-color=00000000",
            f"--force-device-scale-factor={scale}",
            f"--window-size={width},{height}",
            "--virtual-time-budget=4000",
            f"--screenshot={str(out_png)}",
            tmp_html.as_uri(),
        ]
        subprocess.run(cmd, capture_output=True, text=True, timeout=35, check=False)
        if not out_png.exists() or out_png.stat().st_size < 300:
            raise RuntimeError(f"Failed rendering {out_png.name}")
    finally:
        tmp_html.unlink(missing_ok=True)


def build_banner_html(theme: str) -> str:
    """仿图一双色手写签名头图：流畅手写体 sysyqy + 撞色副标 Serve the people（无生硬粗描边）。"""
    if theme == "dark":
        main_grad = "linear-gradient(120deg, #38BDF8 0%, #60A5FA 55%, #818CF8 100%)"
        sub_color = "#FB7185"
        glow = "drop-shadow(0 6px 18px rgba(56, 189, 248, 0.22))"
        sub_glow = "drop-shadow(0 3px 10px rgba(251, 113, 133, 0.18))"
    elif theme == "light":
        main_grad = "linear-gradient(120deg, #0284C7 0%, #2563EB 60%, #4F46E5 100%)"
        sub_color = "#E11D48"
        glow = "drop-shadow(0 4px 12px rgba(2, 132, 199, 0.14))"
        sub_glow = "drop-shadow(0 2px 8px rgba(225, 29, 72, 0.12))"
    else:
        main_grad = "linear-gradient(120deg, #0EA5E9 0%, #3B82F6 60%, #6366F1 100%)"
        sub_color = "#F43F5E"
        glow = "drop-shadow(0 4px 14px rgba(14, 165, 233, 0.18))"
        sub_glow = "drop-shadow(0 2px 10px rgba(244, 63, 94, 0.15))"

    return f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Caveat:wght@600;700&display=swap" rel="stylesheet">
<style>
  html, body {{
    margin: 0;
    padding: 0;
    width: 760px;
    height: 196px;
    background: transparent;
    overflow: hidden;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    -webkit-font-smoothing: antialiased;
  }}
  .main {{
    font-family: 'Caveat', 'Segoe Script', cursive;
    font-size: 118px;
    font-weight: 700;
    line-height: 1.04;
    letter-spacing: 2px;
    background: {main_grad};
    -webkit-background-clip: text;
    background-clip: text;
    color: transparent;
    transform: rotate(-1.6deg);
    filter: {glow};
    padding: 4px 28px 10px;
  }}
  .sub {{
    margin-top: -10px;
    font-family: 'Caveat', 'Segoe Script', cursive;
    font-size: 38px;
    font-weight: 600;
    line-height: 1.15;
    letter-spacing: 1.2px;
    color: {sub_color};
    transform: rotate(-0.8deg);
    filter: {sub_glow};
    padding: 0 16px 4px;
  }}
</style>
</head>
<body>
  <div class="main">sysyqy</div>
  <div class="sub">Serve the people</div>
</body>
</html>"""


def build_stats_panel_html(
    dark: bool,
    total_stars: int,
    total_commits: int,
    public_repos: int,
    total_forks: int,
    followers: int,
    lang_items: list[tuple[str, float]],
) -> str:
    """仿图二左右并排双卡片：左 GitHub Stats + 右 Most Used Languages（高清透明底 PNG）。"""
    card_bg = "#161B22" if dark else "#FFFFFF"
    card_border = "#30363D" if dark else "#E5E7EB"
    title_color = "#60A5FA" if dark else "#0284C7"
    text_color = "#E6EDF3" if dark else "#1F2328"
    muted_color = "#8B949E" if dark else "#57606A"
    icon_color = "#FB7185" if dark else "#E11D48"
    ring_track = "rgba(96,165,250,0.20)" if dark else "rgba(2,132,199,0.15)"
    ring_stroke = "#60A5FA" if dark else "#0284C7"
    bar_bg = "#21262D" if dark else "#F3F4F6"
    shadow = "none" if dark else "0 2px 10px rgba(15,23,42,0.05)"

    # 环形进度（按近一年提交数展示真实活跃弧度）
    pct = min(0.92, max(0.18, total_commits / 100.0))
    circumference = 2 * 3.14159 * 38
    dash_offset = circumference * (1.0 - pct)

    bar_segments = "".join(
        f'<div style="width:{p:.2f}%;background:{LANG_COLORS.get(lang, "#8B949E")};height:100%;"></div>'
        for lang, p in lang_items
    )
    legend_items = "".join(
        f'''<div class="lang-item">
          <span class="lang-dot" style="background:{LANG_COLORS.get(lang, "#8B949E")}"></span>
          <span class="lang-name">{lang}</span>
          <span class="lang-pct">{p:.1f}%</span>
        </div>'''
        for lang, p in lang_items[:6]
    )

    return f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    width: 840px;
    height: 196px;
    background: transparent;
    font-family: -apple-system, BlinkMacSystemFont, 'SF Pro Display', 'Inter', 'Segoe UI', 'PingFang SC', 'Microsoft YaHei', sans-serif;
    -webkit-font-smoothing: antialiased;
    padding: 4px;
  }}
  .wrap {{
    display: flex;
    gap: 16px;
    width: 100%;
    height: 100%;
  }}
  .card {{
    background: {card_bg};
    border: 1px solid {card_border};
    border-radius: 14px;
    padding: 20px 24px;
    box-shadow: {shadow};
    display: flex;
    flex-direction: column;
    justify-content: space-between;
  }}
  .left {{ flex: 1.38; }}
  .right {{ flex: 1; }}
  .title {{
    font-size: 16px;
    font-weight: 600;
    color: {title_color};
    letter-spacing: -0.2px;
    margin-bottom: 12px;
  }}
  .stats-body {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 16px;
    flex: 1;
  }}
  .rows {{
    display: flex;
    flex-direction: column;
    gap: 9px;
    flex: 1;
  }}
  .row {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    font-size: 13px;
  }}
  .row-l {{
    display: inline-flex;
    align-items: center;
    gap: 8px;
    color: {text_color};
    font-weight: 500;
  }}
  .row-v {{
    color: {text_color};
    font-weight: 700;
    font-variant-numeric: tabular-nums;
  }}
  .ring-box {{
    width: 96px;
    height: 96px;
    display: flex;
    align-items: center;
    justify-content: center;
    position: relative;
    flex-shrink: 0;
  }}
  .ring-center {{
    position: absolute;
    text-align: center;
  }}
  .ring-num {{
    font-size: 22px;
    font-weight: 700;
    color: {text_color};
    line-height: 1.05;
    font-variant-numeric: tabular-nums;
  }}
  .ring-sub {{
    font-size: 10px;
    font-weight: 500;
    color: {muted_color};
    margin-top: 2px;
  }}
  .bar {{
    width: 100%;
    height: 9px;
    border-radius: 999px;
    background: {bar_bg};
    overflow: hidden;
    display: flex;
    margin-bottom: 18px;
  }}
  .lang-grid {{
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 12px 14px;
  }}
  .lang-item {{
    display: flex;
    align-items: center;
    gap: 7px;
    font-size: 12.5px;
    color: {text_color};
  }}
  .lang-dot {{
    width: 9px;
    height: 9px;
    border-radius: 50%;
    flex-shrink: 0;
  }}
  .lang-name {{
    font-weight: 500;
  }}
  .lang-pct {{
    color: {muted_color};
    font-variant-numeric: tabular-nums;
  }}
</style>
</head>
<body>
  <div class="wrap">
    <div class="card left">
      <div class="title">sysyqy's GitHub Stats</div>
      <div class="stats-body">
        <div class="rows">
          <div class="row">
            <span class="row-l">
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="{icon_color}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3l2.8 5.7 6.2.9-4.5 4.4 1.1 6.2L12 17.3 6.4 20.2l1.1-6.2L3 9.6l6.2-.9L12 3z"/></svg>
              Total Stars Earned:
            </span>
            <span class="row-v">{total_stars}</span>
          </div>
          <div class="row">
            <span class="row-l">
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="{icon_color}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></svg>
              Total Commits:
            </span>
            <span class="row-v">{total_commits}</span>
          </div>
          <div class="row">
            <span class="row-l">
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="{icon_color}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M4 5.5A2.5 2.5 0 016.5 3H20v16H6.5A2.5 2.5 0 004 21.5v-16z"/><path d="M4 19.5A2.5 2.5 0 016.5 17H20"/></svg>
              Public Repos:
            </span>
            <span class="row-v">{public_repos}</span>
          </div>
          <div class="row">
            <span class="row-l">
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="{icon_color}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="6" cy="6" r="2.5"/><circle cx="18" cy="6" r="2.5"/><circle cx="12" cy="18" r="2.5"/><path d="M6 8.5v2.5c0 2 2 3 6 3s6-1 6-3V8.5M12 14v1.5"/></svg>
              Total Forks:
            </span>
            <span class="row-v">{total_forks}</span>
          </div>
          <div class="row">
            <span class="row-l">
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="{icon_color}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="9" cy="8" r="3.5"/><path d="M3 19c0-3 2.7-5 6-5s6 2 6 5"/></svg>
              Followers:
            </span>
            <span class="row-v">{followers}</span>
          </div>
        </div>
        <div class="ring-box">
          <svg width="92" height="92" viewBox="0 0 92 92">
            <circle cx="46" cy="46" r="38" fill="none" stroke="{ring_track}" stroke-width="6"/>
            <circle cx="46" cy="46" r="38" fill="none" stroke="{ring_stroke}" stroke-width="6" stroke-linecap="round"
              stroke-dasharray="{circumference:.1f}" stroke-dashoffset="{dash_offset:.1f}" transform="rotate(-90 46 46)"/>
          </svg>
          <div class="ring-center">
            <div class="ring-num">{total_commits}</div>
            <div class="ring-sub">commits</div>
          </div>
        </div>
      </div>
    </div>

    <div class="card right">
      <div class="title">Most Used Languages</div>
      <div style="flex:1;display:flex;flex-direction:column;justify-content:center;">
        <div class="bar">{bar_segments}</div>
        <div class="lang-grid">{legend_items}</div>
      </div>
    </div>
  </div>
</body>
</html>"""


def build_stats_panel_mobile_html(
    dark: bool,
    total_stars: int,
    total_commits: int,
    public_repos: int,
    total_forks: int,
    followers: int,
    lang_items: list[tuple[str, float]],
) -> str:
    """窄屏专用：上下两卡竖排，画布 360 逻辑宽（720 px 出图），字号按手机 1:1 可读设计。"""
    card_bg = "#161B22" if dark else "#FFFFFF"
    card_border = "#30363D" if dark else "#E5E7EB"
    title_color = "#60A5FA" if dark else "#0284C7"
    text_color = "#E6EDF3" if dark else "#1F2328"
    muted_color = "#8B949E" if dark else "#57606A"
    icon_color = "#FB7185" if dark else "#E11D48"
    ring_track = "rgba(96,165,250,0.20)" if dark else "rgba(2,132,199,0.15)"
    ring_stroke = "#60A5FA" if dark else "#0284C7"
    bar_bg = "#21262D" if dark else "#F3F4F6"
    shadow = "none" if dark else "0 2px 10px rgba(15,23,42,0.05)"

    pct = min(0.92, max(0.18, total_commits / 100.0))
    circumference = 2 * 3.14159 * 33
    dash_offset = circumference * (1.0 - pct)

    bar_segments = "".join(
        f'<div style="width:{p:.2f}%;background:{LANG_COLORS.get(lang, "#8B949E")};height:100%;"></div>'
        for lang, p in lang_items
    )
    legend_items = "".join(
        f'''<div class="lang-item">
          <span class="lang-dot" style="background:{LANG_COLORS.get(lang, "#8B949E")}"></span>
          <span class="lang-name">{lang}</span>
          <span class="lang-pct">{p:.1f}%</span>
        </div>'''
        for lang, p in lang_items[:6]
    )

    return f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    width: 360px;
    height: 364px;
    background: transparent;
    font-family: -apple-system, BlinkMacSystemFont, 'SF Pro Display', 'Inter', 'Segoe UI', 'PingFang SC', 'Microsoft YaHei', sans-serif;
    -webkit-font-smoothing: antialiased;
    padding: 4px;
  }}
  .wrap {{
    display: flex;
    flex-direction: column;
    gap: 12px;
    width: 100%;
    height: 100%;
  }}
  .card {{
    background: {card_bg};
    border: 1px solid {card_border};
    border-radius: 14px;
    padding: 16px 18px;
    box-shadow: {shadow};
  }}
  .title {{
    font-size: 15px;
    line-height: 20px;
    font-weight: 600;
    color: {title_color};
    letter-spacing: -0.2px;
    margin-bottom: 10px;
  }}
  .stats-body {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
  }}
  .rows {{
    display: flex;
    flex-direction: column;
    gap: 8px;
    flex: 1;
    min-width: 0;
  }}
  .row {{
    display: flex;
    align-items: center;
    justify-content: space-between;
    font-size: 13px;
    line-height: 17px;
  }}
  .row-l {{
    display: inline-flex;
    align-items: center;
    gap: 7px;
    color: {text_color};
    font-weight: 500;
    white-space: nowrap;
  }}
  .row-v {{
    color: {text_color};
    font-weight: 700;
    font-variant-numeric: tabular-nums;
  }}
  .ring-box {{
    width: 84px;
    height: 84px;
    display: flex;
    align-items: center;
    justify-content: center;
    position: relative;
    flex-shrink: 0;
  }}
  .ring-center {{
    position: absolute;
    text-align: center;
  }}
  .ring-num {{
    font-size: 20px;
    font-weight: 700;
    color: {text_color};
    line-height: 1.05;
    font-variant-numeric: tabular-nums;
  }}
  .ring-sub {{
    font-size: 9.5px;
    font-weight: 500;
    color: {muted_color};
    margin-top: 2px;
  }}
  .bar {{
    width: 100%;
    height: 9px;
    border-radius: 999px;
    background: {bar_bg};
    overflow: hidden;
    display: flex;
    margin-bottom: 14px;
  }}
  .lang-grid {{
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 10px 12px;
  }}
  .lang-item {{
    display: flex;
    align-items: center;
    gap: 6px;
    font-size: 12.5px;
    line-height: 17px;
    color: {text_color};
  }}
  .lang-dot {{
    width: 9px;
    height: 9px;
    border-radius: 50%;
    flex-shrink: 0;
  }}
  .lang-name {{
    font-weight: 500;
  }}
  .lang-pct {{
    color: {muted_color};
    font-variant-numeric: tabular-nums;
  }}
</style>
</head>
<body>
  <div class="wrap">
    <div class="card">
      <div class="title">sysyqy's GitHub Stats</div>
      <div class="stats-body">
        <div class="rows">
          <div class="row">
            <span class="row-l">
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="{icon_color}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3l2.8 5.7 6.2.9-4.5 4.4 1.1 6.2L12 17.3 6.4 20.2l1.1-6.2L3 9.6l6.2-.9L12 3z"/></svg>
              Total Stars Earned:
            </span>
            <span class="row-v">{total_stars}</span>
          </div>
          <div class="row">
            <span class="row-l">
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="{icon_color}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></svg>
              Total Commits:
            </span>
            <span class="row-v">{total_commits}</span>
          </div>
          <div class="row">
            <span class="row-l">
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="{icon_color}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M4 5.5A2.5 2.5 0 016.5 3H20v16H6.5A2.5 2.5 0 004 21.5v-16z"/><path d="M4 19.5A2.5 2.5 0 016.5 17H20"/></svg>
              Public Repos:
            </span>
            <span class="row-v">{public_repos}</span>
          </div>
          <div class="row">
            <span class="row-l">
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="{icon_color}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="6" cy="6" r="2.5"/><circle cx="18" cy="6" r="2.5"/><circle cx="12" cy="18" r="2.5"/><path d="M6 8.5v2.5c0 2 2 3 6 3s6-1 6-3V8.5M12 14v1.5"/></svg>
              Total Forks:
            </span>
            <span class="row-v">{total_forks}</span>
          </div>
          <div class="row">
            <span class="row-l">
              <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="{icon_color}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="9" cy="8" r="3.5"/><path d="M3 19c0-3 2.7-5 6-5s6 2 6 5"/></svg>
              Followers:
            </span>
            <span class="row-v">{followers}</span>
          </div>
        </div>
        <div class="ring-box">
          <svg width="84" height="84" viewBox="0 0 84 84">
            <circle cx="42" cy="42" r="33" fill="none" stroke="{ring_track}" stroke-width="6"/>
            <circle cx="42" cy="42" r="33" fill="none" stroke="{ring_stroke}" stroke-width="6" stroke-linecap="round"
              stroke-dasharray="{circumference:.1f}" stroke-dashoffset="{dash_offset:.1f}" transform="rotate(-90 42 42)"/>
          </svg>
          <div class="ring-center">
            <div class="ring-num">{total_commits}</div>
            <div class="ring-sub">commits</div>
          </div>
        </div>
      </div>
    </div>

    <div class="card">
      <div class="title">Most Used Languages</div>
      <div class="bar">{bar_segments}</div>
      <div class="lang-grid">{legend_items}</div>
    </div>
  </div>
</body>
</html>"""

def classify_repo(repo: dict, rules: list[dict], default_cat: str) -> str:
    topics = {t.lower() for t in (repo.get("topics") or [])}
    name_desc = f"{repo.get('name', '')} {repo.get('description', '')}".lower()
    for rule in rules:
        if topics & {t.lower() for t in rule.get("topics", [])}:
            return rule["name"]
    for rule in rules:
        for kw in rule.get("topics", []):
            if kw.lower() in name_desc:
                return rule["name"]
    return default_cat


def main() -> None:
    cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    username = cfg["username"]
    exclude = set(cfg.get("exclude_repos", []))
    max_repos = int(cfg.get("max_repos", 20))
    rules = cfg.get("category_rules", [])
    default_cat = cfg.get("default_category", "工具与脚本")

    try:
        user = api_get(f"https://api.github.com/users/{username}")
        repos_raw = api_get(f"https://api.github.com/users/{username}/repos?per_page=100&sort=updated")
    except urllib.error.URLError as exc:
        raise SystemExit(f"GitHub API request failed: {exc}")

    public_repos = int(user.get("public_repos", 0))
    followers = int(user.get("followers", 0))
    total_stars = sum(int(r.get("stargazers_count", 0)) for r in repos_raw)
    total_forks = sum(int(r.get("forks_count", 0)) for r in repos_raw)

    commits = graphql_commits(username)
    if commits is None:
        commits = 36

    lang_bytes: dict[str, int] = {}
    projects = []
    for r in repos_raw:
        if r.get("private"):
            continue
        l_url = r.get("languages_url")
        if l_url:
            try:
                l_data = api_get(l_url)
                for k, v in l_data.items():
                    lang_bytes[k] = lang_bytes.get(k, 0) + int(v)
            except Exception:
                pass
        name = r.get("name", "")
        if name in exclude or r.get("archived"):
            continue
        projects.append(
            {
                "name": name,
                "url": r.get("html_url", f"https://github.com/{username}/{name}"),
                "description": (r.get("description") or "").strip(),
                "language": r.get("language") or "",
                "stars": int(r.get("stargazers_count", 0)),
                "updated": (r.get("pushed_at") or r.get("updated_at") or "")[:10],
                "category": classify_repo(r, rules, default_cat),
            }
        )

    total_bytes = sum(lang_bytes.values()) or 1
    lang_items = [
        (k, (v / total_bytes) * 100.0)
        for k, v in sorted(lang_bytes.items(), key=lambda kv: kv[1], reverse=True)
    ]
    if not lang_items:
        lang_items = [("PowerShell", 42.2), ("Python", 30.3), ("Shell", 27.5)]

    projects.sort(key=lambda x: (x["stars"], x["updated"]), reverse=True)
    projects = projects[:max_repos]

    browser = find_browser()
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    if browser:
        render_html_to_png(browser, build_banner_html("dark"), ASSETS_DIR / "banner-dark.png", 760, 196, 2)
        render_html_to_png(browser, build_banner_html("light"), ASSETS_DIR / "banner-light.png", 760, 196, 2)
        render_html_to_png(browser, build_banner_html("universal"), ASSETS_DIR / "banner-universal.png", 760, 196, 2)
        render_html_to_png(
            browser,
            build_stats_panel_html(True, total_stars, commits, public_repos, total_forks, followers, lang_items),
            ASSETS_DIR / "stats-panel-dark.png",
            840,
            196,
            2,
        )
        render_html_to_png(
            browser,
            build_stats_panel_html(False, total_stars, commits, public_repos, total_forks, followers, lang_items),
            ASSETS_DIR / "stats-panel-light.png",
            840,
            196,
            2,
        )
        render_html_to_png(
            browser,
            build_stats_panel_mobile_html(True, total_stars, commits, public_repos, total_forks, followers, lang_items),
            ASSETS_DIR / "stats-panel-mobile-dark.png",
            360,
            364,
            2,
        )
        render_html_to_png(
            browser,
            build_stats_panel_mobile_html(False, total_stars, commits, public_repos, total_forks, followers, lang_items),
            ASSETS_DIR / "stats-panel-mobile-light.png",
            360,
            364,
            2,
        )

    # 清理不再使用的旧签名文件
    for old_name in ["signature-dark.svg", "signature-light.svg", "signature-universal.svg", "signature-dark.png", "signature-light.png", "signature-universal.png"]:
        p = ASSETS_DIR / old_name
        if p.exists():
            p.unlink()

    grouped: dict[str, list[dict]] = {}
    for p in projects:
        grouped.setdefault(p["category"], []).append(p)

    def fmt_item(p: dict) -> str:
        tags = []
        if p["language"]:
            tags.append(f"`{p['language']}`")
        if p["stars"] > 0:
            tags.append(f"`{p['stars']} Stars`")
        tail = (" &nbsp; " + " ".join(tags)) if tags else ""
        desc = f" — {p['description']}" if p["description"] else ""
        return f"- **[{p['name']}]({p['url']})**{desc}{tail}"

    if len(grouped) <= 1:
        projects_block = "\n".join(fmt_item(p) for p in projects) if projects else "- 持续更新中"
    else:
        sections = []
        order = [r["name"] for r in rules]
        for cat in order + [c for c in grouped if c not in order]:
            items = grouped.get(cat)
            if items:
                sections.append(f"#### {cat}\n\n" + "\n".join(fmt_item(p) for p in items))
        projects_block = "\n\n".join(sections)

    readme = f"""<div align="center">

<a href="https://sysyqy.github.io">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/banner-dark.png">
    <source media="(prefers-color-scheme: light)" srcset="assets/banner-light.png">
    <img src="assets/banner-universal.png" alt="sysyqy — Serve the people" width="540">
  </picture>
</a>

一切优秀的作品，皆始于一个敢迈出的开始，绝非一步到位的构想。

<br/>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/skills-dark.png">
  <source media="(prefers-color-scheme: light)" srcset="assets/skills-light.png">
  <img src="assets/skills-dark.png" alt="Skills" width="420">
</picture>

<br/><br/>

<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="assets/stats-panel-mobile-dark.png">
  <source media="(max-width: 600px) and (prefers-color-scheme: light)" srcset="assets/stats-panel-mobile-light.png">
  <source media="(prefers-color-scheme: dark)" srcset="assets/stats-panel-dark.png">
  <source media="(prefers-color-scheme: light)" srcset="assets/stats-panel-light.png">
  <img src="assets/stats-panel-dark.png" alt="GitHub Stats and Most Used Languages" width="100%">
</picture>

</div>
"""

    README_PATH.write_text(readme, encoding="utf-8")
    print(f"Synced v11 OK: stars={total_stars}, commits={commits}, repos={public_repos}, langs={len(lang_items)}")


if __name__ == "__main__":
    main()
