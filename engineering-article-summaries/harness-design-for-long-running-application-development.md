# Harness Design for Long-Running Application Development

> 原文链接：[https://www.anthropic.com/engineering/harness-design-long-running-apps](https://www.anthropic.com/engineering/harness-design-long-running-apps)
> 作者：Prithvi Rajasekaran（Anthropic Labs 团队）

## 文章内容详细总结

本文系统探讨了如何设计 harness（编排系统）以支持 Claude 进行长时间（数小时）、复杂的自主全栈应用开发。核心灵感来自 GAN（生成对抗网络）：用 generator（生成器）和 evaluator（评价器）的对抗反馈循环来持续提升产出质量。文章分为两大部分：前端设计中的主观质量评估，以及全栈开发中的多 agent 协作架构。

### 两大关键失败模式

1. **上下文焦虑（Context Anxiety）**：模型在上下文窗口接近填满时会提前"收工"，试图赶在窗口耗尽前完成任务。compaction（上下文压缩）不够用，因为模型仍感知到"快满了"。解决方案是**上下文重置**——清空窗口、启动新 agent，通过结构化 handoff 文件传递状态。Sonnet 4.5 受此问题严重影响，Opus 4.5 则大幅减轻（可以去掉重置）。

2. **自评偏差（Self-evaluation Bias）**：agent 评价自己的产出时系统性偏乐观，即使产出质量明显平庸也会给高分。分离"做事"和"评判"两个角色后，评判者更容易被调教为严格/怀疑态度。

### 前端设计：将主观审美变成可评分的标准

- **四维评分体系**：
  - **Design Quality（设计质量）**：颜色、字体、布局、图像是否形成统一的整体风格和身份感。
  - **Originality（原创性）**：是否有自定义的创意决策，还是只用了模板和默认组件。明确惩罚"AI 烂活"模式（如紫色渐变 + 白色卡片）。
  - **Craft（工艺）**：字体层次、间距一致性、色彩和谐、对比度等技术执行。
  - **Functionality（功能性）**：可用性——用户能否理解界面、找到主要操作、完成任务。
- **权重分配**：Design Quality 和 Originality 权重高于 Craft 和 Functionality，因为后者 Claude 已默认做得不错。
- **评价器使用 Playwright MCP**：评价器不是看截图打分，而是通过 Playwright 实际与页面交互（导航、点击、截图），然后再评分和撰写详细批评意见。
- **反馈循环**：5-15 轮迭代，每轮 generator 根据 evaluator 的反馈改进或彻底转向。某个荷兰艺术博物馆案例中，第 10 轮 generator 彻底重构为 3D 空间体验（CSS 透视渲染的棋盘地板画廊），这种创意跳跃在单次生成中从未出现。
- **发现**：评分标准的措辞本身就影响产出方向——例如"最好的设计是博物馆级别"导致了特定的视觉风格收敛。

### 全栈开发：三 Agent 协作架构

- **Planner（规划者）**：将 1-4 句话的用户 prompt 扩展为完整产品 spec，刻意保持高层次（产品背景 + 高层技术设计），避免过早指定实现细节以防错误级联。被指示寻找机会将 AI 功能编入 spec。
- **Generator（生成器）**：按 sprint 逐个实现 spec 中的功能（React + Vite + FastAPI + SQLite/PostgreSQL 技术栈），每个 sprint 结束时自评后交给 QA。使用 git 做版本控制。
- **Evaluator（评价器）**：使用 Playwright MCP 像真实用户一样点击、测试 UI 功能、API 端点和数据库状态。对每个 sprint 按评分标准打分，任何维度低于阈值则 sprint 失败并给出具体反馈。
- **Sprint 合同机制**：generator 和 evaluator 在每个 sprint 开始前协商"完成定义"，包括具体实现内容和可测试的验收标准，确保双方对齐。
- **通信方式**：agent 间通过文件通信——一方写文件，另一方读取并回应。

### 实验对比与迭代

- **Solo vs. Harness（复古游戏制作器）**：Solo 运行 20 分钟/$9，harness 运行 6 小时/$200（20 倍贵）。Solo 产出的游戏核心功能损坏（实体不响应输入），harness 产出功能完整（可操作角色、AI 辅助关卡设计等），差异立竿见影。
- **Evaluator 的具体发现示例**：如"矩形填充工具只在拖拽起止点放置瓷砖而不是填充区域"、"DELETE 键处理器需要同时设置 selection 和 selectedEntityId 但点击实体只设置后者"、"PUT /frames/reorder 路由定义在 /{frame_id} 之后导致 422 错误"——精确到代码行和根因。
- **Evaluator 调优困难**：初始状态下 Claude 是差劲的 QA，会发现问题后自我说服"不严重"然后通过。需要多轮读日志 → 找分歧 → 更新 prompt 的循环来校准。

### 模型升级后简化 Harness

- **去掉 Sprint 结构**：Opus 4.6 能力提升后，单 agent 能自主规划和持续工作超 2 小时，不再需要 sprint 分解。
- **Evaluator 变为单次最终评估**：对于模型能力范围内的任务，evaluator 成为多余开销；但对处于能力边界的功能，evaluator 仍能发现实际 bug（如音频录制是 stub、clip 不能拖动调整等）。
- **DAW（音频工作站）案例**：用一句话 prompt 生成浏览器内 DAW，约 4 小时/$125，产出包含工作编排视图、混音器、传输控制，且内置 AI agent 可通过自然语言完成曲目编排。

### 关键洞察

- 每个 harness 组件都编码了对"模型不能独立完成什么"的假设，这些假设需要持续验证——可能已经过时。
- 新模型发布时应重新审视 harness，去掉不再必要的结构，加入能利用新能力的组件。
- Harness 的有趣组合空间不会随模型改进而缩小，只是移动了，AI 工程师的工作是持续发现新的有效组合。

## 对实际开发的借鉴

1. **GAN 思维适用于所有 AI 辅助开发**：不要让 AI 既写代码又评审自己——用"生成器+评估器"分离模式。例如让一个 Claude 实现功能，另一个独立审查，就像 code review 流程的自动化。

2. **Planner 解决"开着飞机修引擎"问题**：对于大型重构或迁移任务，先让 AI 生成完整计划文档，人工审核后再执行。避免 AI 在实现过程中偏离目标或遗漏关键步骤。

3. **Feature list JSON 是可复用的模式**：将需求分解为结构化的功能清单（带状态追踪），不仅适用于 AI agent，也适用于日常项目管理。AI 可以生成初始清单，人类审核和调整优先级。

4. **评估器的质量决定了系统上限**：如果你的自动化测试不够好，AI 就无法有效自我迭代。投资于高质量的评估基础设施（测试覆盖率、视觉回归测试、性能基准）比优化 prompt 更有长期价值。

5. **分阶段增加自主权**：不要一开始就让 AI 全自动完成整个功能。先让它规划 → 你审核 → 它实现单个模块 → 你验收 → 逐步扩大范围。这种渐进式信任建立比"全自动或全手动"更实用。

---
