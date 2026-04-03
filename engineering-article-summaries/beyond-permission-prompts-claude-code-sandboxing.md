# Beyond Permission Prompts: Making Claude Code More Secure and Autonomous

> 原文链接：[https://www.anthropic.com/engineering/claude-code-sandboxing](https://www.anthropic.com/engineering/claude-code-sandboxing)
> 作者：David Dworken, Oliver Weller-Davies 等

## 文章内容详细总结

本文介绍了 Claude Code 的沙箱化安全机制，通过文件系统隔离和网络隔离两个维度，让 Claude 在预定义边界内自由工作，大幅减少权限提示的同时提升安全性。内部使用中，沙箱化将权限提示减少了 84%。

### 核心问题

Claude Code 默认是只读模式，大多数操作需要用户批准。频繁点击"approve"导致：
- 开发效率下降
- "批准疲劳"——用户不再仔细审查批准内容，反而降低安全性

### 沙箱化方案：两个安全边界

**有效的沙箱必须同时具备文件系统隔离和网络隔离**——缺少网络隔离则被攻破的 agent 可以外泄 SSH 密钥等敏感文件；缺少文件系统隔离则 agent 可以轻易逃逸沙箱获得网络访问。

1. **文件系统隔离**：
   - 允许读写当前工作目录，阻止修改目录外的任何文件。
   - 基于 OS 级原语：Linux 使用 bubblewrap，macOS 使用 seatbelt。
   - 覆盖 Claude Code 直接操作以及它启动的所有脚本、程序和子进程。

2. **网络隔离**：
   - 通过 Unix domain socket 连接到沙箱外的代理服务器，代理强制域名白名单。
   - 新请求的域名需要用户确认。
   - 支持自定义代理以强制执行任意出站流量规则。

### 两个具体功能

1. **Sandboxed bash tool**：
   - 新的沙箱运行时（开源），让用户定义 agent 可访问的目录和网络主机，无需管理容器。
   - 在沙箱内 Claude 可自主运行命令，无权限提示。
   - 尝试越界时立即通知用户。
   - 即使 prompt injection 成功，也被完全隔离——无法窃取 SSH 密钥或向攻击者服务器发送数据。

2. **Claude Code on the web**：
   - 云端隔离沙箱运行 Claude Code session。
   - 敏感凭证（git 凭证、签名密钥）永远不在沙箱内部。
   - 自定义代理服务处理所有 git 交互——沙箱内的 git 客户端使用 scoped credential 认证，代理验证凭证和操作内容（如只能 push 到指定分支），然后附加正确的认证 token 发送到 GitHub。

### 关键洞察

- 沙箱化通过预定义边界取代逐操作审批，同时提升安全性和自主性。
- OS 级原语（bubblewrap/seatbelt）比应用层限制更可靠，覆盖所有子进程。
- 凭证隔离 + 代理转发是云端 agent 的安全最佳实践。

## 对实际开发的借鉴

1. **OS 级沙箱比应用层限制更安全**：如果你让 AI 在服务器上执行命令，不要只依赖"不要访问 /etc"之类的 prompt 指令。使用 Linux namespace（bubblewrap）、Docker `--read-only` 挂载、或 macOS sandbox-exec 做硬隔离。

2. **"权限提示疲劳"是真实的用户体验问题**：如果你的 AI 工具每次操作都弹确认框，用户很快就会不看内容直接点确认——反而比没有确认框更危险。考虑用分级权限：低风险操作自动通过，高风险操作才提示。

3. **网络隔离 + 域名白名单是实用的平衡**：完全断网太限制，完全联网太危险。只允许 AI agent 访问特定域名（如你的内部 API、npm/pip 源），阻断其他所有外部访问。

4. **凭证永远不应该在 AI 的上下文中**：不要在 prompt 或环境变量中传递 API 密钥。用代理/网关转发认证——AI 只发请求，认证由中间层处理。即使 AI 被注入恶意指令，也无法泄露凭证。

5. **沙箱设计要考虑开发者体验**：最好的沙箱是用户感觉不到它存在的沙箱。84% 的权限提示减少说明好的沙箱设计不会降低生产力——反而因为消除了中断而提升了效率。

---
