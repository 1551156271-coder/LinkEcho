"""Normalize a line-numbered Wikisource page snapshot into RAG passages."""

from __future__ import annotations

import json
import re
from pathlib import Path


def extract_chinese_passages(snapshot: str) -> list[dict[str, str]]:
    passages: list[dict[str, str]] = []
    section: str | None = None
    lines: list[str] = []

    def flush() -> None:
        if section and lines:
            passages.append({"section": section, "text": "\n".join(lines)})

    for raw_line in snapshot.splitlines():
        _, separator, content = raw_line.partition("\t")
        if not separator:
            continue
        heading = re.fullmatch(r"##\s*(\d+)", content.strip())
        if heading:
            flush()
            section = heading.group(1)
            lines = []
        elif section and "cite" not in content and re.search(r"[\u4e00-\u9fff]", content):
            lines.append(content.strip())
    flush()
    return passages


def main() -> None:
    work_dir = Path(__file__).parent / "corpus" / "feiniao"
    snapshot = (work_dir / "wikisource_snapshot.txt").read_text(encoding="utf-8")
    passages = extract_chinese_passages(snapshot)
    with (work_dir / "passages.jsonl").open("w", encoding="utf-8") as output:
        for item in passages:
            record = {
                "external_id": f"feiniao-zheng-zhenduo-{item['section']}",
                "work_title": "飞鸟集",
                "author": "泰戈尔",
                "translator": "郑振铎",
                "language": "zh-Hans",
                "source_url": "https://zh.wikisource.org/zh-hans/%E9%A3%9B%E9%B3%A5%E9%9B%86",
                **item,
            }
            output.write(json.dumps(record, ensure_ascii=False) + "\n")
    print(json.dumps({"passage_count": len(passages), "output": str(work_dir / "passages.jsonl")}, ensure_ascii=False))


if __name__ == "__main__":
    main()
