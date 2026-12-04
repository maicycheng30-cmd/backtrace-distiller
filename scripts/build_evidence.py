#!/usr/bin/env python3
"""校验观点卡的证据字段，按作品聚合生成 evidence-index.md。

观点卡是 JSON（每张卡一个对象），至少含：
  id, claim, work_id, t_start, t_end, quote, url
校验：时间码格式、时长范围、URL 是否为直链（非短链）。
"""
import argparse
import json
import os
import re
import sys
from urllib.parse import urlparse

TIME_RE = re.compile(r"^(\d{1,2}):(\d{2}):(\d{2})$")
SHORT_HOSTS = ("xhslink.com", "v.douyin.com", "t.cn", "dwz.cn", "b23.tv")


def secs(t):
    m = TIME_RE.match(str(t).strip())
    if not m:
        return None
    h, mnt, s = map(int, m.groups())
    return h * 3600 + mnt * 60 + s


def load_claims(path):
    if os.path.isdir(path):
        claims = []
        for name in sorted(os.listdir(path)):
            if not name.endswith(".json"):
                continue
            with open(os.path.join(path, name), encoding="utf-8") as f:
                claims.append(json.load(f))
        return claims
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    return data if isinstance(data, list) else data.get("claims", [])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("claims")
    ap.add_argument("-o", "--output", default="evidence-index.md")
    ap.add_argument("--works", default="works.json")
    ap.add_argument("--accepted", default="accepted_claims.json", help="通过校验的观点卡，供 build_skill.py 使用")
    args = ap.parse_args()

    claims = load_claims(args.claims)
    works = {}
    if os.path.exists(args.works):
        with open(args.works, encoding="utf-8") as f:
            wd = json.load(f)
        for w in wd.get("works", []):
            works[str(w["id"])] = w

    accepted, rejected = [], []
    for c in claims:
        reasons = []
        for key in ("id", "claim", "work_id", "t_start", "t_end", "quote", "url"):
            if not c.get(key):
                reasons.append(f"缺字段 {key}")
        s, e = secs(c.get("t_start", "")), secs(c.get("t_end", ""))
        if s is None or e is None:
            reasons.append("时间码格式不对，应为 HH:MM:SS")
        elif e < s:
            reasons.append("结束时间早于开始时间")
        if len(str(c.get("quote", ""))) > 30:
            reasons.append("原文引用超过 30 字")
        url = str(c.get("url", ""))
        host = urlparse(url).netloc.lower()
        if not host:
            reasons.append("链接为空")
        elif any(host.endswith(h) for h in SHORT_HOSTS):
            reasons.append("是短链，需要换成原视频直链")
        if reasons:
            rejected.append((c.get("id", "?"), reasons))
        else:
            accepted.append(c)

    # 按作品聚合
    by_work = {}
    for c in accepted:
        by_work.setdefault(c["work_id"], []).append(c)

    lines = ["# 证据索引", "", f"- 观点卡总数：{len(claims)}",
             f"- 通过校验：{len(accepted)}", f"- 淘汰：{len(rejected)}", ""]
    lines += ["## 按作品", ""]
    for wid, cards in sorted(by_work.items()):
        w = works.get(wid, {})
        lines.append(f"### {w.get('title', wid)}")
        lines.append(f"- 作品 ID：{wid}")
        lines.append(f"- 直链：{cards[0]['url']}")
        lines.append("")
        for c in sorted(cards, key=lambda x: secs(x["t_start"]) or 0):
            lines.append(f"- `{c['id']}` [{c['t_start']}–{c['t_end']}] {c['claim'][:60]}")
        lines.append("")

    if rejected:
        lines += ["## 淘汰记录", ""]
        for cid, reasons in rejected:
            lines.append(f"- `{cid}`：{'；'.join(reasons)}")

    with open(args.output, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    with open(args.accepted, "w", encoding="utf-8") as f:
        json.dump(accepted, f, ensure_ascii=False, indent=2)
    print(f"校验完成：{len(accepted)}/{len(claims)} 通过 -> {args.output}；通过卡 -> {args.accepted}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
