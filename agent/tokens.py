"""粗略的 token 估算，用于渐进披露/上下文账目这类"比率型"指标。

不是精确计费 —— 只求可复现、可对上账。口径：
- 中文按 1 字 ≈ 1 token；
- 其余（英文/代码/符号）按 4 字符 ≈ 1 token。
"""
from __future__ import annotations


def estimate_tokens(text: str) -> int:
    if not text:
        return 0
    cjk = sum(1 for c in text if "一" <= c <= "鿿")
    other = len(text) - cjk
    return cjk + max(1, other // 4)
