"""生成四份内容相同的样例文档：Markdown / HTML / Word / PDF。

用法：.venv/Scripts/python.exe tools/make_samples.py
输出到 data/，四份文件正文一致，用来对比不同格式的解析结果。
"""

import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

from docx import Document
from fpdf import FPDF

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
FONT = "C:/Windows/Fonts/simhei.ttf"     # 中文 PDF 必须显式注册字体

# (level, text)：level 0 是正文段落，1~3 是标题层级
SECTIONS = [
    (1, "RAG 知识库建设指南"),
    (0, "本文介绍如何把企业文档变成可检索的知识库，覆盖解析、清洗、切分三个步骤。"),
    (2, "一、为什么需要 RAG"),
    (0, "大模型的知识有截止时间，也无法访问企业私有数据。RAG 通过检索外部文档，"
        "把相关内容放进上下文，让模型基于真实资料回答。"),
    (0, "与微调相比，RAG 不需要重新训练模型，文档更新后立即生效，成本也更低。"),
    (2, "二、文档解析"),
    (3, "2.1 支持的格式"),
    (0, "系统需要支持 PDF、Word、HTML 和 Markdown 四种格式。其中 PDF 最复杂，"
        "因为它只有字符坐标，没有段落结构。"),
    (3, "2.2 解析的难点"),
    (0, "双栏排版的论文容易被拼成一行，表格可能被拆成单个词，页眉页脚会混进正文。"
        "扫描版 PDF 没有文本层，必须先用 OCR 识别。"),
    (2, "三、文档切分"),
    (3, "3.1 切分参数"),
    (0, "块大小建议控制在 300 到 800 字之间，相邻块保留 10% 到 20% 的重叠，"
        "避免一句话正好被切断。"),
    (3, "3.2 元数据"),
    (0, "每个块必须记录来源文件、块序号和标题路径。没有元数据的块无法溯源，"
        "检索效果变差时也无从排查。"),
    (2, "四、总结"),
    (0, "解析决定信息丢不丢，切分决定检索准不准。这两步做不好，"
        "后面换更强的模型也无法弥补。"),
]


def write_markdown(path: Path) -> None:
    lines = []
    for level, text in SECTIONS:
        lines.append(f"{'#' * level} {text}" if level else text)
        lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8")


def write_html(path: Path) -> None:
    body = []
    for level, text in SECTIONS:
        body.append(f"<h{level}>{text}</h{level}>" if level else f"<p>{text}</p>")
    html = (
        "<!DOCTYPE html>\n<html lang=\"zh-CN\">\n<head>\n"
        "<meta charset=\"utf-8\">\n<title>RAG 知识库建设指南</title>\n"
        "<style>body{font-family:sans-serif}</style>\n"
        "<script>console.log('这段脚本不应该出现在提取结果里');</script>\n"
        "</head>\n<body>\n" + "\n".join(body) + "\n</body>\n</html>\n"
    )
    path.write_text(html, encoding="utf-8")


def write_docx(path: Path) -> None:
    doc = Document()
    for level, text in SECTIONS:
        if level:
            doc.add_heading(text, level=level)
        else:
            doc.add_paragraph(text)
    # 故意加一个表格，验证解析器会不会漏掉它
    table = doc.add_table(rows=2, cols=2)
    table.cell(0, 0).text = "格式"
    table.cell(0, 1).text = "解析库"
    table.cell(1, 0).text = "PDF"
    table.cell(1, 1).text = "pypdf"
    doc.save(path)


def write_pdf(path: Path) -> None:
    pdf = FPDF()
    pdf.add_page()
    pdf.add_font("hei", "", FONT)
    for level, text in SECTIONS:
        size = {0: 11, 1: 18, 2: 15, 3: 13}[level]
        pdf.set_font("hei", size=size)
        pdf.multi_cell(0, size * 0.7, text)
        pdf.ln(3)
    pdf.output(str(path))


def main() -> None:
    DATA.mkdir(exist_ok=True)
    write_markdown(DATA / "guide.md")
    write_html(DATA / "guide.html")
    write_docx(DATA / "guide.docx")
    write_pdf(DATA / "guide.pdf")
    for f in sorted(DATA.iterdir()):
        print(f"{f.name:<12} {f.stat().st_size:>7} 字节")


if __name__ == "__main__":
    main()
