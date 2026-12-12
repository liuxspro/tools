#!/usr/bin/env python3
"""检查投影坐标文件是否跨带，避免合并后几何出错。

CLI 遇到跨带数据不会报错，只会按第一个点所在经度定带号，面积会放大一个量级。
批量出图前先跑这个脚本。

用法:
    python check_bands.py <文件> [<文件> ...]

判定规则: 投影坐标东坐标整数部分 8 位，前两位为带号（25~45）。
退出码: 0 全部在单一带内（或为经纬度输入）；1 存在跨带或非法带号。
"""

import re
import sys
from pathlib import Path

# 控制台/管道输出统一 UTF-8，避免 Windows 区域编码（cp936）下中文乱码
for _s in (sys.stdout, sys.stderr):
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")

EASTING = re.compile(r"(?<![\d.])(\d{8,})(?:\.\d+)?")
NUMBER = re.compile(r"(?<![\d.])\d+(?:\.\d+)?")
VALID = range(25, 46)


def scan(path):
    text = Path(path).read_text(encoding="utf-8-sig", errors="replace")
    bands = [m.group(1)[:2] for m in EASTING.finditer(text)]
    values = [float(v) for v in NUMBER.findall(text)]
    return bands, (max(values) if values else 0.0)


def check(path):
    if path.suffix.lower() in (".kml", ".kmz"):
        print(f"{path.name}: 跳过（WGS84 经纬度，不存在带号问题）")
        return True
    if not path.exists():
        print(f"{path.name}: 文件不存在")
        return False

    bands, maxv = scan(path)
    if not bands:
        if maxv < 200:
            print(f"{path.name}: 经纬度输入，无需检查带号")
            return True
        print(
            f"{path.name}: 未找到 8 位东坐标（最大数值 {maxv:g}）—— 疑似缺带号，投影坐标必须是 8 位且前两位为带号"
        )
        return False

    counts = {}
    for b in bands:
        counts[b] = counts.get(b, 0) + 1
    ordered = sorted(counts)
    detail = "、".join(f"{b} 带 {counts[b]} 点" for b in ordered)

    bad = [b for b in ordered if int(b) not in VALID]
    if len(ordered) > 1:
        print(f"{path.name}: 跨带（{detail}）—— 不要合并，按带拆开出图")
        return False
    if bad:
        print(
            f"{path.name}: 带号 {bad[0]} 不在 25~45 范围（{detail}）—— 检查东坐标是否写错"
        )
        return False

    print(f"{path.name}: 单带 {ordered[0]}（{counts[ordered[0]]} 点）OK")
    return True


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    results = [check(Path(p)) for p in sys.argv[1:]]
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
