"""把各种格式的文档解析成纯文本。

原则：解析这一步只负责「尽量不丢」，不做切分。
清洗统一在 parse() 的出口做一次，各 parse_x 只管提取。
"""

import logging
import re
from pathlib import Path

from bs4 import BeautifulSoup
from docx import Document
from pypdf import PdfReader

logger = logging.getLogger(__name__)

SUPPORTED = {".md", ".txt", ".html", ".htm", ".docx", ".pdf"}


class ParseError(Exception):
    """解析失败。消息是给用户看的中文，不要直接甩英文异常。"""


def parse(path: Path) -> str:
    """按扩展名分派解析器，返回清洗后的纯文本。"""
    suffix = path.suffix.lower()
    if suffix not in SUPPORTED:
        raise ParseError(f"不支持的格式：{suffix}，支持 {', '.join(sorted(SUPPORTED))}")
    if not path.exists():
        raise ParseError(f"文件不存在：{path}")

    if suffix == ".pdf":
        text = parse_pdf(path)
    elif suffix == ".docx":
        text = parse_docx(path)
    elif suffix in (".html", ".htm"):
        text = parse_html(path)
    else:                      # .md / .txt
        text = parse_text(path)

    return clean(text)         # 所有格式统一在这里洗一遍


def parse_pdf(path: Path) -> str:
    """PDF 只有字符坐标，没有段落。extract_text() 可能返回 None。"""
    reader = PdfReader(path)
    pages = [page.extract_text() or "" for page in reader.pages]
    text = "\n".join(pages)

    # 扫描件没有文本层，extract_text() 会返回空串，不能当成正常结果
    if len(text.strip()) < 10:
        raise ParseError("提取不到文字，可能是扫描件，需要先做 OCR")
    return text


def parse_docx(path: Path) -> str:
    """Word 正文在 paragraphs，表格不在里面，要单独遍历 doc.tables。"""
    doc = Document(path)
    parts = [p.text for p in doc.paragraphs]

    for table in doc.tables:
        for row in table.rows:
            parts.append("\t".join(cell.text for cell in row.cells))

    return "\n".join(parts)


def parse_html(path: Path) -> str:
    """HTML 先删掉 script / style / nav / footer，再取文本。"""
    soup = BeautifulSoup(path.read_text(encoding="utf-8"), "html.parser")
    for tag in soup(["script", "style", "nav", "footer"]):
        tag.decompose()
    return soup.get_text(separator="\n")


def parse_text(path: Path) -> str:
    """Markdown / TXT：先试 utf-8，失败退回 gb18030。"""
    for encoding in ("utf-8", "gb18030"):
        try:
            return path.read_text(encoding=encoding)
        except UnicodeDecodeError:
            logger.warning("%s 不是 %s 编码，换下一个", path.name, encoding)

    # 两种都不行，至少别崩，坏字节会变成 �
    logger.warning("%s 编码无法识别，用替换模式读取", path.name)
    return path.read_text(encoding="utf-8", errors="replace")


def clean(text: str) -> str:
    """修噪音，不改语义。

    只处理：控制字符、行尾空格、连续空行。
    不要删单个换行——PDF 提取出的断行后面切分还要用。
    """
    # 1. 控制字符：\x00-\x1f 里除了 \t \n \r 都不要
    text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", text)
    # 2. 行尾的空格和制表符
    text = re.sub(r"[ \t]+\n", "\n", text)
    # 3. 三个以上连续换行压成两个（空行最多留一个）
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()
