"""把各种格式的文档解析成纯文本。

原则：解析这一步只负责「尽量不丢」，不做切分。
"""

import logging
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

    # TODO（Day 1）：按扩展名选解析器，最后统一过一遍 clean()
    #   .pdf          -> parse_pdf(path)
    #   .docx         -> parse_docx(path)
    #   .html / .htm  -> parse_html(path)
    #   .md / .txt    -> parse_text(path)
    raise NotImplementedError("parse 待实现")


def parse_pdf(path: Path) -> str:
    """PDF 只有字符坐标，没有段落。extract_text() 可能返回 None。"""
    # TODO（Day 1）：PdfReader(path).pages 逐页 extract_text()
    #   扫出来的文本长度接近 0 时，抛 ParseError 提示「可能是扫描件」
    raise NotImplementedError("parse_pdf 待实现")


def parse_docx(path: Path) -> str:
    """Word 正文在 paragraphs，表格不在里面，要单独遍历 doc.tables。"""
    # TODO（Day 1）：段落和表格单元格都要，按阅读顺序拼起来
    raise NotImplementedError("parse_docx 待实现")


def parse_html(path: Path) -> str:
    """HTML 先删掉 script / style / nav / footer，再取文本。"""
    # TODO（Day 1）：BeautifulSoup(..., "html.parser")，噪音标签用 decompose()
    raise NotImplementedError("parse_html 待实现")


def parse_text(path: Path) -> str:
    """Markdown / TXT：先试 utf-8，失败退回 gb18030。"""
    # TODO（Day 1）：两种编码依次尝试，都失败就用 errors="replace" 兜底
    raise NotImplementedError("parse_text 待实现")


def clean(text: str) -> str:
    """修噪音，不改语义。

    只处理：控制字符、行尾空格、连续空行。
    不要删换行——PDF 提取出的断行后面切分还要用。
    """
    # TODO（Day 1）：
    #   1. 去掉 \x00 一类控制字符
    #   2. 行尾空格：re.sub(r"[ \t]+\n", "\n", text)
    #   3. 连续空行压成一个：re.sub(r"\n{3,}", "\n\n", text)
    #   4. strip()
    raise NotImplementedError("clean 待实现")
