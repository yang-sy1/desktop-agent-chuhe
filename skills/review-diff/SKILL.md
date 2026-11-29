---
name: review-diff
description: 按固定清单审阅代码改动（git diff），只报问题不改代码。Use this when 用户说"审一遍""review 一下""帮我看看改了什么"。
---

## 什么时候用

刚改完一批代码，想在合并/提交前让 agent 独立检查一遍改动有没有低级问题。

## 步骤

1. 用 bash 跑本技能自带的脚本收集改动：
   `python <本技能目录>/scripts/collect_diff.py <工作区绝对路径>`
   （脚本只读，跑的是 `git diff --name-only` 和 `git diff`。）
2. 拿到改动后，按五条固定清单逐条检查：
   - 有没有改到不该改的文件（.env / *.pem / *.key）
   - 有没有新增依赖（requirements / pyproject 里多了行）
   - 有没有 `except: pass` 或裸 `except`
   - 改了函数有没有同步改测试
   - diff 里有没有调试残留（`print(` / `TODO` / `FIXME`）
3. 每条给结论：命中 / 未命中。命中要带文件名和行号。
4. 只报问题列表，不要改任何代码。

## 报告的格式

每条问题一行，写成「文件名:行号 → 问题」，例如：

```
foo.py:3 → 调试残留 print("debug")
requirements.txt:1 → 新增依赖 requests
```

没有命中任何一条时，明确写「未发现问题」，不要硬凑。

## 不要做什么

- 不要展开讨论实现思路，这不是这个技能的事。
- 不要因为"看起来更好"就顺手重构。
- 不要审查与 diff 无关的历史代码。

## 怎么算做完了

- 给出问题列表（每条一行，带文件定位），或明确说"未发现问题"。
