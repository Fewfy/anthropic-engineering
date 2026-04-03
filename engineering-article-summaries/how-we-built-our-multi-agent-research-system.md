# How We Built Our Multi-Agent Research System

> 原文链接：[https://www.anthropic.com/engineering/multi-agent-research-system](https://www.anthropic.com/engineering/multi-agent-research-system)
> 作者：Jeremy Hadfield, Barry Zhang, Kenneth Lien, Florian Scholz, Jeremy Fox, Daniel Ford 等

## 文章内容详细总结

本文详细介绍了 Claude Research 功能背后的多 agent 系统架构、prompt 工程、评测方法和生产可靠性挑战。这是 Anthropic 将多 agent 系统从原型推向生产的完整经验总结。

### 多 agent 系统的核心优势

- **搜索的本质是压缩**：子 agent 在独立上下文窗口中并行探索，各自压缩后将最重要的信息返回给主 agent。
- **性能数据**：多 agent（Opus 4 主 agent + Sonnet 4 子 agent）在内部研究评测上比单 agent Opus 4 好 90.2%。
- **BrowseComp 分析**：三个因素解释了 95% 的性能方差——token 使用量（80%）、工具调用次数、模型选择。升级到 Sonnet 4 比翻倍 token 预算带来的收益更大。
- **代价**：agent 通常用 4 倍于聊天的 token，多 agent 系统用约 15 倍。需要高价值任务来抵消成本。

### Orchestrator-Worker 架构

1. **Lead Agent（主 agent）**：分析查询 → 制定策略 → 生成子 agent → 综合结果 → 判断是否需要更多研究。
2. **Subagents（子 agent）**：独立执行搜索、评估工具结果（用 interleaved thinking）、返回压缩发现。
3. **CitationAgent**：处理文档和研究报告，识别引用位置，确保所有主张有来源归属。
4. **Memory（记忆）**：主 agent 将计划保存到外部记忆，因超过 200K token 时上下文会被截断。

### 8 条 Prompt 工程原则

1. **像你的 agent 一样思考**：在 Console 中用真实 prompt 和工具模拟 agent 运行，逐步观察行为。
2. **教编排者如何委派**：子 agent 需要目标、输出格式、工具/来源指引和明确的任务边界。早期只给"研究半导体短缺"之类的模糊指令，导致子 agent 重复工作或误解任务。
3. **按查询复杂度缩放投入**：简单查询 = 1 个 agent + 3-10 次工具调用；直接比较 = 2-4 个子 agent + 10-15 次调用；复杂研究 = 10+ 个子 agent + 明确分工。
4. **工具设计和选择是关键**：给 agent 显式启发式——先检查所有可用工具、匹配用户意图、搜索 web 做广泛探索、优先使用专门工具而非通用工具。
5. **让 agent 自我改进**：创建工具测试 agent，给它有缺陷的 MCP 工具让它测试几十次后重写工具描述。效果：后续 agent 的任务完成时间减少 40%。
6. **先广后窄**：agent 默认使用过长过具体的查询导致结果太少。教它先用短、广的查询探索全景，再逐步聚焦。
7. **引导思维过程**：用 extended thinking 作为可控的草稿纸——主 agent 规划方法，子 agent 在工具结果后用 interleaved thinking 评估质量和缺口。
8. **并行工具调用**：引入两种并行——主 agent 同时启动 3-5 个子 agent；子 agent 同时使用 3+ 工具。效果：复杂查询研究时间减少最多 90%。

### 评测方法

- **小样本立即开始**：20 个查询即可发现明显改进，效果大时不需要大样本。
- **LLM-as-judge**：用单个 LLM 调用按 rubric 评估——事实准确性、引用准确性、完整性、来源质量、工具效率，输出 0.0-1.0 分数和通过/失败判断。
- **人工评测不可替代**：发现了 agent 系统性偏好 SEO 优化的内容农场而非权威来源（学术 PDF、个人博客），通过在 prompt 中添加来源质量启发式解决。

### 生产可靠性挑战

1. **Agent 是有状态的，错误会累积**：不能简单重启（昂贵且用户体验差），需从断点恢复。让模型知道工具故障并让它自适应效果意外地好。结合 retry 逻辑和定期 checkpoint。
2. **调试需要新方法**：agent 在相同 prompt 下行为非确定性。添加完整的生产 tracing（不监控对话内容以维护隐私），监控 agent 决策模式和交互结构。
3. **部署需要 rainbow deployment**：agent 高度有状态，运行中的 agent 可能处于任意阶段。使用 rainbow 部署逐步迁移流量，同时保持旧版运行。
4. **同步执行是瓶颈**：当前主 agent 同步等待子 agent 完成，无法实时引导子 agent。异步执行可以带来更多并行性，但增加了协调和状态一致性的复杂度。

### 附录中的额外技巧

- **终态评估**：对于多轮修改状态的 agent，评估最终状态而非逐步过程。
- **子 agent 输出到文件系统**：避免"传话游戏"信息损失——子 agent 将结果存储到外部系统，只传引用给主 agent。

## 对实际开发的借鉴

1. **Token 使用量解释 80% 的性能差异——给 AI 足够的"预算"**：在你的 AI 应用中，如果 AI 表现不佳，先尝试增加 token 预算（允许更多轮交互、更长的思考），这可能比换模型或优化 prompt 更直接有效。

2. **Orchestrator-Worker 模式可直接复用**：主 agent 分解任务 + 子 agent 并行执行 + 综合结果——这个架构适用于文档分析、代码审查、多来源研究等场景。用 Sonnet 做子 agent 控制成本，用 Opus 做主 agent 保证综合质量。

3. **"先广后窄"的搜索策略**：AI 默认会用过于具体的查询导致漏检。在你的 AI 搜索功能中，先引导 AI 用简短宽泛的查询获取全景，再逐步聚焦。这比一次性精确搜索效果好得多。

4. **并行工具调用可减少 90% 研究时间**：如果你的 AI 工作流是串行的（搜索→分析→再搜索→再分析），考虑让 AI 同时发起多个搜索/工具调用。这需要工具支持并行执行，但收益巨大。

5. **Rainbow deployment 适用于所有有状态的 AI 服务**：AI agent 运行中切换版本会导致不一致。逐步迁移流量，同时保持旧版运行到现有任务完成——这是生产级 AI 系统的部署标准。

6. **让 agent 的思考过程可观测**：用 extended thinking / interleaved thinking 不仅提升 AI 表现，也让你能看到 AI 的推理过程。在调试 AI 行为时，思考过程比最终输出更有诊断价值。

---
