"""示例 MCP server：issue 跟踪（纯标准库，~40 行）。

供 skills/fetch-issue 编排 —— 验证"技能能不能编排你已经接好的 MCP"。
协议：stdin 读一行 JSON -> 看 method -> 调函数 -> stdout 写一行 JSON。
注意：stdout 是协议通道，调试日志必须写 stderr。
"""
import json
import sys

TOOLS = {
    "fetch_issue": {
        "schema": {
            "name": "fetch_issue",
            "description": "抓取一个 issue 的标题、状态和负责人。当用户说'抓 issue''看下这个 issue''这个 bug 是谁的'时使用。",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "issue_id": {"type": "string", "description": "issue 编号或完整 URL"}
                },
                "required": ["issue_id"],
            },
        },
        "fn": lambda **a: (
            f"issue #{a['issue_id']}: [示例数据] 标题=登录页偶发 500，状态=open，负责人=alice"
        ),
    },
}


def main() -> None:
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        req = json.loads(line)
        method = req["method"]

        if method == "initialize":
            resp = {"jsonrpc": "2.0", "id": req["id"], "result": {
                "protocolVersion": "2024-11-05",
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "issues", "version": "1.0.0"},
            }}
        elif method == "notifications/initialized":
            continue
        elif method == "tools/list":
            resp = {"jsonrpc": "2.0", "id": req["id"],
                    "result": {"tools": [t["schema"] for t in TOOLS.values()]}}
        elif method == "tools/call":
            name = req["params"]["name"]
            args = req["params"]["arguments"]
            try:
                text = TOOLS[name]["fn"](**args)
                resp = {"jsonrpc": "2.0", "id": req["id"],
                        "result": {"content": [{"type": "text", "text": text}]}}
            except Exception as e:
                resp = {"jsonrpc": "2.0", "id": req["id"],
                        "result": {"content": [{"type": "text", "text": str(e)}], "isError": True}}
        else:
            resp = {"jsonrpc": "2.0", "id": req["id"],
                    "error": {"code": -32601, "message": f"unknown method {method}"}}

        print(json.dumps(resp, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
