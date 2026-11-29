"""只读 reviewer 子 agent：固定五条检查清单，只回最后一条消息（问题列表）。

核心价值是"上下文可以扔"：子 agent 自己读 diff（全新上下文），
主上下文只增加最终的问题清单 —— 这一条消息就是 main_context_delta。
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from .tokens import estimate_tokens

CHECKLIST = [
    ("scope", "改到了不该改的文件（.env / *.pem / *.key / 依赖锁文件以外）"),
    ("deps", "新增了依赖（requirements / pyproject 里多了行）"),
    ("bare_except", "出现 except: pass 或裸 except"),
    ("coverage", "改了函数但没看到对应测试改动"),
    ("debug", "diff 里有调试残留（print( / TODO / FIXME）"),
]

_CHECKLIST_PROMPT = "你是只读审查员，只检查下面五条，逐条给结论：\n" + "\n".join(
    f"- {c}" for _, c in CHECKLIST
)


@dataclass
class ReviewResult:
    issues: list[str] = field(default_factory=list)
    subagent_tokens: int = 0
    main_context_delta: int = 0

    def summary(self) -> str:
        if not self.issues:
            return "未发现问题"
        return "reviewer 问题清单：\n" + "\n".join(f"- {i}" for i in self.issues)


def scan_diff(diff_text: str, changed_files: list[str] | None = None) -> list[str]:
    """固定清单的确定性扫描（真实可复现）。"""
    issues: list[str] = []
    added = [ln[1:] for ln in diff_text.splitlines() if ln.startswith("+") and not ln.startswith("+++")]
    added_text = "\n".join(added)

    for f in (changed_files or []):
        name = f.replace("\\", "/").rsplit("/", 1)[-1]
        if name == ".env" or name.endswith((".pem", ".key")):
            issues.append(f"改到了不该改的文件：{f}")
            break

    if re.search(r"^\+?\s*[\w-]+\s*(>=|==|~=|<=|<|>)", added_text, re.MULTILINE):
        issues.append("新增了依赖（在 requirements / pyproject 里看到新增行）")

    if re.search(r"except\s*:\s*pass", added_text) or re.search(r"except\s*:\s*$", added_text, re.MULTILINE):
        issues.append("出现 except: pass / 裸 except")

    if re.search(r"^\+?\s*def ", added_text, re.MULTILINE):
        test_changed = any("test" in (f or "").lower() for f in (changed_files or []))
        if not test_changed:
            issues.append("改了函数但没看到对应测试改动")

    if re.search(r"\bprint\s*\(|\bTODO\b|\bFIXME\b", added_text):
        issues.append("diff 里有调试残留（print( / TODO / FIXME）")

    return issues


class ReviewerAgent:
    """只读 reviewer。review() 只用 diff 字符串，不碰主上下文的任何历史。"""

    def __init__(self) -> None:
        pass

    def review(self, diff_text: str, changed_files: list[str] | None = None) -> ReviewResult:
        issues = scan_diff(diff_text, changed_files)
        summary = ReviewResult(issues=issues).summary()
        subagent_tokens = estimate_tokens(_CHECKLIST_PROMPT) + estimate_tokens(diff_text)
        main_context_delta = estimate_tokens(summary)
        return ReviewResult(
            issues=issues,
            subagent_tokens=subagent_tokens,
            main_context_delta=main_context_delta,
        )
