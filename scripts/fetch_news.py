"""매일노동뉴스 RSS에서 안전 관련 기사의 제목·링크·날짜만 모아 news.json을 만든다.

매체가 전재·재배포·AI 활용을 금지하므로 본문, 요약문(description), 사진은 저장하지 않는다.
사용법: fetch_news.py <출력 파일> [이전 news.json]
"""
import json
import os
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone

FEED = "https://www.labortoday.co.kr/rss/allArticle.xml"
LINK = re.compile(r"https://www\.labortoday\.co\.kr/news/articleView\.html\?idxno=\d+")
KST = timezone(timedelta(hours=9))
KEEP_DAYS, MAX_ITEMS = 30, 30
TOPIC = re.compile(
    r"(?<!환자)안전(?!망)|산재|산업재해|중대재해|작업중지|위험성\s?평가|사망사고|직업병|직업성|과로사"
    r"|추락|끼임|질식|폭발|누출|화학물질|유해물질|한파|폭염"
)


def parse(raw):
    items = []
    for it in ET.fromstring(raw).iter("item"):
        title = " ".join((it.findtext("title") or "").split())
        link = (it.findtext("link") or "").strip()
        date = (it.findtext("pubDate") or "").strip()[:10]
        if title and LINK.fullmatch(link) and re.fullmatch(r"\d{4}-\d\d-\d\d", date):
            items.append({"title": title, "link": link, "date": date})
    return items


def merge(new, old, today):
    cutoff = (today - timedelta(days=KEEP_DAYS)).strftime("%Y-%m-%d")
    seen = {i["link"]: i for i in old}
    seen.update({i["link"]: i for i in new if TOPIC.search(i["title"])})
    kept = [i for i in seen.values() if i["date"] >= cutoff]
    kept.sort(key=lambda i: (i["date"], int(i["link"].rsplit("=", 1)[1])), reverse=True)
    return kept[:MAX_ITEMS]


def main():
    out = sys.argv[1]
    old = []
    if len(sys.argv) > 2 and os.path.exists(sys.argv[2]):
        with open(sys.argv[2], encoding="utf-8") as f:
            old = json.load(f)["items"]
    req = urllib.request.Request(FEED, headers={"User-Agent": "Mozilla/5.0 (compatible; rss-reader)"})
    with urllib.request.urlopen(req, timeout=30) as r:
        new = parse(r.read())
    if not new:
        sys.exit("RSS에서 기사를 읽지 못했습니다. 이전 목록을 유지합니다.")
    now = datetime.now(KST)
    items = merge(new, old, now)
    with open(out, "w", encoding="utf-8") as f:
        json.dump({"source": "매일노동뉴스", "updated": now.isoformat(timespec="minutes"), "items": items},
                  f, ensure_ascii=False, indent=1)
    print(f"RSS {len(new)}건 중 안전 관련 기사 반영, 목록 {len(items)}건")
    for i in items:
        print(i["date"], i["title"])


if __name__ == "__main__":
    main()
