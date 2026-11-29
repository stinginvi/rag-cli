"""解析 + 切分，把目录里的文档变成 chunks.jsonl。

用法：
    .venv/Scripts/python.exe cli.py data
    .venv/Scripts/python.exe cli.py data/guide.md --strategy heading
    .venv/Scripts/python.exe cli.py data --strategy fixed --size 300 --overlap 30
"""

import argparse
import hashlib
import json
import logging
import sys
from pathlib import Path

from chunker import split
from parsers import SUPPORTED, ParseError, parse

logger = logging.getLogger(__name__)

END_PUNCT = "。！？.!?\"'）)"
SHORT_CHUNK = 50          # 少于这么多字算超短块


def file_hash(path: Path) -> str:
    """文件内容的 sha256，用来跳过重复上传。"""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def collect_files(root: Path) -> list[Path]:
    """单文件直接返回；目录递归找支持的格式。"""
    if root.is_file():
        return [root] if root.suffix.lower() in SUPPORTED else []
    # 注意括号：生成器表达式要写在 sorted() 里面，直接生成 Path 才能排序
    return sorted(p for p in root.rglob("*") if p.suffix.lower() in SUPPORTED)


def split_text(text: str, strategy: str, size: int, overlap: int,
               source: str) -> list[dict]:
    """按策略调用切分，把参数配对——heading 不接受 size/overlap。"""
    if strategy == "heading":
        chunks = split(text, strategy=strategy, source=source)
    elif strategy == "sentence":
        chunks = split(text, strategy=strategy, source=source, size=size)
    else:
        chunks = split(text, strategy=strategy, source=source,
                       size=size, overlap=overlap)
    return [c.to_dict() for c in chunks]


def summarize(chunks: list[dict]) -> dict:
    """切分质量：块数、平均长度、超短块、断句数。"""
    # TODO（Day 3）：
    #   lens = [len(c["text"]) for c in chunks]
    #   返回 dict：count / avg / short（< SHORT_CHUNK）/ bad_end（块尾不在 END_PUNCT）
    #   注意 chunks 为空时不要让 avg 除零
    return {"count": len(chunks),
            "avg": sum(len(c["text"]) for c in chunks) // len(chunks) if chunks else 0,
            "short": sum(1 for c in chunks if len(c["text"]) < SHORT_CHUNK),
            "bad_end": sum(1 for c in chunks if c["text"][-1] not in END_PUNCT)}



def run(root: Path, out_path: Path, strategy: str, size: int, overlap: int,
        verbose: bool) -> None:
    files = collect_files(root)
    if not files:
        print(f"没有找到可处理的文件：{root}")
        return

    seen: dict[str, str] = {}       # 内容哈希 -> 第一次出现的文件名
    all_chunks: list[dict] = []
    failed: list[tuple[str, str]] = []
    base = root if root.is_dir() else root.parent

    for path in files:
        rel = str(path.relative_to(base))   # 子目录里的同名文件靠它区分

        digest = file_hash(path)            # 别叫 hash，会遮蔽内置函数
        if digest in seen:
            print(f"[跳过] {rel} 和 {seen[digest]} 内容相同")
            continue
        seen[digest] = rel                  # 这一行漏了，去重就永远不生效

        # 单个文件失败不能拖垮整批，try 必须在循环里
        try:
            text = parse(path)
            chunks = split_text(text, strategy, size, overlap, rel)
        except ParseError as e:
            logger.warning("%s 解析失败：%s", rel, e)
            failed.append((rel, str(e)))
            continue
        except Exception as e:
            logger.exception("%s 处理时出现未预期错误", rel)
            failed.append((rel, f"未预期错误：{e}"))
            continue

        all_chunks.extend(chunks)
        if verbose:
            print(f"[完成] {rel}  {len(chunks)} 块")

    with out_path.open("w", encoding="utf-8") as f:
        for chunk in all_chunks:
            f.write(json.dumps(chunk, ensure_ascii=False) + "\n")

    stats = summarize(all_chunks)
    print(f"\n处理 {len(files)} 个文件，失败 {len(failed)} 个")
    print(f"共 {stats['count']} 块，平均 {stats['avg']} 字，"
          f"超短块 {stats['short']}，断句 {stats['bad_end']}")
    print(f"已写入 {out_path}")

    if failed:
        print("\n失败清单：")
        for name, reason in failed:
            print(f"  {name}: {reason}")


def main() -> None:
    parser = argparse.ArgumentParser(description="文档解析与切分")
    parser.add_argument("path", help="文件或目录")
    parser.add_argument("--strategy", default="fixed",
                        choices=["fixed", "heading", "sentence"])
    parser.add_argument("--size", type=int, default=500)
    parser.add_argument("--overlap", type=int, default=50)
    parser.add_argument("--out", default="chunks.jsonl")
    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args()

    sys.stdout.reconfigure(encoding="utf-8")
    logging.basicConfig(level=logging.WARNING)

    run(Path(args.path), Path(args.out), args.strategy,
        args.size, args.overlap, args.verbose)


if __name__ == "__main__":
    main()
