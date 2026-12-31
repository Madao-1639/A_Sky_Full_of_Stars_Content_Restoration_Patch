#!/bin/bash
# 从项目根目录执行：
#   bash script/pack.sh            # 构建并打包 zip
#   bash script/pack.sh --no-zip   # 仅组装未压缩的发布目录（适合测试或手动压缩）
#
# 交付形态：独立外挂归档纯解压覆盖包（无需安装器，不覆盖 Steam 原版 4.3 GB 大包）。
# 产物目录：releases/A_Sky_Full_of_Stars_Content_Restoration_Patch_${VERSION}/
# 发布压缩包：releases/A_Sky_Full_of_Stars_Content_Restoration_Patch_${VERSION}.zip

set -e
cd "$(dirname "$0")/.."

NO_ZIP=0
for arg in "$@"; do
    case "$arg" in
        --no-zip) NO_ZIP=1 ;;
        *) echo "未知参数: $arg" >&2; exit 2 ;;
    esac
done

# 剥掉 VERSION 可能的 CRLF
VERSION=$(tr -d "\r\n" < VERSION)
RELEASE_DIR=releases
NAME="A_Sky_Full_of_Stars_Content_Restoration_Patch_${VERSION}"
BUNDLE="${RELEASE_DIR}/${NAME}"
ZIP="${RELEASE_DIR}/${NAME}.zip"

mkdir -p "$RELEASE_DIR"

# 1) 重新生成 asset/Script.arc 并校验 asset/ 下全部 7 个独立交付文件（含 Lua 5.3 路由回归）
python script/build_patch.py

# 2) 组装纯解压发布目录（仅包含 7 个游戏交付文件 + 简明使用说明）
rm -rf "${BUNDLE}"
mkdir -p "${BUNDLE}/zh-CN"

for f in PChip.arc PGraphic.arc PVoice.arc Script.arc Rio.arc zh-CN/Rio.arc zh-CN/SysGraphic.arc; do
    test -f "asset/${f}" || { echo "缺失交付文件: asset/${f}" >&2; exit 1; }
    cp "asset/${f}" "${BUNDLE}/${f}"
done

cat > "${BUNDLE}/安装说明.txt" <<EOF
========================================================================
《仰望夜空的星辰 / A Sky Full of Stars》Steam 版内容恢复补丁 ${VERSION}
（独立外挂归档纯解压覆盖版）
========================================================================

【安装方法】
1. 关闭正在运行的游戏（AdvHD.exe）。
2. 将本目录内除本说明外的全部文件及 zh-CN 文件夹，直接复制到 Steam
   游戏根目录并覆盖同名文件：
   ...\\steamapps\\common\\A Sky Full of Stars\\
3. 直接从 Steam 启动游戏即可。
   * 不覆盖 Steam 原版 4.3 GB 大资源包（Chip*.arc / Graphic.arc / Voice*.arc），
     仅覆盖 Rio.arc / Script.arc / zh-CN/*.arc 并新增 PChip.arc / PGraphic.arc / PVoice.arc。

【卸载还原】
1. 删除游戏根目录下的 PChip.arc、PGraphic.arc、PVoice.arc；
2. 在 Steam 客户端右键游戏 -> 属性 -> 已安装文件 -> 验证游戏文件的完整性。
========================================================================
EOF

echo
echo "发布目录: ${BUNDLE}"
ls -lh "${BUNDLE}" "${BUNDLE}/zh-CN"

# 3) 可选打包为 zip
if [ "$NO_ZIP" -eq 0 ]; then
    rm -f "${ZIP}"
    python -m zipfile -c "${ZIP}" "${BUNDLE}"
    echo
    echo "发布压缩包: ${ZIP}"
    ls -lh "${ZIP}"
else
    echo
    echo "已跳过 zip 压缩（--no-zip）。如需压缩请运行: bash script/pack.sh"
fi
