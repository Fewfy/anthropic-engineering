# "think"工具：让 Claude 在复杂工具使用场景中停下来思考

> **扩展思考更新（2025 年 12 月 15 日）**
>
> 扩展思考功能自初次发布以来已有改进，我们建议在大多数情况下使用该功能而非专门的 think 工具。扩展思考提供了类似的好处——给 Claude 空间来推理复杂问题——同时具有更好的集成和性能。请参阅我们的扩展思考文档了解实现细节。

随着我们继续增强 Claude 的复杂问题解决能力，我们发现了一种特别有效的方法：一个"think"工具，为复杂任务中的结构化思考创建专门的空间。

这种简单但强大的技术——正如我们将在下面解释的，与 Claude 新的"[扩展思考](https://www.anthropic.com/research/visible-extended-thinking)"功能不同（请参阅[扩展思考实现细节](https://platform.claude.com/docs/en/build-with-claude/extended-thinking)）——在 Claude 的代理工具使用能力方面带来了显著的改进。这包括遵循策略、做出一致的决策和处理多步骤问题，所有这些都只需要最少的实现开销。

在这篇文章中，我们将探讨如何在不同的应用上实现"think"工具，基于经过验证的基准测试结果分享面向开发者的实用指导。

### 什么是"think"工具？

通过"think"工具，我们赋予 Claude 在得到最终答案的过程中包含一个额外思考步骤的能力——配有其自己的专用空间。

虽然听起来类似于扩展思考，但这是一个不同的概念。**扩展思考**是关于 Claude 在开始生成响应之前所做的事情。通过扩展思考，Claude 在采取行动之前深入考虑并迭代其计划。**"think"工具**则是让 Claude 在开始生成响应后，添加一个步骤来停下来思考它是否拥有继续前进所需的所有信息。这在执行长链工具调用或与用户的长时间多步骤对话中特别有用。

这使得"think"工具更适合 Claude 仅凭用户查询无法获得制定响应所需的所有信息、需要处理外部信息（例如工具调用结果中的信息）的情况。Claude 使用"think"工具进行的推理不如扩展思考那样全面，更侧重于模型发现的**新**信息。

我们建议在更简单的工具使用场景中使用扩展思考，如非顺序工具调用或直接的指令遵循。扩展思考也适用于不需要 Claude 调用工具的用例，如编码、数学和物理。**"think"工具更适合** Claude 需要调用复杂工具、在长链工具调用中仔细分析工具输出、在具有详细指南的策略密集环境中导航，或做出每一步都基于前一步且错误代价高昂的顺序决策的场景。

以下是使用来自 [τ-Bench](https://arxiv.org/abs/2406.12045) 的标准工具规范格式的示例实现：

```json
{
  "name": "think",
  "description": "Use the tool to think about something. It will not obtain new information or change the database, but just append the thought to the log. Use it when complex reasoning or some cache memory is needed.",
  "input_schema": {
    "type": "object",
    "properties": {
      "thought": {
        "type": "string",
        "description": "A thought to think about."
      }
    },
    "required": ["thought"]
  }
}
```

### 在 τ-Bench 上的性能

我们使用 τ-bench（tau-bench）评估了"think"工具，这是一个旨在测试模型在现实客户服务场景中使用工具能力的综合基准，其中"think"工具是评估标准环境的一部分。

τ-bench 评估 Claude 的能力包括：

- 在与模拟用户的现实对话中导航
- 一致地遵循复杂的客户服务代理策略指南
- 使用各种工具来访问和操作环境数据库

τ-bench 使用的主要评估指标是 pass^*k*，它衡量给定任务的所有 *k* 次独立试验全部成功的概率，对所有任务取平均。与其他 LLM 评估中常见的 pass@*k* 指标（衡量 *k* 次试验中至少一次成功）不同，pass^*k* 评估的是**一致性和可靠性**——这是客户服务应用中一致遵守策略至关重要的品质。

#### 性能分析

我们的评估比较了几种不同的配置：

1. 基线（无"think"工具，无扩展思考模式）
2. 仅扩展思考模式
3. 仅"think"工具
4. 带有优化提示的"think"工具（针对航空领域）

结果显示，当 Claude 3.7 在基准的"航空"和"零售"客户服务领域中有效使用"think"工具时，有了显著的改进：

- **航空领域：** 带有优化提示的"think"工具在 pass^1 指标上达到 0.570，而基线仅为 0.370——**相对提升 54%**；
- **零售领域：** 仅"think"工具就达到 0.812，而基线为 0.783。

![Claude 3.7 Sonnet 在 Tau-Bench 评估的"航空"领域上的性能折线图](/_next/image?url=https%3A%2F%2Fwww-cdn.anthropic.com%2Fimages%2F4zrzovbb%2Fwebsite%2Fff91e5c84be59ae71306bcc60adba9affed86484-2200x1300.jpg&w=3840&q=75)Claude 3.7 Sonnet 在四种不同配置下在 Tau-Bench 评估的"航空"领域上的性能。

**Claude 3.7 Sonnet 在 Tau-Bench 评估"航空"领域的性能**

| 配置 | k=1 | k=2 | k=3 | k=4 | k=5 |
| --- | --- | --- | --- | --- | --- |
| "Think" + 提示 | 0.584 | 0.444 | 0.384 | 0.356 | 0.340 |
| "Think" | 0.404 | 0.254 | 0.186 | 0.140 | 0.100 |
| 扩展思考 | 0.412 | 0.290 | 0.232 | 0.192 | 0.160 |
| 基线 | 0.332 | 0.206 | 0.148 | 0.116 | 0.100 |

*四种不同配置的评估结果。分数为比例。*

航空领域的最佳性能是通过将"think"工具与优化提示配对实现的，优化提示提供了分析客户请求时使用的推理方法示例。以下是优化提示的示例：

```
## 使用 think 工具

在收到工具结果后，在采取任何行动或回复用户之前，使用 think 工具作为草稿纸来：
- 列出适用于当前请求的具体规则
- 检查是否收集了所有必需的信息
- 验证计划的行动是否符合所有策略
- 迭代工具结果以检查正确性

以下是在 think 工具中迭代的一些示例：
<think_tool_example_1>
用户想要取消航班 ABC123
- 需要验证：用户 ID、预订 ID、原因
- 检查取消规则：
  * 是否在预订后 24 小时内？
  * 如果不是，检查机票等级和保险
- 验证没有已飞行或过去的航段
- 计划：收集缺失信息，验证规则，获得确认
</think_tool_example_1>

<think_tool_example_2>
用户想要预订 3 张到纽约的机票，每人 2 件托运行李
- 需要用户 ID 来检查：
  * 会员等级以确定行李限额
  * 个人资料中有哪些支付方式
- 行李计算：
  * 经济舱 × 3 位乘客
  * 如果是普通会员：每人 1 件免费 → 3 件额外 = $150
  * 如果是银卡会员：每人 2 件免费 → 0 件额外 = $0
  * 如果是金卡会员：每人 3 件免费 → 0 件额外 = $0
- 支付规则验证：
  * 最多 1 张旅行凭证、1 张信用卡、3 张礼品卡
  * 所有支付方式必须在个人资料中
  * 旅行凭证余额会被浪费
- 计划：
1. 获取用户 ID
2. 验证会员等级以确定行李费
3. 检查个人资料中的支付方式及其组合是否允许
4. 计算总额：票价 + 任何行李费
5. 获得预订的明确确认
</think_tool_example_2>
```

特别有趣的是不同方法的比较。使用带有优化提示的"think"工具在扩展思考模式（其表现与未提示的"think"工具相似）之上取得了显著更好的结果。单独使用"think"工具（不带提示）相比基线提高了性能，但仍不及优化方法。

"think"工具与优化提示的组合以显著的优势带来了最强的性能，这可能是因为基准测试中[航空策略](https://github.com/sierra-research/tau-bench/blob/main/tau_bench/envs/airline/wiki.md)部分的高度复杂性，模型从获得"思考"方式的示例中获益最多。

在零售领域，我们也测试了各种配置以了解每种方法的具体影响：

![Claude 3.7 Sonnet 在 Tau-Bench 评估的"零售"领域上的性能折线图](/_next/image?url=https%3A%2F%2Fwww-cdn.anthropic.com%2Fimages%2F4zrzovbb%2Fwebsite%2F5819616b4cc109d30f1a7d47ec8a32a6b839637b-7638x4513.jpg&w=3840&q=75)Claude 3.7 Sonnet 在三种不同配置下在 Tau-Bench 评估的"零售"领域上的性能。

**Claude 3.7 Sonnet 在 Tau-Bench 评估"零售"领域的性能**

| 配置 | k=1 | k=2 | k=3 | k=4 | k=5 |
| --- | --- | --- | --- | --- | --- |
| "Think" + 无提示 | 0.812 | 0.735 | 0.685 | 0.650 | 0.626 |
| 扩展思考 | 0.770 | 0.681 | 0.623 | 0.581 | 0.548 |
| 基线 | 0.783 | 0.695 | 0.643 | 0.607 | 0.583 |

*三种不同配置的评估结果。分数为比例。*

"think"工具即使没有额外提示也达到了最高的 pass^1 分数 0.812。[零售策略](https://github.com/sierra-research/tau-bench/blob/main/tau_bench/envs/retail/wiki.md)明显比航空领域更容易导航，Claude 仅靠拥有一个思考空间就能改进，无需进一步指导。

#### τ-Bench 分析的关键洞察

我们的详细分析揭示了几个模式，可以帮助你有效地实现"think"工具：

1. **提示在困难领域中非常重要。** 简单地提供"think"工具可能会在一定程度上提高性能，但将其与优化提示配对在困难领域中产生了显著更好的结果。然而，较容易的领域可能仅通过有"think"的访问权就能受益。
2. **跨试验的一致性改进。** 使用"think"带来的改进在 pass^k 中保持到 k=5，表明该工具帮助 Claude 更有效地处理边缘情况和不寻常的场景。

### 在 SWE-Bench 上的性能

在评估 Claude 3.7 Sonnet 时，我们的 SWE-bench 设置中添加了类似的"think"工具，这有助于达到 0.623 的最先进分数。改编后的"think"工具定义如下：

```json
{
  "name": "think",
  "description": "Use the tool to think about something. It will not obtain new information or make any changes to the repository, but just log the thought. Use it when complex reasoning or brainstorming is needed. For example, if you explore the repo and discover the source of a bug, call this tool to brainstorm several unique ways of fixing the bug, and assess which change(s) are likely to be simplest and most effective. Alternatively, if you receive some test results, call this tool to brainstorm ways to fix the failing tests.",
  "input_schema": {
    "type": "object",
    "properties": {
      "thought": {
        "type": "string",
        "description": "Your thoughts."
      }
    },
    "required": ["thought"]
  }
}
```

我们的实验（使用"think"工具 n=30 个样本，不使用 n=144 个样本）显示，包含此工具的孤立效应平均提高了 1.6% 的性能（Welch's t 检验：t(38.89) = 6.71，p < .001，d = 1.47）。

### 何时使用"think"工具

基于这些评估结果，我们确定了 Claude 从"think"工具中获益最多的具体场景：

1. **工具输出分析。** 当 Claude 需要在行动前仔细处理先前工具调用的输出，并可能需要在其方法中回溯时；
2. **策略密集环境。** 当 Claude 需要遵循详细的指南并验证合规性时；
3. **顺序决策。** 当每个行动建立在之前的行动之上且错误代价高昂时（通常在多步骤领域中发现）。

## 实现最佳实践

为了充分利用 Claude 的"think"工具，我们根据 τ-bench 实验推荐以下实现实践。

### 1. 使用领域特定示例进行战略性提示

最有效的方法是提供关于何时以及如何使用"think"工具的清晰指令，例如用于 τ-bench 航空领域的那个。提供针对你特定用例的示例显著提高了模型使用"think"工具的效果：

- 推理过程中预期的详细程度；
- 如何将复杂指令分解为可操作的步骤；
- 处理常见场景的决策树；
- 如何检查是否已收集所有必要信息。

### 2. 将复杂指导放在系统提示中

我们发现，当指令较长和/或复杂时，将关于"think"工具的指令放在系统提示中比放在工具描述本身中更有效。这种方法提供了更广泛的上下文，帮助模型更好地将思考过程整合到其整体行为中。

### 何时不使用"think"工具

虽然"think"工具可以提供实质性的改进，但它并不适用于所有工具使用用例，并且确实以增加提示长度和输出 token 为代价。具体来说，我们发现"think"工具在以下用例中不提供任何改进：

1. **非顺序工具调用。** 如果 Claude 只需要进行单个工具调用或多个并行调用来完成任务，添加"think"不太可能有任何改进。
2. **简单的指令遵循。** 当 Claude 不需要遵守许多约束，且其默认行为足够好时，额外的"think"不太可能有增益。

### 开始使用

"think"工具是你 Claude 实现的一个简单补充，只需几步就能带来有意义的改进：

1. **测试代理工具使用场景。** 从具有挑战性的用例开始——Claude 目前在长工具调用链中的策略合规性或复杂推理方面遇到困难的用例。
2. **添加工具定义。** 实现一个为你的领域定制的"think"工具。它需要最少的代码但能实现更结构化的推理。还要考虑在系统提示中包含关于何时以及如何使用该工具的说明，附带与你的领域相关的示例。
3. **监控和改进。** 观察 Claude 在实践中如何使用该工具，并调整你的提示以鼓励更有效的思考模式。

最好的部分是添加此工具在性能结果方面几乎没有缺点。除非 Claude 决定使用它，否则它不会改变外部行为，也不会干扰你现有的工具或工作流程。

### 结论

我们的研究表明，"think"工具可以显著增强 Claude 3.7 Sonnet 在需要策略遵守和长链工具调用中推理的复杂任务上的性能[1]。"Think"不是一个万能的解决方案，但它为正确的用例提供了实质性的好处，所有这些都只需要最少的实现复杂性。

我们期待看到你如何使用"think"工具与 Claude 一起构建更强大、可靠和透明的 AI 系统。

[1] 虽然我们的 τ-Bench 结果专注于 Claude 3.7 Sonnet 使用"think"工具的改进，但我们的实验表明 Claude 3.5 Sonnet (New) 也能在与 3.7 Sonnet 相同的配置下获得性能提升，表明这种改进可以推广到其他 Claude 模型。
