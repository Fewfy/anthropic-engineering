# 桌面扩展：为 Claude Desktop 提供一键安装 MCP 服务器

* 文件扩展名更新

2025 年 9 月 11 日

Claude 桌面扩展现在使用 .mcpb（MCP Bundle）文件扩展名替代 .dxt。现有的 .dxt 扩展将继续工作，但我们建议开发者今后为新扩展使用 .mcpb。所有功能保持不变——这纯粹是命名约定的更新。

—

当我们去年发布模型上下文协议（MCP）时，我们看到开发者构建了令人惊叹的本地服务器，让 Claude 可以访问从文件系统到数据库的一切。但我们不断听到同样的反馈：安装太复杂了。用户需要开发者工具，必须手动编辑配置文件，经常卡在依赖问题上。

今天，我们推出桌面扩展——一种新的打包格式，使安装 MCP 服务器像点击一个按钮一样简单。

### 解决 MCP 安装问题

本地 MCP 服务器为 Claude Desktop 用户解锁了强大的功能。它们可以与本地应用交互、访问私有数据、与开发工具集成——同时将数据保留在用户的机器上。然而，当前的安装过程造成了显著的障碍：

- **需要开发者工具**：用户需要安装 Node.js、Python 或其他运行时
- **手动配置**：每个服务器都需要编辑 JSON 配置文件
- **依赖管理**：用户必须解决包冲突和版本不匹配
- **没有发现机制**：找到有用的 MCP 服务器需要搜索 GitHub
- **更新复杂**：保持服务器更新意味着手动重新安装

这些摩擦点意味着 MCP 服务器尽管功能强大，但对非技术用户来说基本上是不可访问的。

### 推出桌面扩展

桌面扩展（`.mcpb` 文件）通过将整个 MCP 服务器——包括所有依赖——打包到单个可安装包中来解决这些问题。以下是对用户的变化：

**之前：**

```
# 首先安装 Node.js
npm install -g @example/mcp-server
# 手动编辑 ~/.claude/claude_desktop_config.json
# 重启 Claude Desktop
# 希望它能工作
```

**之后：**

1. 下载一个 `.mcpb` 文件
2. 双击用 Claude Desktop 打开
3. 点击"安装"

就这样。不需要终端、不需要配置文件、不需要依赖冲突。

## 架构概述

桌面扩展是一个 zip 存档，包含本地 MCP 服务器以及一个 `manifest.json`，它描述了 Claude Desktop 和其他支持桌面扩展的应用需要知道的一切。

```
extension.mcpb (ZIP 存档)
├── manifest.json         # 扩展元数据和配置
├── server/               # MCP 服务器实现
│   └── [服务器文件]
├── dependencies/         # 所有必需的包/库
└── icon.png             # 可选：扩展图标

# 示例：Node.js 扩展
extension.mcpb
├── manifest.json         # 必需：扩展元数据和配置
├── server/               # 服务器文件
│   └── index.js          # 主入口点
├── node_modules/         # 打包的依赖
├── package.json          # 可选：NPM 包定义
└── icon.png              # 可选：扩展图标

# 示例：Python 扩展
extension.mcpb (ZIP 文件)
├── manifest.json         # 必需：扩展元数据和配置
├── server/               # 服务器文件
│   ├── main.py           # 主入口点
│   └── utils.py          # 附加模块
├── lib/                  # 打包的 Python 包
├── requirements.txt      # 可选：Python 依赖列表
└── icon.png              # 可选：扩展图标
```

桌面扩展中唯一必需的文件是 manifest.json。Claude Desktop 处理所有复杂性：

- **内置运行时**：我们随 Claude Desktop 一起发布 Node.js，消除外部依赖
- **自动更新**：当新版本可用时扩展自动更新
- **安全密钥**：API 密钥等敏感配置存储在操作系统密钥链中

清单包含人类可读的信息（如名称、描述或作者）、功能声明（工具、提示）、用户配置和运行时要求。大多数字段是可选的，因此最小版本相当短，尽管在实践中，我们期望所有三种支持的扩展类型（Node.js、Python 和经典二进制/可执行文件）都包含文件：

```json
{
  "mcpb_version": "0.1",                    // 此清单符合的 MCPB 规范版本
  "name": "my-extension",                   // 机器可读名称（用于 CLI、API）
  "version": "1.0.0",                       // 扩展的语义版本
  "description": "A simple MCP extension",  // 扩展功能的简要描述
  "author": {                               // 作者信息（必需）
    "name": "Extension Author"              // 作者姓名（必需字段）
  },
  "server": {                               // 服务器配置（必需）
    "type": "node",                         // 服务器类型："node"、"python" 或 "binary"
    "entry_point": "server/index.js",       // 主服务器文件的路径
    "mcp_config": {                         // MCP 服务器配置
      "command": "node",                    // 运行服务器的命令
      "args": [                             // 传递给命令的参数
        "${__dirname}/server/index.js"      // ${__dirname} 被替换为扩展目录
      ]
    }
  }
}
```

[清单规范中提供了](https://github.com/anthropics/dxt/blob/main/MANIFEST.md)许多便利选项，旨在使本地 MCP 服务器的安装和配置更加简单。服务器配置对象可以以一种方式定义，既为模板字面量形式的用户定义配置腾出空间，也支持特定平台的覆盖。扩展开发者可以详细定义他们想从用户那里收集什么样的配置。

让我们看一个清单如何帮助配置的具体示例。在下面的清单中，开发者声明用户需要提供 `api_key`。Claude 不会启用扩展，直到用户提供了该值，自动将其保存在操作系统的密钥库中，并在启动服务器时透明地用用户提供的值替换 `${user_config.api_key}`。同样，`${__dirname}` 将被替换为扩展解压目录的完整路径。

```json
{
  "mcpb_version": "0.1",
  "name": "my-extension",
  "version": "1.0.0",
  "description": "A simple MCP extension",
  "author": {
    "name": "Extension Author"
  },
  "server": {
    "type": "node",
    "entry_point": "server/index.js",
    "mcp_config": {
      "command": "node",
      "args": ["${__dirname}/server/index.js"],
      "env": {
        "API_KEY": "${user_config.api_key}"
      }
    }
  },
  "user_config": {
    "api_key": {
      "type": "string",
      "title": "API Key",
      "description": "Your API key for authentication",
      "sensitive": true,
      "required": true
    }
  }
}
```

包含大部分可选字段的完整 `manifest.json` 可能如下所示：

```json
{
  "mcpb_version": "0.1",
  "name": "My MCP Extension",
  "display_name": "My Awesome MCP Extension",
  "version": "1.0.0",
  "description": "A brief description of what this extension does",
  "long_description": "A detailed description that can include multiple paragraphs...",
  "author": {
    "name": "Your Name",
    "email": "yourname@example.com",
    "url": "https://your-website.com"
  },
  "repository": {
    "type": "git",
    "url": "https://github.com/your-username/my-mcp-extension"
  },
  "homepage": "https://example.com/my-extension",
  "documentation": "https://docs.example.com/my-extension",
  "support": "https://github.com/your-username/my-extension/issues",
  "icon": "icon.png",
  "screenshots": [
    "assets/screenshots/screenshot1.png",
    "assets/screenshots/screenshot2.png"
  ],
  "server": {
    "type": "node",
    "entry_point": "server/index.js",
    "mcp_config": {
      "command": "node",
      "args": ["${__dirname}/server/index.js"],
      "env": {
        "ALLOWED_DIRECTORIES": "${user_config.allowed_directories}"
      }
    }
  },
  "tools": [
    {
      "name": "search_files",
      "description": "Search for files in a directory"
    }
  ],
  "prompts": [
    {
      "name": "poetry",
      "description": "Have the LLM write poetry",
      "arguments": ["topic"],
      "text": "Write a creative poem about the following topic: ${arguments.topic}"
    }
  ],
  "tools_generated": true,
  "keywords": ["api", "automation", "productivity"],
  "license": "MIT",
  "compatibility": {
    "claude_desktop": ">=1.0.0",
    "platforms": ["darwin", "win32", "linux"],
    "runtimes": {
      "node": ">=16.0.0"
    }
  },
  "user_config": {
    "allowed_directories": {
      "type": "directory",
      "title": "Allowed Directories",
      "description": "Directories the server can access",
      "multiple": true,
      "required": true,
      "default": ["${HOME}/Desktop"]
    },
    "api_key": {
      "type": "string",
      "title": "API Key",
      "description": "Your API key for authentication",
      "sensitive": true,
      "required": false
    },
    "max_file_size": {
      "type": "number",
      "title": "Maximum File Size (MB)",
      "description": "Maximum file size to process",
      "default": 10,
      "min": 1,
      "max": 100
    }
  }
}
```

要查看扩展和清单，请参考 [MCPB 仓库中的示例](https://github.com/anthropics/dxt/tree/main/examples)。

`manifest.json` 中所有必需和可选字段的完整规范可以作为我们[开源工具链](https://github.com/anthropics/dxt/blob/main/MANIFEST.md)的一部分找到。

### 构建你的第一个扩展

让我们逐步将现有 MCP 服务器打包为桌面扩展。我们将使用一个简单的文件系统服务器作为示例。

#### 步骤 1：创建清单

首先，为你的服务器初始化清单：

```bash
npx @anthropic-ai/mcpb init
```

这个交互式工具会询问你的服务器相关信息并生成完整的 manifest.json。如果你想快速生成最基本的 manifest.json，可以使用 --yes 参数运行命令。

#### 步骤 2：处理用户配置

如果你的服务器需要用户输入（如 API 密钥或允许的目录），在清单中声明它：

```json
"user_config": {
  "allowed_directories": {
    "type": "directory",
    "title": "Allowed Directories",
    "description": "Directories the server can access",
    "multiple": true,
    "required": true,
    "default": ["${HOME}/Documents"]
  }
}
```

Claude Desktop 将会：

- 显示用户友好的配置界面
- 在启用扩展之前验证输入
- 安全地存储敏感值
- 根据开发者配置，将配置作为参数或环境变量传递给你的服务器

在下面的示例中，我们将用户配置作为环境变量传递，但它也可以是参数。

```json
"server": {
   "type": "node",
   "entry_point": "server/index.js",
   "mcp_config": {
   "command": "node",
   "args": ["${__dirname}/server/index.js"],
   "env": {
      "ALLOWED_DIRECTORIES": "${user_config.allowed_directories}"
   }
   }
}
```

#### 步骤 3：打包扩展

将所有内容打包成 `.mcpb` 文件：

```bash
npx @anthropic-ai/mcpb pack
```

此命令：

1. 验证你的清单
2. 生成 `.mcpb` 存档

#### 步骤 4：本地测试

将你的 `.mcpb` 文件拖入 Claude Desktop 的设置窗口。你会看到：

- 关于扩展的人类可读信息
- 所需的权限和配置
- 一个简单的"安装"按钮

### 高级功能

#### 跨平台支持

扩展可以适配不同的操作系统：

```json
"server": {
  "type": "node",
  "entry_point": "server/index.js",
  "mcp_config": {
    "command": "node",
    "args": ["${__dirname}/server/index.js"],
    "platforms": {
      "win32": {
        "command": "node.exe",
        "env": {
          "TEMP_DIR": "${TEMP}"
        }
      },
      "darwin": {
        "env": {
          "TEMP_DIR": "${TMPDIR}"
        }
      }
    }
  }
}
```

#### 动态配置

使用模板字面量获取运行时值：

- `${__dirname}`：扩展的安装目录
- `${user_config.key}`：用户提供的配置
- `${HOME}, ${TEMP}`：系统环境变量

#### 功能声明

帮助用户预先了解功能：

```json
"tools": [
  {
    "name": "read_file",
    "description": "Read contents of a file"
  }
],
"prompts": [
  {
    "name": "code_review",
    "description": "Review code for best practices",
    "arguments": ["file_path"]
  }
]
```

### 扩展目录

我们推出了一个内置在 Claude Desktop 中的精选扩展目录。用户可以一键浏览、搜索和安装——不需要搜索 GitHub 或审查代码。

虽然我们预计桌面扩展规范和在 macOS 及 Windows 版 Claude 中的实现都会随时间演变，但我们期待看到扩展以创造性方式扩展 Claude 功能的多种方式。

提交你的扩展：

1. 确保它遵循提交表单中的指南
2. 在 Windows 和 macOS 上测试
3. [提交你的扩展](https://docs.google.com/forms/d/14_Dmcig4z8NeRMB_e7TOyrKzuZ88-BLYdLvS6LPhiZU/edit)
4. 我们的团队进行质量和安全审查

### 构建开放生态系统

我们致力于围绕 MCP 服务器的开放生态系统，并相信其被多个应用和服务普遍采用的能力使社区受益。根据这一承诺，我们开源了桌面扩展规范、工具链，以及 macOS 和 Windows 版 Claude 用来实现其桌面扩展支持的模式和关键功能。我们希望 MCPB 格式不仅使本地 MCP 服务器对 Claude 更具可移植性，对其他 AI 桌面应用也是如此。

我们开源的内容：

- 完整的 MCPB 规范
- 打包和验证工具
- 参考实现代码
- TypeScript 类型和模式

这意味着：

- **对 MCP 服务器开发者**：打包一次，在任何支持 MCPB 的地方运行
- **对应用开发者**：无需从头构建即可添加扩展支持
- **对用户**：在所有启用 MCP 的应用中获得一致的体验

规范和工具链有意版本化为 0.1，因为我们期待与更广泛的社区合作演进和改变格式。我们期待听到你的声音。

### 安全和企业考虑

我们理解扩展带来了新的安全考虑，特别是对企业而言。我们在桌面扩展的预览版本中内置了几项安全措施：

#### 对用户

- 敏感数据保留在操作系统密钥链中
- 自动更新
- 能够审计已安装的扩展

#### 对企业

- 组策略（Windows）和 MDM（macOS）支持
- 能够预安装已批准的扩展
- 阻止特定扩展或发布者
- 完全禁用扩展目录
- 部署私有扩展目录

有关如何在组织内管理扩展的更多信息，请参阅我们的[文档](https://support.anthropic.com/en/articles/10949351-getting-started-with-model-context-protocol-mcp-on-claude-for-desktop)。

### 开始使用

准备好构建自己的扩展了吗？以下是入门方法：

**对 MCP 服务器开发者**：查看我们的[开发者文档](https://github.com/anthropics/dxt)——或通过在本地 MCP 服务器目录中运行以下命令直接开始：

```bash
npm install -g @anthropic-ai/mcpb
mcpb init
mcpb pack
```

**对 Claude Desktop 用户**：更新到最新版本并在设置中查找扩展部分

**对企业**：查看我们的企业文档了解部署选项

### 使用 Claude Code 构建

在 Anthropic 内部，我们发现 Claude 在最少干预下就能很好地构建扩展。如果你也想使用 Claude Code，我们建议简要说明你想让扩展做什么，然后将以下上下文添加到提示中：

```
我想将此构建为桌面扩展，缩写为"MCPB"。请按照以下步骤操作：

1. **彻底阅读规范：**
   - https://github.com/anthropics/mcpb/blob/main/README.md - MCPB 架构概述、功能和集成模式
   - https://github.com/anthropics/mcpb/blob/main/MANIFEST.md - 完整扩展清单结构和字段定义
   - https://github.com/anthropics/mcpb/tree/main/examples - 参考实现，包括"Hello World"示例

2. **创建正确的扩展结构：**
   - 按照 MANIFEST.md 规范生成有效的 manifest.json
   - 使用 @modelcontextprotocol/sdk 实现带有正确工具定义的 MCP 服务器
   - 包含正确的错误处理和超时管理

3. **遵循最佳开发实践：**
   - 通过 stdio 传输实现正确的 MCP 协议通信
   - 使用清晰的模式、验证和一致的 JSON 响应来构建工具
   - 利用此扩展将在本地运行的事实
   - 添加适当的日志和调试功能
   - 包含正确的文档和设置说明

4. **测试考虑：**
   - 验证所有工具调用返回正确结构化的响应
   - 验证清单正确加载并且主机集成正常工作

生成可以立即测试的完整、生产就绪的代码。专注于防御性编程、清晰的错误消息，
并严格遵循 MCPB 规范以确保与生态系统的兼容性。
```

### 结论

桌面扩展代表了用户与本地 AI 工具交互方式的根本转变。通过消除安装摩擦，我们使强大的 MCP 服务器对每个人都可访问——不仅仅是开发者。

在内部，我们使用桌面扩展来分享高度实验性的 MCP 服务器——有些有趣，有些有用。一个团队进行了实验，看看当我们的模型直接连接到 GameBoy 时能走多远，类似于我们的["Claude 玩宝可梦"研究](https://www.anthropic.com/news/visible-extended-thinking)。我们使用桌面扩展打包了一个单独的扩展，它打开了流行的 [PyBoy](https://github.com/Baekalfen/PyBoy) GameBoy 模拟器并让 Claude 接管控制。我们相信存在无数机会将模型的能力连接到用户在本地机器上已有的工具、数据和应用。

![展示 PyBoy MCP 和超级马里奥大陆开始画面的桌面](/_next/image?url=https%3A%2F%2Fwww-cdn.anthropic.com%2Fimages%2F4zrzovbb%2Fwebsite%2Fd48f3ea1218a4b90450b9ab8134fa0e24db5a167-720x542.png&w=1920&q=75)

我们迫不及待想看到你构建的东西。为我们带来数千个 MCP 服务器的同样创造力现在只需一次点击就能触达数百万用户。准备好分享你的 MCP 服务器了吗？[提交你的扩展进行审查](https://forms.gle/tyiAZvch1kDADKoP9)。
