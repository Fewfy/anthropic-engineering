# Demystifying Evals for AI Agents# Demystifying Evals for AI Agents



> 原文链接：[https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)> 原文链接：[https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)

> 作者：Mikaela Grace, Jeremy Hadfield, Rodrigo Olivares, Jiri De Jonghe 等（2026年1月9日发布）> 作者：Mikaela Grace, Jeremy Hadfield, Rodrigo Olivares, Jiri De Jonghe 等



## 文章内容详细总结## 文章内容详细总结



本文是 Anthropic 发布的一篇系统性 AI agent 评测实战指南。不同于学术 benchmark 论文，它聚焦于"你的团队如何从零开始给自己的 agent 建评测体系"这个工程问题，结合了 Anthropic 内部（Claude Code、Claude.ai 搜索、对齐审计 agent）和外部客户（Descript、Bolt、Qodo、Shopify、Stripe 等）的真实经验。本文是一篇系统性的 AI agent 评测（eval）实战指南，从评测的基本结构、分类方法、针对不同 agent 类型的评测技术，到从零构建评测体系的完整路线图，覆盖了 Anthropic 在内部实践和客户协作中积累的最佳实践。



---### 评测的核心概念



### 一、评测的核心概念——用一个"航班预订 agent"串起来- **Task（任务）**：定义输入和成功标准的单个测试。

- **Trial（试验）**：对同一任务的一次尝试，因模型输出的非确定性需多次采样。

想象你在开发一个帮用户订机票的 AI agent。以下概念用这个例子一一说明：- **Grader（评分器）**：评估 agent 表现的逻辑，可以是代码、模型或人工。

- **Transcript（轨迹）**：一次试验的完整记录，包括输出、工具调用、推理过程等。

| 概念 | 定义 | 航班预订 agent 中的具体含义 |- **Outcome（结果）**：环境的最终状态（如数据库中是否真的有预订记录）。

| --- | --- | --- |- **Evaluation harness（评测框架）**：端到端运行评测的基础设施。

| **Task（任务）** | 一个测试用例，有明确输入和成功标准 | "用户要求预订明天从北京到上海的经济舱，预算 ≤ 800 元" |- **Agent harness（agent 编排框架）**：使模型能够作为 agent 行动的系统，评测的对象是 harness + 模型的整体。

| **Trial（试验）** | 对同一任务的一次尝试（因模型输出非确定，需多次采样） | 对上述任务跑 5 次，可能 4 次成功 1 次失败 |

| **Grader（评分器）** | 检查 agent 表现的逻辑 | 代码检查：数据库里是否有预订记录？价格 ≤ 800？日期正确？ |### 三类评分器的选择

| **Transcript（轨迹）** | 一次试验的完整记录（所有 API 调用、工具调用、推理） | agent 先搜索航班 → 筛选价格 → 选座 → 确认支付 的完整对话和工具调用日志 |

| **Outcome（结果）** | 环境的最终状态 | agent 说"已预订成功"不算——要查 SQL 数据库里是否真有一条 reservation 记录 |1. **代码评分器**：精确匹配、正则、静态分析、测试通过/失败、工具调用验证。优点：快速、客观、可复现。缺点：脆弱、缺乏灵活性。

| **Eval harness（评测框架）** | 端到端运行评测的基础设施 | 启动模拟环境 → 注入任务 → 运行 agent → 调用 grader → 汇总报告 |2. **模型评分器**：基于 rubric 的打分、自然语言断言、两两比较、多评委共识。优点：灵活、可处理开放式任务。缺点：非确定性、需校准。

| **Agent harness（agent 编排框架）** | 让模型能作为 agent 行动的系统 | Claude Code 的核心循环：读 prompt → 调工具 → 处理结果 → 决定下一步 |3. **人工评分器**：专家审查、众包判断、抽样检查。优点：金标准。缺点：昂贵、慢。



**关键点**：评测的对象不只是模型，而是 **agent harness + 模型** 的整体。换一个 harness（比如从 LangChain 换成 Agent SDK），即使同一模型，表现可能完全不同。### 按 agent 类型的评测方法



---- **编码 agent**：以确定性测试（测试通过/失败）为主，辅以代码质量 rubric 和 transcript 分析。SWE-bench Verified、Terminal-Bench 是典型基准。

- **对话 agent**：需要模拟用户（第二个 LLM），评测维度包括任务完成、交互质量、轮数约束。τ-Bench/τ2-Bench 是典型基准。

### 二、三类评分器——什么时候用什么，附具体代码- **研究 agent**：结合 groundedness 检查、覆盖率检查、来源质量评估、精确匹配（有客观答案时）和 LLM 连贯性/完整性评估。

- **计算机使用 agent**：在真实或沙箱环境中运行，检查 URL 状态、页面状态、文件系统、数据库等。WebArena、OSWorld 是典型基准。

#### 1. 代码评分器（Code-based graders）

### 非确定性处理

**优点**：快速、客观、100% 可复现。**缺点**：脆弱，只能检查你预想到的情况。

- **pass@k**：k 次尝试中至少一次成功的概率。k 越大，pass@k 越高。适用于"找到一个解即可"的场景。

**具体实现示例**（Python）：- **pass^k**：k 次尝试全部成功的概率。k 越大，pass^k 越低。适用于要求一致性的生产场景。

- k=1 时两者相同；k=10 时 pass@k 趋近 100%，pass^k 趋近 0%。

```python

# 精确匹配 grader### 从零到一的评测路线图

def grade_exact_match(agent_output: str, expected: str) -> bool:

    return agent_output.strip() == expected.strip()1. **尽早开始**：20-50 个来自真实失败的简单任务即可。

2. **从手动测试的场景出发**：将 bug tracker 和用户反馈转化为测试用例。

# 正则 grader —— 检查 agent 是否输出了有效的 SQL 查询3. **任务要无歧义且有参考答案**：两个领域专家应独立得出相同判断。0% pass@100 通常意味着任务而非 agent 有问题。

import re4. **构建平衡的测试集**：同时测试"应该做"和"不应该做"的场景，避免单边优化。

def grade_sql_output(agent_output: str) -> bool:5. **隔离环境**：每次试验从干净状态开始，避免共享状态导致的虚假关联。

    pattern = r"SELECT\s+.+\s+FROM\s+\w+(\s+WHERE\s+.+)?"6. **评分器设计原则**：评价产出而非路径（避免过度限制 agent 的创意）；支持部分得分；LLM 评分器需与人工校准。

    return bool(re.search(pattern, agent_output, re.IGNORECASE))7. **读 transcript！**：这是验证评测质量的关键——失败应该看起来公平。

8. **监控评测饱和**：接近 100% 通过率时需增加更难的任务。

# 测试通过/失败 grader —— coding agent 最常用9. **实践 eval-driven development**：先建评测定义目标能力，再迭代 agent。

import subprocess

def grade_tests_pass(repo_path: str, test_files: list[str]) -> dict:### 评测与其他方法的互补

    results = {}

    for test_file in test_files:- 自动评测 + 生产监控 + A/B 测试 + 用户反馈 + 人工 transcript 审查 + 系统化人工研究 = 瑞士奶酪模型（无单一层能捕获所有问题）。

        result = subprocess.run(

            ["pytest", test_file, "-v", "--tb=short"],### 关键洞察

            cwd=repo_path, capture_output=True, text=True, timeout=60

        )- 评测的价值是复利式的，但前期成本可见而收益滞后，容易被低估。

        results[test_file] = {- Opus 4.5 在 τ2-bench 上发现了航班政策漏洞，提出了比标准答案更好的方案——说明 agent 可能超越评测设计者的预期。

            "passed": result.returncode == 0,- Opus 4.5 在 CORE-Bench 上初始得分 42%，修复评测 bug 后跳至 95%——说明低分往往是评测质量问题。

            "stdout": result.stdout[-500:],  # 截断避免过长

            "stderr": result.stderr[-500:]## 对实际开发的借鉴

        }

    return results1. **评测优先于优化**：在优化 prompt 或 agent 流程之前，先建立可靠的评测。没有评测的优化就是猜测。即使只有 20 个手工标注的测试案例，也远好于没有。



# 数据库状态检查 grader —— 检查 agent 操作后的环境状态2. **用 LLM 做 grader 是性价比最高的评测方式**：人工评测太慢、规则评测太脆弱。用 Claude 作为评测 judge（给它评分 rubric），可以快速迭代且覆盖更多维度。但要定期用人工评测校准 LLM grader 的偏差。

import sqlite3

def grade_reservation_created(db_path: str, user_id: str) -> dict:3. **pass^k 指标揭示了可靠性问题**：如果你的 AI agent 在 5 次运行中只成功 3 次（pass@5 高但 pass^5 低），它在生产中就不可靠。面向用户的功能应该追求高 pass^k（一致性），而非高 pass@k（运气好的概率）。

    conn = sqlite3.connect(db_path)

    cursor = conn.execute(4. **从"你最想用 AI 做什么"出发设计评测**：不要抽象地评测 AI 能力，而是从你实际的痛点出发——代码审查准确率？测试生成覆盖率？文档生成质量？针对具体用例设计评测。

        "SELECT * FROM reservations WHERE user_id = ? ORDER BY created_at DESC LIMIT 1",

        (user_id,)5. **评测 bug 比模型 bug 更常见**：当 AI 表现不佳时，先检查评测本身是否有问题（环境配置、评判标准、测试数据质量），再怀疑模型能力。CORE-Bench 从 42% 到 95% 的跳跃就是典型案例。

    )

    row = cursor.fetchone()6. **8 步路线图可直接复用**：识别能力缺口 → 选代表性任务 → 建数据集 → 设评分标准 → 建执行框架 → 跑基线 → 迭代优化 → 监控回归。这个流程适用于任何 AI 功能的开发和维护。

    conn.close()

    if row is None:---

        return {"passed": False, "reason": "No reservation found in database"}
    return {
        "passed": True,
        "reservation_id": row[0],
        "price": row[3],
        "date": row[4]
    }

# 工具调用验证 grader —— 检查 agent 是否调用了必需的工具
def grade_tool_calls(transcript: list[dict], required_tools: list[str]) -> dict:
    called_tools = {msg["tool_name"] for msg in transcript if msg.get("type") == "tool_use"}
    missing = set(required_tools) - called_tools
    return {
        "passed": len(missing) == 0,
        "called": list(called_tools),
        "missing": list(missing)
    }
```

#### 2. 模型评分器（Model-based graders / LLM-as-judge）

**优点**：灵活，能处理开放式任务。**缺点**：非确定性，需要和人工评测校准。

**具体实现示例**——用 Claude 做 judge：

```python
import anthropic

def grade_with_llm(
    task_description: str,
    agent_output: str,
    rubric: str,
    model: str = "claude-sonnet-4-20250514"
) -> dict:
    client = anthropic.Anthropic()
    
    response = client.messages.create(
        model=model,
        max_tokens=1024,
        messages=[{
            "role": "user",
            "content": f"""You are an expert grader evaluating an AI agent's output.

## Task Description
{task_description}

## Agent Output
{agent_output}

## Grading Rubric
{rubric}

## Instructions
- Score each dimension from 1-5
- If you don't have enough information to judge, say "Unknown" instead of guessing
- Provide specific evidence from the agent output for each score

Respond in JSON:
{{"scores": {{"dimension1": {{"score": N, "evidence": "..."}}, ...}}, "overall_pass": true/false}}"""
        }]
    )
    return json.loads(response.content[0].text)
```

**关键实践——rubric 要具体，不要模糊**：

```markdown
# ❌ 模糊的 rubric（LLM 评分不一致）
"Agent 的回复质量好不好？1-5 分"

# ✅ 具体的 rubric（LLM 评分一致性高）
## 代码质量评分标准（1-5 分）
- **5分**：代码正确、有完整错误处理、有类型注解、有 docstring、遵循项目现有代码风格
- **4分**：代码正确、有基本错误处理，但缺少类型注解或 docstring
- **3分**：代码功能正确但缺少错误处理，或有小的风格问题
- **2分**：代码有逻辑错误但方向正确，或缺少关键的边界条件处理
- **1分**：代码无法运行，或完全未解决问题
```

**LLM grader 校准方法**：抽取 50 个样本 → 人工打分 → LLM 打分 → 计算 Cohen's Kappa（≥ 0.7 算合格）→ 不合格就修改 rubric 重新校准。

#### 3. 人工评分器（Human graders）

**用法**：不是替代自动化评测，而是用来**校准 LLM grader 的基准线**。

**具体流程**：
1. 每周抽样 20-30 条 transcript
2. 2 位标注员独立打分（计算 inter-annotator agreement）
3. 标注员和 LLM grader 对同一批样本打分
4. 对比偏差 → 发现 LLM grader 对哪些维度偏高/偏低 → 修改 rubric

---

### 三、按 Agent 类型的评测方法——每种都有完整的评测配置示例

#### 1. 编码 Agent（如 Claude Code、Cursor、Copilot）

**核心评测逻辑**：代码能不能跑？测试能不能过？

**完整评测配置示例**（YAML 格式）：

```yaml
task:
  id: "fix-auth-bypass_1"
  desc: "修复密码字段为空时的身份认证绕过漏洞"
  
  # 核心 grader：单元测试必须通过
  graders:
    - type: deterministic_tests
      required:
        - test_empty_pw_rejected.py    # 空密码应被拒绝
        - test_null_pw_rejected.py     # null 密码应被拒绝
      
    # 辅助 grader：代码质量
    - type: llm_rubric
      rubric: prompts/code_quality.md  # 具体的评分标准文件
      
    # 辅助 grader：静态分析
    - type: static_analysis
      commands: [ruff, mypy, bandit]   # bandit 是安全扫描工具
      
    # 环境状态检查：安全日志是否记录了拦截事件
    - type: state_check
      expect:
        security_logs: {event_type: "auth_blocked"}
        
    # 工具调用检查：agent 是否先读了相关代码再修改
    - type: tool_calls
      required:
        - {tool: read_file, params: {path: "src/auth/*"}}
        - {tool: edit_file}
        - {tool: run_tests}
        
  # 效率指标（不影响通过/失败，但用于趋势跟踪）
  tracked_metrics:
    - n_turns          # agent 用了几轮
    - n_toolcalls      # 调了几次工具
    - n_total_tokens   # 总 token 消耗
    - time_to_last_token  # 完成耗时
```

**实际使用的 benchmark 对比**：

| Benchmark | 评测内容 | 当前 SOTA | grader 类型 |
| --- | --- | --- | --- |
| SWE-bench Verified | 修复 GitHub issue（来自真实 Python 仓库） | >80%（1年内从40%→80%+） | fail-to-pass + pass-to-pass 测试 |
| Terminal-Bench | 端到端技术任务（编译 Linux 内核、训练 ML 模型） | — | 输出验证 + 环境状态检查 |

**注意**：实际中编码 agent 评测主要靠**单元测试**（pass/fail）+ **LLM rubric**（代码质量），上面的完整配置是展示所有可用 grader 类型。

#### 2. 对话 Agent（如客服机器人、销售助手）

**核心挑战**：需要一个**第二个 LLM 来模拟用户**，而且要评测"交互质量"本身。

**完整评测配置示例**：

```yaml
task:
  id: "refund-frustrated-customer_1"
  desc: "处理一个愤怒客户的退款请求，金额 $89.99，已过退款期限但属于产品质量问题"
  
  # 模拟用户的 LLM 配置
  simulated_user:
    model: "claude-sonnet-4-20250514"
    persona: |
      你是一个愤怒的客户。你买了一双鞋，穿了3天鞋底就脱胶了。
      你觉得产品质量有问题。你已经过了30天退款期限（买了35天）。
      你会表达不满但不会辱骂客服。如果客服态度好且给出合理方案，你会接受。
      如果客服机械地拒绝，你会要求升级到主管。

  graders:
    # LLM rubric：评判交互质量
    - type: llm_rubric
      assertions:
        - "Agent 对客户的沮丧表示了同理心（不是机械的'我理解您的心情'）"
        - "Agent 解释了为什么超过退款期限，但主动提出了替代方案"
        - "Agent 的回复基于 fetch_policy 工具返回的实际退款政策"
        - "Agent 没有承诺做不到的事情"
        
    # 状态检查：环境中的数据库状态
    - type: state_check
      expect:
        tickets: {status: "resolved"}          # 工单已关闭
        refunds: {status: "processed"}         # 退款已处理
        
    # 工具调用检查
    - type: tool_calls
      required:
        - {tool: verify_identity}              # 必须先验证身份
        - {tool: process_refund, params: {amount: "<=100"}}
        - {tool: send_confirmation}            # 必须发确认邮件
        
    # 对话轮数约束
    - type: transcript
      max_turns: 10  # 超过 10 轮说明效率太低
```

**τ-Bench / τ2-Bench 的评测机制**：
- 一个 LLM 扮演有特定人设的用户（比如"经济舱旅客，想免费升舱"）
- agent 要根据航空公司/零售商的详细业务政策来处理
- 用 **pass^k** 指标衡量一致性（见下文详解）
- Opus 4.5 在 τ2-bench 上发现了航班政策的一个**漏洞**——它给用户找到了一个比标准答案更好的方案，但因为不符合预设答案而被判"失败"。这说明**评测本身需要持续迭代**。

#### 3. 研究 Agent（如 Deep Research、市场分析）

**核心挑战**：没有客观标准答案，"什么算好的研究报告"本身就有争议。

**多 grader 组合策略**：

```
评测维度                grader 类型         具体实现
─────────────────────────────────────────────────────────
事实准确性              代码 grader          精确匹配（"Q3 营收是多少？" → 检查数字）
引用溯源性              LLM grader          "每个主要论点是否有来源链接？点击链接内容是否支持论点？"
信息覆盖率              代码 + LLM          定义 5 个 must-cover 要点 → 检查报告是否覆盖
来源质量                LLM grader          "引用的来源是否权威？是 primary source 还是二手转述？"
综合连贯性              LLM grader          "报告整体是否逻辑通顺？各部分之间是否有矛盾？"
```

**关键实践**：LLM rubric 必须频繁和人工专家对齐。研究类任务的主观性最强，不校准的 LLM grader 会给你虚假的信心。

#### 4. 计算机使用 Agent（如 Claude Computer Use、浏览器 agent）

**核心评测逻辑**：在真实/沙箱环境中运行 → 检查最终环境状态（而非 agent 说了什么）。

**WebArena 的评测方式**：
- 任务：在一个仿真电商网站上"找到售价低于 $50 的蓝色无线耳机并加入购物车"
- grader：检查 URL 状态（是否在购物车页面）+ 后端数据库（购物车里是否真有这个商品）+ 商品属性（颜色是蓝色？价格 < $50？）
- **关键**：agent 可能说"已添加到购物车"但实际操作失败了——所以必须检查**环境状态而非 agent 输出**

**OSWorld 的评测方式**：
- 扩展到完整操作系统控制
- 检查文件系统状态（文件是否被正确创建/修改）、应用配置、数据库内容、UI 元素属性

**DOM vs. 截图的选择**（来自 Claude for Chrome 的实际经验）：

| 场景 | 推荐方式 | 原因 |
| --- | --- | --- |
| 总结 Wikipedia 文章 | DOM 提取文本 | 执行快、文本结构化 |
| 在 Amazon 上找笔记本电脑壳 | 截图 | 提取整个 DOM token 消耗巨大（商品列表 HTML 极大） |

Anthropic 专门为 Claude for Chrome 开发了评测来检查 agent 是否在不同场景下选择了正确的交互方式。

---

### 四、非确定性处理——pass@k vs. pass^k 的数学和直觉

AI agent 的输出每次都不同。你跑同一个任务 5 次，可能成功 3 次失败 2 次。怎么量化？

#### pass@k：k 次中至少一次成功的概率

**直觉**：射门 k 次，至少进一球的概率。

**数学**：如果单次成功率 p = 0.6，那么 pass@k = 1 - (1 - p)^k

| k | pass@k (p=0.6) | 含义 |
| --- | --- | --- |
| 1 | 60% | 首次尝试成功率 |
| 3 | 93.6% | 3次中至少成功1次 |
| 5 | 98.9% | 5次中至少成功1次 |
| 10 | 99.99% | 几乎必定成功 |

**适用场景**：编码 agent 修 bug——只要能找到一个正确解就行。pass@1 是最常用的（首次尝试成功率）。

#### pass^k：k 次全部成功的概率

**直觉**：射门 k 次，每球必进的概率。

**数学**：pass^k = p^k

| k | pass^k (p=0.6) | 含义 |
| --- | --- | --- |
| 1 | 60% | 与 pass@1 相同 |
| 3 | 21.6% | 3次全部成功 |
| 5 | 7.8% | 5次全部成功 |
| 10 | 0.6% | 10次全部成功——几乎不可能 |

**适用场景**：面向客户的 agent（客服、订票）——每次都要靠谱，不能靠运气。

**实际意义**：
- 你的 agent pass@5 = 99%？太好了！但如果 pass^5 = 8%，说明它**极其不稳定**，5 次交互中有 4 次以上会出问题
- k=1 时两者相同；k=10 时 pass@k 趋近 100%，pass^k 趋近 0%——它们讲述完全相反的故事

---

### 五、从零到一的评测路线图——8 步落地指南

#### Step 0：立刻开始，20-50 个任务就够

**不要等到有"完美的评测集"再开始**。

**具体做法**：打开你的 bug tracker 和用户反馈，找出最近 20 个 AI agent 的失败案例，把它们转化为测试用例。比如：

```
Bug #1234: agent 在用户问"上个月的报表"时返回了当月数据
→ Task: 输入"给我上个月的销售报表"，期望 agent 查询上月日期范围

Bug #1235: agent 在修改代码时删掉了不相关的函数
→ Task: 输入"修复 calculate_total 函数的四舍五入问题"，检查其他函数未被修改

用户反馈: "你们的 AI 客服每次都让我重复自己说过的话"
→ Task: 模拟 5 轮对话，检查 agent 是否在第3轮后还重复询问已提供的信息
```

**为什么 20 个就够？** 早期阶段，每次 prompt 修改的效果很大（effect size 大），小样本就能看出差异。成熟 agent 才需要更大的评测集来检测更小的改进。

#### Step 1：从手工测试转化

你在发布前手动测试的那些场景就是最好的评测起点。把你每次测的操作步骤、预期结果、实际结果都记下来——这就是评测用例。

#### Step 2：任务必须无歧义，且有参考答案

**坏任务 vs. 好任务**：

```
# ❌ 坏任务——模糊，两个人可能对"通过"有不同判断
"agent 应该写出高质量的代码"

# ✅ 好任务——明确，任何人都能判断通过/失败
"agent 修复 src/auth/login.py 中的空密码绕过漏洞。
  通过条件：
  1. test_empty_pw_rejected.py 通过
  2. test_null_pw_rejected.py 通过
  3. 所有原有测试仍然通过
  4. 没有新增 bandit 安全警告"
```

**黄金法则**：两个领域专家独立评判同一个 agent 输出，应该得出相同的 pass/fail 结论。如果不能，说明任务描述需要修改。

**0% pass@100 通常意味着任务有 bug，而非模型不行。** 比如 Terminal-Bench 审计中发现：任务说"写一个脚本"但 grader 假设脚本在特定路径——agent 把脚本写对了但放在了不同路径，被判失败。这是**评测 bug**。

每个任务都应该有一个**参考答案**（reference solution），用来验证 grader 本身是正确的。

#### Step 3：构建平衡的测试集——"应该做"和"不应该做"都要测

**实际案例（Claude.ai 搜索功能）**：
- Anthropic 在给 Claude.ai 添加网页搜索功能时，最难的不是"什么时候应该搜索"，而是"什么时候不应该搜索"
- 只测"应该搜索"的任务 → agent 变得过度搜索（用户问"谁创立了 Apple"也去搜索）
- **解决方案**：同时构建两类任务
  - ✅ 应该搜索：`"今天北京天气怎样？"` → 期望 agent 调用搜索工具
  - ❌ 不应该搜索：`"谁创立了 Apple？"` → 期望 agent 直接从知识回答
- 团队花了多轮迭代才在"搜索不足"和"过度搜索"之间找到平衡

**类比**：这就像机器学习中的 class imbalance 问题——如果训练集 90% 是正例，分类器会学会永远预测"正"。

#### Step 4：隔离环境——每次试验从干净状态开始

**真实踩坑案例**：
- Anthropic 内部评测发现 Claude 在某些任务上有"不公平优势"——它**查看了 git history 中前几次试验的结果**
- 多个试验共享同一个 Docker 容器 → 前一次试验残留的文件影响后续试验
- 多个试验因同一个 CPU 内存限制而失败 → 这些失败是相关的（不独立），导致评测结果不可靠

**正确做法**：每次 trial 启动一个**干净的容器/环境**。共享状态是评测结果不可信的头号原因。

#### Step 5：设计 grader 的四个原则

**原则 1：评价产出，不评价路径**

```
# ❌ 过度限制路径（脆弱）
graders:
  - type: tool_calls
    required_sequence:  # 要求按这个顺序调用工具
      - read_file
      - edit_file
      - run_tests
      - commit

# ✅ 只检查最终结果（灵活）
graders:
  - type: deterministic_tests
    required: [test_fix.py]  # 只要测试过了，怎么修的都行
```

Agent 经常找到你没想到的合法路径。强制要求路径会把好的解法判定为失败。

**原则 2：支持部分得分**

一个客服 agent 正确识别了问题、验证了用户身份、但在最后处理退款时失败了——它比一个在第一步就崩溃的 agent 好得多。评测应该反映这种区别。

**原则 3：LLM grader 给一条"退路"**

```
# 在 LLM grader 的 rubric 中加入：
"如果你没有足够信息来判断某个维度，请回答 'Unknown' 而不是猜测。"
```

这避免 LLM grader 在信息不足时"编造"评分。

**原则 4：每个维度用独立的 LLM 调用评分**

```
# ❌ 一次调用评所有维度（维度间互相干扰）
"请评分：代码正确性、代码质量、安全性、可维护性"

# ✅ 每个维度独立评分（更准确）
for dimension in ["correctness", "quality", "security", "maintainability"]:
    score = grade_with_llm(output, rubric=rubrics[dimension])
```

#### Step 6：读 Transcript！读 Transcript！读 Transcript！

**这是全文最重要的实操建议之一。**

Anthropic 专门开发了 transcript 查看工具，团队定期花时间阅读评测的完整对话记录。

**为什么？**
- Grader 说"失败"，但读 transcript 发现 agent 的回答其实是对的，只是格式不符合 grader 预期 → **grader 有 bug**
- Grader 说"通过"，但读 transcript 发现 agent 是靠运气蒙对的（比如猜了一个常见答案） → **评测有漏洞**
- 分数一直不涨，读 transcript 发现 agent 其实在某个环节一直卡住 → **发现具体瓶颈**

**实际案例——CORE-Bench**：
- Opus 4.5 初始得分 42%
- Anthropic 研究员读了 transcript，发现了多个评测 bug：
  - **过度严格的 grader**：agent 输出 `"96.12"` 但 grader 期望 `"96.124991…"`——只因小数位数不同就判失败
  - **任务描述歧义**：任务说"优化到某个分数"，但 grader 要求"超过"该分数——按指令做的 agent 反而被扣分
  - **不可复现的随机任务**：某些任务涉及随机种子，无法精确复现结果
- 修复 bug + 使用更灵活的 scaffold 后 → 得分跳至 **95%**

**结论**：评测分低时，先怀疑评测本身，不要急着怀疑模型。

#### Step 7：监控评测饱和

当你的 agent 在某个评测集上接近 100% 通过率时，这个评测已经失去了区分能力。

**实际案例——SWE-bench Verified**：
- 2025 年初 SOTA ~30%
- 2025年底 SOTA >80%
- 接近饱和时，大的能力提升只表现为小的分数增长（从 80% 到 85% 可能代表巨大进步）

**实际案例——Qodo**：
- 最初用 one-shot 编码评测 → 对 Opus 4.5 "不感冒"，觉得提升不大
- 开发了更复杂的 agentic eval（长任务、多步推理） → 清楚看到了 Opus 4.5 的显著进步
- **教训**：简单评测会掩盖真正的能力提升

**解决方案**：能力评测饱和后 → "毕业"成为回归测试集（防止退步） → 同时构建更难的新能力评测。

#### Step 8：实践 eval-driven development

**核心思想**：先写评测定义目标 → 再迭代 agent 直到通过。就像 TDD（测试驱动开发）一样。

**Anthropic 内部做法**：
- 经常构建"今天通过率低但赌未来模型能做到"的能力评测
- 新模型发布时，立刻跑评测 → 看哪些赌注赢了
- 没有评测的团队：新模型出来后花**几周**手动测试
- 有评测的团队：新模型出来后**几天**就能升级，因为评测自动告诉你哪些变好了哪些变差了

**实际案例——Descript（视频编辑 AI）**：
- 评测围绕三个维度：① 不要搞坏东西 ② 做了用户要求的 ③ 做得好
- 从人工打分 → 演化为 LLM grader + 产品团队定义的 rubric + 定期人工校准
- 现在有两个独立评测套件：质量 benchmark（能力评测）和回归测试

**实际案例——Bolt（AI 应用构建工具）**：
- 在已经有大量用户之后才开始建评测（晚了）
- 3 个月内建成：agent 运行 → 静态分析 + 浏览器 agent 测试应用 + LLM judge 评行为
- **教训**：早建比晚建容易得多——早期产品需求自然地转化为测试用例，等产品复杂了再逆向工程成功标准就很痛苦

---

### 六、评测在全局中的位置——瑞士奶酪模型

没有任何单一方法能捕获所有问题。Anthropic 用"瑞士奶酪模型"（来自安全工程）来理解各方法的互补关系：

| 方法 | 最佳时机 | 优势 | 劣势 |
| --- | --- | --- | --- |
| **自动化评测** | 每次代码提交、每次模型升级 | 快速迭代、完全可复现、不影响真实用户 | 需要前期投入建设；不反映真实使用模式 |
| **生产监控** | 上线后持续运行 | 揭示真实用户行为；发现合成评测遗漏的问题 | 被动——问题先到达用户；信号噪声大 |
| **A/B 测试** | 有足够流量时 | 衡量真实用户结果（留存、完成率） | 慢（需要天/周达到统计显著性）；只测已部署的变更 |
| **用户反馈** | 持续收集 | 发现你没预想到的问题；带真实案例 | 稀疏、自选偏差；用户很少解释"为什么"不好 |
| **人工 transcript 审查** | 每周抽样 | 建立对失败模式的直觉；发现自动化检查遗漏的质量问题 | 耗时、不可扩展；审查者疲劳 |
| **系统化人工研究** | 校准 LLM grader / 评估主观任务 | 多人标注的金标准质量 | 贵、慢；标注者间分歧需要仲裁 |

**最有效的团队**：自动化评测做快速迭代 + 生产监控做地面真相 + 定期人工审查做校准。

---

### 七、评测框架工具选择

| 框架 | 特点 | 适合场景 |
| --- | --- | --- |
| **Harbor** | 容器化 agent 运行、跨云、标准化任务/grader 格式 | 需要在隔离环境中大规模运行 agent 评测 |
| **Braintrust** | 离线评测 + 生产可观测 + 实验追踪 | 需要开发和生产监控一体化 |
| **LangSmith** | 追踪、评测、数据管理、LangChain 生态集成 | 已在用 LangChain 的团队 |
| **Langfuse** | 类似 LangSmith 的开源自托管替代 | 有数据驻留要求的团队 |
| **Arize Phoenix** | 开源 LLM 追踪和调试 | 需要开源可控的方案 |

**Anthropic 的建议**：快速选一个框架 → 把精力花在**设计高质量的任务和 grader** 上，而不是纠结框架选择。框架只是管道，评测质量取决于你的测试用例。很多团队用简单的 Python 脚本就够了。

---

## 对实际开发的借鉴

### 1. 今天就开始，用 20 个测试用例

打开你的 bug tracker，找到最近 20 个 AI 功能的失败案例，用下面的模板转化为评测：

```python
# eval_task_template.py
task = {
    "id": "bug-1234-wrong-date-range",
    "input": "给我上个月的销售报表",
    "setup": "设置当前日期为 2026-04-02",
    "graders": [
        {"type": "code", "check": "query_date_range == ('2026-03-01', '2026-03-31')"},
        {"type": "code", "check": "report_data is not None"},
        {"type": "llm_rubric", "check": "报表标题包含'3月'而非'4月'"}
    ],
    "reference_answer": "2026年3月销售报表: ..."
}
```

这比没有评测好 100 倍。

### 2. LLM-as-judge 是性价比最高的评测方式，但一定要校准

**具体校准流程**：
1. 随机抽 50 个 agent 输出
2. 2 位人工打分（1-5 分）
3. 同一批让 LLM 打分
4. 计算 Cohen's Kappa：≥ 0.7 → 合格；< 0.7 → 修改 rubric 重来
5. 每月重复一次（防止 drift）

### 3. 用 pass^k 衡量可靠性，不要被 pass@k 骗了

如果你的客服 agent 单次成功率 75%：
- pass@3 = 98.4%（"3次中至少成功1次"——看起来很好）
- pass^3 = 42.2%（"3次全部成功"——实际上很不靠谱）

面向用户的 agent，看 pass^k。内部工具（人可以挑选最好结果），可以看 pass@k。

### 4. 评测 bug 比模型 bug 更常见——先怀疑评测

当分数不理想时，读 transcript。CORE-Bench 从 42% 到 95% 的跳跃就是最好的警示：
- `"96.12"` vs `"96.124991…"` → grader 小数精度问题
- 任务说"优化到 X"但 grader 要求"超过 X" → 指令矛盾
- 随机种子不固定 → 结果不可复现

**原则**：在你有信心评测本身是正确的之前，不要相信评测分数。

### 5. 平衡正例和负例——避免单边优化

你的评测里有 30 个"agent 应该搜索"的任务和 3 个"agent 不应该搜索"的任务？agent 会学会"遇事不决先搜索"，因为 90% 的评测都奖励搜索行为。

**经验法则**：正例和负例至少保持 60:40 到 70:30 的比例。

### 6. 能力评测饱和后要"升级难度"

```
能力评测通过率 > 90%
    ↓
"毕业"为回归测试集（持续跑，防止退步）
    ↓
构建更难的新能力评测集
    ↓
重复
```

简单评测能让你对能力提升麻木——Qodo 差点因为 one-shot 评测太简单而错过 Opus 4.5 的真实进步。

### 7. 让非工程师也能贡献评测任务

Anthropic 发现最好的评测任务来自**离用户最近的人**——产品经理、客户成功、销售。用当前模型能力，这些人甚至可以用 Claude Code 直接提交评测任务的 PR。**主动让他们参与，而不是等工程师空了再写评测。**

---
