# Effective Harnesses for Long-Running Agents

> 原文链接：[https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents)
> 作者：Justin Young 等

## 文章内容详细总结

本文探讨了如何让 Claude Agent SDK 上的 agent 在多个上下文窗口之间有效工作，实现长时间自主编码。核心方案是"初始化 agent + 编码 agent"的两阶段架构，灵感来自人类工程师的日常工作实践。

### 长时间 agent 的两大失败模式

1. **一次性尝试过多（One-shotting）**：agent 试图一次性构建整个应用，导致上下文窗口中途耗尽，下一个 session 面对半成品不知所措。即使有 compaction 也不够，因为压缩后的指令传递不够清晰。
2. **过早宣布完成**：已有部分功能后，新 agent 实例看到已有进展就宣布"任务完成"。

### 两阶段解决方案

1. **初始化 agent**：第一个 session 使用专门 prompt，要求设置初始环境——创建 `init.sh` 启动脚本、`claude-progress.txt` 进度日志、初始 git commit。
2. **编码 agent**：后续每个 session 使用不同 prompt，要求做增量进展并留下结构化更新。

### 环境管理的关键组件

1. **Feature list（功能清单）**：
   - 初始化 agent 将用户的高层 prompt 扩展为 200+ 条详细功能描述（JSON 格式），全部标记为 `"passes": false`。
   - 编码 agent 只能改 `passes` 字段状态，不能删除或修改功能描述（用强措辞指令防止篡改）。
   - 用 JSON 而非 Markdown，因为模型更不容易不当修改 JSON。

2. **增量进展**：
   - 每次只做一个功能。
   - 每次结束时用 git commit（描述性消息）+ 进度文件更新，留下"clean state"——适合合入主分支的代码。
   - 使 agent 可通过 git revert 回退坏代码。

3. **端到端测试**：
   - 没有显式 prompt 时，Claude 倾向于用 unit test 或 curl 验证，但不会做真正的端到端测试。
   - 解决方案：给 agent Puppeteer MCP，要求像人类用户一样操作页面。
   - 效果显著提升——agent 能发现仅从代码看不出的 bug。
   - 局限：Claude 无法看到浏览器原生 alert modal，导致依赖这些 modal 的功能更容易出 bug。

### 每个 session 的启动流程

1. `pwd` 确认工作目录
2. 读 git log 和 progress 文件了解最近进展
3. 读 feature list 选择最高优先级的未完成功能
4. 运行 `init.sh` 启动开发服务器
5. 用 Puppeteer 做基本端到端测试确保应用未损坏
6. 如发现 bug 先修复，再开始新功能

### 关键洞察

- 让 agent 快速理解当前工作状态是核心问题，通过 `claude-progress.txt` + git 历史解决。
- 强制增量工作模式避免了 one-shotting 问题。
- 测试工具的选择直接影响 agent 能发现什么 bug。
- 未来方向：多 agent 架构（测试 agent、QA agent、代码清理 agent）可能进一步提升效果。

## 对实际开发的借鉴

1. **Initializer + Agent 模式适合所有 AI 辅助项目**：在让 AI 写代码前，先用脚本自动设置好项目骨架（目录结构、依赖、配置文件），让 AI 在一个"已经能跑"的环境中工作，而非从空白目录开始。这大幅降低 AI 出错的概率。

2. **强制增量工作防止"一锤子买卖"**：AI 倾向于一次性生成大段代码。通过 feature list + 状态追踪，强制它每次只实现一个功能并验证，极大提高代码质量。在 prompt 中明确"实现第一个功能后运行测试，通过后再继续"。

3. **给 AI 提供验证工具比给它更好的 prompt 更重要**：让 AI 可以运行测试、检查 lint、查看截图——这些反馈回路比精心设计的指令更能提升输出质量。投资于可自动验证的基础设施。

4. **Feature list JSON 模式可以直接用于需求管理**：将产品需求拆解为 `[{name, status, description}]` 结构，AI 可以自动追踪进度、决定下一步做什么。这比自然语言描述的需求更不容易遗漏。

5. **测试工具选择影响 AI 的有效性**：如果你用 AI 辅助开发 Web 应用，Playwright/Cypress 等可以给 AI 真实 DOM 反馈的测试工具，远比单元测试更能帮助 AI 理解"它做的对不对"。

---
