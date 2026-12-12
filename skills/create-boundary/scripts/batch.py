#!/usr/bin/env python3
"""按清单 CSV 批量生成地块边界文件：逐行校验字段 -> 查跨带 -> 调用 CLI。

清单列（UTF-8 CSV，首行表头，列名固定）:
    地块名称,地块代码,行政区名称,行政区代码,坐标文件,调查阶段,生产单位,备注
    可选列: 生产日期, 用地面积

用法:
    python batch.py 地块清单.csv [--out 产出] [--dry-run] [--cli-version 0.2.0]

--dry-run 只校验不生成。退出码: 0 全部成功；1 有任一行失败。
"""

import argparse
import csv
import json
import subprocess
import sys
from pathlib import Path

# 控制台/管道输出统一 UTF-8，避免 Windows 区域编码（cp936）下中文乱码
for _s in (sys.stdout, sys.stderr):
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_fields import COL_LABELS, bands_of, validate  # noqa: E402

REQUIRED_COLS = ("地块名称", "地块代码", "行政区名称", "行政区代码", "坐标文件")
SUFFIXES = (".csv", ".kml", ".kmz")


def to_record(row):
    """把清单的一行（中文列名）映射成校验器认识的字段名。"""
    return {
        "dkmc": row.get("地块名称"),
        "dkdm": row.get("地块代码"),
        "xzqmc": row.get("行政区名称"),
        "xzqdm": row.get("行政区代码"),
        "stage": row.get("调查阶段"),
        "scdw": row.get("生产单位"),
        "bz": row.get("备注"),
        "scrq": row.get("生产日期"),
        "ydmj": row.get("用地面积"),
    }


def run_cli(cmd):
    return subprocess.run(
        cmd, capture_output=True, text=True, encoding="utf-8", errors="replace"
    )


def build_command(tool, row, src, out):
    stage = row.get("调查阶段") or "初步调查"
    cmd = list(tool) + [
        str(src),
        "--dkmc",
        row["地块名称"],
        "--dkdm",
        row["地块代码"],
        "--xzqmc",
        row["行政区名称"],
        "--xzqdm",
        row["行政区代码"],
        "-s",
        stage,
        "-o",
        str(out / f"{stage}{row['地块代码']}.zip"),
    ]
    for key, flag in (
        ("生产单位", "--scdw"),
        ("备注", "--bz"),
        ("生产日期", "--scrq"),
        ("用地面积", "--ydmj"),
    ):
        if str(row.get(key) or "").strip():
            cmd += [flag, str(row[key]).strip()]
    return cmd + ["--json"]


def main():
    ap = argparse.ArgumentParser(description="按清单批量生成地块边界文件")
    ap.add_argument("table", help="清单 CSV 路径")
    ap.add_argument("--out", default="产出", help="输出目录（默认 产出）")
    ap.add_argument("--dry-run", action="store_true", help="只校验，不生成")
    ap.add_argument("--cli-version", default="0.2.1", help="CLI 版本（默认 0.2.1）")
    a = ap.parse_args()

    table = Path(a.table)
    if not table.exists():
        print(f"清单不存在: {table}")
        return 1
    if table.suffix.lower() != ".csv":
        print(f"只支持 CSV 清单（当前 {table.suffix}）；Excel 请另存为「CSV UTF-8」")
        return 1

    with table.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        missing = [c for c in REQUIRED_COLS if c not in (reader.fieldnames or [])]
        if missing:
            print(f"清单缺列: {'、'.join(missing)}；需要 {','.join(REQUIRED_COLS)}")
            return 1
        rows = [r for r in reader if any(str(v or "").strip() for v in r.values())]

    if not rows:
        print("清单没有数据行")
        return 1

    out = Path(a.out)
    if not out.is_absolute():
        out = table.parent / out
    if not a.dry_run:
        out.mkdir(parents=True, exist_ok=True)
    tool = ["cmd", "/c", "npx"] if sys.platform == "win32" else ["npx"]
    tool += ["--yes", f"@liuxspro/create-boundary-cli@{a.cli_version}"]

    seen, ok, bad = {}, [], []
    for lineno, row in enumerate(rows, 2):
        code = str(row["地块代码"]).strip()
        tag = f"第{lineno}行 {code or '(无代码)'}"
        errors, warnings = validate(to_record(row), None, COL_LABELS)

        src = Path(str(row["坐标文件"]).strip())
        src = src if src.is_absolute() else table.parent / src
        if not src.exists():
            errors.append(f"坐标文件不存在: {src}")
        elif src.suffix.lower() not in SUFFIXES:
            errors.append(f"坐标文件类型不支持: {src.suffix}（只认 .csv/.kml/.kmz）")
        else:
            found = bands_of(src) if src.suffix.lower() == ".csv" else []
            if len(found) > 1:
                errors.append(
                    f"坐标跨带（{'、'.join(found)} 带），需按带拆分后分批出图"
                )

        if code in seen:
            errors.append(f"地块代码与第{seen[code]}行重复，输出文件会互相覆盖")
        else:
            seen[code] = lineno

        for w in warnings:
            print(f"  警告 {tag}: {w}")
        if errors:
            for e in errors:
                print(f"  错误 {tag}: {e}")
            bad.append((tag, "字段或文件校验未通过"))
            continue
        if a.dry_run:
            ok.append((tag, "校验通过"))
            continue

        p = run_cli(build_command(tool, row, src, out))
        raw = p.stdout.strip() or p.stderr.strip()
        try:
            data = json.loads(raw.splitlines()[-1]) if raw else {}
        except ValueError:
            data = {}
        for w in data.get("warnings") or []:
            print(f"  警告 {tag}: {w}")
        if data.get("ok") and p.returncode == 0:
            ok.append(
                (
                    tag,
                    f"{data.get('output')}（YDMJ={data.get('ydmj')}, DH={data.get('dh')}）",
                )
            )
        else:
            detail = data.get("error") or raw.replace("\n", " | ") or "无输出"
            bad.append((tag, f"exit={p.returncode} {detail}"))

    print(
        f"\n{'成功' if not bad else '完成但有失败'}: {len(ok)} 成功 / {len(bad)} 失败 / 共 {len(rows)} 行"
    )
    for tag, msg in ok:
        print(f"  OK   {tag}: {msg}")
    for tag, msg in bad:
        print(f"  FAIL {tag}: {msg}")
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())
