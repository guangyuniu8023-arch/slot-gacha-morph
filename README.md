# slot-gacha-morph

将单张人像、情侣或萌宠照片制作成 **1080×1920 · 60fps** 抖音爆款**「命运老虎机盲盒抽卡 · SSR 隐藏款出金」**竖屏视频（MP4）的 Agent Skill。

## 效果特点
- **拟物霓虹老虎机滚轮**：支持 `R` / `SR` / `SSR` 稀有度分级与动态模糊滚动，滚轮减速定格瞬间强闪变身。
- **SSR 隐藏款出金高潮**：终局抽爆出红金 `SSR 隐藏款` 横幅 + 漫天金色星尘粒子，并支持出金瞬间无缝切入 4–5 秒 AI 生视频（I2V）高燃大片动态。
- **纯动效交互音轨（无背景音乐）**：默认仅保留与滚轮每一格精确同步的机械咔哒减速声（`tick-tick... DING!`）与 SSR 出金和弦冲击音效，方便导入抖音 / 剪映自由配乐。

## 目录结构
- [`SKILL.md`](./SKILL.md) — Agent 完整执行协议与质检门禁
- [`references/prompts.md`](./references/prompts.md) — 跨次元盲盒 / 平行身份 / 萌宠硬核反差盲盒 Prompt 预设与 SSR I2V 模板
- [`scripts/render.py`](./scripts/render.py) — 独立 1080×1920 60fps 合成与质检脚本
- [`requirements.txt`](./requirements.txt) — Python 依赖

## 快速运行
```bash
pip install -r requirements.txt
python scripts/render.py --manifest path/to/manifest.json --out path/to/out
```
输出 `output.mp4`（H.264 `yuv420p` + AAC 纯动效音轨）、`qa_contact_sheet.jpg` 与 `cover.jpg`。
