# Claude Code 概览

Claude Code 是一款 AI 驱动的编码助手，帮助你构建功能、修复 Bug 和自动化开发任务。它理解你的整个代码库，可以跨多个文件和工具来完成工作。

## 快速开始

选择你的环境开始使用。大多数界面需要 [Claude 订阅](https://claude.com/pricing) 或 [Anthropic Console](https://console.anthropic.com/) 账户。终端 CLI 和 VS Code 也支持[第三方提供商](https://docs.claude.com/en/third-party-integrations)。

### 终端

功能齐全的 CLI，直接在终端中使用 Claude Code。编辑文件、运行命令并从命令行管理整个项目。

安装方法：

**macOS、Linux、WSL：**
```bash
curl -fsSL https://claude.ai/install.sh | bash
```

**Windows PowerShell：**
```powershell
irm https://claude.ai/install.ps1 | iex
```

然后在任何项目中启动 Claude Code：
```bash
cd your-project
claude
```

首次使用时会提示你登录。就这么简单！

### VS Code

VS Code 扩展提供内联差异比较、@提及、计划审查和对话历史，直接在编辑器中使用。

在扩展视图中搜索 "Claude Code"（Mac 上按 `Cmd+Shift+X`，Windows/Linux 上按 `Ctrl+Shift+X`）。

### 桌面应用

独立应用，用于在 IDE 或终端之外运行 Claude Code。可视化查看差异、并行运行多个会话、安排定期任务和启动云会话。

### 网页版

在浏览器中运行 Claude Code，无需本地设置。启动长时间运行的任务，完成后再查看，处理你本地没有的仓库，或并行运行多个任务。

访问 [claude.ai/code](https://claude.ai/code) 开始编码。

## 你可以做什么

以下是使用 Claude Code 的一些方式：

### 自动化你一直拖延的工作

Claude Code 处理那些占用你一天时间的乏味任务：为未测试的代码编写测试、修复整个项目的 lint 错误、解决合并冲突、更新依赖和编写发布说明。

```bash
claude "write tests for the auth module, run them, and fix any failures"
```

### 构建功能和修复 Bug

用自然语言描述你想要的。Claude Code 规划方法、跨多个文件编写代码并验证其工作。

对于 Bug，粘贴错误消息或描述症状。Claude Code 在你的代码库中追踪问题，识别根本原因并实施修复。

### 创建提交和拉取请求

Claude Code 直接与 git 配合工作。它暂存更改、编写提交消息、创建分支并打开拉取请求。

```bash
claude "commit my changes with a descriptive message"
```

在 CI 中，你可以使用 GitHub Actions 或 GitLab CI/CD 自动化代码审查和问题分类。

### 使用 MCP 连接你的工具

[模型上下文协议（MCP）](https://docs.claude.com/en/mcp)是一个用于将 AI 工具连接到外部数据源的开放标准。通过 MCP，Claude Code 可以读取 Google Drive 中的设计文档、更新 Jira 中的工单、从 Slack 拉取数据，或使用你自己的自定义工具。

### 使用指令、技能和钩子进行自定义

[`CLAUDE.md`](https://docs.claude.com/en/memory) 是你添加到项目根目录的 markdown 文件，Claude Code 在每个会话开始时读取它。使用它来设置编码标准、架构决策、首选库和审查清单。

创建[自定义命令](https://docs.claude.com/en/skills)来打包你的团队可以共享的可重复工作流程，如 `/review-pr` 或 `/deploy-staging`。

[钩子](https://docs.claude.com/en/hooks)让你在 Claude Code 操作之前或之后运行 shell 命令，如每次文件编辑后自动格式化或提交前运行 lint。

### 运行代理团队和构建自定义代理

生成[多个 Claude Code 代理](https://docs.claude.com/en/sub-agents)，同时处理任务的不同部分。领导代理协调工作、分配子任务并合并结果。

对于完全自定义的工作流程，[Agent SDK](https://platform.claude.com/docs/en/agent-sdk/overview) 让你构建由 Claude Code 的工具和能力驱动的自己的代理，完全控制编排、工具访问和权限。

### 使用 CLI 进行管道、脚本和自动化

Claude Code 是可组合的，遵循 Unix 哲学。将日志管道传入它，在 CI 中运行它，或与其他工具链接：

```bash
# 分析最近的日志输出
tail -200 app.log | claude -p "Slack me if you see any anomalies"

# 在 CI 中自动化翻译
claude -p "translate new strings into French and raise a PR for review"

# 跨文件批量操作
git diff main --name-only | claude -p "review these changed files for security issues"
```

### 安排定期任务

按计划运行 Claude 来自动化重复的工作：早上的 PR 审查、隔夜的 CI 失败分析、每周的依赖审计或 PR 合并后的文档同步。

- **云端定时任务**在 Anthropic 托管的基础设施上运行，即使你的电脑关机也能继续运行。
- **桌面定时任务**在你的机器上运行，直接访问你的本地文件和工具。
- **`/loop`** 在 CLI 会话中重复提示，用于快速轮询。

### 在任何地方工作

会话不绑定到单个界面。随着上下文的变化在环境之间移动工作：

- 离开办公桌后通过手机或任何浏览器使用 [Remote Control](https://docs.claude.com/en/remote-control) 继续工作
- 从手机向 Dispatch 发送任务消息，然后打开它创建的桌面会话
- 在网页或 iOS 应用上启动长时间运行的任务，然后使用 `/teleport` 将其拉入终端
- 使用 `/desktop` 将终端会话移交给桌面应用进行可视化差异审查
- 从团队聊天路由任务：在 Slack 中 @Claude 提交 Bug 报告并获得拉取请求

## 在任何地方使用 Claude Code

每个界面都连接到相同的底层 Claude Code 引擎，因此你的 CLAUDE.md 文件、设置和 MCP 服务器在所有界面上都能工作。

| 我想要... | 最佳选项 |
| --- | --- |
| 从手机或其他设备继续本地会话 | Remote Control |
| 从 Telegram、Discord、iMessage 或自定义 webhook 推送事件到会话 | Channels |
| 在本地启动任务，在移动端继续 | Web 或 Claude iOS 应用 |
| 按定期计划运行 Claude | 云端定时任务或桌面定时任务 |
| 自动化 PR 审查和问题分类 | GitHub Actions 或 GitLab CI/CD |
| 每个 PR 自动代码审查 | GitHub Code Review |
| 从 Slack 路由 Bug 报告到拉取请求 | Slack |
| 调试实时 Web 应用 | Chrome |
| 为你自己的工作流构建自定义代理 | Agent SDK |

## 下一步

安装 Claude Code 后，这些指南帮助你深入了解：

- [快速入门](https://docs.claude.com/en/quickstart)：完成你的第一个真实任务，从探索代码库到提交修复
- [存储指令和记忆](https://docs.claude.com/en/memory)：使用 CLAUDE.md 文件和自动记忆给 Claude 持久化指令
- [常见工作流程](https://docs.claude.com/en/common-workflows)和[最佳实践](https://docs.claude.com/en/best-practices)：充分利用 Claude Code 的模式
- [设置](https://docs.claude.com/en/settings)：为你的工作流自定义 Claude Code
- [故障排除](https://docs.claude.com/en/troubleshooting)：常见问题的解决方案
