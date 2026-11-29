# Desktop Agent —— 你自己的 Cursor

一个能**双击打开**的桌面智能体：接大模型、四个工具（read / write / edit / bash）、可接 MCP。
对应课程《Python 编程与案例实务 · 智能体专题》大作业。

> v1.2 增量版：在 v1.0 四个工具之上，新增**技能系统（渐进披露）**、**定制层（AGENTS.md + 3 个 hook + reviewer 子 agent）**、**常驻（checkpoint 断点续跑）**。三份数字报告由 `python -m app.inspect ...` 打印，见 `skill_report.json` / `custom_report.json` / `daemon_report.json`。

## 三步启动

```bash
# 1. 装依赖
pip install -r requirements.txt

# 2. 配 Key（复制 .env.example 为 .env，填入 LLM_API_KEY）
#    也可以先跳过，启动后在界面右上角「设置」里填

# 3. 启动（出原生窗口，不是浏览器）
python main.py
```

> 只用后端（不要窗口）：`uvicorn server.app:app --port 8123`
> 然后 `curl -N "http://127.0.0.1:8123/api/stream?task=..."` 就能看到事件流。

### 还没 Key？先验证核心逻辑

```bash
python tests/test_tools.py   # 四个工具的语义测试（10 项）
python tests/test_loop.py    # 循环与护栏测试（4 项）
python -m app.selftest       # 全量自检（含 v1.2 增量：技能/钩子/审查/常驻）
python scripts/gen_trace.py  # 生成 docs/trace.md（脚本化模型，真实跑工具）
```

### 生成三份增量报告（作业提交用，数字由程序打印）

```bash
python -m app.inspect skills  --out skill_report.json   # 增量A：技能系统（渐进披露）
python -m app.inspect custom  --out custom_report.json  # 增量B：定制层（AGENTS.md+钩子+reviewer）
python -m app.inspect daemon  --out daemon_report.json  # 增量C：常驻（checkpoint 续跑）
```

## 三个界面

![截图1：主界面](docs/shot1.png)
![截图2：工具调用与 diff](docs/shot2.png)
![截图3：失败与恢复](docs/shot3.png)

![alt text](bb9727120b6e9961c00253a1ab15e9de.jpg)
![alt text](06bf957c98848829ffb261dccc908784.jpg)
![alt text](7ec88d976ffb56fee72ed666c2bd5657.jpg)

## 目录结构

```
desktop-agent/
├── main.py              # 桌面入口：后台起 FastAPI + pywebview 开窗口
├── agent/               # 循环 + 四个工具 + 模型 + MCP（能脱离界面单独跑）
│   ├── loop.py          #   ReAct 循环 + 护栏 + 事件流（含 use_skill / hook / resume）
│   ├── tools.py         #   read / write / edit / bash
│   ├── llm.py           #   OpenAI 兼容客户端 + 脚本化假模型
│   ├── mcp.py           #   stdio MCP 客户端（纯标准库）
│   ├── skills.py        #   技能注册表：目录常驻、正文按需读（渐进披露）
│   ├── hooks.py         #   硬约束：PreToolUse 拦截 + PostToolUse 自动测试
│   ├── agents_md.py     #   读全局 + 项目两层 AGENTS.md
│   ├── reviewer.py      #   reviewer 子 agent（只回最后一条消息）
│   └── daemon.py        #   checkpoint 断点续跑
├── server/app.py        # FastAPI：REST + SSE + WebSocket
├── ui/                  # index.html / app.js / style.css（三栏界面）
├── skills/              # 三个示例技能（run-tests / review-diff / fetch-issue）
├── AGENTS.md            # 项目定制层（构建/测试/风格/坑/开关）
├── mcp.json             # MCP server 配置（weather + issues）
├── mcp_servers/         # 示例 MCP server（weather / issues）
├── app/                 # inspect.py（报告生成）+ selftest.py（自检）
├── workspace/           # 默认工作目录（含一个带 bug 的 stats.py）
├── tests/               # 工具 / 循环 / 技能 / 钩子测试
└── docs/                # trace.md / build.md / 截图
```

## 现场演示备忘

- 需求示例：「mean 对空列表处理有问题，改掉，让测试通过」
- 演示「失败与恢复」：让它撞上 `edit` 不唯一（改一段出现两次的代码），看它报错后补充上下文。
- MCP：问「杭州今天天气怎么样」会走 `get_weather`（MCP 工具在日志里标紫色 MCP 标签）。
- 技能：「跑一下测试」命中 `run-tests` 技能（日志里标橙色「技能」标签）。
- 钩子：让它 `rm -rf workspace`，会被 PreToolUse 拦截并给出替代方案。
- 常驻：跑到一半强杀进程，重启后从断点接着跑。

## 三个开关（环境变量，默认全开）

```bash
ENABLE_SKILLS=1       # 置 0 关技能系统
ENABLE_HOOKS=1        # 置 0 关硬约束钩子
ENABLE_AGENTS_MD=1    # 置 0 关 AGENTS.md 定制层
SKILLS_DIR=./skills   # 技能目录
CHECKPOINT_PATH=...   # 断点文件位置
```

## 评分自查

- [x] 四个工具语义正确（read 行号/分页、write 原子写、edit 唯一性、bash 超时）
- [x] 工具调用可见、可中断
- [x] MCP 真接上（stdio JSON-RPC）
- [x] trace 真实（`docs/trace.md`，含失败→恢复）
- [x] 增量A 技能系统：渐进披露（目录常驻 / 正文按需）、三种形态、触发语匹配
- [x] 增量B 定制层：AGENTS.md 两层 + 3 个 hook + reviewer 子 agent
- [x] 增量C 常驻：checkpoint 断点续跑 + 幂等
- [x] 数字可复现（`app.inspect` 程序打印，不是手写）
- [ ] public 仓库 + ≥15 commit + ≥7 天跨度
- [ ] Release 里有一个能装的安装包（见 `docs/build.md`）
