"""AGENTS.md 自动注入：全局 → 项目 两层按顺序拼进 system prompt。

- 全局：用户主目录 ~/.desktop-agent/AGENTS.md（跨项目，人人可带）。
- 项目：仓库根目录 AGENTS.md（本项目地图）。
"""
from __future__ import annotations

from pathlib import Path


def global_agents_md() -> Path:
    return Path.home() / ".desktop-agent" / "AGENTS.md"


def project_agents_md(root: Path) -> Path:
    return root / "AGENTS.md"


def load_agents_md(root: Path) -> dict:
    layers: list[str] = []
    chunks: list[str] = []
    total_bytes = 0
    for label, p in [("global", global_agents_md()), ("project", project_agents_md(root))]:
        if p.exists():
            text = p.read_text(encoding="utf-8")
            layers.append(label)
            chunks.append(text)
            total_bytes += len(text.encode("utf-8"))
    return {
        "found": bool(chunks),
        "bytes": total_bytes,
        "layers": layers,
        "text": "\n\n".join(chunks),
    }
