# Introducing Contextual Retrieval

> 原文链接：[https://www.anthropic.com/engineering/contextual-retrieval](https://www.anthropic.com/engineering/contextual-retrieval)
> 作者：Daniel Ford 等（2024年9月19日发布）

## 文章内容详细总结

本文提出了"Contextual Retrieval"方法，通过为每个文档 chunk 预填上下文说明，大幅改进 RAG 系统的检索准确率。这是 Anthropic 在 RAG 领域的核心技术贡献。

### 问题：传统 RAG 的上下文丢失

传统 RAG 将文档切分为小 chunk 后进行嵌入检索，但单个 chunk 往往**缺乏足够上下文**。

例如 SEC 文件中的 chunk："The company's revenue grew by 3% over the previous quarter." 这段文本没有指明哪家公司、哪个时间段，导致检索和使用都不精确。

### 前提：小知识库可以直接用长 prompt

- 如果知识库小于 200,000 token（约 500 页），可以将全部内容放入 prompt。
- 配合 prompt caching，延迟降低 2x，成本降低最多 90%。
- 知识库增长后才需要 Contextual Retrieval。

### 传统 RAG 的双管齐下

1. **Embedding（语义检索）**：将 chunk 转为向量嵌入，按语义相似度检索。
2. **BM25（词汇匹配）**：基于 TF-IDF 的排名函数，擅长精确匹配（如错误代码"TS-999"）。

语义嵌入可能找到关于错误码的通用内容，但遗漏精确的"TS-999"。BM25 通过精确文本匹配弥补。

两者结合（rank fusion）效果远超单一方法。

### Contextual Retrieval 的核心方法

在每个 chunk 前面**预拼接上下文说明**，然后再做嵌入和 BM25 索引。

**变换示例**：

```
原始 chunk: "The company's revenue grew by 3% over the previous quarter."

上下文化 chunk: "This chunk is from an SEC filing on ACME corp's performance in Q2 2023; the previous quarter's revenue was $314 million. The company's revenue grew by 3% over the previous quarter."
```

### 实现方式

用 Claude 自动为每个 chunk 生成上下文（通常 50-100 token）：

```xml
<document>
{{WHOLE_DOCUMENT}}
</document>
Here is the chunk we want to situate within the whole document
<chunk>
{{CHUNK_CONTENT}}
</chunk>
Please give a short succinct context to situate this chunk within the overall document for the purposes of improving search retrieval of the chunk.
```

配合 **prompt caching**，文档只需加载到缓存一次，后续 chunk 处理引用缓存内容。假设 800 token chunk、8K token 文档、50 token 指令、100 token 上下文，一次性生成成本为 **$1.02/百万文档 token**。

### 性能数据

跨多种知识域（代码库、小说、ArXiv 论文、科学论文）、多种嵌入模型测试，使用 **1 - recall@20** 作为指标：

| 方法 | top-20 检索失败率 | 相对降低 |
|---|---|---|
| 基线 Embedding | 5.7% | — |
| Contextual Embedding | 3.7% | **-35%** |
| Contextual Embedding + Contextual BM25 | 2.9% | **-49%** |
| + Reranking | 1.9% | **-67%** |

### Reranking 进一步提升

1. 初始检索 top-150 chunk
2. 用 reranking 模型（如 Cohere reranker）按相关性评分
3. 选取 top-20 传入模型

Reranking 增加少量延迟（并行评分），但显著提升精度。需要在性能和延迟/成本之间平衡。

### 实施考虑

1. **Chunk 边界**：chunk 大小、边界、重叠影响检索表现
2. **嵌入模型**：Gemini 和 Voyage 表现最佳
3. **自定义 contextualizer prompt**：针对特定领域定制（如添加术语表）可进一步提升
4. **Chunk 数量**：top-20 优于 top-10 和 top-5
5. **始终运行评测**：将上下文化 chunk 传给生成模型时，区分上下文和 chunk 内容可能改善生成质量

### 总结发现

六大结论全部叠加：
1. Embedding + BM25 > 单独 Embedding
2. Voyage 和 Gemini 嵌入最佳
3. Top-20 > Top-10 > Top-5
4. 添加上下文大幅提升准确率
5. Reranking 优于不 reranking
6. **所有方法叠加效果最佳**：Contextual Embedding (Voyage/Gemini) + Contextual BM25 + Reranking + top-20 → 检索失败率降低 67%

## 对实际开发的借鉴

1. **小知识库直接塞 prompt 就好**：如果你的文档/知识库小于 500 页（200K token），不需要费劲搭 RAG——直接用 prompt caching 把全部内容放进上下文，简单且效果最好。

2. **BM25 + 语义搜索的混合检索是标准配置**：仅用语义搜索会漏掉精确匹配（如错误代码、产品型号），仅用关键词搜索会漏掉同义表达。两者结合 + rank fusion 应该是所有 RAG 系统的起步配置。

3. **Contextual Retrieval 的 prompt 可以直接复用**：在你的 RAG 预处理管线中，对每个 chunk 用 Claude 生成 50-100 token 的上下文说明（"这段来自哪个文档、关于什么主题"），prepend 到 chunk 前再做嵌入。配合 prompt caching 成本极低。

4. **Reranking 是"最后一公里"优化**：先用便宜的方法（embedding + BM25）检索 100-150 个候选，再用 reranking 模型精选 top-20。这比一开始就用昂贵的方法检索更高效。

5. **Top-20 > Top-5 说明"多给上下文"通常更好**：直觉上觉得给 AI 太多信息会分散注意力，但实验显示 top-20 比 top-5 效果好。在你的 RAG 应用中，不要过度过滤检索结果——让模型自己判断哪些相关。

6. **评测应覆盖多种知识域**：Anthropic 跨代码库、小说、学术论文、科学论文测试。你的 RAG 系统也应该在不同类型的内容上评测，因为最优参数（chunk 大小、top-k、嵌入模型）可能因内容类型而异。

---
