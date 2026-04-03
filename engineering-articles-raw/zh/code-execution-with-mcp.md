# 使用 MCP 进行代码执行：构建更高效的代理

[模型上下文协议（MCP）](https://modelcontextprotocol.io/)是一个用于将 AI 代理连接到外部系统的开放标准。传统上，将代理连接到工具和数据需要为每个配对进行自定义集成，造成碎片化和重复的工作，使得真正互联的系统难以扩展。MCP 提供了一个通用协议——开发者只需在代理中实现一次 MCP，就能解锁整个集成生态系统。

自 2024 年 11 月推出 MCP 以来，采用速度很快：社区已构建了数千个 [MCP 服务器](https://github.com/modelcontextprotocol/servers)，所有主要编程语言都有 [SDK](https://modelcontextprotocol.io/docs/sdk)，行业已将 MCP 作为连接代理与工具和数据的事实标准。

如今，开发者经常构建具有数十个 MCP 服务器上数百甚至数千个工具访问权限的代理。然而，随着连接工具数量的增长，预先加载所有工具定义并通过上下文窗口传递中间结果会减慢代理速度并增加成本。

在这篇博客中，我们将探讨代码执行如何使代理更高效地与 MCP 服务器交互，处理更多工具的同时使用更少的 token。

## 工具带来的过度 token 消耗使代理效率降低

随着 MCP 使用规模的扩大，有两种常见模式会增加代理的成本和延迟：

1. 工具定义使上下文窗口过载；
2. 中间工具结果消耗额外的 token。

### 1. 工具定义使上下文窗口过载

大多数 MCP 客户端预先将所有工具定义直接加载到上下文中，使用直接的工具调用语法将它们暴露给模型。这些工具定义可能如下所示：

```
gdrive.getDocument
     Description: Retrieves a document from Google Drive
     Parameters:
                documentId (required, string): The ID of the document to retrieve
                fields (optional, string): Specific fields to return
     Returns: Document object with title, body content, metadata, permissions, etc.
```

```
salesforce.updateRecord
    Description: Updates a record in Salesforce
    Parameters:
               objectType (required, string): Type of Salesforce object (Lead, Contact, Account, etc.)
               recordId (required, string): The ID of the record to update
               data (required, object): Fields to update with their new values
     Returns: Updated record object with confirmation
```

工具描述占用更多上下文窗口空间，增加响应时间和成本。在代理连接到数千个工具的情况下，它们在读取请求之前需要处理数十万个 token。

### 2. 中间工具结果消耗额外的 token

大多数 MCP 客户端允许模型直接调用 MCP 工具。例如，你可能要求你的代理："从 Google Drive 下载我的会议记录并附加到 Salesforce 线索上。"

模型会进行如下调用：

```
TOOL CALL: gdrive.getDocument(documentId: "abc123")
        → returns "Discussed Q4 goals...\n[full transcript text]"
           (loaded into model context)

TOOL CALL: salesforce.updateRecord(
            objectType: "SalesMeeting",
            recordId: "00Q5f000001abcXYZ",
            data: { "Notes": "Discussed Q4 goals...\n[full transcript text written out]" }
        )
        (model needs to write entire transcript into context again)
```

每个中间结果都必须通过模型。在这个例子中，完整的通话记录流经了两次。对于 2 小时的销售会议，这可能意味着处理额外的 50,000 个 token。更大的文档可能超出上下文窗口限制，破坏工作流程。

对于大型文档或复杂数据结构，模型在工具调用之间复制数据时更可能犯错。

![MCP 客户端如何与 MCP 服务器和 LLM 协作的图示。](/_next/image?url=https%3A%2F%2Fwww-cdn.anthropic.com%2Fimages%2F4zrzovbb%2Fwebsite%2F9ecf165020005c09a22a9472cee6309555485619-1920x1080.png&w=3840&q=75)MCP 客户端将工具定义加载到模型的上下文窗口中，并编排一个消息循环，其中每个工具调用和结果在操作之间通过模型传递。

## 使用 MCP 进行代码执行提高上下文效率

随着代码执行环境对代理变得越来越普遍，一个解决方案是**将 MCP 服务器呈现为代码 API 而不是直接工具调用**。代理随后可以编写代码来与 MCP 服务器交互。这种方法同时解决了两个挑战：代理可以只加载它需要的工具，并在执行环境中处理数据后再将结果传递给模型。

有多种方法可以做到这一点。一种方法是从连接的 MCP 服务器生成所有可用工具的文件树。以下是使用 TypeScript 的实现：

```
servers
├── google-drive
│   ├── getDocument.ts
│   ├── ... (other tools)
│   └── index.ts
├── salesforce
│   ├── updateRecord.ts
│   ├── ... (other tools)
│   └── index.ts
└── ... (other servers)
```

然后每个工具对应一个文件，类似于：

```typescript
// ./servers/google-drive/getDocument.ts
import { callMCPTool } from "../../../client.js";

interface GetDocumentInput {
  documentId: string;
}

interface GetDocumentResponse {
  content: string;
}

/* Read a document from Google Drive */
export async function getDocument(input: GetDocumentInput): Promise<GetDocumentResponse> {
  return callMCPTool<GetDocumentResponse>('google_drive__get_document', input);
}
```

我们上面的 Google Drive 到 Salesforce 示例变成了以下代码：

```typescript
// Read transcript from Google Docs and add to Salesforce prospect
import * as gdrive from './servers/google-drive';
import * as salesforce from './servers/salesforce';

const transcript = (await gdrive.getDocument({ documentId: 'abc123' })).content;
await salesforce.updateRecord({
  objectType: 'SalesMeeting',
  recordId: '00Q5f000001abcXYZ',
  data: { Notes: transcript }
});
```

代理通过浏览文件系统来发现工具：列出 `./servers/` 目录以查找可用服务器（如 `google-drive` 和 `salesforce`），然后读取它需要的特定工具文件（如 `getDocument.ts` 和 `updateRecord.ts`）以了解每个工具的接口。这让代理只加载当前任务所需的定义。这将 token 使用量从 150,000 个减少到 2,000 个——**时间和成本节省了 98.7%**。

Cloudflare [发布了类似的发现](https://blog.cloudflare.com/code-mode/)，将 MCP 的代码执行称为"代码模式"。核心洞察是相同的：LLM 擅长编写代码，开发者应该利用这一优势来构建与 MCP 服务器更高效交互的代理。

## 使用 MCP 进行代码执行的好处

使用 MCP 进行代码执行使代理能够更高效地使用上下文，按需加载工具、在数据到达模型之前进行过滤、在单个步骤中执行复杂逻辑。使用这种方法还有安全和状态管理方面的好处。

### 渐进式揭示

模型擅长浏览文件系统。将工具呈现为文件系统上的代码允许模型按需读取工具定义，而不是预先读取所有内容。

或者，可以向服务器添加一个 `search_tools` 工具来查找相关定义。例如，在使用上面假设的 Salesforce 服务器时，代理搜索"salesforce"并只加载当前任务所需的工具。在 `search_tools` 工具中包含详细级别参数（允许代理选择所需的详细程度，如仅名称、名称和描述，或带模式的完整定义）也有助于代理节省上下文并高效查找工具。

### 上下文高效的工具结果

在处理大型数据集时，代理可以在代码中过滤和转换结果后再返回它们。考虑获取一个 10,000 行的电子表格：

```typescript
// 不使用代码执行 - 所有行流经上下文
TOOL CALL: gdrive.getSheet(sheetId: 'abc123')
        → returns 10,000 rows in context to filter manually

// 使用代码执行 - 在执行环境中过滤
const allRows = await gdrive.getSheet({ sheetId: 'abc123' });
const pendingOrders = allRows.filter(row => 
  row["Status"] === 'pending'
);
console.log(`Found ${pendingOrders.length} pending orders`);
console.log(pendingOrders.slice(0, 5)); // Only log first 5 for review
```

代理看到 5 行而不是 10,000 行。类似的模式适用于聚合、跨多个数据源的连接或提取特定字段——所有这些都不会膨胀上下文窗口。

### 更强大且上下文高效的控制流

循环、条件和错误处理可以用熟悉的代码模式完成，而不是链接单独的工具调用。例如，如果你需要 Slack 中的部署通知，代理可以写：

```typescript
let found = false;
while (!found) {
  const messages = await slack.getChannelHistory({ channel: 'C123456' });
  found = messages.some(m => m.text.includes('deployment complete'));
  if (!found) await new Promise(r => setTimeout(r, 5000));
}
console.log('Deployment notification received');
```

这种方法比通过代理循环在 MCP 工具调用和睡眠命令之间交替更加高效。

此外，能够写出被执行的条件树也节省了"首个 token 时间"延迟：代理可以让代码执行环境来评估 if 语句，而不必等待模型来做。

### 隐私保护操作

当代理使用 MCP 进行代码执行时，默认情况下中间结果留在执行环境中。这样，代理只看到你显式记录或返回的内容，意味着你不希望与模型共享的数据可以在工作流中流动而不进入模型的上下文。

对于更敏感的工作负载，代理框架可以自动对敏感数据进行标记化。例如，假设你需要将客户联系详情从电子表格导入 Salesforce。代理写道：

```typescript
const sheet = await gdrive.getSheet({ sheetId: 'abc123' });
for (const row of sheet.rows) {
  await salesforce.updateRecord({
    objectType: 'Lead',
    recordId: row.salesforceId,
    data: { 
      Email: row.email,
      Phone: row.phone,
      Name: row.name
    }
  });
}
console.log(`Updated ${sheet.rows.length} leads`);
```

MCP 客户端截获数据并在到达模型之前对 PII 进行标记化：

```typescript
// 代理看到的内容，如果它记录了 sheet.rows：
[
  { salesforceId: '00Q...', email: '[EMAIL_1]', phone: '[PHONE_1]', name: '[NAME_1]' },
  { salesforceId: '00Q...', email: '[EMAIL_2]', phone: '[PHONE_2]', name: '[NAME_2]' },
  ...
]
```

然后，当数据在另一个 MCP 工具调用中共享时，它通过 MCP 客户端中的查找进行反标记化。真实的电子邮件地址、电话号码和姓名从 Google Sheets 流向 Salesforce，但永远不通过模型。这防止代理意外记录或处理敏感数据。你还可以使用它来定义确定性安全规则，选择数据可以流向和流出的位置。

### 状态持久化和技能

具有文件系统访问权限的代码执行允许代理在操作之间维护状态。代理可以将中间结果写入文件，使其能够恢复工作和跟踪进度：

```typescript
const leads = await salesforce.query({ 
  query: 'SELECT Id, Email FROM Lead LIMIT 1000' 
});
const csvData = leads.map(l => `${l.Id},${l.Email}`).join('\n');
await fs.writeFile('./workspace/leads.csv', csvData);

// 后续执行从中断处继续
const saved = await fs.readFile('./workspace/leads.csv', 'utf-8');
```

代理还可以将自己的代码持久化为可复用函数。一旦代理为任务开发了有效的代码，它可以保存该实现供将来使用：

```typescript
// In ./skills/save-sheet-as-csv.ts
import * as gdrive from './servers/google-drive';
export async function saveSheetAsCsv(sheetId: string) {
  const data = await gdrive.getSheet({ sheetId });
  const csv = data.map(row => row.join(',')).join('\n');
  await fs.writeFile(`./workspace/sheet-${sheetId}.csv`, csv);
  return `./workspace/sheet-${sheetId}.csv`;
}

// 后续，在任何代理执行中：
import { saveSheetAsCsv } from './skills/save-sheet-as-csv';
const csvPath = await saveSheetAsCsv('abc123');
```

这与[技能](https://docs.claude.com/en/docs/agents-and-tools/agent-skills/overview)的概念密切相关，技能是可复用的指令、脚本和资源文件夹，供模型在专门任务上提高性能。向这些保存的函数添加 SKILL.md 文件创建了一个结构化技能，模型可以引用和使用它。随着时间的推移，这允许你的代理构建一个更高级别能力的工具箱，发展它最有效工作所需的脚手架。

注意，代码执行引入了自身的复杂性。运行代理生成的代码需要具有适当[沙箱](https://www.anthropic.com/engineering/claude-code-sandboxing)、资源限制和监控的安全执行环境。这些基础设施要求增加了直接工具调用所避免的运营开销和安全考虑。代码执行的好处——减少 token 成本、降低延迟和改进工具组合——应与这些实施成本进行权衡。

## 总结

MCP 为代理连接到许多工具和系统提供了基础协议。然而，一旦连接了太多服务器，工具定义和结果可能消耗过多 token，降低代理效率。

虽然这里的许多问题感觉很新颖——上下文管理、工具组合、状态持久化——但它们在软件工程中有已知的解决方案。代码执行将这些成熟的模式应用于代理，让它们使用熟悉的编程构造来更高效地与 MCP 服务器交互。如果你实施这种方法，我们鼓励你与 [MCP 社区](https://modelcontextprotocol.io/community/communication)分享你的发现。

### 致谢

*本文由 Adam Jones 和 Conor Kelly 撰写。感谢 Jeremy Fox、Jerome Swannack、Stuart Ritchie、Molly Vorwerck、Matt Samuels 和 Maggie Vo 对本文草稿的反馈。*
