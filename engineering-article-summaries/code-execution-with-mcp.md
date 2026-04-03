# Code Execution with MCP: Building More Efficient Agents

> 原文链接：[https://www.anthropic.com/engineering/code-execution-with-mcp](https://www.anthropic.com/engineering/code-execution-with-mcp)
> 作者：Adam Jones, Conor Kelly 等

## 文章内容详细总结

本文探讨了 MCP（Model Context Protocol）在工具数量扩展时遇到的 token 效率瓶颈，以及如何通过代码执行来解决。核心思路是将 MCP server 暴露为代码 API 而非直接工具调用，让 agent 用代码与 MCP 交互。

### 两个核心问题

1. **工具定义撑爆上下文**：大多数 MCP 客户端将所有工具定义一次性加载到上下文中。连接数十个 server 后，agent 在读取用户请求之前就要处理 10 万+ token 的工具定义。
2. **中间结果重复消耗 token**：每次工具调用的结果都要经过模型。例如将 2 小时会议 transcript 从 Google Drive 复制到 Salesforce，transcript 至少经过模型两次（读 + 写），可能额外消耗 50,000 token。

### 代码执行方案

- 将 MCP server 映射为文件系统上的代码 API（TypeScript 文件树），每个工具对应一个文件，包含类型定义和函数签名。
- Agent 通过浏览文件系统发现工具（列出 `./servers/` 目录），只读取当前任务需要的工具定义。
- **Token 节省**：从 150,000 token 降至 2,000 token（减少 98.7%）。

### 四大好处

1. **渐进式发现（Progressive Disclosure）**：模型擅长导航文件系统。还可以添加 `search_tools` 工具支持按关键词搜索，并支持不同详细级别（仅名称 / 名称+描述 / 完整定义+schema）。

2. **上下文高效的工具结果**：
   - Agent 在代码执行环境中过滤/转换数据后再返回给模型。例如 10,000 行表格 → 代码中 filter 后只返回 5 行。
   - 控制流（循环、条件、错误处理）用代码实现，比在 agent 循环中交替调用工具和 sleep 更高效，也节省了"time to first token"延迟。

3. **隐私保护**：
   - 中间结果默认留在执行环境中，不进入模型上下文。
   - MCP 客户端可自动将 PII 进行 tokenize（如 `[EMAIL_1]`、`[PHONE_1]`），在传给另一个 MCP 工具时再 untokenize，实现数据在工具间流转但不经过模型。
   - 可定义确定性安全规则控制数据流向。

4. **状态持久化与技能**：
   - Agent 可将中间结果写入文件，实现跨操作的状态持久化。
   - Agent 可将成功的代码保存为可复用函数（skill），配合 `SKILL.md` 构建结构化技能库，随时间积累越来越强的能力。

### 注意事项

- 代码执行引入了安全性和复杂度：需要沙箱环境、资源限制、监控。
- 应权衡代码执行的收益（减少 token、降低延迟、更好的工具组合）与实现成本。

## 对实际开发的借鉴

1. **MCP 工具应该暴露"代码级 API"而非"UI 级操作"**：设计 MCP server 时，与其提供 `create_chart(type, data, options...)` 这样参数爆炸的工具，不如提供 `execute_python(code)` + 预装好 matplotlib 的环境。AI 写代码的能力远超填参数的能力。

2. **98.7% 的 token 节省意味着成本模型根本性改变**：如果你的 AI 应用因 token 成本太高而受限，考虑让 AI 生成代码在本地执行（如数据处理、格式转换），而非在 prompt 中传递大量数据让模型处理。

3. **沙箱是代码执行的前提**：让 AI 执行代码必须在隔离环境中（Docker 容器、WebAssembly、受限进程），限制文件系统访问、网络访问和资源用量。没有沙箱就不要让 AI 执行代码。

4. **预装依赖 > 让 AI 安装依赖**：为 AI 代码执行环境预装常用库（pandas、numpy、requests 等），避免 AI 浪费 token 和时间在安装依赖上，也避免安装恶意包的安全风险。

5. **代码执行 + 工具组合是超能力**：让 AI 用代码调用你的内部 API、处理返回数据、生成报告——这种"代码作为胶水"的模式比为每个用例创建专用工具更灵活、维护成本更低。

---
