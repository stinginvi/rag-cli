"""解析层单元测试：全部用 tmp_path 构造文件，不依赖 data/ 里的样例。"""

from pathlib import Path

import pytest

from parsers import ParseError, clean, parse

FONT = Path("C:/Windows/Fonts/simhei.ttf")
needs_font = pytest.mark.skipif(not FONT.exists(), reason="没有中文字体，跳过 PDF 测试")


# ---------- 入口与错误 ----------

def test_unsupported_suffix(tmp_path):
    path = tmp_path / "a.xyz"
    path.write_text("x", encoding="utf-8")
    with pytest.raises(ParseError, match="不支持的格式"):
        parse(path)


def test_missing_file(tmp_path):
    with pytest.raises(ParseError, match="文件不存在"):
        parse(tmp_path / "nope.md")


# ---------- 纯文本 ----------

def test_parse_text_utf8(tmp_path):
    path = tmp_path / "a.md"
    path.write_text("# 标题\n\n正文内容。", encoding="utf-8")
    assert "正文内容" in parse(path)


def test_parse_text_gbk(tmp_path):
    path = tmp_path / "b.txt"
    path.write_bytes("中文内容".encode("gbk"))
    assert "中文内容" in parse(path)


# ---------- 清洗 ----------

def test_clean_removes_control_chars():
    assert "\x00" not in clean("a\x00b\x07c")


def test_clean_collapses_blank_lines():
    assert clean("a\n\n\n\n\nb") == "a\n\nb"


def test_clean_keeps_single_newline():
    # 单个换行是 PDF 的段落内断行，不能删
    assert clean("第一行\n第二行") == "第一行\n第二行"


# ---------- HTML ----------

def test_parse_html_drops_script_and_style(tmp_path):
    path = tmp_path / "a.html"
    path.write_text(
        "<html><head><style>.x{color:red}</style>"
        "<script>console.log('坏东西')</script></head>"
        "<body><h1>标题</h1><p>正文</p></body></html>",
        encoding="utf-8",
    )
    text = parse(path)
    assert "正文" in text
    assert "坏东西" not in text
    assert "color:red" not in text


# ---------- Word ----------

def test_parse_docx_includes_table(tmp_path):
    from docx import Document

    path = tmp_path / "a.docx"
    doc = Document()
    doc.add_heading("标题", level=1)
    doc.add_paragraph("正文段落")
    table = doc.add_table(rows=1, cols=2)
    table.cell(0, 0).text = "表格左边"
    table.cell(0, 1).text = "表格右边"
    doc.save(path)

    text = parse(path)
    assert "正文段落" in text
    assert "表格左边" in text          # 只读 paragraphs 会漏掉这句


# ---------- PDF ----------

@needs_font
def test_parse_pdf_extracts_chinese(tmp_path):
    from fpdf import FPDF

    path = tmp_path / "a.pdf"
    pdf = FPDF()
    pdf.add_page()
    pdf.add_font("hei", "", str(FONT))
    pdf.set_font("hei", size=12)
    pdf.multi_cell(0, 8, "这是 PDF 里的中文内容")
    pdf.output(str(path))

    assert "中文内容" in parse(path)


@needs_font
def test_empty_pdf_looks_like_scan(tmp_path):
    from fpdf import FPDF

    path = tmp_path / "empty.pdf"
    pdf = FPDF()
    pdf.add_page()
    pdf.output(str(path))

    with pytest.raises(ParseError, match="扫描件"):
        parse(path)
