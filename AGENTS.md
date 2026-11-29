# 项目地图

- `main.py` —— 桌面入口：后台起 FastAPI + pywebview 开原生窗口。
- `agent/loop.py` —— ReAct 循环 + 护栏 + 事件流；改这里要同步改 `render_trace` 与事件类型。
- `agent/tools.py` —— 四个工具（read/write/edit/bash）实现；语义只在这里。
- `agent/skills.py` —— 技能系统（目录常驻、正文按需）；`agent/hooks.py` —— 三条硬 hook；`agent/reviewer.py` —— 只读 reviewer。
- `server/app.py` —— FastAPI：REST + SSE + WebSocket；UI 只依赖它。
- `ui/` —— 单页界面，无构建步骤；`skills/` —— 技能目录（可带走）。
- `app/` —— 验收命令：`selftest`（回归自检）+ `inspect`（生成三份 JSON）。

# 构建与测试

```
python -m pytest -q            # 不要用 -v，输出太长
python -m app.selftest         # 冒烟：四工具 + 循环 + 技能/hook，10 秒内跑完
python -m app.inspect skills --out skill_report.json
python -m app.inspect custom --out custom_report.json
```

# 代码风格

- 只用标准库 + fastapi + uvicorn + openai + pywebview + python-dotenv，不引新依赖。
- 错误一律抛 `ToolError` 或返回 `ToolResult(ok=False)`，不要 `except: pass`。
- 工具返回要"能让人看懂"：给文件:行号、给下一步做什么，别给 E5001 这种码。

# 坑

- 这是 Python 3.11+，`X | None`、`list[str]` 可以直接写。
- `workspace/` 是沙箱根，所有路径必须过 `Workspace.resolve()`（`resolve()` + `relative_to` 校验）。
- `edit` 的 `old` 必须精确且唯一，出现多次就报错要求补充上下文。
- 技能正文是按需加载的，目录只放 name + description；别把正文塞进 system prompt。
- hook 必须是 `before_tool()` 里的 `if`，写在提示词里不算。

# 开关

```
ENABLE_SKILLS=0   # 关技能系统（退回 v1.0）
ENABLE_HOOKS=0    # 关三条 hook
ENABLE_AGENTS_MD=0  # 关 AGENTS.md 注入
```
