#!/usr/bin/env python3
"""生成前校验地块字段，避免产出能上传但字段错、宽度超、日期被替换的边界文件。

校验项（按系统 .dbf 要求）:
    DKMC 254 / DKDM 100 / XZQMC 100 / XZQDM 12 / SCDW 254 / BZ 254  字节（UTF-8，中文 3 字节）
    SCRQ 必须是 YYYY-MM-DD —— CLI 遇到非法格式不报错，会静默替换成当天
    YDMJ 正数且整数位不超过 14 位；DH 在 25~45，且与坐标带号一致

用法:
    python check_fields.py --dkmc 名称 --dkdm 代码 --xzqmc 行政区 --xzqdm 代码 \\
        [--stage 初步调查] [--scdw 单位] [--bz 备注] [--scrq 2026-11-02] \\
        [--ydmj 130241.33] [--dh 39] [--coords 坐标.csv]

退出码: 0 通过（可有警告）；1 存在错误；2 缺必填参数。
"""

import argparse
import datetime
import re
import sys
from pathlib import Path

# 控制台/管道输出统一 UTF-8，避免 Windows 区域编码（cp936）下中文乱码
for _s in (sys.stdout, sys.stderr):
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")

LIMITS = {
    "dkmc": ("DKMC", 254),
    "dkdm": ("DKDM", 100),
    "xzqmc": ("XZQMC", 100),
    "xzqdm": ("XZQDM", 12),
    "scdw": ("SCDW", 254),
    "bz": ("BZ", 254),
}
LABELS = {
    "dkmc": "--dkmc 地块名称",
    "dkdm": "--dkdm 地块代码",
    "xzqmc": "--xzqmc 行政区名称",
    "xzqdm": "--xzqdm 行政区代码",
    "scdw": "--scdw 生产单位",
    "bz": "--bz 备注",
    "stage": "-s 调查阶段",
    "scrq": "--scrq 生产日期",
    "ydmj": "--ydmj 用地面积",
    "dh": "--dh 带号",
}
COL_LABELS = {
    "dkmc": "「地块名称」列",
    "dkdm": "「地块代码」列",
    "xzqmc": "「行政区名称」列",
    "xzqdm": "「行政区代码」列",
    "scdw": "「生产单位」列",
    "bz": "「备注」列",
    "stage": "「调查阶段」列",
    "scrq": "「生产日期」列",
    "ydmj": "「用地面积」列",
    "dh": "「带号」列",
}
REQUIRED = ("dkmc", "dkdm", "xzqmc", "xzqdm")
STAGES = ("初步调查", "详细调查")
BAD_FILENAME_CHARS = set('/\\:*?"<>|')
EASTING = re.compile(r"(?<![\d.])(\d{8,})(?:\.\d+)?")


def nbytes(s):
    return len(s.encode("utf-8"))


def bands_of(path):
    text = Path(path).read_text(encoding="utf-8-sig", errors="replace")
    return sorted({m.group(1)[:2] for m in EASTING.finditer(text)})


def validate(record, coords=None, labels=None):
    """校验一条地块记录。record 的键用 CLI 参数名。返回 (errors, warnings)。"""
    labels = labels or LABELS
    errors, warnings = [], []

    for key in REQUIRED:
        if not str(record.get(key) or "").strip():
            errors.append(f"{labels[key]} 不能为空")

    for key, (field, limit) in LIMITS.items():
        value = str(record.get(key) or "")
        if not value:
            continue
        if value != value.strip():
            warnings.append(f"{labels[key]} 首尾有空格，会原样写入 {field}")
        size = nbytes(value)
        if size > limit:
            errors.append(
                f"{labels[key]} 超出 {field} 字段宽度（{limit} 字节，当前 {size} 字节）"
            )
        if any(c in BAD_FILENAME_CHARS for c in value):
            errors.append(
                f'{labels[key]} 含文件名非法字符（/ \\ : * ? " < > |），DKDM 会拼进默认文件名'
            )

    stage = str(record.get("stage") or "").strip()
    if stage and stage not in STAGES:
        errors.append(
            f"{labels['stage']} 只能是「初步调查」或「详细调查」，当前 {stage}"
        )

    scrq = str(record.get("scrq") or "").strip()
    if scrq:
        try:
            datetime.datetime.strptime(scrq, "%Y-%m-%d")
        except ValueError:
            errors.append(
                f"{labels['scrq']} 必须是 YYYY-MM-DD（如 2026-11-02），当前 {scrq}；格式错会被静默替换成当天"
            )

    ydmj = str(record.get("ydmj") or "").strip()
    if ydmj:
        try:
            value = float(ydmj)
        except ValueError:
            errors.append(f"{labels['ydmj']} 不是数字：{ydmj}")
        else:
            if value <= 0:
                errors.append(f"{labels['ydmj']} 应为正数，当前 {ydmj}")
            elif len(ydmj.split(".")[0].lstrip("-")) > 14:
                errors.append(
                    f"{labels['ydmj']} 整数位超过 14 位，会报 String length exceeds limit"
                )

    dh = str(record.get("dh") or "").strip()
    if dh:
        if not dh.isdigit() or not 25 <= int(dh) <= 45:
            errors.append(f"{labels['dh']} 应在 25~45，当前 {dh}")
        elif coords:
            found = bands_of(coords)
            if len(found) == 1 and found[0] != dh.zfill(2):
                errors.append(
                    f"{labels['dh']}={dh} 与坐标带号 {found[0]} 不一致："
                    f".dbf 会写 {dh}、.prj 写着 Zone_{found[0]}，两者打架"
                )

    return errors, warnings


def main():
    ap = argparse.ArgumentParser(add_help=True, description="生成前校验地块字段")
    ap.add_argument("--dkmc"), ap.add_argument("--dkdm")
    ap.add_argument("--xzqmc"), ap.add_argument("--xzqdm")
    ap.add_argument("--stage"), ap.add_argument("--scdw"), ap.add_argument("--bz")
    ap.add_argument("--scrq"), ap.add_argument("--ydmj"), ap.add_argument("--dh")
    ap.add_argument("--coords", help="可选：坐标文件，用于比对 --dh 与带号")
    a = ap.parse_args()

    record = {
        k: getattr(a, k)
        for k in (
            "dkmc",
            "dkdm",
            "xzqmc",
            "xzqdm",
            "stage",
            "scdw",
            "bz",
            "scrq",
            "ydmj",
            "dh",
        )
    }
    coords = a.coords
    if coords and not Path(coords).exists():
        print(f"--coords 文件不存在: {coords}")
        return 1

    errors, warnings = validate(record, coords)
    for w in warnings:
        print(f"警告: {w}")
    if errors:
        for e in errors:
            print(f"错误: {e}")
        print(f"未通过，共 {len(errors)} 处需要修正")
        return 1

    print("字段校验通过")
    for key in ("dkmc", "dkdm", "xzqmc", "xzqdm"):
        field, limit = LIMITS[key]
        print(f"  {field}: {record[key]}（{nbytes(record[key])}/{limit} 字节）")
    if coords:
        found = bands_of(coords)
        dh = str(record.get("dh") or "").strip()
        if len(found) > 1:
            print(f"  带号: 坐标文件跨带（{'、'.join(found)}），需按带拆分")
        elif found:
            tail = f"，与 --dh={dh} 一致" if dh else "（未指定 --dh，自动计算）"
            print(f"  带号: 坐标文件为 {found[0]} 带{tail}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
