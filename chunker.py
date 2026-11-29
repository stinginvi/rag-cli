"""文本切分：把长文本变成带元数据的块。

三种策略：
- fixed     固定长度，优先在标点处断，带重叠
- heading   按 Markdown 标题层级切，保留标题路径
- sentence  按句子边界合并，不切断句子

统一入口是 split()，W12 只需要认 Chunk 和 jsonl 格式。
"""

import re
from dataclasses import asdict, dataclass, field


@dataclass
class Chunk:
    """一个可检索的最小单元。元数据比正文更重要。"""

    text: str
    source: str = ""
    chunk_index: int = 0
    heading_path: str = ""
    page: int | None = None
    start: int = 0

    def to_dict(self) -> dict:
        return asdict(self)


# Markdown 标题：# 到 ###### 开头
HEADING_RE = re.compile(r"^(#{1,6})\s+(.+)$", re.MULTILINE)

# 句子：一段非标点内容 + 可选的一个终止标点（中英文都认）
SENTENCE_RE = re.compile(r"[^。！？.!?]+[。！？.!?]?")


def _make_chunk(text: str, source: str, index: int, start: int,
                heading_path: str = "") -> Chunk:
    return Chunk(
        text=text.strip(),
        source=source,
        chunk_index=index,
        heading_path=heading_path,
        start=start,
    )


def _find_break(text: str, start: int, end: int) -> int:
    """在 [start, end] 里从后往前找一个断点，返回断点之后的位置。

    优先标点和换行，找不到就返回 end（硬切）。
    """
    # 第一轮只认句末标点：切完块尾是完整句子
    for i in range(end - 1, start - 1, -1):
        if text[i] in "。！？.!?":
            return i + 1          # 标点留在前一块的结尾

    # 第二轮退一步：换行也是可接受的自然边界
    for i in range(end - 1, start - 1, -1):
        if text[i] == "\n":
            return i + 1

    return end                    # 什么边界都没有，只能硬切


def split_fixed(text: str, size: int = 500, overlap: int = 50,
                source: str = "") -> list[Chunk]:
    """固定长度切分，尽量在标点处断开，相邻块保留 overlap 个字符。"""
    chunks = []
    start = 0

    while start < len(text):
        end = min(start + size, len(text))

        # 不是最后一块才需要找断点；最后一块直接切到底
        cut = _find_break(text, start, end) if end < len(text) else end
        if cut <= start:          # 防御：断点没前进就退化成硬切
            cut = end

        piece = text[start:cut].strip()
        if piece:
            chunks.append(_make_chunk(piece, source, len(chunks), start))

        if cut >= len(text):
            break
        # max 防止 overlap 太大时 start 原地踏步，变成死循环
        start = max(cut - overlap, start + 1)

    return chunks


def split_by_heading(text: str, source: str = "") -> list[Chunk]:
    """按 Markdown 标题层级切。每个块记住自己从哪个标题下来。"""
    chunks = []
    stack: list[tuple[int, str]] = []      # [(级别, 标题)]，用来拼 heading_path
    last_pos = 0
    last_path = ""                          # 第一个标题之前的前言，路径为空

    for match in HEADING_RE.finditer(text):
        # 上一个标题到这次标题之间的正文，归属上一个标题
        body = text[last_pos:match.start()].strip()
        if body:
            chunks.append(
                _make_chunk(body, source, len(chunks), last_pos, last_path)
            )

        level = len(match.group(1))
        title = match.group(2).strip()

        # 同级或更高级的标题已经结束，先弹出，再把当前标题压栈
        stack = [(lvl, name) for lvl, name in stack if lvl < level]
        stack.append((level, title))

        last_path = " > ".join(name for _, name in stack)
        last_pos = match.end()

    # 最后一个标题后面的正文
    tail = text[last_pos:].strip()
    if tail:
        chunks.append(_make_chunk(tail, source, len(chunks), last_pos, last_path))

    return chunks


def split_by_sentence(text: str, size: int = 500, source: str = "") -> list[Chunk]:
    """按句子合并，不切断句子。块大小是软上限。"""
    chunks = []
    buf = ""
    buf_start = 0

    for match in SENTENCE_RE.finditer(text):
        sentence = match.group()

        if not buf:
            buf_start = match.start()

        # buf and 不能省：第一句本身超长时，不加判断会先收一个空块
        if buf and len(buf) + len(sentence) > size:
            chunks.append(_make_chunk(buf, source, len(chunks), buf_start))
            buf = ""
            buf_start = match.start()

        buf += sentence

    if buf.strip():
        chunks.append(_make_chunk(buf, source, len(chunks), buf_start))

    return chunks


def split(text: str, strategy: str = "fixed", source: str = "",
          **kwargs) -> list[Chunk]:
    """统一入口：按名字选策略。"""
    if strategy == "fixed":
        return split_fixed(text, source=source, **kwargs)
    if strategy == "heading":
        return split_by_heading(text, source=source)
    if strategy == "sentence":
        return split_by_sentence(text, source=source, **kwargs)
    raise ValueError(f"未知切分策略：{strategy}，可选 fixed / heading / sentence")
