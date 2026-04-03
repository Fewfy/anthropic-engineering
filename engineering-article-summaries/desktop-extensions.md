# Desktop Extensions: One-Click MCP Server Installation for Claude Desktop

> 原文链接：[https://www.anthropic.com/engineering/desktop-extensions](https://www.anthropic.com/engineering/desktop-extensions)
> 作者：Anthropic 工程团队

## 文章内容详细总结

本文介绍了 Desktop Extensions（`.mcpb` 文件），一种将 MCP server 打包为一键安装包的新格式，解决了 MCP server 安装过于复杂的问题。

### 解决的核心问题

MCP server 虽然强大（访问本地应用、私有数据、开发工具），但安装门槛极高：需要 Node.js/Python 等运行时、手动编辑 JSON 配置、处理依赖冲突、无发现机制（需搜索 GitHub）、手动更新。这使得 MCP server 基本只对技术用户可用。

### 方案：Desktop Extensions（.mcpb）

- 将整个 MCP server（包括所有依赖）打包为单个 ZIP 归档。
- 安装过程：下载 `.mcpb` → 双击 → 点击 "Install"。无需终端、配置文件或依赖解决。

### 技术架构

- `.mcpb` 文件结构：`manifest.json`（必须）+ `server/`（服务器文件）+ `dependencies/`（打包的依赖）+ `icon.png`（可选）。
- 支持 Node.js、Python 和原生二进制三种 server 类型。
- Claude Desktop 内置 Node.js 运行时，无需外部依赖。
- `manifest.json` 包含元数据、功能声明（tools/prompts）、用户配置定义、运行时要求。

### 用户配置机制

- 开发者在 manifest 中声明需要的用户输入（如 API 密钥、允许的目录）。
- Claude Desktop 自动生成配置 UI、验证输入、安全存储敏感值（OS 钥匙串）。
- 配置通过 `${user_config.key}` 模板变量传递给 server。

### 高级特性

- **跨平台支持**：manifest 中定义 `platforms` 对象为不同 OS 定制命令和环境变量。
- **动态配置**：`${__dirname}`（安装目录）、`${user_config.key}`、`${HOME}` 等模板变量。
- **自动更新**：扩展自动检查和安装更新。
- **扩展目录**：内置于 Claude Desktop 的策划目录，用户可一键浏览、搜索、安装。

### 企业安全

- Group Policy（Windows）和 MDM（macOS）支持。
- 可预装批准的扩展、封锁特定扩展/发布者、禁用扩展目录、部署私有扩展目录。

### 开源与生态

- 开源 MCPB 规范、打包工具链、参考实现、TypeScript 类型和 schema。
- 目标：开发者"打包一次，任何支持 MCPB 的应用都能运行"。

### 构建流程

```bash
npm install -g @anthropic-ai/mcpb
mcpb init     # 交互式生成 manifest.json
mcpb pack     # 打包为 .mcpb
```

- 可以拖入 Claude Desktop 的设置窗口测试。
- 用 Claude Code 构建扩展效果很好——附上 MCPB 规范和示例仓库的链接即可。

## 对实际开发的借鉴

1. **打包和分发是 MCP 生态的关键瓶颈**：如果你开发了 MCP server，把它打包成 `.mcpb` Desktop Extension 能让非技术用户也能使用。这是从"开发者工具"到"产品"的关键一步。

2. **用户配置应声明式定义**：不要让用户手动编辑 JSON 配置 API 密钥。在 manifest 中声明需要的配置项（类型、默认值、敏感标志），让宿主应用自动生成配置 UI 和安全存储。

3. **内嵌运行时消除"在我机器上能跑"问题**：如果你的工具依赖特定版本的 Node.js 或 Python，把运行时打包进去或依赖宿主应用提供的内嵌运行时。依赖用户系统环境的工具注定有安装问题。

4. **企业部署需要 MDM/Group Policy 支持**：如果你面向企业用户，从一开始就考虑集中管控——预装、封锁、私有扩展目录。这不是"以后再说"的功能，而是企业采购的前提。

5. **开源规范比私有生态更有生命力**：MCPB 规范开源意味着其他应用也可以支持这种格式。如果你在设计类似的扩展/插件系统，开源规范可以吸引更多开发者构建生态。

---
