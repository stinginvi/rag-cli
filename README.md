# rag-cli

> 文档解析与切分：把 PDF / Word / HTML / Markdown 变成带元数据的检索块。
> 阶段四（W11）项目，RAG 知识库的第一步。本周不接 embedding。

## 功能

- [x] 四种格式解析：PDF、Word、HTML、Markdown/TXT
- [x] 清洗：控制字符、行尾空格、连续空行
- [x] 扫描版 PDF 检测（提取不到文字时明确报错）
- [x] 文档级去重（sha256）
- [x] 三种切分策略：固定长度、标题层级、句子边界
- [x] 每块带 `source` / `chunk_index` / `heading_path` / `start`
- [x] 切分质量统计：平均长度、超短块、断句数
- [x] 30 个单元测试，不依赖真实文档

## 安装

```bash
python -m venv .venv
.venv/Scripts/python.exe -m pip install -r requirements.txt
```

## 用法

```bash
# 处理整个目录，默认固定长度切分
.venv/Scripts/python.exe cli.py data

# 按标题层级切（只对 Markdown 有效，见已知限制）
.venv/Scripts/python.exe cli.py data --strategy heading

# 调整块大小和重叠
.venv/Scripts/python.exe cli.py data --strategy fixed --size 300 --overlap 30

# 只处理一个文件，看每个文件的块数
.venv/Scripts/python.exe cli.py data/guide.md --verbose
```

输出 `chunks.jsonl`，一行一个块：

```json
{"text": "大模型的知识有截止时间……", "source": "guide.md", "chunk_index": 1, "heading_path": "RAG 知识库建设指南 > 一、为什么需要 RAG", "page": null, "start": 98}
```

## 样例文档

`data/` 下四份文件内容相同、格式不同，用来对比解析结果：

```bash
.venv/Scripts/python.exe tools/make_samples.py   # 重新生成
```

## 切分策略对比（`guide.md`，size=200）

| 策略 | 块数 | 平均长度 | 块尾无标点 |
|---|---|---|---|
| fixed | 3 | 191 字 | 0 |
| sentence | 3 | 177 字 | 0 |
| heading | 7 | 57 字 | 0 |

- `fixed`：长度可控，优先在句号处断，找不到再退到换行，都没有才硬切
- `sentence`：不切断句子，块大小是软上限
- `heading`：语义最完整，块偏短，适合有明确章节结构的文档

## 四格式解析对比

```
guide.docx     504 字
guide.html     516 字
guide.md       533 字
guide.pdf      493 字
```

字数差异主要来自 Markdown 的 `#` 标记。把空白去掉后逐句比对，四份文档的关键句全部命中——**内容没丢，差别在换行和标记**。

PDF 的换行是按纸面宽度切的，和语义无关：

```
大模型的知识有截止时间，RAG
通过检索外部文档……
```

这是 PDF 解析的固有特征，切分时会靠断点选择处理。

## 项目结构

```
rag-cli/
├── parsers.py        # 四种格式 → 纯文本
├── chunker.py        # 三种切分策略
├── cli.py            # 管线入口，输出 chunks.jsonl
├── data/             # 样例文档（内容相同，格式不同）
├── tools/
│   └── make_samples.py
└── tests/
```

## 设计说明

- **清洗只在 `parse()` 出口做一次**，各 `parse_x` 只管提取，职责单一
- **断点两轮查找**：先找句末标点，再退到换行，最后才硬切
- **`start = max(cut - overlap, start + 1)`**：防止 overlap 过大导致死循环
- **标题路径用栈维护**：遇到同级标题先弹栈再压栈
- **单个文件失败不影响整批**：异常包在循环里，最后汇总失败清单
- **块必须带元数据**：没有 `source` 的块无法溯源，检索效果差时无从排查

## 已知限制

- **标题策略只对 Markdown 有效**。HTML 的 `<h2>`、Word 的标题样式在解析时被抹平成纯文本，结构信息丢失。要支持需要解析层保留结构。
- **扫描版 PDF 不支持**，会明确报错，需要先做 OCR。
- **Word 表格顺序不精确**：目前先输出所有段落，再输出所有表格，不能完全还原原文的穿插顺序。
- **PDF 断行不合并**：提取出的行内换行保留在文本里，靠切分的断点选择处理。
- **块大小按字符数算**，不是 token。中文约 1 字 0.7 token，英文更省。
- **语义切分未实现**：按相邻句子相似度断开，成本高、阈值难调，W11 不做。
