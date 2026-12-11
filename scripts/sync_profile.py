#!/usr/bin/env python3
"""通用 GitHub 主页自动同步脚本：按仓库 About 与 Topics 自动分类，并输出手机端全兼容 PNG 图卡。"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = ROOT / "config" / "featured.json"
README_PATH = ROOT / "README.md"


def api_get(url: str) -> dict | list:
    headers = {
        "User-Agent": "sysyqy-profile-sync/6.0",
        "Accept": "application/vnd.github+json",
    }
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8"))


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

    # 使用仓库内自托管高清 PNG（无查询参数、无首帧隐藏动画），确保桌面端与 GitHub iOS/Android 手机端 100% 稳定加载
    readme = f"""<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/signature-dark.png">
  <source media="(prefers-color-scheme: light)" srcset="assets/signature-light.png">
  <img src="assets/signature-universal.png" alt="sysyqy" width="300">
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
  <source media="(prefers-color-scheme: dark)" srcset="assets/skills-dark.png">
  <source media="(prefers-color-scheme: light)" srcset="assets/skills-light.png">
  <img src="assets/skills-dark.png" alt="Skills" height="38">
</picture>

</div>

<br/>

### Projects

<!-- PROJECTS:START -->
{projects_block}
<!-- PROJECTS:END -->
"""

    README_PATH.write_text(readme, encoding="utf-8")
    print(f"Synced mobile-safe PNG v10 OK: projects={len(projects)}, categories={len(grouped)}")


if __name__ == "__main__":
    main()
