# Slot Gacha Morph · 盲盒池预设与 Prompt 手册（默认 4 图单轮批量出齐）

> **批量出图格式要求**：调用生图模型前，必须先一次性完整输出全部 4 条独立 Prompt（3 常规 + 1 隐藏 SSR），随后单轮批量出齐 4 张互不相同的盲盒图（**1 条 Prompt 严格只出 1 张，绝不对单个盲盒款重复出 4 张**）。若使用单次固定出 4 张的组图模型（如 Seedream 5.0 组图），须把 4 款不同盲盒写入同一组图指令（图1=R款；图2=SR款1；图3=SR款2；图4=SSR隐藏款），严禁重复输出同一款。

## 1. 推荐 3 大高爆款 4 抽盲盒池（单轮 4 张）

### 池 A：跨次元画风 × 星河敦煌 SSR（人像通用）
1. `R · 日漫主角`：modern high-budget Japanese anime cel-shaded film style, luminous glossy hair highlights, sparkling anime eyes, locked exact pose and framing
2. `SR · 3D盲盒手办`：Pop Mart designer 3D vinyl blind-box collectible figurine style, smooth matte PVC sculpted look, miniature studio diorama rim light
3. `SR · 赛博霓虹`：cyberpunk neon digital concept art illustration, electric cyan and magenta rim lighting, futuristic glowing reflections
4. **`SSR · 星河敦煌仙女`（或男版 `SSR · 紫微星君/机甲战神`）**：epic celestial Dunhuang-meets-haute-couture cinema masterpiece preserving exact real face and head position, iridescent gold-and-celadon silk couture, pearl-and-gold filigree hairpins, floating golden stardust particles, flowing silk ribbons, dramatic warm god-ray halo against twilight celestial palace

### 池 B：平行身份职业盲盒（人像反差）
1. `R · 90s港片明星` / 2. `SR · 古风侠客` / 3. `SR · 太空宇航员` / 4. **`SSR · 奥斯卡红毯巨星`**（高定晚礼服 + 漫天闪光灯星光大道）

### 池 C：萌宠硬核反差盲盒（猫/狗/仓鼠爆款）
1. `R · 墨镜大佬`（戴酷炫黑墨镜 + 小金链）
2. `SR · 宇航员汪/喵`（NASA 宇航服 + 太空舱俯瞰地球）
3. `SR · 赛博机甲犬/猫`（霓虹赛博战甲 + 雨夜东京街头）
4. **`SSR · 动作片爆炸老大`**（墨镜皮衣重机车 + 身后好莱坞巨型烈焰火球爆炸淡定不回头！）

---

## 2. 改图 Prompt 模板（并发调用）

- **常规款（`R` / `SR`）：**
  `基于参考原图中的主体，将其重绘为盲盒款【{STYLE_DESC}】。100% 严格锁死原图主体的真实五官辨识度、头部位置与比例、微笑神态与构图居中位置，无文字、无水印。`
- **终局隐藏款（`SSR`）：**
  `基于参考原图中的主体，打造极致震撼的「SSR 隐藏款」8K 电影大片：【{SSR_DESC}】。100% 保留主体一眼可认的真实五官长相、自然表情与构图位置，加入华丽电影级光影、丁达尔体积光、飘浮粒子与史诗背景，无文字、无水印。`

---

## 3. SSR 压轴生视频 Prompt（I2V，强烈推荐）

- **人像 SSR（4–5s）：**
  `严格从 SSR 隐藏款首帧无缝启动，镜头缓缓优雅推进不切镜。人物真实五官稳定，眼神灵动轻笑，发丝与丝带随微风轻盈飘动，周围金色星尘与神圣逆光缓缓流转闪烁，史诗大片质感。`
- **萌宠 SSR（4–5s）：**
  `严格从首帧无缝启动。戴墨镜的萌宠淡定稳坐机车上纹丝不动、微微眨眼，身后橘红烈焰爆炸与浓烟以超燃 0.5x 慢动作翻涌升腾，火星光斑在墨镜上闪耀反光。`

---

## 4. 爆款发布文案与评论钩子

- `拿照片连抽 5 发命运盲盒🎰 前 4 发以为就这，结果第 5 发直接金光爆屏出 SSR 隐藏款！！给这个隐藏款打几分？#盲盒变身 #AIGC #SSR隐藏款`
