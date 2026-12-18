"""Compile one news-library file from a day of Wikipedia's Current events portal (organiser tool, not used in play).

    python data/news/compile_wikipedia.py 2008-09-15 lehman "Lehman Brothers collapse" raw.txt

raw.txt is the page's wikitext, saved by hand from
https://en.wikipedia.org/wiki/Portal:Current_events/2008_September_15?action=raw
Writes many_earths/data/news/<date>-<slug>.json with at most 25 items: title, source, cites, url, date, tier, topic.
Text is CC BY-SA 4.0 (Wikipedia contributors); each file carries that licence line. Check every file by hand
before it is checked in and set "verified" to the checker's name; the engine shows unverified files as samples.
"""
import datetime
import json
import re
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parents[2] / "many_earths" / "data" / "news"
HINT = re.compile(r"\b(1[89]\d\d|20\d\d|January|February|March|April|May|June|July|August|September|October|"
                  r"November|December|Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday|yesterday|today|"
                  r"tonight|tomorrow|last (?:week|month|year)|next (?:week|month|year))\b", re.I)
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December"]


def plain(s):
    s = re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]", r"\1", s)        # [[a|b]] -> b, [[a]] -> a
    s = re.sub(r"\[https?://[^\]]*\]", "", s)      # drop citation links
    s = re.sub(r"<[^>]*>", "", s).replace("'''", "").replace("''", "")
    return re.sub(r"\s+", " ", s).strip()


def items(raw, date):
    topic, out = "general", []
    for line in raw.splitlines():
        h = re.match(r"^'''(.+?)'''\s*$", line.strip())
        if h:
            topic = h.group(1).strip().lower()
            continue
        cite = re.search(r"\[(https?://\S+) \(?([^)\]]*)\)?\]", line)
        if not line.startswith("*") or not cite:
            continue
        title = plain(line.lstrip("*"))
        if len(title) > 200:
            title = title[:197].rstrip() + "..."
        out.append({"title": title, "source": "Wikipedia Current events", "cites": cite.group(2).strip("'"),
                    "url": cite.group(1), "date": date, "tier": "C", "topic": topic})
    by_topic = {}
    for it in out:
        by_topic.setdefault(it["topic"], []).append(it)
    mixed = []                                   # one per topic in turn, so no one subject fills the file
    while any(by_topic.values()) and len(mixed) < 25:
        for t in list(by_topic):
            if by_topic[t] and len(mixed) < 25:
                mixed.append(by_topic[t].pop(0))
    return mixed


def main():
    date, slug, label, raw_path = sys.argv[1:5]
    y, m, d = (int(x) for x in date.split("-"))
    page = f"Portal:Current_events/{y}_{MONTHS[m - 1]}_{d}"
    doc = {"id": f"{date}-{slug}", "date": date, "label": label, "tier": "C",
           "licence": f"Text: Wikipedia contributors, {page}, CC BY-SA 4.0 "
                      "(https://creativecommons.org/licenses/by-sa/4.0/). Changed: wiki markup and citations removed, "
                      "items cut to 200 characters, at most 25 items picked one topic at a time.",
           "page": f"https://en.wikipedia.org/wiki/{page}",
           "compiled": datetime.date.today().isoformat(), "verified": "",
           "items": items(Path(raw_path).read_text(encoding="utf-8"), date)}
    OUT.mkdir(parents=True, exist_ok=True)
    p = OUT / f"{doc['id']}.json"
    p.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(p, len(doc["items"]))
    for i, it in enumerate(doc["items"]):          # Dredd N4: hindsight hints for the human checker to read
        if HINT.search(it["title"]):
            print(f"  check item {i}: {it['title'][:100]}")
    print("Then: check by hand, set verified, and run python -m many_earths.news freeze")


if __name__ == "__main__":
    main()
