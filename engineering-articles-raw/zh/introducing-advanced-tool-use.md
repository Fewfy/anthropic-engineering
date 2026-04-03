# 在 Claude 开发者平台上推出高级工具使用

AI 代理的未来是模型在数百或数千个工具之间无缝工作。一个集成了 git 操作、文件操作、包管理器、测试框架和部署管道的 IDE 助手。一个同时连接 Slack、GitHub、Google Drive、Jira、公司数据库和数十个 MCP 服务器的运维协调器。

要[构建有效的代理](https://www.anthropic.com/research/building-effective-agents)，它们需要在不将每个定义都塞入上下文的情况下使用无限的工具库。我们关于使用 [MCP 进行代码执行](https://www.anthropic.com/engineering/code-execution-with-mcp)的博客文章讨论了工具结果和定义有时在代理阅读请求之前如何消耗 50,000+ token。代理应该按需发现和加载工具，只保留与当前任务相关的内容。

代理还需要能够从代码中调用工具。使用自然语言工具调用时，每次调用都需要完整的推理过程，中间结果无论是否有用都会堆积在上下文中。代码是编排逻辑（如循环、条件和数据转换）的天然选择。代理需要根据手头任务在代码执行和推理之间灵活选择。

代理还需要从示例中学习正确的工具用法，而不仅仅是模式定义。JSON 模式定义了结构上有效的内容，但不能表达使用模式：何时包含可选参数、哪些组合有意义，或你的 API 期望什么约定。

今天，我们发布三个使这成为可能的功能：

- **工具搜索工具**，允许 Claude 使用搜索工具访问数千个工具而不消耗其上下文窗口
- **程序化工具调用**，允许 Claude 在代码执行环境中调用工具，减少对模型上下文窗口的影响
- **工具使用示例**，提供一个通用标准来演示如何有效使用给定工具

在内部测试中，我们发现这些功能帮助我们构建了传统工具使用模式无法实现的东西。例如，**[Claude for Excel](https://www.claude.com/claude-for-excel)** 使用程序化工具调用来读取和修改包含数千行的电子表格，而不会使模型的上下文窗口过载。

基于我们的经验，我们相信这些功能为你使用 Claude 构建的东西开辟了新的可能性。

## 工具搜索工具

### 挑战

MCP 工具定义提供了重要的上下文，但随着更多服务器连接，这些 token 会累加。考虑一个五服务器设置：

- GitHub：35 个工具（约 26K token）
- Slack：11 个工具（约 21K token）
- Sentry：5 个工具（约 3K token）
- Grafana：5 个工具（约 3K token）
- Splunk：2 个工具（约 2K token）

这是 58 个工具在对话开始之前消耗约 55K token。添加更多服务器如 Jira（单独使用约 17K token），你很快就接近 100K+ token 的开销。在 Anthropic，我们曾看到工具定义在优化前消耗 134K token。

但 token 成本不是唯一的问题。最常见的失败是错误的工具选择和不正确的参数，特别是当工具有类似名称如 `notification-send-user` vs. `notification-send-channel` 时。

### 我们的解决方案

工具搜索工具按需发现工具而不是预先加载所有工具定义。Claude 只看到它当前任务实际需要的工具。

![工具搜索工具示意图](/_next/image?url=https%3A%2F%2Fwww-cdn.anthropic.com%2Fimages%2F4zrzovbb%2Fwebsite%2Ff359296f770706608901eadaffbff4ca0b67874c-1999x1125.png&w=3840&q=75)
_工具搜索工具保留了 191,300 个 token 的上下文，而 Claude 传统方法只有 122,800。_

传统方法：

- 所有工具定义预先加载（50+ MCP 工具约 72K token）
- 对话历史和系统提示竞争剩余空间
- 任何工作开始前总上下文消耗：约 77K token

使用工具搜索工具：

- 只有工具搜索工具预先加载（约 500 token）
- 工具按需发现（3-5 个相关工具，约 3K token）
- 总上下文消耗：约 8.7K token，保留 95% 的上下文窗口

这在保持对完整工具库访问的同时，token 使用量减少了 85%。内部测试显示在处理大型工具库时 MCP 评估的准确性有显著提升。Opus 4 从 49% 提升到 74%，Opus 4.5 启用工具搜索工具后从 79.5% 提升到 88.1%。

### 工具搜索工具如何工作

工具搜索工具让 Claude 动态发现工具而不是预先加载所有定义。你向 API 提供所有工具定义，但用 `defer_loading: true` 标记工具使其可按需发现。延迟工具最初不加载到 Claude 的上下文中。Claude 只看到工具搜索工具本身加上 `defer_loading: false` 的工具（你最关键、最常用的工具）。

当 Claude 需要特定功能时，它搜索相关工具。工具搜索工具返回匹配工具的引用，这些引用在 Claude 的上下文中展开为完整定义。

例如，如果 Claude 需要与 GitHub 交互，它搜索"github"，只有 `github.createPullRequest` 和 `github.listIssues` 被加载——而不是你来自 Slack、Jira 和 Google Drive 的其他 50+ 工具。

这样，Claude 可以访问你的完整工具库，同时只为它实际需要的工具支付 token 成本。

**提示缓存说明：** 工具搜索工具不会破坏提示缓存，因为延迟工具完全排除在初始提示之外。它们只在 Claude 搜索后才添加到上下文中，所以你的系统提示和核心工具定义保持可缓存。

**实现：**

```json
{
  "tools": [
    // 包含一个工具搜索工具（regex、BM25 或自定义）
    {"type": "tool_search_tool_regex_20251119", "name": "tool_search_tool_regex"},

    // 标记工具为按需发现
    {
      "name": "github.createPullRequest",
      "description": "Create a pull request",
      "input_schema": {...},
      "defer_loading": true
    }
    // ... 数百个更多的延迟工具，设置 defer_loading: true
  ]
}
```

对于 MCP 服务器，你可以延迟加载整个服务器同时保持特定高频工具加载：

```json
{
  "type": "mcp_toolset",
  "mcp_server_name": "google-drive",
  "default_config": {"defer_loading": true},
  "configs": {
    "search_files": {
      "defer_loading": false
    }
  }
}
```

Claude 开发者平台提供了开箱即用的正则和 BM25 搜索工具，但你也可以使用嵌入或其他策略实现自定义搜索工具。

### 何时使用工具搜索工具

像任何架构决策一样，启用工具搜索工具涉及权衡。该功能在工具调用前添加了搜索步骤，因此当上下文节省和准确性改进超过额外延迟时，它提供最佳投资回报。

**使用场景：**

- 工具定义消耗 >10K token
- 遇到工具选择准确性问题
- 构建具有多个服务器的 MCP 驱动系统
- 10+ 工具可用

**较少受益的场景：**

- 小工具库（<10 个工具）
- 所有工具在每个会话中都频繁使用
- 工具定义紧凑

## 程序化工具调用

### 挑战

传统工具调用随着工作流变得更复杂而产生两个基本问题：

- **中间结果的上下文污染**：当 Claude 分析 10MB 日志文件查找错误模式时，整个文件进入其上下文窗口，即使 Claude 只需要错误频率的摘要。获取跨多个表的客户数据时，每条记录无论相关与否都累积在上下文中。这些中间结果消耗大量 token 预算，可以将重要信息完全推出上下文窗口。
- **推理开销和手动综合**：每次工具调用需要完整的模型推理过程。收到结果后，Claude 必须"目测"数据以提取相关信息，推理各部分如何组合，并决定下一步做什么——所有这些都通过自然语言处理。五个工具的工作流意味着五次推理过程加上 Claude 解析每个结果、比较值并综合结论。这既慢又容易出错。

### 我们的解决方案

程序化工具调用使 Claude 能够通过代码而非单独的 API 往返来编排工具。Claude 编写调用多个工具、处理其输出并控制什么信息实际进入其上下文窗口的代码，而不是一次请求一个工具并将每个结果返回到其上下文。

Claude 擅长编写代码，让它用 Python 而非自然语言工具调用来表达编排逻辑，你获得更可靠、更精确的控制流。循环、条件、数据转换和错误处理在代码中都是显式的，而不是隐含在 Claude 的推理中。

#### 示例：预算合规检查

考虑一个常见的业务任务："哪些团队成员超出了他们的 Q3 差旅预算？"

你有三个可用工具：

- `get_team_members(department)` - 返回包含 ID 和级别的团队成员列表
- `get_expenses(user_id, quarter)` - 返回用户的费用明细
- `get_budget_by_level(level)` - 返回员工级别的预算限制

**传统方法：**

- 获取团队成员 → 20 人
- 对每个人获取 Q3 费用 → 20 次工具调用，每次返回 50-100 个明细（机票、酒店、餐饮、收据）
- 获取按员工级别的预算限制
- 所有这些进入 Claude 的上下文：2,000+ 个费用明细（50 KB+）
- Claude 手动汇总每个人的费用，查找他们的预算，比较费用与预算限制
- 更多与模型的往返，显著的上下文消耗

**使用程序化工具调用：**

Claude 编写一个 Python 脚本来编排整个工作流，而不是每个工具结果都返回给 Claude。脚本在代码执行工具（沙箱环境）中运行，当它需要你的工具的结果时暂停。当你通过 API 返回工具结果时，它们由脚本处理而非模型消耗。脚本继续执行，Claude 只看到最终输出。

![程序化工具调用流程](/_next/image?url=https%3A%2F%2Fwww-cdn.anthropic.com%2Fimages%2F4zrzovbb%2Fwebsite%2F65737d69a3290ed5c1f3c3b8dc873645a9dcc2eb-1999x1491.png&w=3840&q=75)
程序化工具调用使 Claude 能够通过代码而非单独的 API 往返来编排工具，允许并行工具执行。

以下是 Claude 为预算合规任务编写的编排代码：

```python
team = await get_team_members("engineering")

# 获取每个唯一级别的预算
levels = list(set(m["level"] for m in team))
budget_results = await asyncio.gather(*[
    get_budget_by_level(level) for level in levels
])

# 创建查找字典：{"junior": budget1, "senior": budget2, ...}
budgets = {level: budget for level, budget in zip(levels, budget_results)}

# 并行获取所有费用
expenses = await asyncio.gather(*[
    get_expenses(m["id"], "Q3") for m in team
])

# 找到超出差旅预算的员工
exceeded = []
for member, exp in zip(team, expenses):
    budget = budgets[member["level"]]
    total = sum(e["amount"] for e in exp)
    if total > budget["travel_limit"]:
        exceeded.append({
            "name": member["name"],
            "spent": total,
            "limit": budget["travel_limit"]
        })

print(json.dumps(exceeded))
```

Claude 的上下文只收到最终结果：超出预算的两三个人。2,000+ 个明细、中间汇总和预算查找不影响 Claude 的上下文，将消耗从 200KB 原始费用数据减少到仅 1KB 的结果。

效率收益显著：

- **Token 节省**：通过将中间结果排除在 Claude 的上下文之外，PTC 大幅减少 token 消耗。在复杂研究任务中，平均使用量从 43,588 降至 27,297 个 token，减少了 37%。
- **降低延迟**：每次 API 往返需要模型推理（数百毫秒到数秒）。当 Claude 在单个代码块中编排 20+ 次工具调用时，你消除了 19+ 次推理过程。API 处理工具执行而无需每次返回模型。
- **提高准确性**：通过编写显式编排逻辑，Claude 比在自然语言中处理多个工具结果时犯更少的错误。内部知识检索从 25.6% 提升到 28.5%；[GIA 基准](https://arxiv.org/abs/2311.12983)从 46.5% 提升到 51.2%。

### 何时使用程序化工具调用

**最有益的场景：**

- 处理只需要汇总或摘要的大型数据集
- 运行三个或更多依赖工具调用的多步工作流
- 在 Claude 看到之前过滤、排序或转换工具结果
- 处理中间数据不应影响 Claude 推理的任务
- 对许多项目运行并行操作（例如检查 50 个端点）

**较少受益的场景：**

- 进行简单的单工具调用
- Claude 应该看到并推理所有中间结果的任务
- 响应较小的快速查找

## 工具使用示例

### 挑战

JSON Schema 擅长定义结构——类型、必需字段、允许的枚举——但不能表达使用模式：何时包含可选参数、哪些组合有意义，或你的 API 期望什么约定。

考虑一个支持工单 API，模式定义了什么是有效的，但留下了关键问题未回答：

- **格式歧义：** `due_date` 应该使用 "2024-11-06"、"Nov 6, 2024" 还是 "2024-11-06T00:00:00Z"？
- **ID 约定：** `reporter.id` 是 UUID、"USR-12345" 还是只是 "12345"？
- **嵌套结构用法：** Claude 何时应该填充 `reporter.contact`？
- **参数相关性：** `escalation.level` 和 `escalation.sla_hours` 如何与优先级关联？

这些歧义可能导致格式错误的工具调用和不一致的参数使用。

### 我们的解决方案

工具使用示例允许你直接在工具定义中提供示例工具调用。你不是仅依赖模式，而是向 Claude 展示具体的使用模式。

从三个示例中，Claude 学会了：

- **格式约定**：日期使用 YYYY-MM-DD，用户 ID 遵循 USR-XXXXX，标签使用 kebab-case
- **嵌套结构模式**：如何构造带有嵌套 contact 对象的 reporter 对象
- **可选参数相关性**：关键 bug 有完整联系信息 + 紧急 SLA 升级；功能请求有 reporter 但无 contact/升级；内部任务只有标题

在我们自己的内部测试中，工具使用示例在复杂参数处理上将准确率从 72% 提升到 90%。

### 何时使用工具使用示例

**最有益的场景：**

- 有效 JSON 不意味着正确用法的复杂嵌套结构
- 具有许多可选参数且包含模式重要的工具
- 具有模式中未捕获的领域特定约定的 API
- 示例有助于澄清使用哪个的类似工具（例如 `create_ticket` vs `create_incident`）

**较少受益的场景：**

- 用法明显的简单单参数工具
- Claude 已经理解的标准格式如 URL 或电子邮件
- 通过 JSON Schema 约束更好处理的验证问题

## 最佳实践

构建采取真实世界行动的代理意味着同时处理规模、复杂性和精确性。这三个功能协同解决工具使用工作流中的不同瓶颈。以下是如何有效地组合它们。

### 战略性地分层功能

不是每个代理的每个任务都需要使用所有三个功能。从你最大的瓶颈开始：

- 工具定义导致的上下文膨胀 → 工具搜索工具
- 大量中间结果污染上下文 → 程序化工具调用
- 参数错误和格式错误的调用 → 工具使用示例

然后根据需要分层添加功能。它们是互补的：工具搜索工具确保找到正确的工具，程序化工具调用确保高效执行，工具使用示例确保正确调用。

### 设置工具搜索工具以实现更好的发现

工具搜索根据名称和描述匹配，因此清晰、描述性的定义提高了发现准确性。保持你最常用的三到五个工具始终加载，延迟其余的。这在常见操作的即时访问和其他所有操作的按需发现之间取得平衡。

### 设置程序化工具调用以确保正确执行

由于 Claude 编写代码来解析工具输出，请清楚地记录返回格式。选择受益于程序化编排的选入工具：

- 可以并行运行的工具（独立操作）
- 可以安全重试的操作（幂等）

### 设置工具使用示例以确保参数准确性

为行为清晰性制作示例：

- 使用真实数据（真实城市名、合理价格，而非"string"或"value"）
- 展示多样性：最小、部分和完整的规格模式
- 保持简洁：每个工具 1-5 个示例
- 专注于歧义（只在正确用法从模式中不明显时添加示例）

## 入门

这些功能以 beta 版提供。要启用它们，添加 beta 头并包含你需要的工具：

```python
client.beta.messages.create(
    betas=["advanced-tool-use-2025-11-20"],
    model="claude-sonnet-4-5-20250929",
    max_tokens=4096,
    tools=[
        {"type": "tool_search_tool_regex_20251119", "name": "tool_search_tool_regex"},
        {"type": "code_execution_20250825", "name": "code_execution"},
        # 你的工具，配置 defer_loading、allowed_callers 和 input_examples
    ]
)
```

有关详细的 API 文档和 SDK 示例，请参阅：

- 工具搜索工具的[文档](https://platform.claude.com/docs/en/agents-and-tools/tool-use/tool-search-tool)和 [cookbook](https://github.com/anthropics/claude-cookbooks/blob/main/tool_use/tool_search_with_embeddings.ipynb)
- 程序化工具调用的[文档](https://platform.claude.com/docs/en/agents-and-tools/tool-use/programmatic-tool-calling)和 [cookbook](https://github.com/anthropics/claude-cookbooks/blob/main/tool_use/programmatic_tool_calling_ptc.ipynb)
- 工具使用示例的[文档](https://platform.claude.com/docs/en/agents-and-tools/tool-use/implement-tool-use#providing-tool-use-examples)

这些功能将工具使用从简单的函数调用推向智能编排。随着代理处理跨越数十个工具和大型数据集的更复杂工作流，动态发现、高效执行和可靠调用变得至关重要。

我们很期待看到你构建的东西。

## 致谢

由 Bin Wu 撰写，Adam Jones、Artur Renault、Henry Tay、Jake Noble、Noah Picard、Sam Jiang 和 Claude 开发者平台团队贡献。这项工作建立在 Chris Gorgolewski、Daniel Jiang、Jeremy Fox 和 Mike Lambert 的基础研究之上。我们还从 AI 生态系统中汲取了灵感，包括 [Joel Pobar 的 LLMVM](https://github.com/9600dev/llmvm)、[Cloudflare 的 Code Mode](https://blog.cloudflare.com/code-mode/) 和[代码执行即 MCP](https://www.anthropic.com/engineering/code-execution-with-mcp)。特别感谢 Andy Schumeister、Hamish Kerr、Keir Bradwell、Matt Bleifer 和 Molly Vorwerck 的支持。
