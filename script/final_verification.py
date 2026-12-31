#!/usr/bin/env python3
"""最终验收：检查调用链完整性与资源存在性。

映射数据（引入场景、同名冲突、跳转改写）取自 resource/ 下的表，脚本不再各自
硬编码。【检查 5】把这些表与归档实测结果对账，防止表本身漂移。
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import json
import re
from collections import Counter
from tool import arcbuild, resources, ws2

ASSET = Path('asset')
BACKUP = Path('backup')

SCENES = resources.load('scenes.json')['scenes']
CONFLICTS = resources.load('cg-conflicts.json')['conflicts']
CHAIN = resources.load('call-chain.json')

# 两侧归档都没有、由游戏另处归档（Effect/SysGraphic 等）提供的资源 → 引用安全、零新增。
# 来源：resource/seam-diffs.json 的 verdict == "ABSENT_BOTH"。
ABSENT_BOTH = {(n or '').rsplit('.', 1)[0].upper()
               for n in resources.load('seam-diffs.json').get('absent_both', [])}

# 加载归档：Rio.arc 来自 asset/；基础资源先读 backup/，再叠加 asset/PChip.arc 与 asset/PGraphic.arc
# （与游戏运行时的 Script.arc 路由语义完全一致，优先命中外挂独立归档）
archives = {}
ARCH_BASE = {}
for arc in ['Rio.arc']:
    p = ASSET / arc
    if p.exists():
        archives[arc] = {n.decode('utf-16-le').upper(): (n.decode('utf-16-le'), d)
                         for n, d in arcbuild.read_raw(p)}
        ARCH_BASE[arc] = ASSET.name

for arc in ['PChip.arc', 'PGraphic.arc']:
    p = ASSET / arc
    if p.exists():
        archives[arc] = {n.decode('utf-16-le').upper(): (n.decode('utf-16-le'), d)
                         for n, d in arcbuild.read_raw(p)}
        ARCH_BASE[arc] = ASSET.name

for arc in ['Chip1.arc', 'Chip1A.arc', 'Chip2.arc', 'Chip3.arc',
            'Chip3A.arc', 'Chip3B.arc', 'Chip4.arc', 'Graphic.arc']:
    p = BACKUP / arc
    if p.exists():
        archives[arc] = {n.decode('utf-16-le').upper(): (n.decode('utf-16-le'), d)
                         for n, d in arcbuild.read_raw(p)}
        ARCH_BASE[arc] = BACKUP.name

rio = archives['Rio.arc']

# 0x34 <slot> \x00 <STEM>.PNA \x00 显示指令
DISPLAY_REF = re.compile(rb'\x34[\x20-\x7e]{2,12}\x00([^\x00]{2,40}?)\.PNA\x00', re.I)


def pna_refs(script_stem):
    """脚本引用的 PNA stem 集合（Shift-JIS 解码，含日文立绘名）。"""
    member = rio.get(script_stem.upper() + '.WS2')
    if member is None:
        return set()
    stems = set()
    for m in DISPLAY_REF.finditer(ws2.decode(member[1])):
        try:
            stems.add(m.group(1).decode('shift_jis'))
        except UnicodeDecodeError:
            pass
    return stems


print('=' * 84)
print('【检查 1】还原场景调用链完整性')
print('=' * 84)

opcode = bytes([int(CHAIN['opcode'], 16)])

print('预期调用链:')
for link in CHAIN['links']:
    print(f"  {link['caller']} --{CHAIN['opcode']}--> {link['target'].upper()}  [{link['kind']}]")

print('\n实际验证:')
all_ok = True
for link in CHAIN['links']:
    caller = link['caller'].upper() + '.WS2'
    target = link['target'].upper()
    if caller not in rio:
        print(f'  FAIL {caller} 不存在')
        all_ok = False
        continue

    _, raw = rio[caller]
    count = ws2.decode(raw).count(opcode + target.encode('ascii') + b'\x00')
    status = 'OK' if count > 0 else 'FAIL'
    print(f'  [{status}] {link["caller"]} 调用 {target}: {count} 处')
    if count == 0:
        all_ok = False

# 跳转目标脚本存在性（由 links 派生，不再单独维护清单）
print('\n目标脚本存在性:')
for target in sorted({link['target'].upper() + '.WS2' for link in CHAIN['links']}):
    exists = target in rio
    status = 'OK' if exists else 'FAIL'
    print(f'  {status} {target}: {"存在" if exists else "缺失"}')
    if not exists:
        all_ok = False

print(f'\n调用链完整性: {"OK 通过" if all_ok else "FAIL 失败"}')

print('\n' + '=' * 84)
print('【检查 2】还原场景的资源完整性')
print('=' * 84)

# 所有还原脚本（resource/scenes.json）
original_scripts = [scene['id'] + '.ws2' for scene in SCENES]

# 收集所有 PNA 引用（使用 0x34 显示指令精确解析）
ref_counts = Counter()
DISPLAY_PATTERN = re.compile(rb'\x34([^\x00]{2,12})\x00([^\x00]+)\.PNA\x00\x01\x01', re.S | re.I)

for script in original_scripts:
    if script.upper() not in rio:
        continue
    _, raw = rio[script.upper()]
    data = ws2.decode(raw)

    for m in DISPLAY_PATTERN.finditer(data):
        stem_bytes = m.group(2)
        try:
            # 尝试 Shift-JIS 解码（游戏使用的编码）
            stem = stem_bytes.decode('shift-jis')
        except:
            # 失败则用 ASCII
            try:
                stem = stem_bytes.decode('ascii')
            except:
                continue
        ref_counts[stem] += 1

print(f'还原脚本引用的 PNA（共 {len(ref_counts)} 种）:')
for stem, cnt in sorted(ref_counts.items()):
    print(f'  {stem}.pna: {cnt} 次引用')

# 检查资源存在性
print('\n资源存在性检查:')
missing = []
for stem in sorted(ref_counts.keys()):
    pna_name = (stem + '.PNA').upper()
    found = False
    location = None

    for arc_name, members in archives.items():
        if pna_name in members:
            found = True
            location = '%s (%s/)' % (arc_name, ARCH_BASE[arc_name])
            break

    if not found and stem.upper() in ABSENT_BOTH:
        found = True
        location = 'ABSENT_BOTH：两侧归档都没有，由游戏另处归档提供'

    status = 'OK' if found else 'FAIL'
    info = f'({location})' if found else '缺失'
    print(f'  {status} {stem}.pna: {info}')

    if not found:
        missing.append(stem)

if missing:
    print(f'\nFAIL 缺失 {len(missing)} 个资源: {missing}')
    all_ok = False
else:
    print('\nOK 所有引用的资源都存在')

print('\n' + '=' * 84)
print('【检查 3】冗余资源检测')
print('=' * 84)

# 检查是否有未被引用的 ORG_ 资源
print('ORG_ 资源使用情况:')
org_resources = {}
for arc_name, members in archives.items():
    for name_upper, (name, data) in members.items():
        if name.upper().startswith('ORG_') and name.upper().endswith('.PNA'):
            stem = name[:-4].upper()  # 去掉 .PNA
            org_resources[stem] = (arc_name, len(data))

all_scripts = {n.upper(): d for n, d in rio.values()}
used_orgs = set()
for script_name, raw in all_scripts.items():
    if not script_name.endswith('.WS2'):
        continue
    data = ws2.decode(raw)
    # capture ORG_ names including Shift-JIS Japanese ones (ORG_Aひかり_*, ORG_B沙夜_*)
    for m in re.finditer(rb'(ORG_[^\x00]+?)\.PNA', data):
        used_orgs.add(m.group(1))

for org_stem in sorted(org_resources.keys()):
    used = org_stem.encode('shift_jis') in used_orgs
    arc, size = org_resources[org_stem]
    status = 'OK' if used else 'FAIL'
    usage = '被引用' if used else '未被引用（冗余）'
    print(f'  {status} {org_stem}.pna ({arc}, {size:,} bytes): {usage}')
    if not used:
        all_ok = False

print('\n' + '=' * 84)
print('【检查 4】Rio.arc 成员统计')
print('=' * 84)

members_count = len(rio)
saya_107_count = len([n for n in rio.keys() if 'SAYA_107' in n])

print(f'总成员数: {members_count}')
print(f'saya_107 系列: {saya_107_count} 个')
print(f'  - yozora_saya_107_E.ws2')
print(f'  - yozora_saya_107a_E.ws2')
print(f'  - yozora_saya_107b_H.ws2')
print(f'  - yozora_saya_107c_E.ws2 (已修改跳转)')
print(f'  - yozora_saya_107d_H.ws2')
print(f'  - yozora_saya_107e_E.ws2')

print('\n' + '=' * 84)
print('【检查 5】resource/ 映射表与归档实测对账')
print('=' * 84)

backup_rio = {n.decode('utf-16-le').upper() for n, _ in arcbuild.read_raw(BACKUP / 'Rio.arc')}
scene_members = {scene['id'].upper() + '.WS2' for scene in SCENES}

# 5.1 scenes.json 应与 asset/Rio.arc 相对 backup/Rio.arc 的新增成员一致
added = {n for n in rio if n not in backup_rio}
added_ws2 = {n for n in added if n.endswith('.WS2')}
# 有意删除的 Steam 成员（"零破坏性"的例外白名单，见 resource/removed-scripts.json）：
# 被旁路的 `*_E` 脚本已由去 `_E` 的重建接缝脚本取代；3 个 `*_H_E` 是过审 H 场景的孤儿替换版。
try:
    EXPECTED_REMOVED = {n.upper() for n in resources.load('removed-scripts.json')['rio']}
except Exception:                                                     # noqa: BLE001
    EXPECTED_REMOVED = set()
removed_all = {n for n in backup_rio if n not in rio}
removed = removed_all - EXPECTED_REMOVED
if removed_all - removed:
    print(f'    [INFO] 有意删除（白名单）{len(removed_all - removed)} 个: '
          f'{sorted(removed_all - removed)}')

print('  scenes.json vs Rio.arc 成员差集:')
for label, extra in (('表中有但归档未新增', scene_members - added_ws2),
                     ('归档新增但表中没有', added_ws2 - scene_members)):
    status = 'OK' if not extra else 'FAIL'
    detail = sorted(extra) if extra else ''
    print(f'    [{status}] {label}: {len(extra)} 个 {detail}')
    if extra:
        all_ok = False

non_script = added - added_ws2
status = 'OK' if not non_script else 'FAIL'
print(f'    [{status}] 非脚本类新增成员: {sorted(non_script) if non_script else "无"}')
if non_script:
    all_ok = False

status = 'OK' if not removed else 'FAIL'
print(f'    [{status}] 零破坏性（backup 有而 asset 无）: {sorted(removed) if removed else "无"}')
if removed:
    all_ok = False

# 5.2 cg-conflicts.json 的部署状态应与独立外挂归档 PChip.arc 一致
print('\n  同名冲突部署状态:')
pchip_members = archives.get('PChip.arc', {})
for conflict in CONFLICTS:
    for size, variant in conflict['variants'].items():
        name = (conflict['patch'] + size + '.PNA').upper()
        present = name in pchip_members
        ok = present == variant['deployed']
        status = 'OK' if ok else 'FAIL'
        print(f'    [{status}] {conflict["patch"]}{size} 部署={variant["deployed"]} '
              f'归档={present} (PChip.arc)')
        if not ok:
            all_ok = False

# 5.3 referenced_by 外键闭包，且被引用的场景确实引用该补丁名
print('\n  同名冲突的引用场景:')
scene_ids = {scene['id'] for scene in SCENES}
for conflict in CONFLICTS:
    prefix = conflict['patch'].upper()
    for scene_id in conflict['referenced_by']:
        if scene_id not in scene_ids:
            print(f'    [FAIL] {scene_id} 不在 scenes.json 中（{conflict["patch"]} 的引用）')
            all_ok = False
            continue
        hits = sorted(s for s in pna_refs(scene_id) if s.upper().startswith(prefix))
        status = 'OK' if hits else 'FAIL'
        print(f'    [{status}] {scene_id} 引用 {conflict["patch"]}: {hits if hits else "未引用"}')
        if not hits:
            all_ok = False

print('\n' + '=' * 84)
print('【检查 6】resource/ 映射表可解析')
print('=' * 84)
# 表是手工维护的权威记录，语法错误只能在下游脚本崩溃时才暴露，这里先整目录过一遍。
for path in sorted(resources.RESOURCE_DIR.glob('*.json')):
    try:
        json.loads(path.read_text('utf-8'))
        print(f'  [OK]   {path.name}')
    except Exception as exc:  # noqa: BLE001
        all_ok = False
        print(f'  [FAIL] {path.name} :: {type(exc).__name__} line {getattr(exc, "lineno", "?")}'
              f' col {getattr(exc, "colno", "?")}')

print('\n' + '=' * 84)
print('【检查 7】CG 画廊 / 成就解锁位点守恒')
print('=' * 84)
import subprocess
_gate = Path(__file__).resolve().parent / 'checks' / 'check_cg_unlock.py'
_rc = subprocess.call([sys.executable, str(_gate)])
if _rc:
    all_ok = False
    print('  [FAIL] check_cg_unlock.py 返回 %d' % _rc)
else:
    print('  [OK] check_cg_unlock.py 通过')

print('\n' + '=' * 84)
print('【检查 8】0x35 PlayMovie 影片目标与 10 页画廊/回想旗标完整性')
print('=' * 84)
from tool import ws2disasm  # noqa: E402
_all_0b = set()
_bad_movies = []
_empty_skip_bgm = []
_known_dats = {
    'ED_B_EN.DAT', 'ED_B_SC.DAT', 'ED_EN.DAT', 'ED_SC.DAT',
    'EFMOV_02.DAT', 'EFMOV_03.DAT', 'EFMOV_04_LP.DAT', 'EFMOV_05.DAT',
    'EFMOV_PRAYER.DAT', 'EFMOV_TITLE_EN.DAT', 'OP_EN.DAT', 'OP_SC.DAT',
    'PV_EN.DAT', 'PV_SC.DAT', 'STARMOV_01.DAT', 'STARMOV_01B.DAT',
    'STARMOV_02A.DAT', 'STARMOV_03C.DAT', 'STARMOV_05A.DAT',
    'STARMOV_06.DAT', 'STARMOV_07B.DAT', 'STARMOV_08B.DAT',
    'STARMOV_09A.DAT', 'STARMOV_15.DAT', 'STARMOV_16.DAT',
}
for _nm, (_, _raw) in rio.items():
    if not _nm.endswith('.WS2'):
        continue
    _ins_list = ws2disasm.disassemble(ws2.decode(_raw))
    for _idx, _ins in enumerate(_ins_list):
        if _ins.opcode == 0x35:
            _fn = (_ins.fields.get('file') or '').upper()
            if _fn and _fn not in _known_dats:
                _bad_movies.append((_nm, _fn))
        elif _ins.opcode == 0x0b and len(_ins.operands) >= 2:
            _all_0b.add(int.from_bytes(_ins.operands[:2], 'little'))
        elif (_ins.opcode == 0x1c and _ins.fields.get('name') == 'GetMsgSkip'
              and _idx + 2 < len(_ins_list)
              and _ins_list[_idx + 1].opcode == 0x01
              and _ins_list[_idx + 2].opcode == 0x02):
            _empty_skip_bgm.append((_nm, _ins.offset))

if _bad_movies:
    print(f'  [FAIL] PlayMovie 缺失影片目标: {_bad_movies}')
    all_ok = False
else:
    print('  [OK] 全库 0x35 PlayMovie 目标均在 Steam 目录存在')

if _empty_skip_bgm:
    print(f'  [FAIL] 存在空 GetMsgSkip 真分支（快进跳过停 BGM 等）: {len(_empty_skip_bgm)} 处, 示例 {_empty_skip_bgm[:5]}')
    all_ok = False
else:
    print('  [OK] 全库 GetMsgSkip 分支完整（0 处快进跳过 StopBGM）')

_hcg_flags = set(range(1700, 2311))
_rep_flags = set(range(1090, 1107))
if len(_hcg_flags & _all_0b) != 611:
    print(f'  [FAIL] 新增 H-CG 画廊旗标 1700..2310 缺失: {sorted(_hcg_flags - _all_0b)[:20]}')
    all_ok = False
else:
    print('  [OK] 新增 H-CG 画廊旗标 1700..2310 完整: 611/611')

if len(_rep_flags & _all_0b) != 17:
    print(f'  [FAIL] 17 场景回想旗标 1090..1106 缺失: {sorted(_rep_flags - _all_0b)}')
    all_ok = False
else:
    print('  [OK] 17 场景回想旗标 1090..1106 完整: 17/17')

# 数据驱动校验：按 resource/image-censorship.json 裁定核对画廊缩略图与实机 CG 一致性
import struct
from tool import pna  # noqa: E402
_ic_items = resources.load('image-censorship.json').get('items', [])
_kept_steam_cgs = [it for it in _ic_items if it.get('kind') == 'event-cg' and it.get('shipped') == 'kept-steam']
if _kept_steam_cgs and (BACKUP / 'SysGraphic.arc').exists() and (BACKUP / 'Rio.arc').exists():
    def _cg_ret_map(rio_map):
        _cur, _out = None, {}
        for _ins in ws2disasm.disassemble(ws2.decode(rio_map['CG_PAGE.WS2'][1])):
            if _ins.opcode == 0x01 and _ins.operands[:3] == b'\x82\x69\x00':
                _cur = int(round(struct.unpack_from('<f', _ins.operands, 3)[0]))
            elif _ins.opcode == 0x1c and _ins.operands.startswith(b'openCgBrowser\x00') and _cur is not None:
                _fn = _ins.operands.split(b'\x00')[1].decode('ascii').upper()
                _out.setdefault(_fn, _cur)
        return _out

    def _patch_th_idx(ret_no):
        _pg, _sl = (ret_no - 1) // 12 + 1, (ret_no - 1) % 12 + 1
        if _pg == 10:
            return 272 - (_sl - 1), 275 - (_sl - 1)
        return (_pg - 1) * 30 - (_sl - 1) + 13, (_pg - 1) * 30 - (_sl - 1) + 27

    _b_rio = {n.decode('utf-16-le').upper(): (n.decode('utf-16-le'), d)
              for n, d in arcbuild.read_raw(BACKUP / 'Rio.arc')}
    _b_cg = _cg_ret_map(_b_rio)
    _a_cg = _cg_ret_map(rio)
    _b_sg = {n.decode('utf-16-le').upper(): d for n, d in arcbuild.read_raw(BACKUP / 'SysGraphic.arc')}
    _bp = pna.load(_b_sg['SYS_GALLERYCGTH.PNA'])
    _ap = pna.load(archives['PChip.arc']['SYS_GALLERYCGTH.PNA'][1])
    # 按哨兵分段恢复 Steam 7 页缩略图分组（倒序：页7在最前）
    _bgroups, _cur_g = [], []
    for _i, _e in enumerate(_bp['entries']):
        if _e[0] != 0:
            if _cur_g:
                _bgroups.append(_cur_g)
                _cur_g = []
        else:
            _cur_g.append(_i)
    if _cur_g:
        _bgroups.append(_cur_g)
    _pchip_set = set(archives.get('PChip.arc', {}).keys())
    _cg_th_ok = True
    for _it in _kept_steam_cgs:
        for _m in _it.get('members', []):
            _mu = _m.upper()
            if _mu in _pchip_set:
                print(f'  [FAIL] {_it["id"]} 裁定 kept-steam 但 {_m} 仍在 PChip.arc 中')
                all_ok = False
                _cg_th_ok = False
            if _mu in _a_cg and _mu in _b_cg:
                _ar, _br = _a_cg[_mu], _b_cg[_mu]
                _a_on, _a_off = _patch_th_idx(_ar)
                _b_pg, _b_sl = (_br - 1) // 12 + 1, (_br - 1) % 12 + 1
                _gi = (7 - _b_pg) * 2
                _b_on = _bgroups[_gi][len(_bgroups[_gi]) - _b_sl]
                _b_off = _bgroups[_gi + 1][len(_bgroups[_gi + 1]) - _b_sl]
                if _ap['images'][_a_on] != _bp['images'][_b_on] or _ap['images'][_a_off] != _bp['images'][_b_off]:
                    print(f'  [FAIL] {_it["id"]} 画廊预览图（retNo={_ar}）与 Steam 原版 CG 不一致')
                    all_ok = False
                    _cg_th_ok = False
    if _cg_th_ok:
        print(f'  [OK] kept-steam 裁定项（{[x["id"] for x in _kept_steam_cgs]}）画廊预览图与实机 CG 一致')

print('\n' + '=' * 84)
print('【检查 9】独立外挂归档（asset/）完整性、Script.arc 路由与鼠标手势修复')
print('=' * 84)
_deliverables = [
    'PChip.arc', 'PGraphic.arc', 'PVoice.arc', 'Script.arc',
    'Rio.arc', 'zh-CN/Rio.arc', 'zh-CN/SysGraphic.arc',
]
for _rel in _deliverables:
    _p = ASSET / _rel
    if not _p.exists():
        print(f'  [FAIL] 缺失交付件: {_p}')
        all_ok = False
        continue
    try:
        _cnt, _sz, _ = arcbuild.verify(_p)
        print(f'  [OK] {_rel:22s}: {_cnt:4d} 成员, {_sz:,} B')
    except Exception as _e:  # noqa: BLE001
        print(f'  [FAIL] {_rel}: {_e}')
        all_ok = False

# 校验 Script.arc 包含路由与画廊挂钩，且 GameInfo.lua 保持 Steam 原版未改动
if (BACKUP / 'Script.arc').exists() and (ASSET / 'Script.arc').exists():
    _bsc = {n.decode('utf-16-le'): d for n, d in arcbuild.read_raw(BACKUP / 'Script.arc')}
    _asc = {n.decode('utf-16-le'): d for n, d in arcbuild.read_raw(ASSET / 'Script.arc')}
    for _req in ('p_arc_routes.lua', 'p_gallery_hook.lua'):
        if _req not in _asc:
            print(f'  [FAIL] asset/Script.arc 缺少 {_req}')
            all_ok = False
    if _bsc.get('GameInfo.lua') != _asc.get('GameInfo.lua'):
        print('  [FAIL] GameInfo.lua 被意外改动')
        all_ok = False
    else:
        print('  [OK] Script.arc 路由/画廊挂钩完整且 GameInfo.lua 保持 Steam 原版未改动')

# 校验 zh-CN/SysGraphic.arc 内置鼠标手势修复符合定版 SHA-256（与 Mouse Gesture Fix 项目 PINS.json 一致）
if (ASSET / 'zh-CN' / 'SysGraphic.arc').exists():
    import hashlib
    _asg = {n.decode('utf-16-le').upper(): d for n, d in arcbuild.read_raw(ASSET / 'zh-CN' / 'SysGraphic.arc')}
    _gesture_pins = {
        'SYS_C_CONFIG_P7.PNA': 'cb68efad1aea823a54e0ab20e4fd4098655a9fa808382ecd234a2e45c3e7da7d',
        'SYS_C_ARROW.PNA': '6a32ed1f94a5d102a6d8e3237834bdd57b3710cafe3ce7a20c94e855dc27ac5b',
    }
    _mg_ok = True
    for _mg, _want in _gesture_pins.items():
        _got = hashlib.sha256(_asg[_mg]).hexdigest() if _mg in _asg else None
        if _got != _want:
            print(f'  [FAIL] {_mg} SHA-256 与定版鼠标手势修复不一致: {_got} != {_want}')
            all_ok = False
            _mg_ok = False
    if _mg_ok:
        print('  [OK] 鼠标手势修复（sys_C_config_P7.pna / Sys_C_Arrow.pna）SHA-256 与定版一致')

print('\n' + '=' * 84)
print('【最终结论】')
print('=' * 84)
if all_ok:
    print('OK 所有检查通过，可以推送')
else:
    print('FAIL 存在问题，需要修复')
sys.exit(0 if all_ok else 1)
