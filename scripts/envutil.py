"""共享的环境定位工具：在 PATH 没刷新时也能找到 yt-dlp / ffmpeg。

被 check_env.py 和 download.py 共用。不改动系统 PATH，只在 Python 内部解析出可用路径。
"""
import glob
import os
import shutil
import subprocess
import sys
import sysconfig

WIN = os.name == "nt"


def expand(p):
    return os.path.expandvars(os.path.expanduser(p))


def find_binary(name, extra_hints=()):
    """返回可执行文件的绝对路径，找不到返回 None。"""
    # 1. PATH
    found = shutil.which(name)
    if found:
        return found

    exe = name + (".exe" if WIN else "")
    hints = list(extra_hints)

    # 2. 当前 Python 的 Scripts 目录（pip 安装位置）
    try:
        hints.append(os.path.join(sysconfig.get_path("scripts"), exe))
    except Exception:
        pass

    # 3. 常见安装位置（Windows）
    if WIN:
        home = expand("%USERPROFILE%")
        hints += [
            os.path.join(home, "AppData", "Local", "Microsoft", "WinGet",
                         "Packages", "Gyan.FFmpeg*", "*", "bin", "ffmpeg.exe"),
            os.path.join(home, "AppData", "Local", "Microsoft", "WinGet",
                         "Packages", "Gyan.FFmpeg*", "bin", "ffmpeg.exe"),
            os.path.join(home, "AppData", "Local", "Programs", "ffmpeg", "bin", "ffmpeg.exe"),
            os.path.join(home, "scoop", "apps", "ffmpeg", "current", "bin", "ffmpeg.exe"),
        ]
    else:
        hints += ["/usr/local/bin/" + name, "/opt/homebrew/bin/" + name]

    for h in hints:
        for p in glob.glob(expand(h)):
            if os.path.isfile(p) and os.access(p, os.X_OK):
                return p
    return None


def find_yt_dlp():
    return find_binary("yt-dlp")


def find_ffmpeg():
    return find_binary("ffmpeg")


def yt_dlp_cmd():
    """返回调用 yt-dlp 的命令前缀。

    优先用 `python -m yt_dlp`：在 Windows 上 pip 生成的 .exe 启动器
    偶尔会因为环境/PATH 问题静默失败，而模块调用总是可靠。
    """
    probe = subprocess.run(
        [sys.executable, "-m", "yt_dlp", "--version"],
        capture_output=True, text=True, timeout=30,
    )
    if probe.returncode == 0:
        return [sys.executable, "-m", "yt_dlp"]
    path = find_yt_dlp()
    if path:
        return [path]
    return ["yt-dlp"]
