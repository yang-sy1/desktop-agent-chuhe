"""技能系统测试：渐进披露 + 触发匹配（不依赖 API Key）。"""
from __future__ import annotations

import sys
import traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from agent.skills import SkillRegistry  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


def _reg():
    return SkillRegistry(ROOT / "skills")


def test_three_skills_three_forms():
    reg = _reg()
    names = {s["name"] for s in reg.list_skills()}
    assert {"run-tests", "review-diff", "fetch-issue"} <= names
    by = {s["name"]: s for s in reg.list_skills()}
    assert by["run-tests"]["has_scripts"] is False
    assert by["review-diff"]["has_scripts"] is True
    assert by["fetch-issue"]["uses_mcp"] is True


def test_progressive_disclosure_ratio():
    reg = _reg()
    assert reg.catalog_tokens() > 0
    assert reg.full_tokens() > reg.catalog_tokens()
    assert reg.disclosure_ratio() >= 5, "目录:正文的渐进披露比率应 >= 5"


def test_catalog_has_no_body():
    reg = _reg()
    cat = reg.catalog()
    # 正文里的流程词不该出现在目录表里
    assert "怎么算做完了" not in cat
    assert "先跑" not in cat


def test_trigger_match_and_no_false_positive():
    reg = _reg()
    assert reg.match("帮我跑一下测试") == "run-tests"
    assert reg.match("把这段 diff 审一遍") == "review-diff"
    assert reg.match("帮我抓一下这个 issue") == "fetch-issue"
    assert reg.match("今天天气怎么样") is None


def test_use_returns_body():
    reg = _reg()
    body = reg.load_body("run-tests")
    assert "怎么算做完了" in body
    assert reg.load_body("不存在的技能") == ""


if __name__ == "__main__":
    fns = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    failed = 0
    for fn in fns:
        try:
            fn()
            print(f"PASS {fn.__name__}")
        except Exception:
            failed += 1
            print(f"FAIL {fn.__name__}")
            traceback.print_exc()
    print(f"\n{len(fns) - failed}/{len(fns)} passed")
    raise SystemExit(1 if failed else 0)
