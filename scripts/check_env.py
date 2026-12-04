#!/usr/bin/env python3
"""检查蒸馏所需的本地环境：yt-dlp、ffmpeg、faster-whisper。

只做检测和提示，不自动安装任何东西（避免在没有用户确认时改动环境）。
即使 PATH 没刷新，也会去常见安装位置查找；yt-dlp 用 python -m 方式探测。
以 JSON 输出，方便 AI 读取。
"""
import json
import subprocess
import sys

from envutil import find_ffmpeg, yt_dlp_cmd


def run(cmd):
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        return p.returncode == 0, (p.stdout or "").strip()
    except (FileNotFoundError, subprocess.TimeoutExpired, OSError):
        return False, ""


def main():
    results = []

    ok, out = run([sys.executable, "--version"])
    results.append({"name": "python", "ok": ok, "path": sys.executable,
                    "version": out if ok else "", "install": "" if ok else "需要 Python 3.10+"})

    cmd = yt_dlp_cmd()
    ok, out = run(cmd + ["--version"])
    results.append({"name": "yt-dlp", "ok": ok, "path": " ".join(cmd),
                    "version": out.splitlines()[0][:120] if out else "",
                    "install": "" if ok else "pip install yt-dlp"})

    ffmpeg = find_ffmpeg()
    ok, out = run([ffmpeg, "-version"]) if ffmpeg else (False, "")
    results.append({"name": "ffmpeg", "ok": ok, "path": ffmpeg or "",
                    "version": out.splitlines()[0][:120] if out else "",
                    "install": "" if ok else "Windows: winget install Gyan.FFmpeg"})

    ok, out = run([sys.executable, "-c", "import faster_whisper; print(faster_whisper.__version__)"])
    results.append({"name": "faster-whisper", "ok": ok, "path": "",
                    "version": out if ok else "",
                    "install": "" if ok else "pip install faster-whisper"})

    report = {
        "results": results,
        "all_ok": all(r["ok"] for r in results),
        "note": "yt-dlp/ffmpeg 是下载音轨必需；faster-whisper 只在本地转写时必需（已有字幕可不需要）",
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["all_ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
