#!/usr/bin/env python3
"""通用 GitHub 主页自动同步脚本：按仓库 About 与 Topics 全自动分类并更新 README.md。"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = ROOT / "config" / "featured.json"
ASSETS_DIR = ROOT / "assets"
README_PATH = ROOT / "README.md"


def api_get(url: str) -> dict | list:
    headers = {
        "User-Agent": "sysyqy-profile-sync/5.0",
        "Accept": "application/vnd.github+json",
    }
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8"))


def build_signature_svg(dark: bool) -> str:
    """手写风格 sysyqy 透明底签名 SVG（支持昼夜模式与平滑笔迹书写动画）。"""
    ink = "#F0F6FC" if dark else "#1D1D1F"
    accent = "#2997FF" if dark else "#0071E3"
    # 流畅连笔手写路径：s - y - s - y - q - y + 收笔弧线
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 420 108" width="320" height="82" role="img" aria-label="sysyqy">
  <style>
    .sig {{
      fill: none;
      stroke: {ink};
      stroke-width: 2.8;
      stroke-linecap: round;
      stroke-linejoin: round;
      stroke-dasharray: 1200;
      stroke-dashoffset: 1200;
      animation: draw 2.1s cubic-bezier(0.22, 1, 0.36, 1) forwards;
    }}
    .dot {{
      fill: {accent};
      opacity: 0;
      animation: pop 0.45s ease-out 1.85s forwards;
    }}
    @keyframes draw {{
      to {{ stroke-dashoffset: 0; }}
    }}
    @keyframes pop {{
      from {{ opacity: 0; transform: scale(0.4); }}
      to {{ opacity: 1; transform: scale(1); }}
    }}
    @media (prefers-reduced-motion: reduce) {{
      .sig {{ stroke-dashoffset: 0; animation: none; }}
      .dot {{ opacity: 1; animation: none; }}
    }}
  </style>
  <!-- s -->
  <path class="sig" d="M 106 41 C 94 34, 78 41, 82 50 C 86 58, 108 55, 107 66 C 106 74, 88 76, 80 68"/>
  <!-- y -->
  <path class="sig" style="animation-delay:0.22s" d="M 122 44 C 122 58, 126 69, 136 69 C 145 69, 151 56, 154 44 C 151 64, 146 86, 137 95 C 130 101, 124 95, 128 86 C 133 75, 150 67, 163 58"/>
  <!-- s -->
  <path class="sig" style="animation-delay:0.52s" d="M 192 41 C 180 34, 164 41, 168 50 C 172 58, 194 55, 193 66 C 192 74, 174 76, 166 68"/>
  <!-- y -->
  <path class="sig" style="animation-delay:0.74s" d="M 208 44 C 208 58, 212 69, 222 69 C 231 69, 237 56, 240 44 C 237 64, 232 86, 223 95 C 216 101, 210 95, 214 86 C 219 75, 236 67, 249 58"/>
  <!-- q -->
  <path class="sig" style="animation-delay:1.02s" d="M 284 48 C 279 38, 263 39, 257 50 C 252 60, 258 71, 270 70 C 279 69, 285 57, 287 44 C 284 64, 280 84, 277 96 C 283 87, 293 74, 302 62"/>
  <!-- y + flourish -->
  <path class="sig" style="animation-delay:1.32s" d="M 304 44 C 304 58, 308 69, 318 69 C 327 69, 333 56, 336 44 C 333 64, 327 86, 317 95 C 310 101, 303 95, 309 86 C 316 76, 336 70, 354 66"/>
  <circle class="dot" cx="364" cy="65" r="3.4" style="transform-origin:364px 65px"/>
</svg>
'''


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
    skill_icons = ",".join(cfg.get("skill_icons", []))

    try:
        repos_raw = api_get(f"https://api.github.com/users/{username}/repos?per_page=100&sort=updated")
    except urllib.error.URLError as exc:
        raise SystemExit(f"GitHub API request failed: {exc}")

    projects = []
    for r in repos_raw:
        name = r.get("name", "")
        if name in exclude or r.get("archived") or r.get("private"):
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

    projects.sort(key=lambda x: (x["stars"], x["updated"]), reverse=True)
    projects = projects[:max_repos]

    # 清理旧头图，只保留手写签名双主题 SVG
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    for old_svg in ASSETS_DIR.glob("*.svg"):
        if old_svg.name not in ("signature-light.svg", "signature-dark.svg"):
            old_svg.unlink()

    (ASSETS_DIR / "signature-light.svg").write_text(build_signature_svg(False), encoding="utf-8")
    (ASSETS_DIR / "signature-dark.svg").write_text(build_signature_svg(True), encoding="utf-8")

    # 通用分类渲染：1 类时平铺简洁，多类时自动分组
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

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/signature-dark.svg?v=1">
  <source media="(prefers-color-scheme: light)" srcset="assets/signature-light.svg?v=1">
  <img src="assets/signature-light.svg?v=1" alt="sysyqy" width="320">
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
  <source media="(prefers-color-scheme: dark)" srcset="https://skillicons.dev/icons?i={skill_icons}&theme=dark">
  <source media="(prefers-color-scheme: light)" srcset="https://skillicons.dev/icons?i={skill_icons}&theme=light">
  <img src="https://skillicons.dev/icons?i={skill_icons}&theme=light" alt="Skills" height="38">
</picture>

</div>

<br/>

### Projects

<!-- PROJECTS:START -->
{projects_block}
<!-- PROJECTS:END -->
"""

    README_PATH.write_text(readme, encoding="utf-8")
    print(f"Synced universal v9 OK: projects={len(projects)}, categories={len(grouped)}")


if __name__ == "__main__":
    main()
