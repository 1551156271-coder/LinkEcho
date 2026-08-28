"""Fetch and normalize publicly available Zhu Ziqing prose from Wikisource."""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen


API_URL = "https://zh.wikisource.org/w/api.php"
SOURCE_BASE = "https://zh.wikisource.org/zh-hans/"

# Prose-first selection from the author's published collections.  Critical and
# pedagogical works are intentionally left out of the style corpus.
WORK_TITLES = [
    "匆匆", "歌聲", "春 (朱自清)", "溫州的蹤跡", "槳聲燈影裏的秦淮河", "航船中的文明",
    "背影", "女人", "白種人——上帝的驕子", "阿河", "飄零", "荷塘月色", "一封信", "儿女",
    "旅行雜記", "說夢", "海行雜記", "歐遊雜記/威尼斯", "歐遊雜記/佛羅倫司", "歐遊雜記/羅馬",
    "歐遊雜記/滂卑故城", "歐遊雜記/瑞士", "歐遊雜記/荷蘭", "歐遊雜記/柏林", "歐遊雜記/德瑞司登",
    "歐遊雜記/萊茵河", "歐遊雜記/巴黎", "歐遊雜記/西行通訊", "揚州的夏日", "看花 (朱自清)",
    "給亡婦", "你我", "冬天", "南京", "潭柘寺戒壇寺", "倫敦雜記/三家書店", "倫敦雜記/乞丐",
    "倫敦雜記/公園", "倫敦雜記/加爾東尼市場", "倫敦雜記/博物院", "倫敦雜記/吃的",
    "倫敦雜記/房東太太", "倫敦雜記/文人宅", "倫敦雜記/聖誕節",
]


class _BodyParagraphParser(HTMLParser):
    def __init__(self, *, drop_short: bool = False) -> None:
        super().__init__(convert_charrefs=True)
        self.paragraphs: list[str] = []
        self.drop_short = drop_short
        self._div_context: list[str | None] = []
        self._paragraph: list[str] | None = None

    @property
    def _header_depth(self) -> int:
        return self._div_context.count("header")

    @property
    def _license_depth(self) -> int:
        return self._div_context.count("license")

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = dict(attrs)
        classes = set((attributes.get("class") or "").split())
        if tag == "div":
            if attributes.get("id") == "headerContainer":
                self._div_context.append("header")
            elif "licenseContainer" in classes:
                self._div_context.append("license")
            else:
                self._div_context.append(None)
        elif tag == "p" and self._header_depth == 0 and self._license_depth == 0:
            self._paragraph = []

    def handle_endtag(self, tag: str) -> None:
        if tag == "p" and self._paragraph is not None:
            text = re.sub(r"[\s\u200b\u200c\u200d\ufeff]+", "", "".join(self._paragraph)).strip()
            metadata_only = re.fullmatch(r"[\d年月日時分\.\-（）()、，,\s]+", text or "")
            dated_note = bool(
                re.match(r"^(?:19|20)\d{2}年|^\d{1,2}月\d{1,2}日", text or "")
                and re.search(r"原载|原載|作。|作，|写毕|寫畢", text or "")
            )
            dated_note = dated_note or "原载" in (text or "") or "原載" in (text or "")
            tiny_fragment = self.drop_short and len(text or "") <= 8
            salutation = bool(re.fullmatch(r".+兄[：:]", text or ""))
            if (
                text
                and not metadata_only
                and not dated_note
                and not tiny_fragment
                and not salutation
                and re.search(r"[\u3400-\u9fff]", text)
            ):
                self.paragraphs.append(text)
            self._paragraph = None
        elif tag == "div" and self._div_context:
            self._div_context.pop()

    def handle_data(self, data: str) -> None:
        if self._paragraph is not None:
            self._paragraph.append(data)


def extract_passages_from_html(html: str, *, drop_short: bool = False) -> list[str]:
    """Return body paragraphs, excluding the page header and license banner."""
    parser = _BodyParagraphParser(drop_short=drop_short)
    parser.feed(html)
    parser.close()
    return parser.paragraphs


def _fetch_page(title: str) -> tuple[int, str]:
    query = urlencode(
        {
            "action": "parse",
            "page": title,
            "prop": "text|revid",
            "format": "json",
            "formatversion": "2",
            "variant": "zh-hans",
        }
    )
    request = Request(f"{API_URL}?{query}", headers={"User-Agent": "LinkEcho corpus builder/1.0"})
    for attempt in range(4):
        try:
            with urlopen(request, timeout=30) as response:
                payload = json.load(response)
            if "parse" not in payload:
                raise ValueError(f"Wikisource did not return a parsed page for {title!r}: {payload}")
            return int(payload["parse"]["revid"]), payload["parse"]["text"]
        except Exception as error:
            if "429" not in str(error) or attempt == 3:
                raise
            time.sleep(10 * (attempt + 1))
    raise RuntimeError("unreachable")


def _slug(title: str) -> str:
    return quote(title, safe="").lower()


def build_corpus(output_path: Path, sources_path: Path, *, refresh: bool = False) -> dict[str, int]:
    existing: list[dict] = []
    if output_path.exists():
        existing = [
            json.loads(line)
            for line in output_path.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        if refresh:
            existing = [record for record in existing if record.get("source_line") is not None]
    prior_sources: dict[str, dict] = {}
    if sources_path.exists() and not refresh:
        prior_sources = {
            item["title"]: item
            for item in json.loads(sources_path.read_text(encoding="utf-8")).get("works", [])
            if item.get("status") == "ok"
        }
    known_ids = {record["external_id"] for record in existing}
    known_text = {record["text"] for record in existing}
    source_records: list[dict] = []
    added = 0
    failed = 0

    for title in WORK_TITLES:
        if title in prior_sources:
            source_records.append(prior_sources[title])
            continue
        try:
            revision, html = _fetch_page(title)
            paragraphs = extract_passages_from_html(html, drop_short=True)
        except Exception as error:  # Keep a single unavailable page from losing the batch.
            failed += 1
            source_records.append({"title": title, "status": "error", "error": str(error)})
            continue
        source_url = f"{SOURCE_BASE}{quote(title, safe='')}"
        source_records.append(
            {
                "title": title,
                "status": "ok",
                "revision": revision,
                "source_url": source_url,
                "paragraph_count": len(paragraphs),
                "license_note": "页面授权栏标注为 Public domain；维基文库文字按 CC BY-SA 4.0 提供。",
            }
        )
        for index, text in enumerate(paragraphs, start=1):
            external_id = f"zhu-ziqing-{_slug(title)}-{index:03d}"
            if external_id in known_ids or text in known_text:
                continue
            existing.append(
                {
                    "external_id": external_id,
                    "work_title": title,
                    "author": "朱自清",
                    "language": "zh-Hans",
                    "source_url": source_url,
                    "source_line": None,
                    "text": text,
                }
            )
            known_ids.add(external_id)
            known_text.add(text)
            added += 1
        time.sleep(2.0)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8", newline="\n") as output:
        for record in existing:
            output.write(json.dumps(record, ensure_ascii=False, separators=(",", ":")) + "\n")
    sources_path.parent.mkdir(parents=True, exist_ok=True)
    sources_path.write_text(json.dumps({"author": "朱自清", "works": source_records}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {"existing": len(existing) - added, "added": added, "total": len(existing), "failed": failed}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("data/zhuziqing/passages.jsonl"))
    parser.add_argument("--sources", type=Path, default=Path("data/zhuziqing/sources.json"))
    parser.add_argument("--refresh", action="store_true", help="re-fetch and re-normalize all pages")
    args = parser.parse_args()
    print(json.dumps(build_corpus(args.output, args.sources, refresh=args.refresh), ensure_ascii=False))


if __name__ == "__main__":
    sys.exit(main())
