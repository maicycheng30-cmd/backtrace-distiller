#!/usr/bin/env python3
"""把浏览器枚举出的原始作品清单，规范成统一的 works.json。

原始清单 JSON 接受数组，每项至少含 url，可选 title / likes / date / duration。
字段别名自动兼容：link/href -> url, like_count/likes_count/digg_count -> likes,
create_time/publish_time -> date。

范围筛选：
  all       全部
  half      最近 183 天（需要 date 字段，缺日期的按未知处理并保留）
  top10     按点赞数取前 10
  recent10  按日期取最近 10
"""
import argparse
import json
import sys
from datetime import datetime, timedelta


def first(d, *keys, default=""):
    for k in keys:
        if k in d and d[k] not in (None, ""):
            return d[k]
    return default


def parse_count(v):
    """把 '1.2w' / '3.4万' / '1,234' / 1234 统一转成整数。"""
    if isinstance(v, (int, float)):
        return int(v)
    s = str(v).strip().replace(",", "").replace(" ", "")
    mult = 1
    for suffix, factor in (("w", 10000), ("W", 10000), ("万", 10000), ("k", 1000), ("K", 1000)):
        if s.endswith(suffix):
            mult = factor
            s = s[:-1]
            break
    try:
        return int(float(s) * mult)
    except ValueError:
        return 0


def normalize(item):
    url = str(first(item, "url", "link", "href")).strip()
    if not url:
        return None
    likes = first(item, "likes", "like_count", "likes_count", "digg_count", default=0)
    likes = parse_count(likes)
    date = str(first(item, "date", "create_time", "publish_time", "time", default=""))
    return {
        "id": str(first(item, "id", "note_id", "aweme_id", default=url)),
        "url": url,
        "title": str(first(item, "title", "desc", "description", default="")),
        "likes": likes,
        "date": date,
        "duration": first(item, "duration", default=0),
        "source": str(first(item, "source", default="browser")),
    }


def parse_date(s):
    if not s:
        return None
    s = str(s)
    for fmt in ("%Y-%m-%d", "%Y/%m/%d", "%Y-%m-%d %H:%M:%S", "%Y/%m/%d %H:%M"):
        try:
            return datetime.strptime(s[:19], fmt)
        except ValueError:
            continue
    if s.isdigit():
        try:
            ts = int(s)
            if ts > 1e12:
                ts //= 1000
            return datetime.fromtimestamp(ts)
        except (ValueError, OSError, OverflowError):
            return None
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("input", help="原始清单 JSON 文件")
    ap.add_argument("-o", "--output", default="works.json")
    ap.add_argument("--platform", choices=["douyin", "xhs"], required=True)
    ap.add_argument("--scope", choices=["all", "half", "top10", "recent10"], default="top10")
    args = ap.parse_args()

    with open(args.input, encoding="utf-8") as f:
        raw = json.load(f)
    if isinstance(raw, dict):
        raw = raw.get("works") or raw.get("items") or raw.get("data") or []

    works = []
    seen = set()
    for item in raw:
        w = normalize(item)
        if not w:
            continue
        key = w["id"] if w["id"] != w["url"] else w["url"]
        if key in seen:
            continue
        seen.add(key)
        works.append(w)

    total = len(works)
    if args.scope == "top10":
        works = sorted(works, key=lambda x: x["likes"], reverse=True)[:10]
    elif args.scope == "recent10":
        works = sorted(works, key=lambda x: parse_date(x["date"]) or datetime.min, reverse=True)[:10]
    elif args.scope == "half":
        cutoff = datetime.now() - timedelta(days=183)
        works = [w for w in works if (parse_date(w["date"]) or datetime.min) >= cutoff]

    out = {
        "platform": args.platform,
        "scope": args.scope,
        "total_found": total,
        "kept": len(works),
        "note": "只代表枚举时登录身份可见的作品",
        "works": works,
    }
    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(f"枚举 {total} 条，按 {args.scope} 留下 {len(works)} 条 -> {args.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
