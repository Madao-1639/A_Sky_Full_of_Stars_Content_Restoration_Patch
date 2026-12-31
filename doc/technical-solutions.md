# 技术方案

本文档记录已完成的技术修复方案。

## 4.1 saya_107c 冗余清理 ✓

### 问题描述

Resto 1.1.0 存在两个功能重复的脚本：
- `yozora_saya_107c.ws2` (裸名)：Resto 1.1.0 添加，跳转已修改为 `107d_H`
- `yozora_saya_107c_E.ws2` (_E 后缀)：Steam 原版，跳转为 `107e_E`

两者除跳转外，实际内容完全相同，造成脚本冗余和调用混乱。

### 解决方案

**修改内容**：

1. **删除** `yozora_saya_107c.ws2` (裸名版本)
2. **修改** `yozora_saya_107b_H.ws2`：
   - 调用改为：`0x07 YOZORA_SAYA_107C` → `0x07 YOZORA_SAYA_107C_E`
3. **修改** `yozora_saya_107c_E.ws2`：
   - 跳转改为：`0x07 YOZORA_SAYA_107E_E` → `0x07 YOZORA_SAYA_107D_H`

**最终调用链**：
```
107b_H → 107c_E → 107d_H → 107e_E
```

保证 H 场景连贯性。

**实现脚本**：`cleanup_saya107c.py`

**结果**：
- Rio.arc 成员数：368 → 367
- 新大小：9,004,688 bytes
- 备份：`Rio.arc.before_107c_cleanup`

---

## 4.2 PNA 资源引用修复（"同名冲突"）✓

### 问题描述

当移植进来的原版脚本与 Steam 版脚本同时引用了相同的 PNA（如 `COM_04L.pna`），大概率会产生渲染失败（0x00000039 错误），原因如下：

- 原版 PNA 与 Steam 版 PNA 的内容组成不完全相同
- 如果两者同名，意味着游戏内只存在能够满足一方的 PNA，另一方在调用时就会发生错误

**常见错误**：
1. 场景混乱：错误的资源被脚本组织在一起
2. 图层 id 越界：请求的 layer_id ≥ 实际 layer_count

### 解决方案：命名空间隔离

**方针**：
1. 一旦原版和 Steam 版脚本引用了同名的 PNA，就必须为原版的 PNA 重命名为带 `ORG_` 前缀的文件（或使用 9X 段位无前缀名），再加入游戏中
2. 原版 PNA 文件一旦改名，就必须在相应的原版脚本中修改原来的引用名为新的名称，否则将导致场景缺失

### 修改脚本引用（共 129 处，历史统计）

原版脚本里的资源引用必须同步改名，否则场景缺失。**具体映射（原版名 → 补丁名、以及每个
补丁名被哪些场景引用）→ [`resource/cg-conflicts.json`](../resource/cg-conflicts.json)**。
立绘的 `ORG_` 前缀改名适用同一方针。

例外：`yozora_ori_118_H` 同时引用裸名 `ORI_13L/S`、`ORI_14L/S`——Steam 与 Miazora
内容一致（SHA256 核实），**未改名、无需隔离**。

**注意**：由于 ev01/ev02 事件槽拒绝 ORG_ 前缀，所有事件 CG 改用 9X 段位无前缀命名
（如 `COM_90L.pna`, `ORI_90L.pna`, `ORI_91L.pna`）。早期方案曾用 `HIK_99L`/
`ORG_COM_04L`/`ORG_ORI_11L` 等命名，现已统一为 9X 段位格式，历史命名仅见于旧文档/
旧脚本注释。

### 9X 段位资源位置

补丁名 → 归属归档 → 对应 Miazora 原版名，见
[`resource/cg-conflicts.json`](../resource/cg-conflicts.json) 的 `archive` / `original`
字段；实际存在性与部署状态由 `script/final_verification.py`【检查 5】对账。

Miazora 侧的层数（引擎事实，不在表中）：`COM_04L` 29 层、`ORI_11` 20 层、`ORI_12` 16 层。

**说明**：
- 事件 CG（进 ev01/ev02 槽）：使用 9X 段位无前缀命名
- 角色立绘（进 st* 槽）：继续使用 ORG_ 前缀

**部署校验要点**（见 `doc/lessons-learned.md` 第五类缺陷）：每次往 9X 段位部署资源，
必须回读并核对 `sha(部署结果) == sha(对应 Miazora 源文件)`，不能只看 slot 是否有内容。
本次曾出现 `ORI_91S.pna` 被错误装入 `ORI_11S` 的数据（应为 `ORI_12S`），表现为无报错的
背景黑屏，已修复。

### 检查方法

检查 _H 脚本是否错误引用 Steam 资源：
```python
if script.endswith('_H.ws2'):
    for pna_ref in extract_pna_refs(script):
        if not pna_ref.startswith('ORG_'):
            print(f'ERROR: {script} 引用非 ORG_ 资源 {pna_ref}')
```

---

## 4.3 独立外挂归档与 Lua 路由 ✓

### 功能说明

将补丁新增与覆盖的 CG、立绘、语音资源独立封装为 `PChip.arc`、`PGraphic.arc`、`PVoice.arc`，通过 `Script.arc` 中由 `LegacyGame.inc` 挂载的 `p_arc_routes.lua` 按需拦截并路由至外挂归档，其余请求透传 Steam 原版 `ArcFileName.lua`，彻底避免覆盖 Steam 原版 4.3 GB 大资源包。

### 路径约定

| 路径 | 用途 |
|------|------|
| `asset/` | 7 个独立交付文件（`PChip.arc` / `PGraphic.arc` / `PVoice.arc` / `Script.arc` / `Rio.arc` / `zh-CN/Rio.arc` / `zh-CN/SysGraphic.arc`） |
| `backup/` | Steam 原版只读基线（用于对比与校验，不可改动） |
| `resource/lua/p_gallery_hook.lua` | 10 页 H-CG 画廊与 17 场景回想的明文 Lua 挂钩源码 |
| `releases/` | 纯解压发布目录与压缩包输出位置 |

### 工作流程

```bash
# 1. 重建 asset/Script.arc 并执行 Lua 5.3 路由回归与交付件校验
python script/build_patch.py

# 2. 全量验收
python script/final_verification.py

# 3. 组装并打包纯解压发布包
bash script/pack.sh
```

### 关键设计要点

- **零破坏原版大包**：Steam 原版 `Chip*.arc`、`Graphic.arc`、`Voice*.arc` 保持原样，卸载仅需删掉 3 个 `P*.arc` 并验证 Steam 完整性。
- **Shift-JIS 路由键安全**：路由表生成与运行时查询均使用按字节仅转小写 ASCII 的归一化函数（避开 Shift-JIS 汉字第二字节落入 `0x41..0x5A` 被 `string.lower()` 篡改的问题，见 `doc/lessons-learned.md`）。
- **保持原版 `GameInfo.lua` 完整**：画廊/回想扩展与外挂路由全部以增量挂钩挂载在 `LegacyGame.inc` 中，不修改原版 `GameInfo.lua`、`ArcFileName.lua`、`menu_gallery.lua`。

---

## 4.4 资源缺失修复（Miazora 独有资源）✓

### 问题描述：第三类缺陷——"资源缺失卡死"

此前已识别两类资源缺陷：
1. **同名冲突**：Steam/原版同名 PNA 内容不同 → 渲染失败（0x39）或画错图
2. **图层 id 越界**：请求 id ≥ layer_count → 崩溃 0x39

本次实测发现第三类：**资源缺失**。原版脚本引用了 Steam 已删除的**非 PNA 资源**（转场静帧 `EST_*.png`、背景 `BG_*.png`、特效遮罩 `EFMSK_*.png`），引擎在硬载入时找不到文件，**直接无响应（卡死），不弹任何错误码**。

### 症状

saya 第一个 H 场景 `yozora_saya_102c_H` 播放到台词「沙夜一边说着不满，一边温柔地紧抱着那样的我。」结束后：

1. 画面放大正常出现（`0x34` 显示 `SAY_19L.PNA`）
2. 随后 `0x33` 硬载入 `EST_1033.PNG` —— Steam 无此文件 → **卡死**

### 定位方法（可复用）

1. **台词 → 脚本偏移**：在 `zh-CN/Rio.arc` 的 lng 中定位台词 slot，再到解码后脚本里找到对应的文本槽引用偏移
2. **偏移 → 指令**：`ws2.decode()` 后按偏移解析紧随其后的 `0x33/0x34/0x66` 资源引用
3. **三方资源审计**：枚举脚本全部 `.PNA/.PNG/.OGG/.MOS` 引用，逐一对 Steam 安装目录与 Miazora 目录求交集，筛出"仅 Miazora 存在"的资源

### 根因

Steam 删除 H 场景时，不仅删了 H 场景 CG（PNA）与语音，还删了**只被这些 H 场景使用的转场/背景/遮罩 PNG**。Steam 的 `Chip2.arc` 中 `EST_*` 编号为 `…1031, 1032, 1034…`，**唯独跳过 1033**——正是被删场景的转场静帧。

### 关键机制

| 操作码 | 含义 | 缺失时的行为 |
| :--- | :--- | :--- |
| `0x33` | 硬载入资源（转场/背景） | **卡死（无响应）** |
| `0x66` | 特效遮罩 | **容忍（静默跳过，仅画面瑕疵）** |
| `0x34` | 显示 CG 图层 | 另有 layer_id 越界风险（0x39） |

### 修复

从 Miazora 提取 9 个 Steam 缺失资源，按**裸名**收录至独立外挂归档（原属 `Chip*.arc` 的静帧/背景归入 `PChip.arc`，原属 `Graphic.arc` 的遮罩归入 `PGraphic.arc`）：

| 资源 | 原属归档 → 现外挂归档 | 大小 | 修复的卡死/隐患 |
| :--- | :--- | :--- | :--- |
| `EST_1033.png` | Chip2.arc → `PChip.arc` | 6.9KB | saya 102c_H 卡死主因 |
| `EST_1069/1071/1077.png` | Chip2.arc → `PChip.arc` | 36KB | koro 115/121/126/131_H 同类卡死 |
| `BG_04N_X1/X2.png` | Chip1.arc → `PChip.arc` | 5.3MB | hika 108g_H 同类卡死 |
| `BG_04N_L.png` | Chip1A.arc → `PChip.arc` | 3.4MB | hika 108g_H 同类卡死 |
| `EFMSK_59.png` | Graphic.arc → `PGraphic.arc` | 935KB | saya 102c_H 遮罩瑕疵 |
| `EFMSK_40.png` | Graphic.arc → `PGraphic.arc` | 648KB | hika 108g_H 遮罩瑕疵 |

### 验证

- 全脚本 × 全资源引用（19,939 个引用）重扫：仅 Miazora 存在而 Steam 缺失的资源 = 0
- 四个重建 arc 与 Steam 逐成员比对：共有成员逐字节一致，新增成员恰为预期清单
- 102c_H 静态链：17 处 `0x33` 载入全部命中

---

## 4.5 EVRET 偏移指针修复 ✓

### 症状

原版场景如 saya_102c_H 结束后直接回主菜单，而非续接后续场景。

**影响 3 个场景**：

| 场景 | 偏差 | 来源 |
| :--- | :--- | :--- |
| `yozora_saya_102c_H` | −20 | 本次 B沙夜 改名（5×4B） |
| `yozora_ori_115_H` | −392 | 之前 ORG_ORI 改名（98×4B） |
| `yozora_hika_103g_H` | −12 | 之前 ORG_COM 改名（3×4B） |

### 根因

每个 `_H` 场景结尾是固定结构：

```
<field1 u32> 01 82 6e 00 00 00 <float> 00 00 <field2 u32> 07 EVRET 00 0b <gallery u16> 01 07 <next> 00
```

其中 `field1`（`07` 前 20 字节）与 `field2`（`07` 前 4 字节）是**绝对 u32 偏移**，指向 `0b <gallery> 01` 指令（`07` 后 7 字节处）。

**ORG_ 前缀改名在该指令前插入字节，使 `0b` 后移，但偏移指针未同步更新** → 指针失效 → EVRET 走 TITLE 分支 → 回主菜单。

### 修复

`fix_evret_offsets.py`（幂等）重算并修正 3 处偏移指针，回读验证通过（field1==field2==`0b` 偏移），其余 11 个 `_H` 场景偏移本已正确。

### 重要提醒

**任何改动脚本长度后必须跑 `fix_evret_offsets.py` 重算偏移（幂等）**；`01 82 6e` 的 0x6e82 是常量不是偏移，不用改。

---

## 4.6 PNA 图层级内容修复（"阉割内容残留"）✓

### 问题描述

`Chip3.arc` 中部分 CG 的 PNA 在 Steam 阉割时**不是整体删除/替换**，而是**逐图层**改写：
同一 PNA 内，一部分图层是原版内容，另一部分被换成了阉割版新画的内容。这与此前记录的
"同名冲突"（整份 PNA 内容不同，见 4.2）是不同的缺陷——PNA 文件名、`layer_count`、
每层的裁切框（box）都可能完全对得上，只有**部分图层的像素内容**被替换。

**首次发现**：`COM_04L.pna`/`COM_04S.pna`/`COM_05L.pna`/`COM_05S.pna`（均为裸名，Steam
保留 CG，按以往认知"无冲突不需要处理"，但实际存在图层级阉割）。

**症状**：肉眼可见————全画布主图（背景）换成原版后，画面中角色的面部/表情与背景**光照
不协调**，看起来像是"贴上去的"。无报错、无 0x39，因为 PNA 结构合法、layer_id 不越界，
纯粹是被替换的那部分图层内容与其余图层（或新背景）不匹配。

### PNA 图层格式（新增认知）

结构详见 `tool/pna.py` 顶部注释与 `doc/pna-resources.md`；关键点：

- 每个非哨兵图层的 `box_w`/`box_h` 字段**恒等于该图层内嵌 PNG 自身的像素宽高**——验证
  Chip3.arc 全部 COM_04/05 系列共 84 个非空图层，0 处不匹配。box 是"该图层在画布上的
  贴图位置"，与画布尺寸（`canvas_w`/`canvas_h`）无关。
- 一个 CG 通常包含：
  - 1（或 2）个全画布图层（`box == (0,0,canvas_w,canvas_h)`），承载主图/背景
  - 若干组共享同一裁切框的局部图层（角色面部/口型的循环帧），每组对应一位角色
- `u0` 哨兵（值 1/2）仅标记动画相位分组的**边界**，不记录"哪组局部帧配哪个全画布状态"
  ——这层配对关系**格式里没有字段能验证**，只能靠实机测试确认。

### 判定"哪些图层需要换"的正确方法（及一次误判教训）

**错误方法（已踩坑）**：拿 Steam 图层与 Miazora **自己的**对应图层比对像素差异，diff 小
就认为"内容一致、无需修复"。

**问题**：这只能证明"Steam 没有改动这个图层的内容"，**不能证明它与新替换的背景图层协调**。
排查中曾用这个方法误判 `COM_04L.pna`/`COM_04S.pna` 左侧角色的局部动画帧（`box=(489,0,553,574)`
/`(244,0,277,287)`，`lid=5~16`）"无需替换"，实机测试后证明仍然不融合，说明该判断方法本身
不成立——正确的比对基准应该是**换掉之后的新背景**，而不是原始素材彼此之间的差异。

**正确方法**：
1. 先用 `layer_count` 粗筛：与 Miazora 对应 PNA 层数一致 → 可以尝试逐层 1:1 映射；层数不同
   （如 Steam 42 层 vs Miazora 29 层）→ 说明 Steam 额外插入了本地才有的图层，需要先按
   `box` 坐标分组，找出哪些帧编号有精确的 Miazora 对应版本
2. 按 `box` 坐标分组后，在同一组内逐帧核对：与 Miazora 对应帧的像素差异若在纯压缩噪声级别
   （mean per-channel diff 数值个位数），大概率是同一素材换了编码/压缩参数，可以直接用
   Miazora 版本替换
3. **无论 diff 大小，最终都要以实机测试为准**——参数层面的"接近"不等于视觉上的"融合"，
   尤其当同一 PNA 里有全画布图层被替换时，所有与之共同渲染的局部图层都需要重新验证，
   不能因为局部图层"看起来没被动过"就跳过

### 修复范围与映射关系

具体的 `(steam_lid, miazora_lid)` 逐层配对、全画布图层与涉及的 4 个成员 →
[`resource/layer-repairs.json`](../resource/layer-repairs.json)（`script/tools/replace_pna_layers.py` 直接读它）。

范围概要：`COM_04L/S.pna`（Steam 42 层 vs Miazora 29 层）与 `COM_05L/S.pna`（9 层 vs 9 层）
各替换全画布 `lid=1` 及两位角色的局部动画帧。

`COM_04L/S` 的 `lid=2`（Steam 独有 blink 变体）与 `lid=29~40`（配 `lid=2` 的 Steam 原创
局部帧）保留 Steam 原样：Miazora 该 PNA 层数更少，没有多出来的这组 blink 变体和与之配套
的局部帧，找不到可对应的原版素材，替换没有数据来源。

### 实现脚本

`script/tools/replace_pna_layers.py`（幂等，可重复运行）：
- 全画布图层：整层字节从 Miazora 对应 `lid=1` 复制过来
- 局部动画帧：逐帧按 `resource/layer-repairs.json` 的 `(steam_lid, miazora_lid)` 配对替换，
  替换前校验两边 `box` 完全一致（不一致则拒绝执行，防止误配）
- 写入后回读校验：全部替换目标的字节与来源逐一比对；同时断言 `lid=2`/`lid=29~40` 等不在
  替换范围内的图层字节保持不变

### 验证

- `arcbuild.verify()` 通过（无 null padding）
- 全部 60 处替换（4 全画布 + 56 局部帧）回读校验通过
- `lid=2`、`lid=29~40` 逐一核对与替换前字节完全一致
- 实机测试通过：两位角色面部与新背景光照统一，无融合违和感
