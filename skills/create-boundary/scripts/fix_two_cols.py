#!/usr/bin/env python3
"""把缺编号列的坐标文件补成 CLI 要求的三列格式（编号,X,Y）。

CLI 遇到两列数据会把第一行当表头，产出 YDMJ=NaN，因此必须先补列。

用法:
    python fix_two_cols.py <输入文件> [输出文件]

输出文件名省略时，写到输入同目录的 <原名>_补编号.csv。
分隔符（逗号/制表符/分号/竖线/空格）与 BOM 自动处理。
"""

import re
import sys
from pathlib import Path

# 控制台/管道输出统一 UTF-8，避免 Windows 区域编码（cp936）下中文乱码
for _s in (sys.stdout, sys.stderr):
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")

SPLIT = re.compile(r"[,;\t| ]+")
HEADER_HINT = ("编号", "点号", "序号", "x", "y", "经度", "纬度", "id", "no")


def is_number(s):
    try:
        float(s)
        return True
    except ValueError:
        return False


def read_rows(path):
    text = Path(path).read_text(encoding="utf-8-sig", errors="replace")
    rows = []
    for line in text.splitlines():
        line = line.strip().lstrip("\ufeff")
        if not line:
            continue
        cells = [c for c in SPLIT.split(line) if c]
        if cells:
            rows.append(cells)
    return rows


def looks_like_header(cells):
    if any(c.lower() in HEADER_HINT for c in cells):
        return True
    return sum(is_number(c) for c in cells) < 2


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2

    src = Path(sys.argv[1])
    if not src.exists():
        print(f"输入文件不存在: {src}")
        return 1
    dst = (
        Path(sys.argv[2])
        if len(sys.argv) > 2
        else src.with_name(src.stem + "_补编号.csv")
    )

    rows = read_rows(src)
    if not rows:
        print(f"文件为空: {src}")
        return 1
    if looks_like_header(rows[0]):
        rows = rows[1:]

    out, skipped = [], []
    for idx, cells in enumerate(rows, 1):
        nums = [c for c in cells if is_number(c)]
        if len(nums) < 2:
            skipped.append((idx, cells))
            continue
        out.append((nums[-2], nums[-1]))

    if not out:
        print(f"未识别到坐标数据: {src}")
        return 1

    with dst.open("w", encoding="utf-8", newline="") as f:
        f.write("编号,X,Y\n")
        for i, (x, y) in enumerate(out, 1):
            f.write(f"{i},{x},{y}\n")

    print(f"已补编号列: {src.name} -> {dst}（{len(out)} 点）")
    for idx, cells in skipped:
        print(f"  跳过第 {idx} 行（不足两列数值）: {','.join(cells)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
