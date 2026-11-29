"""技能系统：渐进披露（progressive disclosure）。

启动时只扫描 skills/ 目录，把每个技能的 name + description 拼成一张"目录表"
常驻上下文；正文要等模型判断需要时、调 use_skill(name) 才注入。

三种形态：
- 纯提示词（run-tests）
- 提示词 + scripts/ 脚本（review-diff）
- 提示词 + MCP 工具（fetch-issue）
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from .tokens import estimate_tokens

_FRONTMATTER = re.compile(r"^---\s*\n(.*?)\n---\s*\n", re.DOTALL)
_TRIGGER_MARKER = re.compile(r"Use this when\s*(.*)", re.IGNORECASE | re.DOTALL)


@dataclass
class Skill:
    name: str
    description: str
    body: str
    path: Path
    has_scripts: bool = False
    uses_mcp: bool = False

    @property
    def catalog_text(self) -> str:
        return f"- {self.name}: {self.description}"


def _parse_frontmatter(text: str) -> tuple[dict, str]:
    m = _FRONTMATTER.match(text)
    if not m:
        return {}, text
    meta: dict = {}
    for line in m.group(1).splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            meta[k.strip()] = v.strip()
    return meta, text[m.end():]


def _trigger_phrases(description: str) -> list[str]:
    """从 description 里抽出触发语（'Use this when' 之后的片段）。

    优先取引号里的触发语（模板写法：用户说"测一下""跑测试"）；
    没有引号时再按分隔符切。
    """
    m = _TRIGGER_MARKER.search(description)
    if not m:
        return []
    tail = m.group(1).strip().rstrip("。.")
    quoted = [q.strip() for q in re.findall(r'["“]([^"”]+)["”]', tail) if q.strip()]
    if quoted:
        return quoted
    return [p.strip() for p in re.split(r"[、，,。；;\s]+", tail) if p.strip()]


def _match_description(query: str, description: str) -> bool:
    q = query.lower()
    return any(p and p.lower() in q for p in _trigger_phrases(description))


class SkillRegistry:
    def __init__(self, skills_dir: Path):
        self.skills_dir = Path(skills_dir)
        self.skills: dict[str, Skill] = {}
        self.load()

    def load(self) -> None:
        self.skills.clear()
        if not self.skills_dir.exists():
            return
        for d in sorted(self.skills_dir.iterdir()):
            if not d.is_dir():
                continue
            skill_md = d / "SKILL.md"
            if not skill_md.exists():
                continue
            meta, body = _parse_frontmatter(skill_md.read_text(encoding="utf-8"))
            name = meta.get("name") or d.name
            self.skills[name] = Skill(
                name=name,
                description=meta.get("description", ""),
                body=body.strip(),
                path=skill_md,
                has_scripts=(d / "scripts").is_dir(),
                uses_mcp=("MCP" in body),
            )

    # ---- 目录（常驻） vs 正文（按需） ----
    def catalog(self) -> str:
        return "\n".join(
            s.catalog_text for s in sorted(self.skills.values(), key=lambda s: s.name)
        )

    def catalog_tokens(self) -> int:
        return estimate_tokens(self.catalog())

    def full_tokens(self) -> int:
        return sum(estimate_tokens(s.body) for s in self.skills.values())

    def disclosure_ratio(self) -> float:
        cat = self.catalog_tokens()
        return round(self.full_tokens() / cat, 1) if cat else 0.0

    # ---- 运行时：按需加载正文 ----
    def use(self, name: str) -> Optional[Skill]:
        return self.skills.get(name)

    def load_body(self, name: str) -> str:
        s = self.skills.get(name)
        if not s:
            return ""
        head = f"已加载技能 {s.name}（按需注入正文）：\n"
        if s.has_scripts:
            head += f"本技能附带脚本目录：{s.path.parent / 'scripts'}\n"
        return head + "\n" + s.body

    # ---- 用于报告 ----
    def list_skills(self) -> list[dict]:
        return [
            {"name": s.name, "has_scripts": s.has_scripts, "uses_mcp": s.uses_mcp}
            for s in sorted(self.skills.values(), key=lambda s: s.name)
        ]

    # ---- 触发匹配（确定性，供 trials 用；线上也由 description 决定） ----
    def match(self, query: str) -> Optional[str]:
        for s in sorted(self.skills.values(), key=lambda s: s.name):
            if _match_description(query, s.description):
                return s.name
        return None
