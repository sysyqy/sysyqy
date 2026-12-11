#!/usr/bin/env python3
"""自动同步 GitHub 公开仓库（按 Topics 自动分类）与实时 Stars 到极简主页 README.md。"""

from __future__ import annotations

import json
import math
import os
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = ROOT / "config" / "featured.json"
ASSETS_DIR = ROOT / "assets"
README_PATH = ROOT / "README.md"

SANS_FONT = "-apple-system,BlinkMacSystemFont,'SF Pro Display','Inter','Segoe UI',Helvetica,Arial,sans-serif"


def api_get(url: str) -> dict | list:
    headers = {
        "User-Agent": "sysyqy-profile-sync/4.0",
        "Accept": "application/vnd.github+json",
    }
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8"))


def build_centered_hero(dark: bool) -> str:
    """居中对称透明底头图：极简 sysyqy 标识 + 两侧柔隐点阵，无边框无发虚中文。"""
    title = "#F0F6FC" if dark else "#1F2328"
    accent = "#2997FF" if dark else "#0071E3"
    dot_muted = "#8B949E" if dark else "#6E6E73"

    dots = []
    # 左右对称柔隐点阵装饰（避开中心文字区 x in [235..445]）
    for row in range(4):
        for col in range(31):
            x = 40 + col * 20
            y = 18 + row * 19
            if 228 <= x <= 452:
                continue
            # 靠近中心文字边缘微微凸起并染浅蓝，向外围渐隐消散
            dist_center = abs(x - 340.0)
            norm_x = (dist_center - 112.0) / 210.0
            norm_y = (y - 46.5) / 38.0
            ed2 = norm_x * norm_x + norm_y * norm_y
            if ed2 >= 1.0:
                continue
            fade = (1.0 - ed2) ** 1.45
            peak = math.exp(-((dist_center - 145.0) / 42.0) ** 2 - ((y - 46.5) / 24.0) ** 2)
            r = max(0.75, (1.15 + peak * 1.65) * (0.65 + 0.35 * fade))
            if peak > 0.32:
                color = accent
                op = min(0.85, (0.3 + peak * 0.55) * fade)
            else:
                color = dot_muted
                op = 0.28 * fade
            if op < 0.05:
                continue
            dots.append(f'  <circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.2f}" fill="{color}" opacity="{op:.2f}"/>')

    dots_svg = "\n".join(dots)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 680 92" width="680" height="92" role="img" aria-label="sysyqy">
{dots_svg}
  <text x="340" y="60" fill="{title}" font-family="{SANS_FONT}" font-size="44" font-weight="700" letter-spacing="-1.6" text-anchor="middle">sysyqy<tspan fill="{accent}">.</tspan></text>
</svg>
'''


def classify_repo(repo: dict, rules: list[dict], default_cat: str, override: dict) -> str:
    if override.get("category"):
        return override["category"]
    topics = {t.lower() for t in (repo.get("topics") or [])}
    name_desc = f"{repo.get('name', '')} {repo.get('description', '')}".lower()
    for rule in rules:
        rule_topics = {t.lower() for t in rule.get("topics", [])}
        if topics & rule_topics:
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
    max_repos = int(cfg.get("max_repos", 16))
    overrides = cfg.get("featured_overrides", {})
    rules = cfg.get("category_rules", [])
    default_cat = cfg.get("default_category", "工具与脚本")

    try:
        repos_raw = api_get(f"https://api.github.com/users/{username}/repos?per_page=100&sort=updated")
    except urllib.error.URLError as exc:
        raise SystemExit(f"GitHub API request failed: {exc}")

    projects = []
    seen: set[str] = set()
    for r in repos_raw:
        name = r.get("name", "")
        if name in exclude or r.get("archived"):
            continue
        seen.add(name)
        ov = overrides.get(name, {})
        projects.append(
            {
                "name": name,
                "url": r.get("html_url", f"https://github.com/{username}/{name}"),
                "description": ov.get("description") or r.get("description") or "",
                "language": r.get("language") or ov.get("language") or "",
                "stars": int(r.get("stargazers_count", 0)),
                "updated": (r.get("pushed_at") or r.get("updated_at") or "")[:10],
                "featured": name in overrides,
                "category": classify_repo(r, rules, default_cat, ov),
            }
        )

    for name, ov in overrides.items():
        if name not in seen:
            projects.append(
                {
                    "name": name,
                    "url": f"https://github.com/{username}/{name}",
                    "description": ov.get("description", ""),
                    "language": ov.get("language", ""),
                    "stars": 0,
                    "updated": "",
                    "featured": True,
                    "category": ov.get("category", default_cat),
                }
            )

    projects.sort(key=lambda x: (x["featured"], x["stars"], x["updated"]), reverse=True)
    projects = projects[:max_repos]

    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    for old_svg in ASSETS_DIR.glob("*.svg"):
        if old_svg.name not in ("hero-light.svg", "hero-dark.svg"):
            old_svg.unlink()
    (ASSETS_DIR / "hero-light.svg").write_text(build_centered_hero(False), encoding="utf-8")
    (ASSETS_DIR / "hero-dark.svg").write_text(build_centered_hero(True), encoding="utf-8")

    # 按分类聚合：只有 1 个分类时平铺避免冗余标题；多分类时自动按类别分组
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
        projects_block = "\n".join(fmt_item(p) for p in projects)
    else:
        sections = []
        order = [r["name"] for r in rules]
        for cat in order + [c for c in grouped if c not in order]:
            items = grouped.get(cat)
            if not items:
                continue
            sections.append(f"#### {cat}\n\n" + "\n".join(fmt_item(p) for p in items))
        projects_block = "\n\n".join(sections)

    skills_icons = "py,powershell,bash,html,css,js,git,github,githubactions,vscode"

    readme = f"""<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/hero-dark.svg?v=8">
  <source media="(prefers-color-scheme: light)" srcset="assets/hero-light.svg?v=8">
  <img src="assets/hero-light.svg?v=8" alt="sysyqy" width="680">
</picture>

一切优秀的作品，皆始于一个敢迈出的开始，绝非一步到位的构想。

<p align="center">
  <samp>
    <a href="https://sysyqy.github.io">site</a> ·
    <a href="https://github.com/sysyqy?tab=repositories">repos</a> ·
    <a href="https://github.com/sysyqy?tab=stars">stars</a>
  </samp>
</p>

<br/>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://skillicons.dev/icons?i={skills_icons}&theme=dark">
  <source media="(prefers-color-scheme: light)" srcset="https://skillicons.dev/icons?i={skills_icons}&theme=light">
  <img src="https://skillicons.dev/icons?i={skills_icons}&theme=light" alt="Skills" height="40">
</picture>

</div>

<br/>

### Projects

<!-- PROJECTS:START -->
{projects_block}
<!-- PROJECTS:END -->

<br/>

<div align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/sysyqy/sysyqy/output/github-contribution-grid-snake-dark.svg?v=1">
    <source media="(prefers-color-scheme: light)" srcset="https://raw.githubusercontent.com/sysyqy/sysyqy/output/github-contribution-grid-snake.svg?v=1">
    <img alt="contribution graph" src="https://raw.githubusercontent.com/sysyqy/sysyqy/output/github-contribution-grid-snake.svg?v=1" width="100%">
  </picture>
</div>
"""

    README_PATH.write_text(readme, encoding="utf-8")
    print(f"Synced clean v8 OK: projects={len(projects)}, categories={len(grouped)}")


if __name__ == "__main__":
    main()
