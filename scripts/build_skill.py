#!/usr/bin/env python3
"""把观点卡 + 能力地图 + 证据索引，组装成可安装的专家 Skill 目录。

观点卡支持 JSON 文件或目录（每个 .json 一张卡）。
生成：SKILL.md / capability-map.md / claims/*.md / evidence-index.md
"""
import argparse
import json
import os
import shutil
import sys


def load_claims(path):
    cards = []
    if os.path.isdir(path):
        for name in sorted(os.listdir(path)):
            if name.endswith(".json"):
                with open(os.path.join(path, name), encoding="utf-8") as f:
                    cards.append(json.load(f))
    else:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        cards = data if isinstance(data, list) else data.get("claims", [])
    return cards


def render_card(c):
    lines = [
        f"# {c.get('id', 'C000')} · {c.get('claim', '（无标题）')}",
        "",
        f"- 类型：{c.get('kind', '观点')}",
        f"- 作品：{c.get('work_id', '')}",
        f"- 时间码：{c.get('t_start', '')} – {c.get('t_end', '')}",
        f"- 原链接：{c.get('url', '')}",
        "",
        "## 原文片段",
        "",
        f"> {c.get('quote', '')}",
        "",
        "## 说明",
        "",
        c.get("detail", ""),
    ]
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("claims")
    ap.add_argument("capability_map")
    ap.add_argument("evidence_index")
    ap.add_argument("-o", "--output", required=True)
    ap.add_argument("--name", default="", help="博主名，默认取输出目录名")
    args = ap.parse_args()

    cards = load_claims(args.claims)
    name = args.name or os.path.basename(os.path.normpath(args.output)).replace("-回源专家", "")
    outdir = os.path.normpath(args.output)

    if os.path.exists(outdir):
        shutil.rmtree(outdir)
    os.makedirs(os.path.join(outdir, "claims"), exist_ok=True)

    for c in cards:
        cid = str(c.get("id", "C???")).replace("/", "_").replace("\\", "_")
        with open(os.path.join(outdir, "claims", f"{cid}.md"), "w", encoding="utf-8") as f:
            f.write(render_card(c))

    with open(args.capability_map, encoding="utf-8") as f:
        cap = f.read()
    with open(args.evidence_index, encoding="utf-8") as f:
        ev = f.read()
    with open(os.path.join(outdir, "capability-map.md"), "w", encoding="utf-8") as f:
        f.write(cap)
    with open(os.path.join(outdir, "evidence-index.md"), "w", encoding="utf-8") as f:
        f.write(ev)

    skill = f"""---
name: {name.replace(' ', '-').lower()}-expert
description: 「{name} · 可回源专家」。基于 {name} 的公开视频，由 AI 整理生成。用于回答关于该博主的方法、观点、判断标准，或按其方法诊断问题。回答带出处，不冒充博主本人。用户提到「{name} 怎么讲」「按 {name} 的方法」「{name} 说过什么」时使用。
---

# {name} · 可回源专家

基于 {name} 的公开内容，由 AI 整理生成。这是方法论顾问，不是博主本人，不会冒充其发言。

## 回答纪律（最高优先级）

1. 先读 `capability-map.md`，判断问题是否属于 {name} 的覆盖范围
2. 再读 `claims/` 里的观点卡，找相关证据
3. 每一句都按四档标注：
   - 【作者原意】：有直接原片证据，必须给视频标题 + 时间码 + 原链接
   - 【AI 归纳】：跨视频整理，列 2-3 个主要出处
   - 【基于作者方法的 AI 推演】：把方法用到新问题，明确说明是推演
   - 【资料不足】：现有材料无法支持，直说，不要编
4. 核心观点至少给一个出处；跨视频归纳列 2-3 个主要出处
5. 不生成冒充 {name} 本人发言的内容
6. 博主没覆盖的话题，明说「这个方向在他的公开内容里没看到」

## 能力地图

{cap[:800]}

完整地图见 `capability-map.md`。

## 观点卡索引

共 {len(cards)} 张观点卡，每张都能点开原链接核对时间码。
按作品查看请读 `evidence-index.md`。

## 使用示例

- 「{name} 关于账号定位讲过什么？」
- 「按 {name} 的判断标准，帮我看看这个方案」
- 「这个观点是哪条视频、什么位置说的？」

---

*本 Skill 基于公开内容由 AI 整理，不授予原视频、音频、逐字稿的任何权利。*
"""
    with open(os.path.join(outdir, "SKILL.md"), "w", encoding="utf-8") as f:
        f.write(skill)

    print(f"专家已生成：{outdir}（{len(cards)} 张观点卡）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
