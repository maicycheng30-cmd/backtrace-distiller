# 本地转写指南

## 依赖

| 工具 | 作用 | 安装 |
| --- | --- | --- |
| yt-dlp | 下载字幕或音轨 | `pip install yt-dlp` |
| ffmpeg | 音频格式转换 | Windows: `winget install Gyan.FFmpeg`；macOS: `brew install ffmpeg` |
| faster-whisper | 本地语音转文字 | `pip install faster-whisper` |

运行 `python scripts/check_env.py` 一次性检查。脚本只检测不安装，避免未经用户同意改环境。

## 模型档位

| 档位 | 准确率 | 速度 | 何时用 |
| --- | --- | --- | --- |
| tiny | 最低 | 最快 | 只做粗定位 |
| base | 约七成 | 快 | 默认，够定位观点出处 |
| small | 较高 | 中等 | 用户要更准的背景噪音多的视频 |
| medium | 高 | 慢 | 关键视频、用户明确要求 |

每升一档，转写时间大约翻倍。默认 base。

## 时间码格式

逐字稿每行固定 `[HH:MM:SS] 文本`，例如：

```
[00:00:12] 今天我们聊一下账号定位这个问题
[00:00:19] 很多人一上来就想做大而全的号
```

观点卡里的 `t_start` / `t_end` 必须用同样的 `HH:MM:SS` 格式，`build_evidence.py` 会校验。

## 有字幕时跳过转写

如果 `download.py` 已经拿到现成字幕（status=subtitle），不要再做本地转写。字幕本身就是带时间码的，直接从 VTT 里读时间码和文本。

## 失败处理

- 某条音轨转写出错：记进 `job.json` 的失败列表，跳过继续下一条
- 整批失败：检查 ffmpeg 是否在 PATH 里、音轨文件是否完整
- 用户选了网络转写：按他指定的接口和 Key 走，开始前确认费用上限，结果仍然写成同样的 `[HH:MM:SS]` 格式
