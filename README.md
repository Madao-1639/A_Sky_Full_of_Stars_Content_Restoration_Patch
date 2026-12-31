# 仰望夜空的星辰 内容还原补丁

为 Steam 版[《A Sky Full of Stars 仰望夜空的星辰》](https://store.steampowered.com/app/745960/)还原被移除的 R18 剧情、语音、CG、完整 10 页 H-CG 画廊与 17 场景 H 回想模式，同时完整保留 Steam 成就系统与精校简体中文文本。

> 本补丁仅供已购买正版游戏的用户使用，不包含任何游戏本体文件。

![Banner](https://shared.steamstatic.com/store_item_assets/steam/apps/745960/library_hero.jpg?t=1612501446)

---

## 安装

本补丁采用**纯解压覆盖**方式，无需运行安装器。

1. 从 [Releases](../../releases) 下载最新压缩包并解压。
2. 完全关闭正在运行的游戏（`AdvHD.exe`）。
3. 将解压得到的 5 个文件及 `zh-CN` 文件夹复制到 Steam 游戏根目录，提示时选择覆盖同名文件：

```
<游戏根目录>/
├── PChip.arc            （新增：还原 CG、背景与画廊图素）
├── PGraphic.arc         （新增：还原立绘与遮罩）
├── PVoice.arc           （新增：还原角色语音）
├── Script.arc           （覆盖：外挂资源加载与画廊/回想扩展）
├── Rio.arc              （覆盖：剧情脚本与画廊数据）
└── zh-CN/
    ├── Rio.arc          （覆盖：全量精校简体中文文本）
    └── SysGraphic.arc   （覆盖：画廊/回想中文界面与鼠标手势图标修复）
```

游戏根目录一般位于 `<Steam 库>\steamapps\common\A Sky Full of Stars`（可在 Steam 库中右键游戏 → 管理 → 浏览本地文件快速打开）。复制完成后直接从 Steam 启动游戏即可。

## 卸载

1. 删除游戏根目录下的 `PChip.arc`、`PGraphic.arc`、`PVoice.arc` 三个新增文件。
2. 在 Steam 库中右键游戏 → 属性 → 已安装文件 → 验证游戏文件完整性（仅需恢复约 27 MB 小文件即可回到纯净原版）。

## 关联修复

- **Windows 10/11 播放影片无声**：属于引擎音频渲染器问题，与本补丁完全独立。如遇 OP/ED 有画面无声音，请按需安装独立的[影片无声修复补丁](https://github.com/Madao-1639/A_Sky_Full_of_Stars_Movie_Audio_Fix)（与本补丁互不冲突，安装顺序不限）。
- **简体中文鼠标手势图标错位**：本补丁已在 `zh-CN/SysGraphic.arc` 中内置修复，**无需**再单独安装[简体中文鼠标手势修复](https://github.com/Madao-1639/A_Sky_Full_of_Stars_Mouse_Gesture_Fix)。

---

## 补丁内容与实现概览

- **无损外挂资源**：新增/替换的 CG、立绘与语音独立存放在 `PChip.arc`、`PGraphic.arc`、`PVoice.arc`，由 `Script.arc` 按需路由加载，Steam 原版大资源包保持原样。
- **完整剧情与接缝还原**：补齐被删 H 场景并重建全部差分接缝，保留 Steam 控制流、多语言影片分支与演出时序，不破坏原有剧情衔接。
- **画面和谐清理**：还原残留和谐 CG/UI 与温泉场景图层；刻意保留 Steam 版 Q 版 CG `SDEV_02` 并同步画廊预览图，保证实机与画廊一致。
- **10 页 H-CG 画廊与 17 场景 H 回想**：恢复全部 H-CG 差分与场景回想入口，新增画廊旗标与 Steam 原版成就旗标号段隔离，全部 20 项 Steam 成就与画廊成就计数均可正常触发。
- **全量精校简体中文**：结合原版日文、民汉繁中底稿与 Steam 官中口径逐条复审定稿，统一全剧本术语与人名，并修正官中误译、错别字与和谐措辞。
- **内置官中鼠标手势修复**：修正 `zh-CN/SysGraphic.arc` 中手势图标顺序倒置问题，使设置界面的手势图标与实际执行动作一致。

## 工程结构

```
├── asset/              待打包的 7 个交付文件（本地存放，不入 Git）
├── backup/             Steam 原版只读对照基准（本地存放，不入 Git）
├── doc/                技术架构、格式规范、验收标准与问题记录
├── resource/           可复用映射表、Lua 源码与文本数据（清单见 resource/README.md）
├── tool/               Arc / WS2 / PNA / LNG 等通用处理库
├── script/             构建、全量验收、接缝处理与资源查探脚本（用法见 AGENTS.md）
├── test_save_files/    实机回归测试存档
├── releases/           打包输出目录（构建后生成）
└── VERSION             版本号唯一来源
```

## 构建与验收

```bash
python script/build_patch.py         # 重建 Script.arc 并校验全部交付文件（含 Lua 5.3 回归）
python script/final_verification.py  # 全量验收
bash script/pack.sh --no-zip         # 组装未压缩的纯解压发布目录到 releases/
bash script/pack.sh                  # 组装并打包发布 zip 到 releases/
```

## 测试进度

- [x] 共通线
- [x] 箒星光线
- [x] 天之川沙夜线
- [x] 白鸟织姬线
- [x] 日下部来露娜线
- [x] 10 页 H-CG 画廊与 17 场景 H 回想
- [x] 全 CG 解锁
- [x] 全成就解锁

## 反馈

遇到问题请提交 [Issue](../../issues)，并附上：

- 补丁版本与安装方式
- 出现问题的具体场景（角色线与大致进度，建议附带存档，路径：`C:\Users\<你的用户名>\Saved Games\MoeNovel\A Sky Full of Stars`）
- 游戏弹出的错误日志（如有）
- 问题的具体表现

## 致谢

- 还原剧情底稿参考 AUGUST 中文化委员会 V1.10 人工汉化，并结合官中口径与模型独立复审精校
- 画廊与回想扩展方案及部分残余和谐画面核对参考社区二次整合实践
