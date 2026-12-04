#!/usr/bin/env python3
"""用 faster-whisper 把 m4a 音轨转成带时间码的逐字稿。

输出格式：每行 [HH:MM:SS] 文本，方便观点卡绑定时间码。
已转写的作品自动跳过，支持中断续跑。
"""
import argparse
import json
import os
import re
import sys


def fmt_time(seconds):
    s = int(seconds)
    h, s = divmod(s, 3600)
    m, s = divmod(s, 60)
    return f"[{h:02d}:{m:02d}:{s:02d}]"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("manifest")
    ap.add_argument("-o", "--outdir", default="transcripts")
    ap.add_argument("--model", default="base")
    ap.add_argument("--cache-dir", default=None,
                    help="Whisper 模型缓存目录，默认放在 manifest.json 同级的 _model_cache/")
    args = ap.parse_args()

    # 模型默认走 Hugging Face 缓存（C 盘）。这里改到工作区，避免占系统盘。
    # 必须在 import faster_whisper 之前设置：huggingface_hub 在导入时读取环境变量。
    if args.cache_dir:
        cache_dir = os.path.abspath(args.cache_dir)
    else:
        cache_dir = os.path.join(
            os.path.dirname(os.path.abspath(args.manifest)), "_model_cache")
    os.makedirs(cache_dir, exist_ok=True)
    os.environ["HF_HOME"] = cache_dir
    os.environ["HF_HUB_CACHE"] = os.path.join(cache_dir, "hub")
    print(f"模型缓存目录：{cache_dir}")

    try:
        from faster_whisper import WhisperModel
    except ImportError:
        print("缺少 faster-whisper，请先 pip install faster-whisper", file=sys.stderr)
        return 2

    with open(args.manifest, encoding="utf-8") as f:
        items = json.load(f).get("items", [])
    os.makedirs(args.outdir, exist_ok=True)

    jobs = [m for m in items if m.get("status") == "audio" and m.get("file")]
    if not jobs:
        print("没有需要转写的音轨（可能全部已有字幕，或都没有拿到媒体）")
        return 0

    print(f"加载模型 {args.model}，共 {len(jobs)} 条待转写")
    model = WhisperModel(args.model, device="cpu", compute_type="int8")

    for i, job in enumerate(jobs, 1):
        wid = str(job["id"])
        outpath = os.path.join(args.outdir, f"{wid}.md")
        if os.path.exists(outpath) and os.path.getsize(outpath) > 0:
            print(f"[{i}/{len(jobs)}] {wid} 已转写，跳过")
            continue

        segments, _info = model.transcribe(job["file"], beam_size=5, language="zh")
        lines = [f"# {job.get('title', wid)}", f"# 来源: {job.get('url', '')}", ""]
        for seg in segments:
            text = re.sub(r"\s+", " ", (seg.text or "").strip())
            if text:
                lines.append(f"{fmt_time(seg.start)} {text}")
        with open(outpath, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
        print(f"[{i}/{len(jobs)}] {wid} -> {outpath}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
