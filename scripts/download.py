#!/usr/bin/env python3
"""对 works.json 里的每条作品，优先拿字幕，否则下载音轨。

失败的单条记进 manifest，不中断整体。每 10 条打印一次进度（AI 据此存盘）。
"""
import argparse
import json
import os
import subprocess
import sys

from envutil import find_ffmpeg, yt_dlp_cmd

# PATH 可能没刷新，统一用 python -m yt_dlp 调用，最可靠
YTDLP = yt_dlp_cmd()
# yt-dlp 的 -x 后处理需要 ffmpeg；找不到时交由 yt-dlp 自己报错
_FFMPEG = find_ffmpeg()


def run_ytdlp(url, extra, outtmpl):
    cmd = YTDLP + ["--no-warnings", "--no-playlist", "-o", outtmpl]
    if _FFMPEG:
        cmd += ["--ffmpeg-location", os.path.dirname(_FFMPEG)]
    cmd += extra + [url]
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        return p.returncode == 0, (p.stderr or p.stdout or "").strip()[-300:]
    except (FileNotFoundError, subprocess.TimeoutExpired, OSError) as e:
        return False, str(e)[:300]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("works")
    ap.add_argument("-o", "--outdir", default="media")
    ap.add_argument("--manifest", default="manifest.json")
    ap.add_argument("--prefer-subs", action="store_true", help="优先下载现成字幕")
    args = ap.parse_args()

    with open(args.works, encoding="utf-8") as f:
        data = json.load(f)
    works = data["works"] if isinstance(data, dict) else data

    os.makedirs(args.outdir, exist_ok=True)
    manifest = []
    if os.path.exists(args.manifest):
        with open(args.manifest, encoding="utf-8") as f:
            manifest = json.load(f).get("items", [])
    done_ids = {m["id"] for m in manifest if m.get("status") in ("subtitle", "audio")}

    for i, w in enumerate(works, 1):
        wid = str(w.get("id") or w["url"])
        if wid in done_ids:
            continue
        stem = os.path.join(args.outdir, wid)
        entry = {"id": wid, "url": w["url"], "title": w.get("title", ""),
                 "status": "failed", "file": "", "error": ""}

        # 第一步：字幕
        got = False
        if args.prefer_subs:
            extra = ["--write-auto-subs", "--write-subs", "--sub-langs", "zh.*,en.*",
                     "--skip-download", "--convert-subs", "vtt"]
            ok, msg = run_ytdlp(w["url"], extra, stem + ".%(ext)s")
            if ok:
                vtts = [x for x in os.listdir(args.outdir)
                        if x.startswith(wid + ".") and x.endswith(".vtt")]
                if vtts:
                    entry.update(status="subtitle", file=os.path.join(args.outdir, vtts[0]))
                    got = True

        # 第二步：音轨
        if not got:
            extra = ["-x", "--audio-format", "m4a", "--audio-quality", "5"]
            ok, msg = run_ytdlp(w["url"], extra, stem + ".%(ext)s")
            if ok:
                m4as = [x for x in os.listdir(args.outdir)
                        if x.startswith(wid + ".") and x.endswith(".m4a")]
                if m4as:
                    entry.update(status="audio", file=os.path.join(args.outdir, m4as[0]))
                    got = True
                else:
                    entry["error"] = "yt-dlp 成功但没找到 m4a 文件"
            else:
                entry["error"] = msg

        manifest.append(entry)
        if i % 10 == 0:
            with open(args.manifest, "w", encoding="utf-8") as f:
                json.dump({"items": manifest}, f, ensure_ascii=False, indent=2)
            print(f"已处理 {i}/{len(works)} 条")

    with open(args.manifest, "w", encoding="utf-8") as f:
        json.dump({"items": manifest}, f, ensure_ascii=False, indent=2)

    ok_count = sum(1 for m in manifest if m.get("status") in ("subtitle", "audio"))
    print(f"完成：{ok_count}/{len(manifest)} 条拿到媒体，清单 -> {args.manifest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
