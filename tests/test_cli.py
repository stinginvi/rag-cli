"""管线层单元测试：文件用 tmp_path 构造，不读 data/。"""

from pathlib import Path

from cli import collect_files, file_hash, split_text, summarize


def test_file_hash_same_content(tmp_path):
    a = tmp_path / "a.txt"
    b = tmp_path / "b.txt"
    a.write_text("相同内容", encoding="utf-8")
    b.write_text("相同内容", encoding="utf-8")
    assert file_hash(a) == file_hash(b)


def test_file_hash_different_content(tmp_path):
    a = tmp_path / "a.txt"
    b = tmp_path / "b.txt"
    a.write_text("内容一", encoding="utf-8")
    b.write_text("内容二", encoding="utf-8")
    assert file_hash(a) != file_hash(b)


def test_collect_files_single(tmp_path):
    path = tmp_path / "a.md"
    path.write_text("内容", encoding="utf-8")
    assert collect_files(path) == [path]


def test_collect_files_directory(tmp_path):
    (tmp_path / "a.md").write_text("一", encoding="utf-8")
    (tmp_path / "b.html").write_text("<p>二</p>", encoding="utf-8")
    (tmp_path / "c.xyz").write_text("三", encoding="utf-8")
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub" / "d.txt").write_text("四", encoding="utf-8")

    names = sorted(p.name for p in collect_files(tmp_path))
    assert names == ["a.md", "b.html", "d.txt"]      # 不支持的 .xyz 被过滤


def test_summarize_empty():
    stats = summarize([])
    assert stats["count"] == 0
    assert stats["avg"] == 0


def test_summarize_counts():
    long_text = "这是一个完整的句子。" * 10          # 100 字
    chunks = [
        {"text": long_text},                         # 正常块，有标点
        {"text": "短。"},                             # 超短块，但有标点
        {"text": long_text.rstrip("。")},             # 正常长度，但没标点结尾
    ]
    stats = summarize(chunks)
    assert stats["count"] == 3
    assert stats["short"] == 1
    assert stats["bad_end"] == 1


def test_split_text_heading_ignores_size():
    # heading 策略不接受 size/overlap，传了也不能报 TypeError
    chunks = split_text("# 标题\n\n正文。", "heading", 100, 10, "a.md")
    assert len(chunks) == 1
    assert chunks[0]["heading_path"] == "标题"


def test_split_text_fixed_uses_size():
    text = "第一句。" * 50
    chunks = split_text(text, "fixed", 50, 0, "a.md")
    assert len(chunks) > 1
