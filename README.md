# slot-gacha-morph

将单张人像、情侣或萌宠照片制作成 **1080×1920 · 60fps** 抖音爆款**「命运老虎机盲盒抽卡 · SSR 隐藏款出金」**竖屏视频（MP4）的 Agent Skill。

## 效果特点
- **拟物霓虹老虎机滚轮**：支持 `R` / `SR` / `SSR` 稀有度分级与纯 NumPy 垂直动态模糊滚动，滚轮减速定格瞬间强闪变身。
- **SSR 隐藏款出金高潮**：终局抽爆红金 `SSR 隐藏款` 横幅 + 漫天金色星尘粒子，并支持出金瞬间无缝切入 4–5 秒 AI 生视频（I2V）高燃大片动态。
- **单轮一次出齐 4 张不同盲盒图**：内置「先一次性输出 4 条独立 Prompt → 并发 `n=1` / Seedream 4 图不同组图 / 2×2 `grid_sheet` 自动切分」三重防呆协议，杜绝单款重复出 4 张。
- **纯 Pillow + NumPy + FFmpeg（零 OpenCV）**：100% 兼容端内沙箱单命令 `--config-json` 执行与本地 `--manifest` 调试。
- **纯动效音轨（无背景音乐）**：默认 `audio: "sfx-only"`，仅保留与滚轮每格精准同步的机械咔哒减速声（`tick-tick... DING!`）与 SSR 出金和弦冲击音效，方便导入抖音 / 剪映自配热门 BGM。

## 目录结构
- [`SKILL.md`](./SKILL.md) — Agent 完整执行协议、端内沙箱契约与交付门禁
- [`references/prompts.md`](./references/prompts.md) — 跨次元盲盒 / 平行身份 / 萌宠硬核反差盲盒 Prompt 模板（含并发单图、4 图不同组图与 2×2 兜底模板）
- [`scripts/render.py`](./scripts/render.py) — 纯 Pillow+NumPy+FFmpeg 1080×1920 60fps 独立渲染脚本
- [`requirements.txt`](./requirements.txt) — Python 依赖（无 OpenCV）

## 快速运行
```bash
# 单命令 inline JSON 模式（端内沙箱推荐，无需临时文件）
python3 scripts/render.py --out path/to/out --config-json '{"base":"base.jpg","steps":[{"label":"日漫主角","rarity":"R","image":"01.jpg"},{"label":"3D盲盒手办","rarity":"SR","image":"02.jpg"},{"label":"赛博霓虹","rarity":"SR","image":"03.jpg"},{"label":"星河敦煌仙女","rarity":"SSR","image":"04_ssr.jpg"}]}'

# 本地 manifest 文件模式
python3 scripts/render.py --manifest path/to/manifest.json --out path/to/out
```
输出严格隔离：`outputs/final.mp4`（唯一可发布成片，H.264 `yuv420p` + AAC 纯动效音轨）、`work/qa_contact_sheet.jpg` 与 `work/cover.jpg`。
