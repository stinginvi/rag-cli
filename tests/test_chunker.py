"""切分层单元测试：全部用字符串构造，不读文件。"""

import pytest

from chunker import Chunk, split, split_by_heading, split_by_sentence, split_fixed


# ---------- 数据结构 ----------

def test_chunk_to_dict():
    chunk = Chunk(text="abc", source="a.md", chunk_index=3)
    data = chunk.to_dict()
    assert data["text"] == "abc"
    assert data["source"] == "a.md"
    assert data["chunk_index"] == 3


def test_unknown_strategy():
    with pytest.raises(ValueError, match="未知切分策略"):
        split("随便什么", strategy="nope")


# ---------- 固定长度 ----------

def test_fixed_splits_long_text():
    text = "第一句话。" * 100
    chunks = split_fixed(text, size=100, overlap=0)
    assert len(chunks) > 1
    assert all(len(c.text) <= 100 for c in chunks)


def test_fixed_prefers_punctuation():
    text = "甲" * 80 + "。" + "乙" * 80
    chunks = split_fixed(text, size=100, overlap=0)
    assert chunks[0].text.endswith("。")


def test_fixed_keeps_overlap():
    text = "0123456789" * 30
    chunks = split_fixed(text, size=50, overlap=10)
    assert chunks[1].start < chunks[0].start + 50


def test_fixed_no_infinite_loop_without_punctuation():
    text = "甲" * 1000          # 一个标点都没有，逼它硬切
    chunks = split_fixed(text, size=100, overlap=90)
    assert len(chunks) > 1


# ---------- 标题层级 ----------

def test_heading_path():
    text = "# 第一章\n\n正文一。\n\n## 1.1 小节\n\n正文二。\n"
    chunks = split_by_heading(text)
    assert chunks[0].heading_path == "第一章"
    assert chunks[1].heading_path == "第一章 > 1.1 小节"


def test_heading_keeps_preamble():
    text = "前言文字。\n\n# 标题\n\n正文。"
    chunks = split_by_heading(text)
    assert chunks[0].heading_path == ""
    assert "前言" in chunks[0].text


def test_heading_ignores_standalone_hash():
    # 正文里的 # 不算标题（必须 # + 空格开头）
    text = "# 标题\n\nC# 是一种语言。\n"
    chunks = split_by_heading(text)
    assert len(chunks) == 1
    assert "C#" in chunks[0].text


# ---------- 句子边界 ----------

def test_sentence_not_cut_in_middle():
    text = "这是第一句话。这是第二句话。这是第三句话。"
    chunks = split_by_sentence(text, size=10)
    assert all(c.text.endswith("。") for c in chunks)


def test_sentence_respects_size():
    text = "短句。短句。短句。短句。短句。短句。"
    chunks = split_by_sentence(text, size=9)
    assert all(len(c.text) <= 12 for c in chunks)
