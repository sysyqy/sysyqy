#!/usr/bin/env python3
"""自动同步 GitHub 用户资料、公开仓库与实时 Star 数据到 README.md 与双主题 SVG。"""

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

SANS_FONT = "-apple-system,BlinkMacSystemFont,'SF Pro Display','SF Pro Text','Inter','PingFang SC','Hiragino Sans GB','Microsoft YaHei',sans-serif"


def api_get(url: str) -> dict | list:
    headers = {
        "User-Agent": "sysyqy-profile-sync/1.0",
        "Accept": "application/vnd.github+json",
    }
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8"))


def xml_escape(text: str) -> str:
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def build_dot_grid(dark: bool) -> str:
    cx0, cy0 = 796.0, 92.0
    sigma = 54.0
    dots = []
    for row in range(6):
        for col in range(11):
            x = 676 + col * 22
            y = 44 + row * 22
            dx = x - cx0
            dy = y - cy0
            r2 = (dx * dx + dy * dy) / (sigma * sigma)
            wave = (1.0 - 0.55 * r2) * math.exp(-0.5 * r2)
            radius = max(0.85, 1.55 + wave * 2.35)
            if wave > 0.20:
                color = "#2997FF" if dark else "#0071E3"
                opacity = min(0.92, 0.38 + wave * 0.56)
                y_draw = y - wave * 2.4
            elif wave < -0.05:
                color = "#6E7681" if dark else "#86868B"
                opacity = max(0.15, 0.28 + wave * 0.45)
                y_draw = y - wave * 1.6
            else:
                color = "#6E7681" if dark else "#AEAEB2"
                opacity = 0.26
                y_draw = y
            dots.append(
                f'    <circle cx="{x:.1f}" cy="{y_draw:.1f}" r="{radius:.2f}" fill="{color}" opacity="{opacity:.2f}"/>'
            )
    return "\n".join(dots)


def build_hero_svg(dark: bool) -> str:
    bg = "#161B22" if dark else "#F5F5F7"
    stroke = "rgba(255,255,255,0.08)" if dark else "rgba(0,0,0,0.06)"
    title = "#F5F5F7" if dark else "#1D1D1F"
    sub = "#8B949E" if dark else "#6E6E73"
    muted = "#6E7681" if dark else "#86868B"
    accent = "#2997FF" if dark else "#0071E3"
    aura_op = "0.09" if dark else "0.06"
    dots_svg = build_dot_grid(dark)

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 200" width="960" height="200" role="img" aria-label="sysyqy — 一切优秀的作品，皆始于一个敢迈出的开始，绝非一步到位的构想。">
  <defs>
    <radialGradient id="peakAura" cx="0.82" cy="0.46" r="0.34">
      <stop offset="0" stop-color="{accent}" stop-opacity="{aura_op}"/>
      <stop offset="1" stop-color="{accent}" stop-opacity="0"/>
    </radialGradient>
    <clipPath id="cardClip">
      <rect x="0" y="0" width="960" height="200" rx="20"/>
    </clipPath>
  </defs>
  <g clip-path="url(#cardClip)">
    <rect x="0" y="0" width="960" height="200" rx="20" fill="{bg}"/>
    <rect x="0" y="0" width="960" height="200" fill="url(#peakAura)"/>
    <rect x="0.5" y="0.5" width="959" height="199" rx="19.5" fill="none" stroke="{stroke}" stroke-width="1"/>
{dots_svg}
  </g>
  <circle cx="43" cy="44" r="3" fill="{accent}"/>
  <text x="54" y="48" fill="{muted}" font-family="{SANS_FONT}" font-size="11.5" font-weight="500" letter-spacing="1.2">SYSYQY · TSINGHUA</text>
  <text x="40" y="96" fill="{title}" font-family="{SANS_FONT}" font-size="40" font-weight="600" letter-spacing="-1.2">sysyqy</text>
  <text x="40" y="132" fill="{sub}" font-family="{SANS_FONT}" font-size="14.5" font-weight="400">一切优秀的作品，皆始于一个敢迈出的开始，</text>
  <text x="40" y="156" fill="{sub}" font-family="{SANS_FONT}" font-size="14.5" font-weight="400">绝非一步到位的构想。</text>
  <text x="920" y="176" fill="{muted}" font-family="{SANS_FONT}" font-size="11" font-weight="500" letter-spacing="0.6" text-anchor="end">Works  ·  Skills  ·  Guides  ·  Notes</text>
</svg>
'''


def build_stats_svg(
    dark: bool,
    public_repos: int,
    total_stars: int,
    followers: int,
    top_langs: str,
) -> str:
    bg = "#161B22" if dark else "#F5F5F7"
    stroke = "rgba(255,255,255,0.08)" if dark else "rgba(0,0,0,0.05)"
    title = "#F5F5F7" if dark else "#1D1D1F"
    muted = "#8B949E" if dark else "#6E6E73"
    accent = "#2997FF" if dark else "#0071E3"

    cards = [
        (
            0,
            "公开仓库 · Repos",
            str(public_repos),
            f'<g transform="translate(20,20)" fill="none" stroke="{muted}" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M4 4.5A2.5 2.5 0 016.5 2H17v14H6.5A2.5 2.5 0 004 18.5v-14z"/><path d="M4 16.5A2.5 2.5 0 016.5 14H17"/></g>',
            False,
        ),
        (
            244,
            "获得星标 · Stars",
            str(total_stars),
            f'<g transform="translate(264,20)" fill="none" stroke="{accent}" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M10 2.5l2.3 4.7 5.2.8-3.8 3.7.9 5.2L10 14.4 5.4 16.9l.9-5.2L2.5 8l5.2-.8L10 2.5z"/></g>',
            True,
        ),
        (
            488,
            "关注者 · Followers",
            str(followers),
            f'<g transform="translate(508,20)" fill="none" stroke="{muted}" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><circle cx="8" cy="7" r="3"/><path d="M3 16.5c0-2.5 2.2-4.5 5-4.5s5 2 5 4.5"/><circle cx="14.5" cy="7.5" r="2.2"/><path d="M14.5 12.2c1.8.3 3.2 1.7 3.5 3.8"/></g>',
            False,
        ),
        (
            732,
            "常用语言 · Stack",
            top_langs,
            f'<g transform="translate(752,20)" fill="none" stroke="{muted}" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M7 6L3 10l4 4M13 6l4 4-4 4M11 4l-2 12"/></g>',
            False,
        ),
    ]

    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 104" width="960" height="104" role="img" aria-label="GitHub 实时指标">'
    ]
    for x, label, val, icon, is_accent in cards:
        val_color = accent if is_accent else title
        font_size = "15.5" if len(val) > 10 else "24"
        y_val = "76" if len(val) > 10 else "78"
        parts.append(f'  <rect x="{x}" y="0" width="228" height="104" rx="16" fill="{bg}"/>')
        parts.append(f'  <rect x="{x + 0.5}" y="0.5" width="227" height="103" rx="15.5" fill="none" stroke="{stroke}" stroke-width="1"/>')
        parts.append(f'  {icon}')
        parts.append(f'  <text x="{x + 48}" y="35" fill="{muted}" font-family="{SANS_FONT}" font-size="12" font-weight="500">{xml_escape(label)}</text>')
        parts.append(f'  <text x="{x + 20}" y="{y_val}" fill="{val_color}" font-family="{SANS_FONT}" font-size="{font_size}" font-weight="600" style="font-variant-numeric:tabular-nums">{xml_escape(val)}</text>')
    parts.append("</svg>\n")
    return "\n".join(parts)


def build_skills_svg(dark: bool) -> str:
    bg = "#161B22" if dark else "#F5F5F7"
    stroke = "rgba(255,255,255,0.08)" if dark else "rgba(0,0,0,0.05)"
    title = "#F5F5F7" if dark else "#1D1D1F"
    sub = "#8B949E" if dark else "#6E6E73"
    muted = "#6E7681" if dark else "#86868B"

    groups = [
        (0, "01", "AI 协作与工程化", "Multi-AI Workflow · Skills", "Prompt 体系 · 规则治理"),
        (244, "02", "自动化与脚本工具", "Python · PowerShell", "CLI 脚手架 · 桌面提效"),
        (488, "03", "界面与交互体验", "HTML5 · CSS Grid · SVG", "Canvas 动效 · Apple 规范"),
        (732, "04", "工程基础设施", "Git · GitHub Actions", "GitHub Pages · 系统排障"),
    ]

    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 128" width="960" height="128" role="img" aria-label="核心技能与能力栈">'
    ]
    for x, idx, head, l1, l2 in groups:
        parts.append(f'  <rect x="{x}" y="0" width="228" height="128" rx="16" fill="{bg}"/>')
        parts.append(f'  <rect x="{x + 0.5}" y="0.5" width="227" height="127" rx="15.5" fill="none" stroke="{stroke}" stroke-width="1"/>')
        parts.append(f'  <text x="{x + 20}" y="30" fill="{muted}" font-family="{SANS_FONT}" font-size="11" font-weight="600" style="font-variant-numeric:tabular-nums">{idx}</text>')
        parts.append(f'  <text x="{x + 20}" y="58" fill="{title}" font-family="{SANS_FONT}" font-size="14.5" font-weight="600">{xml_escape(head)}</text>')
        parts.append(f'  <text x="{x + 20}" y="84" fill="{sub}" font-family="{SANS_FONT}" font-size="12" font-weight="400">{xml_escape(l1)}</text>')
        parts.append(f'  <text x="{x + 20}" y="104" fill="{sub}" font-family="{SANS_FONT}" font-size="12" font-weight="400">{xml_escape(l2)}</text>')
    parts.append("</svg>\n")
    return "\n".join(parts)


def build_focus_svg(dark: bool) -> str:
    bg = "#161B22" if dark else "#F5F5F7"
    stroke = "rgba(255,255,255,0.08)" if dark else "rgba(0,0,0,0.05)"
    title = "#F5F5F7" if dark else "#1D1D1F"
    sub = "#8B949E" if dark else "#6E6E73"
    muted = "#6E7681" if dark else "#86868B"
    icon_color = "#F5F5F7" if dark else "#1D1D1F"

    cards = [
        {
            "x": 0,
            "num": "01",
            "title": "实用小项目 · Tools",
            "l1": "开源效率工具与跨 AI 工程脚手架，",
            "l2": "新仓库推送后自动同步上墙。",
            "icon": f'<g transform="translate(24,24)" fill="none" stroke="{icon_color}" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="3" width="16" height="14" rx="2.5"/><path d="M6.5 8.5l2.5 2-2.5 2M11 12.5h3"/></g>',
        },
        {
            "x": 328,
            "num": "02",
            "title": "教程与排障 · Guides",
            "l1": "环境配置 SOP、真实系统排障复盘与",
            "l2": "可直接照着执行的实践教程。",
            "icon": f'<g transform="translate(352,24)" fill="none" stroke="{icon_color}" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M3 4.5A1.5 1.5 0 014.5 3H10v14H4.5A1.5 1.5 0 013 15.5v-11z"/><path d="M17 4.5A1.5 1.5 0 0015.5 3H10v14h5.5a1.5 1.5 0 001.5-1.5v-11z"/></g>',
        },
        {
            "x": 656,
            "num": "03",
            "title": "学习笔记 · Sandbox",
            "l1": "技术原理整理与开放实验区，",
            "l2": "保持结构克制、随时扩展新方向。",
            "icon": f'<g transform="translate(680,24)" fill="none" stroke="{icon_color}" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="5.5" height="5.5" rx="1.2"/><rect x="11.5" y="3" width="5.5" height="5.5" rx="1.2"/><rect x="3" y="11.5" width="5.5" height="5.5" rx="1.2"/><rect x="11.5" y="11.5" width="5.5" height="5.5" rx="1.2"/></g>',
        },
    ]

    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 148" width="960" height="148" role="img" aria-label="方向与沉淀">'
    ]
    for c in cards:
        x = c["x"]
        parts.append(f'  <rect x="{x}" y="0" width="304" height="148" rx="16" fill="{bg}"/>')
        parts.append(f'  <rect x="{x + 0.5}" y="0.5" width="303" height="147" rx="15.5" fill="none" stroke="{stroke}" stroke-width="1"/>')
        parts.append(f'  {c["icon"]}')
        parts.append(f'  <text x="{x + 280}" y="38" fill="{muted}" font-family="{SANS_FONT}" font-size="11.5" font-weight="600" text-anchor="end" style="font-variant-numeric:tabular-nums">{c["num"]}</text>')
        parts.append(f'  <text x="{x + 24}" y="76" fill="{title}" font-family="{SANS_FONT}" font-size="15" font-weight="600">{xml_escape(c["title"])}</text>')
        parts.append(f'  <text x="{x + 24}" y="102" fill="{sub}" font-family="{SANS_FONT}" font-size="12.5" font-weight="400">{xml_escape(c["l1"])}</text>')
        parts.append(f'  <text x="{x + 24}" y="122" fill="{sub}" font-family="{SANS_FONT}" font-size="12.5" font-weight="400">{xml_escape(c["l2"])}</text>')
    parts.append("</svg>\n")
    return "\n".join(parts)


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

    lang_counts: dict[str, int] = {}
    project_rows = []
    seen_names: set[str] = set()

    for r in repos_raw:
        name = r.get("name", "")
        lang = r.get("language")
        if lang:
            lang_counts[lang] = lang_counts.get(lang, 0) + 1
        if name in exclude or r.get("archived"):
            continue
        seen_names.add(name)
        ov = overrides.get(name, {})
        desc = ov.get("description") or r.get("description") or "开源项目仓库（持续完善中）"
        project_rows.append(
            {
                "name": name,
                "url": r.get("html_url", f"https://github.com/{username}/{name}"),
                "description": desc,
                "language": lang or ov.get("language") or "Docs",
                "stars": int(r.get("stargazers_count", 0)),
                "updated": (r.get("pushed_at") or r.get("updated_at") or "")[:10],
                "featured": name in overrides,
            }
        )

    # 补充配置中已声明但尚未推到远端的重点项目（推送后会自动与远端真实 Star 合并）
    for name, ov in overrides.items():
        if name not in seen_names:
            project_rows.append(
                {
                    "name": name,
                    "url": f"https://github.com/{username}/{name}",
                    "description": ov.get("description", ""),
                    "language": ov.get("language", "Framework"),
                    "stars": 0,
                    "updated": ov.get("status_when_unpushed", "待推送"),
                    "featured": True,
                }
            )

    project_rows.sort(key=lambda x: (x["featured"], x["stars"], x["updated"]), reverse=True)
    project_rows = project_rows[:max_repos]

    if lang_counts:
        top_list = [k for k, _ in sorted(lang_counts.items(), key=lambda kv: kv[1], reverse=True)[:3]]
        top_langs = " · ".join(top_list)
    else:
        top_langs = "Python · PS · Web"

    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    (ASSETS_DIR / "hero-light.svg").write_text(build_hero_svg(False), encoding="utf-8")
    (ASSETS_DIR / "hero-dark.svg").write_text(build_hero_svg(True), encoding="utf-8")
    (ASSETS_DIR / "stats-light.svg").write_text(
        build_stats_svg(False, public_repos, total_stars, followers, top_langs), encoding="utf-8"
    )
    (ASSETS_DIR / "stats-dark.svg").write_text(
        build_stats_svg(True, public_repos, total_stars, followers, top_langs), encoding="utf-8"
    )
    (ASSETS_DIR / "skills-light.svg").write_text(build_skills_svg(False), encoding="utf-8")
    (ASSETS_DIR / "skills-dark.svg").write_text(build_skills_svg(True), encoding="utf-8")
    (ASSETS_DIR / "focus-light.svg").write_text(build_focus_svg(False), encoding="utf-8")
    (ASSETS_DIR / "focus-dark.svg").write_text(build_focus_svg(True), encoding="utf-8")

    table_lines = [
        "| 项目 | 简介与核心价值 | 语言 / 形态 | Stars | 更新 |",
        "|---|---|---|---:|---|",
    ]
    for p in project_rows:
        desc_safe = p["description"].replace("|", "\\|")
        table_lines.append(
            f"| **[{p['name']}]({p['url']})** | {desc_safe} | {p['language']} | {p['stars']} | {p['updated']} |"
        )
    now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    projects_block = "\n".join(table_lines) + f"\n\n<sub>以上项目与 Stars 由 GitHub API 自动同步（最近同步：{now_str} UTC），新增公开仓库无需手动改表。</sub>"

    readme_template = f"""<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/hero-dark.svg?v=5">
  <source media="(prefers-color-scheme: light)" srcset="assets/hero-light.svg?v=5">
  <img src="assets/hero-light.svg?v=5" alt="sysyqy" width="100%">
</picture>

<p align="right">
  <a href="https://sysyqy.github.io/">交互个人主站（全量仓库与凹凸点阵）</a> &nbsp;·&nbsp;
  <a href="https://github.com/sysyqy?tab=repositories">全部仓库</a> &nbsp;·&nbsp;
  <a href="https://github.com/sysyqy?tab=stars">Stars</a>
</p>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/stats-dark.svg?v=5">
  <source media="(prefers-color-scheme: light)" srcset="assets/stats-light.svg?v=5">
  <img src="assets/stats-light.svg?v=5" alt="GitHub 实时指标" width="100%">
</picture>

### 开源作品 · Projects

<!-- PROJECTS:START -->
{projects_block}
<!-- PROJECTS:END -->

### 能力与技能栈 · Skills

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/skills-dark.svg?v=5">
  <source media="(prefers-color-scheme: light)" srcset="assets/skills-light.svg?v=5">
  <img src="assets/skills-light.svg?v=5" alt="核心技能与能力栈" width="100%">
</picture>

### 方向与沉淀 · Focus

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/focus-dark.svg?v=5">
  <source media="(prefers-color-scheme: light)" srcset="assets/focus-light.svg?v=5">
  <img src="assets/focus-light.svg?v=5" alt="方向与沉淀" width="100%">
</picture>
"""

    if README_PATH.exists():
        current = README_PATH.read_text(encoding="utf-8")
        if "<!-- PROJECTS:START -->" in current and "<!-- PROJECTS:END -->" in current:
            updated = re.sub(
                r"<!-- PROJECTS:START -->.*?<!-- PROJECTS:END -->",
                f"<!-- PROJECTS:START -->\n{projects_block}\n<!-- PROJECTS:END -->",
                current,
                flags=re.S,
            )
            README_PATH.write_text(updated, encoding="utf-8")
        else:
            README_PATH.write_text(readme_template, encoding="utf-8")
    else:
        README_PATH.write_text(readme_template, encoding="utf-8")

    print(f"Synced OK: repos={public_repos}, stars={total_stars}, followers={followers}, rows={len(project_rows)}")


if __name__ == "__main__":
    main()
