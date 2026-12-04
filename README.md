# 可回源博主蒸馏器（backtrace-distiller）

把抖音 / 小红书博主的主页，蒸馏成一个**能答疑、能诊断、每条观点都能追到原视频具体时间点**的 AI 专家 Skill。

## 它和别的蒸馏工具不一样在哪

市面上的博主蒸馏工具大多给你一个"像博主的文风"，这个给你的是一个**能追责的专家**：

- 每条观点绑定**视频标题 + 时间码 + 原视频直链**，点开就能核对
- 回答时按四档标注：【作者原意】（有原片证据）/【AI 归纳】（跨视频整理）/【基于作者方法的 AI 推演】/【资料不足】
- 不冒充博主本人，明确区分 AI 整理和原作者观点

## 能做什么

- 给一个博主主页链接，自动枚举作品、下载字幕或音轨、本地转写
- 从内容里提取观点卡、方法、判断标准、案例、边界
- 每条观点做证据绑定：时间码校验、链接直链校验、去重
- 生成一个可安装的专家 Skill（能力地图 + 观点卡 + 证据索引）
- 支持中断续跑、增量同步新视频

## 三条铁律

1. **无料不蒸** —— 所有内容来自主页可见作品，不凭模型记忆编造
2. **无证据不成卡** —— 每条观点必须绑定具体视频时间码和原链接
3. **不冒充本人** —— 产出的是"基于公开内容由 AI 整理的顾问"

## 安装

适用于 WorkBuddy（或兼容 Claude Skill 格式的助手）。

把本仓库的 `backtrace-distiller` 目录放到助手的 skills 目录：

- WorkBuddy 用户级：`~/.workbuddy/skills/backtrace-distiller`
- Claude Code：`~/.claude/skills/backtrace-distiller`

也可以直接下载仓库的 zip，解压后放进 skills 目录。

## 运行环境

首次使用需要装三个依赖（都已写成脚本自动定位，PATH 没刷新也能找到）：

```bash
python -m pip install yt-dlp faster-whisper
winget install Gyan.FFmpeg
```

检测环境是否就绪：

```bash
python scripts/check_env.py
```

全部显示 `all_ok: true` 就可以用了。

## 用法

重开一个对话，说：

```
蒸馏这个博主：<抖音/小红书主页链接>
```

它会问三个问题：处理范围（默认半年内 Top10）、转写方式（默认本地）、要不要限定主题。之后全自动跑完，中途可以打断，同一个对话里说"继续"接着跑。

换对话续跑就说：`继续蒸馏，目录在 <工作目录完整路径>`。

## 磁盘占用

- 视频字幕 / 音轨、逐字稿、观点卡、专家包、语音模型，全部放在工作区目录，**不占 C 盘**
- Whisper 模型缓存默认放在 `manifest.json` 同级的 `_model_cache/`，可用 `--cache-dir` 改成共享目录
- 本地转写用 CPU，不占显存

## 目录结构

```
backtrace-distiller/
├── SKILL.md                  # 完整工作流（10 步）
├── README.md
├── LICENSE
├── scripts/
│   ├── check_env.py          # 检查 yt-dlp / ffmpeg / faster-whisper
│   ├── envutil.py            # 跨平台定位可执行程序
│   ├── enumerate.py          # 作品筛选、去重、范围过滤
│   ├── download.py           # 优先字幕、否则音轨，断点续跑
│   ├── transcribe.py         # 本地转写，带时间码
│   ├── build_evidence.py     # 校验时间码和链接，生成证据索引
│   └── build_skill.py        # 从观点卡生成专家 Skill
└── references/
    ├── platform-notes.md     # 抖音 / 小红书枚举方法与坑
    ├── transcribe-guide.md   # 转写环境安装与模型档位
    ├── extraction-framework.md
    ├── skill-template.md
    └── test-prompts-template.md
```

## 合规边界

- 只处理用户浏览器当前登录身份**可见的公开作品**
- 不碰付费、私密、已删除内容，不破解验证码，不绕过风控，不导出 Cookie
- 登录由用户在自己浏览器完成，验证码用户手动过
- 不对外传播逐字稿和原视频，分享包只含观点卡与出处链接

## License

MIT —— 见 [LICENSE](LICENSE)。
