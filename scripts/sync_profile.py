#!/usr/bin/env python3
"""同步 GitHub 公开仓库与 Stars 到极简个人主页 README.md。"""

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
        "User-Agent": "sysyqy-profile-sync/3.0",
        "Accept": "application/vnd.github+json",
    }
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8"))


def build_vignette_dots(dark: bool) -> str:
    cx_grid, cy_grid = 694.0, 52.0
    cx_peak, cy_peak = 706.0, 48.0
    sigma = 38.0
    dots = []
    for row in range(5):
        for col in range(13):
            x = 574 + col * 20
            y = 14 + row * 19
            ex = (x - cx_grid) / 132.0
            ey = (y - cy_grid) / 46.0
            ed2 = ex * ex + ey * ey
            if ed2 >= 1.0:
                continue
            vignette = (1.0 - ed2) ** 1.4

            dx = x - cx_peak
            dy = y - cy_peak
            r2 = (dx * dx + dy * dy) / (sigma * sigma)
            wave = (1.0 - 0.58 * r2) * math.exp(-0.5 * r2)

            radius = max(0.75, (1.35 + wave * 2.0) * (0.65 + 0.35 * vignette))
            if wave > 0.18:
                color = "#2997FF" if dark else "#0071E3"
                opacity = min(0.92, (0.35 + wave * 0.6) * vignette)
                y_draw = y - wave * 2.2
            elif wave < -0.05:
                color = "#8B949E" if dark else "#6E6E73"
                opacity = max(0.08, (0.26 + wave * 0.4) * vignette)
                y_draw = y - wave * 1.2
            else:
                color = "#8B949E" if dark else "#86868B"
                opacity = 0.26 * vignette
                y_draw = y

            if opacity < 0.05:
                continue
            dots.append(
                f'  <circle cx="{x:.1f}" cy="{y_draw:.1f}" r="{radius:.2f}" fill="{color}" opacity="{opacity:.2f}"/>'
            )
    return "\n".join(dots)


def build_hero_svg(dark: bool) -> str:
    title = "#F0F6FC" if dark else "#1F2328"
    muted = "#7D8590" if dark else "#6E7781"
    accent = "#2997FF" if dark else "#0071E3"
    dots_svg = build_vignette_dots(dark)

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 832 104" width="832" height="104" role="img" aria-label="sysyqy">
{dots_svg}
  <circle cx="4" cy="22" r="3" fill="{accent}"/>
  <text x="15" y="26" fill="{muted}" font-family="{SANS_FONT}" font-size="11.5" font-weight="600" letter-spacing="1.2">TSINGHUA</text>
  <text x="0" y="80" fill="{title}" font-family="{SANS_FONT}" font-size="48" font-weight="700" letter-spacing="-1.8">sysyqy</text>
</svg>
'''


def main() -> None:
    cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    username = cfg["username"]
    exclude = set(cfg.get("exclude_repos", []))
    max_repos = int(cfg.get("max_repos", 12))
    overrides = cfg.get("featured_overrides", {})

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
                }
            )

    projects.sort(key=lambda x: (x["featured"], x["stars"], x["updated"]), reverse=True)
    projects = projects[:max_repos]

    # 仅保留 2 张极简透明头图，清理冗余按钮图
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    for old_svg in ASSETS_DIR.glob("*.svg"):
        if old_svg.name not in ("hero-light.svg", "hero-dark.svg"):
            old_svg.unlink()

    (ASSETS_DIR / "hero-light.svg").write_text(build_hero_svg(False), encoding="utf-8")
    (ASSETS_DIR / "hero-dark.svg").write_text(build_hero_svg(True), encoding="utf-8")

    lines = []
    for p in projects:
        suffix = []
        if p["language"]:
            suffix.append(f"`{p['language']}`")
        if p["stars"] > 0:
            suffix.append(f"`{p['stars']} Stars`")
        tail = (" &nbsp; " + " ".join(suffix)) if suffix else ""
        desc = f" — {p['description']}" if p["description"] else ""
        lines.append(f"- **[{p['name']}]({p['url']})**{desc}{tail}")

    projects_block = "\n".join(lines)

    readme = f"""<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/hero-dark.svg?v=7">
  <source media="(prefers-color-scheme: light)" srcset="assets/hero-light.svg?v=7">
  <img src="assets/hero-light.svg?v=7" alt="sysyqy" width="100%">
</picture>

一切优秀的作品，皆始于一个敢迈出的开始，绝非一步到位的构想。

[个人网站](https://sysyqy.github.io) · [全部仓库](https://github.com/sysyqy?tab=repositories)

### Projects

<!-- PROJECTS:START -->
{projects_block}
<!-- PROJECTS:END -->

### Stack

- **AI 工程** · Multi-AI Workflow / Agent Skills / Prompt Architecture
- **开发工具** · Python / PowerShell / Shell / Git / GitHub Actions
- **前端界面** · HTML / CSS / Canvas / SVG
"""

    README_PATH.write_text(readme, encoding="utf-8")
    print(f"Synced clean v7 OK: rows={len(projects)}")


if __name__ == "__main__":
    main()
