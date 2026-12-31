# 验收标准

## 自动化验收门禁（全部通过 ✓）

每次构建或重大改动后，依次运行：

```powershell
python script/build_patch.py
python script/final_verification.py
python script/checks/check_nametable.py
python script/checks/check_quotes.py
```

### `build_patch.py` 构建与 Lua 回归门禁

- [x] `asset/PChip.arc`（99 成员）：全量包含补丁新增/隔离/无损修复的事件 CG、场景 PNG 与画廊系统 PNA（Q 版 `SDEV_02` 刻意保留 Steam 版且预览图同步一致），且零 null padding
- [x] `asset/PGraphic.arc`（20 成员）：全量包含 16 个 `ORG_` 立绘与 4 个遮罩 PNG，且零 null padding
- [x] `asset/PVoice.arc`（3,012 成员）：全量包含还原 H 场景与接缝语音，且零 null padding
- [x] `asset/Script.arc`（16 成员）：自动注入 `p_arc_routes.lua`、`p_gallery_hook.lua` 与 `LegacyGame.inc` 入口；`GameInfo.lua` 保持 Steam 原版未改动
- [x] Lua 5.3 语法与路由回归测试全部通过（17 项：含 UTF-8 / Shift-JIS 尾字节避坑如 `織`/`姫`、未命中回落原归档、`GalleryCgMenu.PageMax == 10`）
- [x] `asset/MANIFEST.json` 记录全部 7 个交付文件的大小与 SHA256

### `final_verification.py` 9 项核心检查

1. **调用链完整性**：`resource/call-chain.json` 中全部 9 条跨场景跳转与目标脚本存在性均验证通过
2. **资源完整性**：还原脚本引用的全部 165 种 PNA、场景 PNG 与语音均可在资产归档中解析
3. **冗余与配对检测**：`ORG_*` 立绘与 9X 段位事件 CG（`COM_90L`、`HIK_90/91`、`SAY_90`、`ORI_90/91`）均被脚本引用，无冗余资源
4. **Arc 成员统计与规范化**：`Rio.arc` 共 367 个脚本成员，所有归档无尾部 null padding
5. **映射表与归档实测对账**：`scenes.json`、`cg-conflicts.json`、`removed-scripts.json` 与 `asset/` 归档零漂移，零破坏性修改
6. **映射表可解析**：`resource/*.json` 全部通过 JSON 解析校验
7. **Steam 画廊 / 成就守恒**：`script/checks/check_cg_unlock.py` 零 FAIL、零 WARN（Steam 原有 410 格 `B=1250..1659` 全部可置位，20 个 `0xf0` 成就无丢失，`present-ops.json` 策略自洽）
8. **`0x35 PlayMovie`、`GetMsgSkip` 与 10 页画廊/回想完整性**：全库所有 `0x35` 影片目标均在 Steam 目录存在（含 `ED_EN.DAT` / `ED_SC.DAT` 多语言分支）；全库 `GetMsgSkip` 分支零空真分支（快进时 `0x1f StopBGM` 正常执行）；新增 H-CG 画廊旗标 `1700..2310` 完整 `611/611`；17 场景 H 回想旗标 `1090..1106` 完整 `17/17`；所有 `kept-steam` 裁定项画廊预览图与实机 CG 一致
9. **独立外挂归档（`asset/`）完整性、路由与鼠标手势修复**：全部 7 个交付文件通过 `arcbuild.verify()` 校验；`Script.arc` 包含 `p_arc_routes.lua` / `p_gallery_hook.lua` 且 `GameInfo.lua` 与 Steam 原版一致；`zh-CN/SysGraphic.arc` 包含画廊中文界面与定版 SHA-256 鼠标手势修复（`sys_C_config_P7.pna` / `Sys_C_Arrow.pna`）

### 文本与脚本质量校验

- [x] `script/checks/check_nametable.py`：144 项称谓/专名全量命中，无译名漂移
- [x] `script/checks/check_quotes.py`：`zh-CN/Rio.arc` 全部 11,267 行成对引号与括号格式零错误

## 实机测试标准

### 功能测试

1. **调用链测试**：
   - 从 Steam 版入口进入每条路线，确认能正常触发 H 场景并顺畅续接后续接缝脚本
   - 织姬线（`YOZORA_ORI_130`）与来露娜线（`YOZORA_KORO_132_EP2`）片尾正常播放对应语言的 `ED_SC.DAT` / `ED_EN.DAT`
2. **资源与画面测试**：
   - H 场景事件 CG（含 9X 段位）、立绘（含 `ORG_`）正常显示，无黑屏或图层错位
   - 残余和谐清理点（`COM_04/05`、`KOR_04`、`SAY_10`、`APPLI_ORI121a`）显示完整无遮挡画面，Q 版 `SDEV_02` 保持 Steam 原版且画廊预览图一致
   - 转场/背景/遮罩与 `PVoice.arc` 语音正常载入播放
3. **10 页画廊与 17 场景回想测试**：
   - 画廊界面可翻至第 10 页，中英文界面按钮显示正常
   - 新增 H-CG 缩略图与差分（`1700..2310`）解锁正常，17 场景 H 回想（`1090..1106`）可正常进入与返回

### 兼容性与性能标准

- [ ] 解压覆盖 7 个文件即完成安装，无需执行安装器、不改写 Steam 原版 4.3 GB 大包
- [ ] Steam 成就系统正常触发，原有存档可读可写
- [ ] 游戏启动时间与场景切换无明显延迟

## 发布标准

### 交付文件清单（`bash script/pack.sh` 输出）

- [x] `PChip.arc`、`PGraphic.arc`、`PVoice.arc`（独立外挂资源归档）
- [x] `Script.arc`、`Rio.arc`（路由与脚本归档）
- [x] `zh-CN/Rio.arc`、`zh-CN/SysGraphic.arc`（精校简中文本、画廊中文界面与鼠标手势图标修复）
- [x] `安装说明.txt`（解压覆盖与卸载指引）

### 文档与版本同步

- [ ] `README.md`、`AGENTS.md` 及 `doc/` 各状态文档与当前实现一致
- [ ] `VERSION` 版本号与发布说明一致

## 回归测试清单

每次修改后必须重新验证：

1. 运行 `python script/build_patch.py` 与 `python script/final_verification.py`
2. 运行 `python script/checks/check_nametable.py` 与 `python script/checks/check_quotes.py`
3. 实机抽测关键场景（含 10 页画廊、H 回想与片尾 ED 影片）
4. 确认 Steam 成就触发正常且无新增错误
