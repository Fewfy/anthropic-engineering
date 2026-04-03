# Claude Code Best Practices

> 原文链接：[https://www.anthropic.com/engineering/claude-code-best-practices](https://www.anthropic.com/engineering/claude-code-best-practices)（现已重定向至 [https://code.claude.com/docs/en/best-practices](https://code.claude.com/docs/en/best-practices)）
> 作者：Anthropic 工程团队（2025年4月18日发布）

## 文章内容详细总结

本文是 Claude Code 使用的全面最佳实践指南，涵盖从环境配置到大规模自动化的完整工作流。核心主题围绕一个关键约束：**Claude 的上下文窗口（context window）是最需要管理的稀缺资源**。

### 核心约束：上下文窗口

- 上下文窗口容纳整个对话：每条消息、每个读取的文件、每个命令输出。
- 单次调试或代码探索可能消耗数万 token。
- **上下文填满时 LLM 性能下降**——会"遗忘"早期指令或犯更多错误。

### 七大实践领域

#### 1. 给 Claude 自我验证的能力（最高杠杆）

- 提供测试、截图或预期输出，让 Claude 可以自检。
- 没有明确成功标准时，Claude 可能产生"看起来对但实际不工作"的代码，你成为唯一的反馈回路。
- UI 变更可通过 Claude in Chrome 扩展验证——自动打开浏览器、测试 UI、迭代。
- 验证也可以是测试套件、linter、检查输出的 bash 命令。

#### 2. 先探索、再计划、再编码

四阶段工作流：
1. **Explore**：进入 Plan Mode，Claude 读文件但不做修改
2. **Plan**：让 Claude 制定详细实现计划，可按 `Ctrl+G` 在编辑器中直接修改计划
3. **Implement**：切回 Normal Mode 执行
4. **Commit**：让 Claude 提交并创建 PR

> 如果你能用一句话描述 diff，就跳过计划阶段。

#### 3. 提供精确上下文

- 用 `@` 引用文件而非描述文件位置
- 直接粘贴图片（拖拽或复制粘贴）
- 给 URL 让 Claude 查阅文档
- 用 `cat error.log | claude` 管道传入数据
- **反面案例** vs. **正面案例**对比：
  - ❌ "修复登录 bug"
  - ✅ "用户报告说 session 超时后登录失败。检查 src/auth/ 的 token 刷新逻辑。写一个能重现问题的失败测试，然后修复"

#### 4. 配置环境

**CLAUDE.md 文件**：
- 用 `/init` 生成初始文件，然后逐步精练
- 只包含 Claude 无法从代码推断的信息（bash 命令、代码风格偏好、测试指令、仓库规范）
- 不要包含：标准语言约定、详细 API 文档（链接即可）、频繁变化的信息
- 如果 CLAUDE.md 太长，Claude 会忽略重要规则——像代码一样维护，定期修剪
- 可用 `@path/to/import` 语法导入其他文件
- 放置层级：`~/.claude/CLAUDE.md`（全局）→ 项目根 → 父目录 → 子目录

**权限配置**：
- Auto mode：分类器模型审核命令，仅阻止风险操作
- 权限白名单：允许已知安全的特定工具
- 沙箱：OS 级隔离

**Skills**：在 `.claude/skills/` 创建 `SKILL.md` 文件，Claude 按需加载而非每次都加载

**Hooks**：确定性脚本，在 Claude 工作流特定节点自动运行（如每次编辑后运行 eslint）。与 CLAUDE.md 指令不同，hooks 是"保证执行"的。

**子 agent**：在 `.claude/agents/` 定义专门助手，有独立上下文和工具集。

#### 5. 有效沟通

- 像问高级工程师一样问问题（"日志系统怎么工作？""这段代码为什么调 foo() 而不是 bar()？"）
- **让 Claude 面试你**：对大功能，让 Claude 用 `AskUserQuestion` 工具提问，覆盖技术实现、UX、边缘案例、权衡。生成完整 spec 后，启动新 session 执行。

#### 6. 管理会话

- **尽早纠偏**：`Esc` 停止、`Esc+Esc` 回退、`/rewind` 恢复检查点、`/clear` 清除上下文
- **如果纠正 Claude 超过两次同一问题**，上下文已被失败方法污染——`/clear` 后用更好的 prompt 重新开始
- **积极管理上下文**：`/clear` 切换任务、`/compact <指令>` 手动压缩、`/btw` 进行不进入历史的快速提问
- **用子 agent 做调研**：子 agent 在独立上下文中探索，返回摘要，不污染主对话
- **检查点**：每个操作自动创建检查点，可恢复对话、代码或两者。支持跨 session 持久化。
- **恢复对话**：`claude --continue` 继续最近对话，`claude --resume` 选择历史 session

#### 7. 自动化与扩展

- **非交互模式**：`claude -p "prompt"` 用于 CI、pre-commit hooks、脚本
- **多 session 并行**：Desktop app、Web、Agent teams 三种方式
- **Writer/Reviewer 模式**：一个 Claude 写代码，另一个 review
- **Fan out**：循环调用 `claude -p` 处理文件列表，用 `--allowedTools` 限制权限
- **Auto mode**：`claude --permission-mode auto -p "fix all lint errors"` 无人值守运行

### 五大常见失败模式

1. **厨房水槽 session**：混合不相关任务 → `/clear`
2. **反复纠正**：失败方法堆积 → `/clear` + 更好的初始 prompt
3. **过长的 CLAUDE.md**：重要规则被噪声淹没 → 精简或转为 hook
4. **信任-验证间隙**：看起来合理但未处理边缘案例 → 始终提供验证
5. **无限探索**：无范围限制的调研填满上下文 → 用子 agent 或限定范围

## 对实际开发的借鉴

1. **"给 AI 自检能力"是最高优先级**：在任何 AI 辅助开发场景中，确保 AI 可以运行测试、查看错误、检查输出。没有反馈回路的 AI 就像闭眼编程——看起来写了很多代码但很可能不能用。

2. **CLAUDE.md 模式适用于所有 AI 工具**：不管你用哪个 AI 编码助手，在项目根目录维护一个"AI 指南"文件（编码规范、常用命令、架构决策、常见陷阱）。这比在每次对话中重复说明要高效得多。

3. **`/clear` 思维——知道何时重新开始**：当 AI 反复犯错且纠正不见效时，不要继续在当前对话中修补。清空上下文，用包含了你学到的教训的新 prompt 重新开始。一个好的新 prompt 几乎总是胜过一个长且杂乱的对话。

4. **Plan Mode → Implement 的两阶段工作流**：对复杂任务，先让 AI 生成计划（不做修改），你审核计划后再让它执行。这避免了 AI 在错误方向上跑太远，也给你提前审查架构决策的机会。

5. **子 agent 做调研，主对话做实现**：当需要 AI 了解一个它不熟悉的代码模块时，让它用子 agent 去调研，只返回摘要。这保持了主对话的干净，避免了上下文被大量文件内容淹没。

6. **非交互模式打通 AI 与 CI/CD**：`claude -p "prompt"` 的非交互模式意味着你可以在 pre-commit hook、CI pipeline、定时任务中使用 AI。例如：每次 PR 自动跑 AI 代码审查、每天自动检查依赖安全性、提交前自动修复 lint 错误。

7. **Writer/Reviewer 模式提升代码质量**：用一个 AI session 写代码，另一个独立的 AI session 审查——因为审查者没有写代码时的"锚定效应"，能更客观地发现问题。

---
