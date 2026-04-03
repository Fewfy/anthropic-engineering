# Introducing Advanced Tool Use on the Claude Developer Platform

> 原文链接：[https://www.anthropic.com/engineering/advanced-tool-use](https://www.anthropic.com/engineering/advanced-tool-use)
> 作者：Bin Wu 等

## 文章内容详细总结

本文介绍了 Claude 开发者平台新推出的三个 beta 特性，解决 agent 在使用大量工具时遇到的 token 膨胀、调用错误和延迟问题。

### 1. Tool Search Tool（工具搜索工具）

**问题**：5 个 MCP server（GitHub/Slack/Sentry/Grafana/Splunk）= 58 个工具 ≈ 55K token 在对话开始前就消耗掉。Anthropic 内部见过 134K token 的工具定义。最常见的失败是工具选错和参数填错（尤其相似名称如 `notification-send-user` vs. `notification-send-channel`）。

**方案**：
- 标记工具为 `defer_loading: true`，不加载到初始上下文。
- Claude 只看到 Tool Search Tool（约 500 token）+ 少量常驻工具。
- 需要时通过搜索按需发现并加载 3-5 个相关工具（约 3K token）。
- **效果**：token 消耗从 77K 降至 8.7K（减少 85%）；Opus 4 准确率从 49% 提升至 74%，Opus 4.5 从 79.5% 提升至 88.1%。
- 不破坏 prompt caching，因为 deferred 工具从初始 prompt 中完全排除。
- 提供 regex/BM25 内置搜索，也支持自定义嵌入搜索。

### 2. Programmatic Tool Calling（编程式工具调用）

**问题**：传统工具调用中，每次调用都需要一次完整模型推理，中间结果全部进入上下文。例如查 20 人费用报销需 20+ 次工具调用 + 2000+ 条记录进上下文。

**方案**：
- Claude 编写 Python 编排脚本，在 Code Execution 沙箱中运行。
- 脚本调用工具时暂停，API 返回结果由脚本（而非模型）处理。
- 仅最终 `print()` 输出进入 Claude 上下文。
- 支持 `asyncio.gather` 并行调用多个工具。
- **效果**：token 使用平均减少 37%（43,588 → 27,297）；消除 19+ 次推理 pass；内部知识检索准确率从 25.6% → 28.5%，GIA benchmark 从 46.5% → 51.2%。
- 具体实现：工具定义中添加 `allowed_callers: ["code_execution_20250825"]`，API 会自动将工具转为可在代码中调用的 Python 函数。

### 3. Tool Use Examples（工具使用示例）

**问题**：JSON Schema 只定义结构（类型、必填字段、枚举值），无法表达使用模式——何时填可选参数、参数间的关联、API 约定（如日期格式、ID 格式）。

**方案**：
- 在工具定义中直接提供 `input_examples`（1-5 个示例）。
- 示例应展示从最简到最全的不同使用场景，用真实数据（真实城市名、合理价格，而非 "string" 或 "value"）。
- **效果**：复杂参数处理准确率从 72% 提升至 90%。

### 最佳实践

- **分层使用**：先解决最大瓶颈（上下文膨胀 → Tool Search；中间结果膨胀 → PTC；参数错误 → Examples），再按需叠加。
- **Tool Search 优化**：工具命名和描述要清晰，保留 3-5 个高频工具常驻，其余 defer。
- **PTC 优化**：清晰文档化工具返回格式（字段名、类型、枚举值）帮助 Claude 写正确的解析代码。
- **Examples 优化**：聚焦于 schema 无法表达的歧义场景，不需要为简单工具添加示例。

## 对实际开发的借鉴

1. **工具多了就该用"工具搜索"模式**：如果你的 MCP server 或 API 集成超过 10 个工具，不要全部塞进 system prompt。实现一个工具索引（名称+描述），让 AI 先搜索再加载——直接节省 80%+ 的 token 成本。

2. **让 AI 写代码调用 API 比让 AI 直接调 API 更灵活**：Programmatic Tool Calling (PTC) 的思路是让 AI 生成调用代码而非直接发起调用。在实际场景中，当需要循环处理、条件判断或多步 API 组合时，让 AI 写一段 Python 脚本比让它反复调用工具更高效。

3. **Token 成本是可以工程化降低的**：85% 的工具描述 token 节省和 37% 的工具调用 token 节省不是靠换模型实现的，而是靠工程优化。在你的 AI 应用中审视每次 API 调用的 token 构成，找到最大的浪费点。

4. **Few-shot 示例是被低估的优化手段**：在工具 schema 无法表达的歧义场景（如日期格式、特殊查询语法），添加 1-2 个精选示例比添加更多描述文字更有效。

5. **渐进式披露（progressive disclosure）适用于所有 AI 接口设计**：先给 AI 最基本的工具和信息，它需要更多时再动态加载。这不仅节省 token，还减少了 AI 被不相关信息分散注意力的风险。

---
