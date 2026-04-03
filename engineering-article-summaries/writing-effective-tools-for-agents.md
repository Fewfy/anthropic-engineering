# Writing Effective Tools for Agents — with Agents

> 原文链接：[https://www.anthropic.com/engineering/writing-tools-for-agents](https://www.anthropic.com/engineering/writing-tools-for-agents)
> 作者：Ken Aizawa 等

## 文章内容详细总结

本文系统介绍了如何为 AI agent 设计高质量工具（特别是 MCP server），并展示了用 Claude Code 自动优化工具的完整工作流。核心洞察：工具是确定性系统与非确定性 agent 之间的合同，需要从根本上重新思考软件设计方式。

### 工具设计的三步流程

1. **快速原型**：用 Claude Code 一次性生成工具原型，封装为 MCP server 或 Desktop Extension，在 Claude Code/Claude Desktop 中测试。可给 Claude 提供 API 文档或 `llms.txt` 帮助生成。

2. **评测驱动的迭代**：
   - **生成评测任务**：用 Claude Code 探索工具并创建数十个 prompt-response 对，任务应反映真实场景且可能需要多次工具调用。
   - **好 vs. 坏任务示例**：好任务如"安排下周与 Jane 的会议讨论 Acme 项目，附上上次规划会议笔记，预订会议室"；坏任务如"与 jane@acme.corp 安排下周会议"。
   - **运行评测**：用简单的 while 循环 agent（交替 LLM API 和工具调用），每个任务配一个评测 agent。建议开启 interleaved thinking 以获得 agent 推理过程。
   - **收集指标**：除准确率外，还跟踪运行时间、工具调用次数、token 消耗、工具错误。

3. **让 agent 自我优化**：将评测 transcript 拼接后喂给 Claude Code，让它分析失败模式并改进工具。使用 held-out 测试集防止过拟合。实际效果超过了人工手写的"专家"工具实现。

### 六大工具设计原则

1. **选对工具**：不要简单包装已有 API——agent 的"affordance"与传统软件不同。agent 的上下文有限，应避免返回大量不相关数据（如 `list_contacts` 返回所有联系人），而是提供针对性工具（如 `search_contacts`）。工具可以合并多步操作（如 `schedule_event` 同时查可用性和创建事件）。太多工具或重叠工具会分散 agent 注意力。

2. **命名空间**：用前缀分组相关工具（如 `asana_search`、`jira_search`），帮助 agent 在数百工具中选对。前缀 vs. 后缀命名对评测有非平凡影响，需根据实测选择。

3. **返回有意义的上下文**：
   - 优先返回语义可读字段（`name`、`file_type`）而非底层 ID（`uuid`、`mime_type`）。
   - 将 UUID 解析为自然语言或简单 0-索引 ID 可显著减少 hallucination。
   - 提供 `response_format` 枚举（`"concise"` / `"detailed"`），让 agent 控制返回详细度。例如 detailed 格式 206 token，concise 格式 72 token（约 1/3）。

4. **优化 token 效率**：实现分页、范围选择、过滤、截断，默认参数值要合理。Claude Code 默认限制工具响应为 25,000 token。截断时附上引导性指令（如"请使用更精确的过滤条件"），错误响应应包含具体可操作的改进建议而非 opaque 错误码。

5. **Prompt-engineer 工具描述**：像给新入职同事解释工具一样写描述——把隐含的上下文（专用查询格式、术语定义、资源间关系）显式化。输入参数命名无歧义（`user_id` 而非 `user`）。Claude Sonnet 3.5 在 SWE-bench Verified 上的 SOTA 表现部分归功于精确的工具描述调优。

6. **响应格式也有影响**：XML、JSON、Markdown 对评测表现有不同影响，因 LLM 对训练分布中常见格式更熟悉。无万能格式，需实测选择。

### 关键洞察

- Claude web search 工具曾因 agent 不必要地在 `query` 参数中附加 `2025` 导致搜索结果偏差，通过改进工具描述解决。
- 让 agent 自动优化工具后，工具测试 agent 使任务完成时间减少 40%。
- 对 agent 最"ergonomic"的工具，对人类也出奇地直觉。

## 对实际开发的借鉴

1. **工具设计应从"评测"开始而非"实现"开始**：先写 20-30 个你希望 AI 能完成的任务（包含输入和期望输出），然后围绕这些任务设计工具。这比凭直觉设计工具后再发现不好用要高效得多。

2. **`response_format` 枚举是立即可用的优化**：在你的 API 工具中添加 `response_format: "concise" | "detailed"` 参数，让 AI 根据需要选择返回详细度。concise 模式可节省 2/3 的 token，对列表/搜索类操作效果显著。

3. **命名空间前缀解决多工具混淆**：如果你的 AI agent 可以访问多个服务（Jira、GitHub、Slack），用前缀分组（`jira_search`、`github_search`、`slack_search`），避免 AI 调错工具。

4. **让 AI 优化 AI 工具是可行的闭环**：将评测失败的 transcript 喂给另一个 AI 分析失败模式并改进工具描述/参数，效果超过人工手写的优化。这种"AI-in-the-loop"工具开发流程值得在团队中推广。

5. **错误消息是工具体验的关键**：工具返回错误时，不要只给一个 error code——给出具体的修正建议（如"搜索结果为空，请尝试更简短的查询词"）。AI 和人类一样，好的错误消息能让它更快修正行为。

6. **不要直接包装已有 API**：AI 的需求和人类 UI 的需求不同。人类可以用分页浏览 100 个联系人，AI 不行。为 AI 设计专门的工具（如 `search_contacts` 而非 `list_contacts`），而非简单暴露已有 REST API。

---
