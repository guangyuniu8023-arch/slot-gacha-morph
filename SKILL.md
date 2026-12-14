---
name: slot-gacha-morph
description: >-
  将单张人像、情侣或萌宠照片制作成 1080×1920 60fps 抖音爆款「命运老虎机盲盒抽卡 · SSR 隐藏款出金」动态视频（MP4）。
  画面底部嵌入拟物霓虹老虎机滚轮，内置与每格精确同步的机械咔哒减速声效（tick-tick... DING!），
  滚轮高速旋转→减速定格锁定瞬间画面强闪变身（支持 R / SR / SSR 稀有度分级），终局爆出红金「SSR 隐藏款」
  配漫天金色星尘与出金和弦冲击。要求 Agent 先一次性输出全部 4 条独立盲盒 Prompt（3 常规 + 1 隐藏 SSR）再单轮批量出齐 4 张不同盲盒图
  （1 条 Prompt 严格出 1 张，绝不对单个盲盒款生成 4 张重复图），可选对 SSR 接 I2V 大片动态，由内置 60fps 排版脚本直出纯动效音轨（无 BGM）成片与质检图。
  当用户想要制作“盲盒抽卡变身 / 老虎机随机变身 / SSR 隐藏款出金 / 命运抽签换身份”视频时触发本 Skill。
license: "MIT"
---

# Slot Gacha Morph（命运老虎机盲盒抽卡 · SSR 出金）

**工作流本质：** Agent 先一次性规划并输出全部 **4 条完整独立盲盒 Prompt**（`1×R` + `2×SR` + `1×SSR 隐藏款`），再单轮批量调用**生图/改图模型**出齐 4 张互不相同的盲盒变体图（可选对 SSR 压轴图调用 **I2V 生视频模型**制作 4–5s 史诗动态收尾），最后运行包内独立排版脚本 [`scripts/render.py`](./scripts/render.py) 输出 60fps 霓虹老虎机纯动效成片。

---

## 执行前硬约束（CRITICAL — 严格遵守！）

1. **必须有真实用户底图**：严禁无底图空跑；未收到照片时先请用户上传。
2. **先一次性输出全部 4 条独立 Prompt，再单轮批量出齐 4 张不同盲盒图（严禁单款出 4 张重复候选 / 严禁分多轮中断！）**：
   - 在发起任何生图调用前，必须**一次性把全部 4 抽盲盒的完整独立 Prompt（Prompt 1 ~ Prompt 4，含终局 SSR）全部写齐输出**，绝不能只写第 1 抽就急着调生图。
   - **严格 1 抽 = 1 张图，共出 4 张不同盲盒款（绝不对同一个款式生成 4 张候选图！）**：
     - 若生图工具支持并发多调用或 `prompts[]` 数组传参：在同一轮一次性提交全部 4 条不同 Prompt，且每条显式指定 **`n = 1` / `count = 1`（单张输出）**；
     - 若生图工具单次强制/默认输出 4 张组图（如端内 Seedream 组图模式）且每轮仅允许发 1 次调用：绝不要只传入 1 个盲盒款让它重复出 4 张！必须将 4 条不同 Prompt 组织为清晰的**「4 张互不相同组图指令（图1=R款；图2=SR款1；图3=SR款2；图4=SSR隐藏款，4张分别对应4种不同主题，严禁重复）」**一次性生成 4 张不同图。
   - **禁止生完第 1 抽就停下来问用户“是否继续生成剩余盲盒”**；拿到全部 4 张图后立即自动合成 MP4。
3. **SSR 隐藏款必须拉开视觉层级**：最后 1 步（`"rarity": "SSR"`）的光影华丽度、服化道与气场必须明显超越前面的 `R`/`SR` 常规款，真正配得上“出金爆闪”时刻。
4. **交付前必查 `qa_contact_sheet.jpg`**：核验滚轮中文字体清晰、缩略图对齐、SSR 金框与横幅居中不遮脸。

---

## 标准 5 步执行流

### Step 1：审图定 4 抽盲盒池 + 一次性输出全部 4 条完整 Prompt
按照片主体从 [`references/prompts.md`](./references/prompts.md) 选用 4 抽盲盒池（默认 3 常规 `R/SR` + 1 隐藏 `SSR`；如用户指定更多抽数亦可兼容），**先一次性完整输出 Prompt 1 ~ Prompt 4**。

### Step 2：单轮批量调用生图模型一次出齐 4 张不同盲盒图
按「执行前硬约束第 2 条」单轮批量出齐 4 张互不相同的盲盒变体图（每条 Prompt 严格只出 1 张），保存至 `variants/01.jpg`..`04_ssr.jpg`。

### Step 3：强烈推荐对 SSR 隐藏款调用 1 次生视频模型（I2V）
若当前 Agent 挂载了生视频模型（Seedance / Kling / Wan / Vidu / Veo）：
- **Tier 1（仅 1 次生视频）**：把 `variants/04_ssr.jpg` 作为首帧传入 I2V，生成 4–5 秒史诗大片动态（金色星尘飘舞、逆光呼吸闪烁，或萌宠身后慢动作爆炸火光）保存为 `variants/ssr_finale.mp4`，写入最后一步 `"video"` 字段。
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
    {"label": "3D盲盒手办",   "rarity": "SR",  "image": "variants/02.jpg"},
    {"label": "赛博霓虹",     "rarity": "SR",  "image": "variants/03.jpg"},
    {"label": "星河敦煌仙女", "rarity": "SSR", "image": "variants/04_ssr.jpg"}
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
