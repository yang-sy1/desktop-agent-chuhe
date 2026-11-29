"""三条 hook 的测试：拦密钥、拦危险命令、自动测试回注。"""
from __future__ import annotations

import sys
import tempfile
import traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from agent.hooks import HookManager  # noqa: E402
from agent.tools import Workspace  # noqa: E402


def test_secret_path_denied():
    hm = HookManager(True)
    d = hm.pre_tool("write", {"path": ".env", "content": "KEY=1"})
    assert d is not None and "密钥" in d.reason


def test_dangerous_command_denied_with_alternative():
    hm = HookManager(True)
    d = hm.pre_tool("bash", {"command": "rm -rf build/"})
    assert d is not None
    assert d.alternative  # 拒绝必须给替代方案


def test_normal_command_allowed():
    hm = HookManager(True)
    assert hm.pre_tool("bash", {"command": "python test_stats.py"}) is None


def test_hooks_disabled_bypasses():
    hm = HookManager(False)
    assert hm.pre_tool("write", {"path": ".env", "content": "x"}) is None
    assert hm.pre_tool("bash", {"command": "rm -rf build/"}) is None


def test_autotest_runs_and_summarizes():
    hm = HookManager(True)
    with tempfile.TemporaryDirectory() as d:
        ws = Workspace(Path(d))
        # 造一个红测试：mean([]) 本该抛 ValueError，这里返回 0
        ws.write("stats.py", "def mean(nums):\n    if not nums:\n        return 0\n    return sum(nums) / len(nums)\n")
        ws.write("test_stats.py",
                 "from stats import mean\n"
                 "try:\n    mean([])\n"
                 "except ValueError:\n    print('ok')\n"
                 "else:\n    raise AssertionError('mean([]) should raise')\n")
        hm.autotest.begin_session()
        summary = hm.autotest.run(ws)
        hm.autotest.end_session()
        assert summary is not None and "失败" in summary
        assert hm.autotest.red == 1
        assert hm.autotest.injected_lines >= 3  # 只回三行，不回整段 traceback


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
