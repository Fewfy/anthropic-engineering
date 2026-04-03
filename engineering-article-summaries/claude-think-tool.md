# The "Think" Tool: Enabling Claude to Stop and Think in Complex Tool Use Situations

> 原文链接：[https://www.anthropic.com/engineering/claude-think-tool](https://www.anthropic.com/engineering/claude-think-tool)
> 作者：Anthropic 工程团队（2025年3月20日发布）

## 文章内容详细总结

本文介绍了一个简单但强大的技术：给 Claude 添加一个"think"工具，让模型在复杂工具调用链中有专门的思考空间。这种方法与 extended thinking 不同，但互补。

### Think 工具 vs. Extended Thinking 的区别

**一句话区分：Extended thinking 是"考试前在草稿纸上打草稿"，Think 工具是"做题过程中遇到新信息停下来想一想"。**

#### Extended Thinking（响应前的深度思考）

Claude 在**开始输出任何内容之前**，先在内部进行一轮深度推理。类似于人类拿到题目后，先花几分钟在脑子里规划整体思路，然后再动笔。

**具体场景举例**：
- 用户问"帮我用 Python 实现一个 LRU Cache" → Claude 在输出代码之前，先在 extended thinking 中思考：用 OrderedDict 还是双向链表+哈希？时间复杂度要求是什么？需不需要线程安全？→ 想清楚后，一次性输出完整代码
- 用户问"证明 √2 是无理数" → Claude 先在 extended thinking 中推演反证法的完整步骤 → 然后输出证明过程
- **特点**：思考发生在**第一个 token 输出之前**，是一次性的"开局深度思考"，不需要外部信息输入

#### Think 工具（响应过程中的中途思考）

Claude 在**已经开始工作、调用了工具、拿到了新信息之后**，调用一个叫 `think` 的工具来"暂停思考"。类似于程序员在 debug 过程中，查到了一个日志信息，停下来想"这个 error 说明什么？下一步该查哪里？"

**具体场景举例——航空客服 agent 处理退票请求**：

```
用户：我要取消明天的航班 ABC123

第1步：Claude 调用 get_reservation(id="ABC123") 获取订单信息
       ↓ 返回结果：经济舱，3天前购买，无保险

第2步：Claude 调用 think 工具 ← 这就是 Think 工具的作用！
       思考内容：
       "订单信息显示：经济舱、3天前购买、无保险。
        需要检查取消规则：
        - 是否在24小时内购买？→ 否（3天前），不适用免费取消
        - 经济舱无保险 → 取消费 $150
        - 需要确认用户是否接受取消费
        - 还需要检查是否有已飞过的航段..."

第3步：Claude 调用 check_cancellation_fee(reservation="ABC123")
       ↓ 返回结果：取消费 $150

第4步：Claude 调用 think 工具
       思考内容：
       "费用确认是 $150，和规则一致。
        但我还需要确认支付方式——退款应退回原支付方式。
        原支付方式是信用卡，可以退回。可以继续。"

第5步：Claude 回复用户："取消航班 ABC123 需要支付 $150 取消费，退款将退回您的信用卡。确认取消吗？"
```

**如果没有 Think 工具**，Claude 可能在第1步拿到订单信息后直接说"好的，已为您取消"——跳过了规则检查，导致违反业务策略。

#### 对比总结表

| 维度 | Extended Thinking | Think 工具 |
|---|---|---|
| **触发时机** | 第一个 token 输出之前 | 工具调用返回结果之后，下一步操作之前 |
| **类比** | 考试前打草稿规划思路 | 做实验过程中看到数据后停下来分析 |
| **信息来源** | 只有用户的原始问题 | 用户问题 + 已经获取的工具调用结果 |
| **适合场景** | 写代码、解数学题、回答复杂问题 | 多步工具调用链、需要遵守复杂规则的 agent |
| **思考次数** | 1次（开局） | 多次（每次收到新信息都可以思考） |
| **实际效果** | 航空客服 pass^1 = 0.412 | 航空客服 pass^1 = 0.570（+54%） |

**为什么 Think 工具在复杂 agent 场景更强？** 因为 extended thinking 只能基于用户最初的问题来思考，它不知道后续工具调用会返回什么。而 Think 工具让 Claude 在拿到**每一步的实际数据**后都能重新评估——这在规则复杂（航空退改签有几十条规则）、信息逐步揭示的场景中至关重要。

> 2025年12月更新：extended thinking 能力已显著增强（支持在工具调用间持续思考），大多数场景现推荐使用 extended thinking 而非专用 think 工具。但在策略极其复杂的领域，think 工具仍有独特价值。

### 工具定义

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

### τ-Bench 评测结果

τ-bench 是一个测试模型在真实客服场景中使用工具能力的综合 benchmark，评估导航对话、遵循复杂策略、操作数据库的能力。使用 **pass^k** 指标（所有 k 次独立试验全部成功的概率），而非常见的 pass@k（至少一次成功）。

**航空领域**（策略复杂）：
| 配置 | pass^1 |
|---|---|
| Baseline（无 think 工具） | 0.370 |
| Extended thinking | 0.412 |
| Think 工具（无 prompt） | 0.404 |
| **Think 工具 + 优化 prompt** | **0.570**（+54%） |

**零售领域**（策略较简单）：
| 配置 | pass^1 |
|---|---|
| Baseline | 0.783 |
| Extended thinking | 0.770 |
| **Think 工具（无 prompt）** | **0.812** |

### 关键发现

1. **Prompt 在困难领域至关重要**：单纯给 think 工具提供一定改进，但配合优化 prompt 效果显著提升。简单领域则仅需工具本身。
2. **一致性跨试验保持**：改进在 pass^k 到 k=5 时仍保持，说明 think 工具帮助处理边缘案例和异常场景。
3. **SWE-bench 验证**：在 SWE-bench 上使用类似 think 工具，Claude 3.7 Sonnet 达到 0.623 SOTA。隔离效果测试显示平均提升 1.6%（p < .001）。

### 优化 Prompt 示例

最佳效果来自在 system prompt 中提供领域特定的思考示例：

```
## Using the think tool
Before taking any action or responding to the user after receiving tool results, use the think tool as a scratchpad to:
- List the specific rules that apply to the current request
- Check if all required information is collected
- Verify that the planned action complies with all policies
- Iterate over tool results for correctness
```

附带具体场景的思考示例（取消航班时的规则检查、购票时的行李费计算和支付方式验证）。

### 最佳使用场景

1. **工具输出分析**：需仔细处理前一工具调用结果后再行动，可能需要回溯
2. **策略密集环境**：需遵循详细指南并验证合规
3. **顺序决策**：每一步基于前一步，错误代价高昂

### 不适用场景

1. 非顺序工具调用（单次或并行工具调用）
2. 简单指令遵循（约束少、默认行为已足够好）

### 实施建议

- 添加 think 工具**几乎没有负面影响**——除非 Claude 决定使用它，否则不会改变外部行为
- 对复杂指令，将 think 工具的使用指引放在 system prompt 而非工具描述中效果更好
- 监控实际使用，根据 Claude 的使用模式调优 prompt

## 对实际开发的借鉴

1. **给 AI 一个"暂停思考"的空间**：在你的 agent 流程中，在工具调用返回结果后，显式要求 AI 先分析结果再决定下一步（而非立即行动）。可以在 system prompt 中加入"在收到工具结果后，先用 think 工具分析结果是否符合预期"。

2. **策略密集型任务最需要 think 工具**：如果你的 AI agent 需要遵守复杂的业务规则（审批流程、合规要求、权限检查），think 工具的提升最显著（54% 在航空领域）。在 prompt 中提供具体的思考模板——列出需要检查的规则和步骤。

3. **成本几乎为零的改进**：think 工具只是一个不做任何事的工具定义——它的实现是空的。但仅仅给 AI 一个"可以思考"的选项就能改善表现。对你现有的任何 agent，添加这个工具几乎没有风险。

4. **Think 工具 vs. Extended Thinking 的选择指南**：单步任务（写代码、回答问题）→ 用 extended thinking；多步工具调用链 → 用 think 工具。前者在开始前深入思考，后者在过程中根据新信息调整。

5. **领域特定的思考示例是关键**：不要只给一个通用的"请仔细思考"指令。为你的特定场景编写 2-3 个具体的思考示例（如：处理退款时列出需要检查的所有条件），这比通用指令的提升大得多。

---
