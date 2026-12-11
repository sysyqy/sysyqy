#!/usr/bin/env python3
"""自动同步 GitHub 公开仓库、实时 Stars 与极简通透个人主页（透明底 SVG + 原生锐利排版）。"""

from __future__ import annotations

import json
import math
import os
import re
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = ROOT / "config" / "featured.json"
ASSETS_DIR = ROOT / "assets"
README_PATH = ROOT / "README.md"

SANS_FONT = "-apple-system,BlinkMacSystemFont,'SF Pro Display','Inter','Segoe UI',Helvetica,Arial,sans-serif"


def api_get(url: str) -> dict | list:
    headers = {
        "User-Agent": "sysyqy-profile-sync/2.0",
        "Accept": "application/vnd.github+json",
    }
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8"))


def build_vignette_dot_matrix(dark: bool) -> str:
    """透明底柔边凹凸点阵：边缘自然消融，无矩形边框与糊状光斑。"""
    cx_grid, cy_grid = 676.0, 62.0
    cx_peak, cy_peak = 690.0, 56.0
    sigma = 42.0
    dots = []
    for row in range(6):
        for col in range(15):
            x = 536 + col * 20
            y = 14 + row * 19
            # 椭圆形边缘柔隐遮罩，确保四周无缝融入页面底色
            ex = (x - cx_grid) / 148.0
            ey = (y - cy_grid) / 56.0
            edge_dist2 = ex * ex + ey * ey
            if edge_dist2 >= 1.0:
                continue
            vignette = (1.0 - edge_dist2) ** 1.35

            dx = x - cx_peak
            dy = y - cy_peak
            r2 = (dx * dx + dy * dy) / (sigma * sigma)
            wave = (1.0 - 0.58 * r2) * math.exp(-0.5 * r2)

            radius = max(0.75, (1.4 + wave * 2.15) * (0.65 + 0.35 * vignette))
            if wave > 0.16:
                color = "#2997FF" if dark else "#0071E3"
                opacity = min(0.95, (0.36 + wave * 0.62) * vignette)
                y_draw = y - wave * 2.4
            elif wave < -0.05:
                color = "#8B949E" if dark else "#6E6E73"
                opacity = max(0.08, (0.28 + wave * 0.42) * vignette)
                y_draw = y - wave * 1.4
            else:
                color = "#8B949E" if dark else "#86868B"
                opacity = 0.28 * vignette
                y_draw = y

            if opacity < 0.05:
                continue
            dots.append(
                f'  <circle cx="{x:.1f}" cy="{y_draw:.1f}" r="{radius:.2f}" fill="{color}" opacity="{opacity:.2f}"/>'
            )
    return "\n".join(dots)


def build_hero_svg(dark: bool) -> str:
    """832x128 透明背景头图：1:1 匹配 GitHub 正文宽度，无盒子套盒子、无缩放发糊中文。"""
    title = "#F0F6FC" if dark else "#1F2328"
    sub = "#8B949E" if dark else "#57606A"
    muted = "#7D8590" if dark else "#6E7781"
    accent = "#2997FF" if dark else "#0071E3"
    line_color = "#30363D" if dark else "#D0D7DE"
    dots_svg = build_vignette_dot_matrix(dark)

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 832 128" width="832" height="128" role="img" aria-label="sysyqy">
  <defs>
    <linearGradient id="ruleFade" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0" stop-color="{line_color}" stop-opacity="0.85"/>
      <stop offset="0.72" stop-color="{line_color}" stop-opacity="0.25"/>
      <stop offset="1" stop-color="{line_color}" stop-opacity="0"/>
    </linearGradient>
  </defs>
{dots_svg}
  <circle cx="4" cy="24" r="3" fill="{accent}"/>
  <text x="16" y="28" fill="{muted}" font-family="{SANS_FONT}" font-size="11.5" font-weight="600" letter-spacing="1.4">SYSYQY · TSINGHUA</text>
  <text x="0" y="82" fill="{title}" font-family="{SANS_FONT}" font-size="48" font-weight="700" letter-spacing="-1.8">sysyqy</text>
  <text x="2" y="108" fill="{sub}" font-family="{SANS_FONT}" font-size="13.5" font-weight="500" letter-spacing="0.1">AI Workflow  ·  Automation Tools  ·  Open Engineering</text>
  <rect x="0" y="126" width="832" height="1" fill="url(#ruleFade)"/>
</svg>
'''


def build_button_svg(
    dark: bool,
    width: int,
    label: str,
    icon_paths: str,
    primary: bool = False,
) -> str:
    if primary:
        bg = "#F0F6FC" if dark else "#1F2328"
        fg = "#0D1117" if dark else "#FFFFFF"
        border = bg
    else:
        bg = "#21262D" if dark else "#F6F8FA"
        fg = "#E6EDF3" if dark else "#1F2328"
        border = "#30363D" if dark else "#D0D7DE"

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} 32" width="{width}" height="32" role="img" aria-label="{label}">
  <rect x="0.5" y="0.5" width="{width - 1}" height="31" rx="8" fill="{bg}" stroke="{border}" stroke-width="1"/>
  <g transform="translate(12, 9)" fill="none" stroke="{fg}" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">{icon_paths}</g>
  <text x="33" y="20.5" fill="{fg}" font-family="{SANS_FONT}" font-size="12.5" font-weight="500">{label}</text>
</svg>
'''


def main() -> None:
    cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    username = cfg["username"]
    exclude = set(cfg.get("exclude_repos", []))
    max_repos = int(cfg.get("max_repos", 12))
    overrides = cfg.get("featured_overrides", {})

    try:
        user = api_get(f"https://api.github.com/users/{username}")
        repos_raw = api_get(f"https://api.github.com/users/{username}/repos?per_page=100&sort=updated")
    except urllib.error.URLError as exc:
        raise SystemExit(f"GitHub API request failed: {exc}")

    public_repos = int(user.get("public_repos", 0))
    followers = int(user.get("followers", 0))
    total_stars = sum(int(r.get("stargazers_count", 0)) for r in repos_raw)

    project_rows = []
    seen_names: set[str] = set()

    for r in repos_raw:
        name = r.get("name", "")
        if name in exclude or r.get("archived"):
            continue
        seen_names.add(name)
        ov = overrides.get(name, {})
        desc = ov.get("description") or r.get("description") or "开源项目仓库，持续完善中。"
        project_rows.append(
            {
                "name": name,
                "url": r.get("html_url", f"https://github.com/{username}/{name}"),
                "homepage": r.get("homepage") or "",
                "description": desc,
                "language": r.get("language") or ov.get("language") or "Docs",
                "topics": r.get("topics") or [],
                "stars": int(r.get("stargazers_count", 0)),
                "forks": int(r.get("forks_count", 0)),
                "updated": (r.get("pushed_at") or r.get("updated_at") or "")[:10],
                "featured": name in overrides,
                "is_remote": True,
            }
        )

    for name, ov in overrides.items():
        if name not in seen_names:
            project_rows.append(
                {
                    "name": name,
                    "url": f"https://github.com/{username}/{name}",
                    "homepage": "",
                    "description": ov.get("description", ""),
                    "language": ov.get("language", "Framework"),
                    "topics": [],
                    "stars": 0,
                    "forks": 0,
                    "updated": ov.get("status_when_unpushed", "本地就绪待推"),
                    "featured": True,
                    "is_remote": False,
                }
            )

    project_rows.sort(key=lambda x: (x["featured"], x["stars"], x["updated"]), reverse=True)
    project_rows = project_rows[:max_repos]

    # 生成极简透明头图 + 3 枚原生质感按钮（清理旧版笨重灰盒图卡）
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    for obsolete in ["stats-light.svg", "stats-dark.svg", "skills-light.svg", "skills-dark.svg", "focus-light.svg", "focus-dark.svg"]:
        old_file = ASSETS_DIR / obsolete
        if old_file.exists():
            old_file.unlink()

    (ASSETS_DIR / "hero-light.svg").write_text(build_hero_svg(False), encoding="utf-8")
    (ASSETS_DIR / "hero-dark.svg").write_text(build_hero_svg(True), encoding="utf-8")

    icon_site = '<circle cx="7" cy="7" r="5.5"/><path d="M1.8 7h10.4M7 1.5c1.6 1.5 2.4 3.4 2.4 5.5S8.6 11 7 12.5M7 1.5C5.4 3 4.6 4.9 4.6 7S5.4 11 7 12.5"/>'
    icon_repo = '<path d="M2.5 3A1.5 1.5 0 014 1.5h8v10H4A1.5 1.5 0 002.5 13V3z"/><path d="M2.5 11.5A1.5 1.5 0 014 10h8"/>'
    icon_star = '<path d="M7 1.5l1.7 3.5 3.8.6-2.8 2.7.7 3.8L7 10.3 3.6 12.1l.7-3.8-2.8-2.7 3.8-.6L7 1.5z"/>'

    (ASSETS_DIR / "btn-site-light.svg").write_text(build_button_svg(False, 152, "Interactive Site", icon_site, True), encoding="utf-8")
    (ASSETS_DIR / "btn-site-dark.svg").write_text(build_button_svg(True, 152, "Interactive Site", icon_site, True), encoding="utf-8")
    (ASSETS_DIR / "btn-repos-light.svg").write_text(build_button_svg(False, 122, "Repositories", icon_repo, False), encoding="utf-8")
    (ASSETS_DIR / "btn-repos-dark.svg").write_text(build_button_svg(True, 122, "Repositories", icon_repo, False), encoding="utf-8")
    (ASSETS_DIR / "btn-stars-light.svg").write_text(build_button_svg(False, 84, "Stars", icon_star, False), encoding="utf-8")
    (ASSETS_DIR / "btn-stars-dark.svg").write_text(build_button_svg(True, 84, "Stars", icon_star, False), encoding="utf-8")

    # 拼装清爽通透的项目列表（避免窄列 Markdown 表格折行挤压）
    item_blocks = []
    for p in project_rows:
        meta_parts = [f"`{p['language']}`"]
        if p["is_remote"]:
            meta_parts.append(f"`{p['stars']} Stars`")
            if p["forks"] > 0:
                meta_parts.append(f"`{p['forks']} Forks`")
            meta_parts.append(f"`{p['updated']}`")
        else:
            meta_parts.append(f"`{p['updated']}`")
        meta_line = " &nbsp; ".join(meta_parts)
        extra_link = f" &nbsp;·&nbsp; [在线文档]({p['homepage']})" if p["homepage"] else ""
        item_blocks.append(
            f"- **[`{p['name']}`]({p['url']})** &nbsp; {meta_line}{extra_link}  \n"
            f"  {p['description']}"
        )

    now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    projects_block = "\n\n".join(item_blocks)
    footer_stats = f"{public_repos} Public Repos · {total_stars} Stars · {followers} Followers · Auto-synced {now_str} UTC"

    readme_content = f"""<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/hero-dark.svg?v=6">
  <source media="(prefers-color-scheme: light)" srcset="assets/hero-light.svg?v=6">
  <img src="assets/hero-light.svg?v=6" alt="sysyqy" width="100%">
</picture>

<br/>

> 一切优秀的作品，皆始于一个敢迈出的开始，绝非一步到位的构想。

<p>
  <a href="https://sysyqy.github.io/"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/btn-site-dark.svg?v=6"><source media="(prefers-color-scheme: light)" srcset="assets/btn-site-light.svg?v=6"><img src="assets/btn-site-light.svg?v=6" alt="Interactive Site" height="32"></picture></a>&nbsp;&nbsp;<a href="https://github.com/sysyqy?tab=repositories"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/btn-repos-dark.svg?v=6"><source media="(prefers-color-scheme: light)" srcset="assets/btn-repos-light.svg?v=6"><img src="assets/btn-repos-light.svg?v=6" alt="Repositories" height="32"></picture></a>&nbsp;&nbsp;<a href="https://github.com/sysyqy?tab=stars"><picture><source media="(prefers-color-scheme: dark)" srcset="assets/btn-stars-dark.svg?v=6"><source media="(prefers-color-scheme: light)" srcset="assets/btn-stars-light.svg?v=6"><img src="assets/btn-stars-light.svg?v=6" alt="Stars" height="32"></picture></a>
</p>

### Works

<!-- PROJECTS:START -->
{projects_block}
<!-- PROJECTS:END -->

### Skills

- **AI 工程化** &nbsp;&nbsp; `Multi-AI Workflow` &nbsp; `Agent Skills` &nbsp; `Prompt Architecture`
- **自动化工具** &nbsp; `Python` &nbsp; `PowerShell` &nbsp; `Shell` &nbsp; `CLI Tools`
- **界面与交互** &nbsp; `HTML5` &nbsp; `CSS Grid` &nbsp; `Canvas 2D` &nbsp; `SVG`
- **工程基础** &nbsp;&nbsp;&nbsp; `Git` &nbsp; `GitHub Actions` &nbsp; `GitHub Pages` &nbsp; `System Debug`

### Focus

- **01 · 实用小项目** — Windows 效率工具、脚本脚手架与跨 AI 工程化项目，推送新仓后自动同步。
- **02 · 教程与排障** — 环境配置指南、真实系统排障复盘与可直接照着执行的实践文档。
- **03 · 开放实验区** — 读书笔记与探索中的轻量原型，保持结构克制、随建随展。

---

<sub>{footer_stats}</sub>
"""

    README_PATH.write_text(readme_content, encoding="utf-8")
    print(f"Synced v6 OK: repos={public_repos}, stars={total_stars}, followers={followers}, rows={len(project_rows)}")


if __name__ == "__main__":
    main()
