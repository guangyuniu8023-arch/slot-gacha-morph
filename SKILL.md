---
name: slot-gacha-morph
description: >-
  将单张人像、情侣或萌宠照片制作成 1080×1920 60fps 抖音爆款「命运老虎机盲盒抽卡 · SSR 隐藏款出金」动态视频（MP4）。
  画面底部嵌入拟物霓虹老虎机滚轮，内置与每格精确同步的机械咔哒减速声效（tick-tick... DING!），
  滚轮高速旋转→减速定格锁定瞬间画面强闪变身（支持 R / SR / SSR 稀有度分级），终局爆出红金「SSR 隐藏款」
  配漫天金色星尘与重低音 Drop。结合 Agent 生图模型（生成普通款 + 华丽 SSR 隐藏款）与可选生视频模型
  （SSR 出金瞬间无缝切入 4–5s 电影级高燃大片动态），由内置 60fps 排版脚本直出成片与质检图。
  当用户想要制作“盲盒抽卡变身 / 老虎机随机变身 / SSR 隐藏款出金 / 命运抽签换身份”视频时触发本 Skill。
license: "MIT"
---

# Slot Gacha Morph（命运老虎机盲盒抽卡 · SSR 出金）

**工作流本质：** Agent 用 Prompt 并发调用**生图/改图模型**生成 4–5 张强反差盲盒变体（含 1 张极具视觉冲击力的 **SSR 隐藏款**），可选对 SSR 压轴图调用 **I2V 生视频模型**制作 4–5s 史诗动态收尾，再运行包内独立排版脚本 [`scripts/render.py`](./scripts/render.py) 输出 60fps 霓虹老虎机抽卡成片。

## 适用场景与核心卖点

- **极强悬念完播钩子**：借用人类最上头的“老虎机减速定格 + 抽盲盒出金”机制，配合每格真实同步的机械咔哒声效，完播率奇高。
- **天然强反差终局**：前几抽展示 `R` / `SR` 常规趣味款，最后 1 抽爆出红金 **`SSR 隐藏款`** + 金色星尘粒子 + 压轴高燃生视频，把多巴胺爽感推到顶点。
- **人像 / 萌宠 / 情侣通吃**：支持次元盲盒、身份职业盲盒、萌宠硬核变身盲盒等多种创意脚本。

---

## 执行前硬约束

1. **必须有真实用户底图**：严禁无底图空跑；未收到照片时先请用户上传。
2. **SSR 隐藏款必须拉开视觉层级**：最后 1 步（`"rarity": "SSR"`）的光影华丽度、服化道与气场必须明显超越前面的 `R`/`SR` 常规款，真正配得上“出金爆闪”时刻。
3. **交付前必查 `qa_contact_sheet.jpg`**：核验滚轮中文字体清晰、缩略图对齐、SSR 金框与横幅居中不遮脸。

---

## 标准 5 步执行流

### Step 1：审图与规划 5 抽盲盒池（4 常规 + 1 隐藏 SSR）
按照片主体从 [`references/prompts.md`](./references/prompts.md) 选用对应盲盒主题（次元画风盲盒 / 平行身份盲盒 / 萌宠硬核盲盒），或按用户脑洞定制 5 个简短中文名（`2–6` 字）。

### Step 2：并发调用生图 / 改图模型生成 5 抽盲盒图
以用户原图为统一身份锚点，并发生成 4 张 `R`/`SR` 变体图 + 1 张华丽震撼的 `SSR` 隐藏款大图，保持同构图与五官高辨识度，保存至 `variants/01.jpg`..`05_ssr.jpg`。

### Step 3：强烈推荐对 SSR 隐藏款调用 1 次生视频模型（I2V）
若当前 Agent 挂载了生视频模型（Seedance / Kling / Wan / Vidu / Veo）：
- **Tier 1（黄金配置：仅 1 次生视频）**：把 `variants/05_ssr.jpg` 作为首帧传入 I2V，生成 4–5 秒史诗大片动态（金色星尘飘舞、逆光呼吸闪烁、微风拂动发丝与丝带，或萌宠身后慢动作爆炸火光）保存为 `variants/ssr_finale.mp4`，写入最后一步 `"video"` 字段。
- **Tier 3（无生视频工具）**：跳过本步，脚本内置 SSR 金色星尘粒子与缓推镜头保障出金张力。

### Step 4：写 `manifest.json` 并一键排版合成 60fps MP4

```json
{
  "base": "portrait_base.jpg",
  "beat_sec": 2.20,
  "hold_outro_sec": 3.2,
  "fps": 60,
  "align": "auto",
  "audio": "sfx-only",
  "machine_title": "命运盲盒抽签机 · GACHA",
  "steps": [
    {"label": "日漫主角",     "rarity": "R",   "image": "variants/01.jpg"},
    {"label": "吉卜力少女",   "rarity": "SR",  "image": "variants/02.jpg"},
    {"label": "3D盲盒手办",   "rarity": "SR",  "image": "variants/03.jpg"},
    {"label": "赛博霓虹",     "rarity": "SR",  "image": "variants/04.jpg"},
    {"label": "星河敦煌仙女", "rarity": "SSR", "image": "variants/05_ssr.jpg", "video": "variants/ssr_finale.mp4"}
  ]
}
```

运行独立渲染脚本：
```bash
python ".agents/skills/slot-gacha-morph/scripts/render.py" \
  --manifest "output_dir/manifest.json" \
  --out "output_dir"
```
- `audio` 默认 `"sfx-only"`（仅保留每格精确同步的老虎机机械咔哒减速声、锁定金属叮声与 SSR 隐藏款出金和弦冲击音效，不含背景音乐，方便在抖音/剪映自配热门 BGM）；如确需混入自带音乐，可传入本地 `.mp3`/`.wav`/`.m4a` 路径。

### Step 5：质检交付
打开 `qa_contact_sheet.jpg` 确认旋转动态模糊、锁定框、SSR 金色横幅与粒子效果无遮挡，交付 `output.mp4`、`cover.jpg` 及爆款抽卡互动文案。
