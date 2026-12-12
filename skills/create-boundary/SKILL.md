---
name: create-boundary
version: 0.1.0
display_name: 地块边界文件制作
display_name_en: Parcel Boundary File Generator
description_zh: 制作「全国建设用地土壤环境管理信息系统」要求的地块边界文件：输入 CSV 坐标或 KML/KMZ 红线，输出 CGCS2000 3 度带的边界文件 ZIP；支持批量生成与 ZIP 核对，并可用 create-boundary-image 输出带卫星底图的示意图。
description_en: Generate parcel boundary ZIP files required by China's national construction land soil environmental management information system. Converts CSV coordinates or KML/KMZ redlines into CGCS2000 3-degree Gauss-Kruger boundary data, supports batch generation and ZIP validation, and renders satellite-backed boundary maps with create-boundary-image.
description: 制作「全国建设用地土壤环境管理信息系统」要求的地块边界文件：输入 CSV 坐标或 KML/KMZ 红线，输出 CGCS2000 3 度带的边界文件 ZIP；并可用 create-boundary-image（PyPI 上的 Python 工具，需 Python 3.14 及以上，已有 3.15 直接用，支持离线线稿）把边界文件出成带卫星底图的示意图。当用户要生成或更新地块边界文件、把测量坐标或 KML 转成系统可上传的格式、批量生成多个地块、核对已生成的 ZIP 是否可用、给地块出边界示意图，或需要 CLI 的参数、安装方式、字段宽度限制、报错含义时使用。
agent_created: true
---

# create-boundary 制作地块边界文件

把外业测量的坐标（CSV）或 Google Earth 画的红线（KML/KMZ），做成「全国建设用地土壤环境管理信息系统」要求的**地块边界文件**（下文简称边界文件）。
支持一次传多个文件，合并成同一个地块的边界。

## 什么时候用

- 用户要给某个地块出一份**边界文件**，上传到土壤环境管理信息系统
- 一次要出多个地块的边界，需要批量生成
- 已有 KML/KMZ 红线或测量 CSV，需要转成系统要求的格式
- 排查 CLI 报错、确认参数含义或字段宽度
- 核对已生成的 ZIP 能不能上传（面积、带号、字段）
- 要给地块出带卫星底图的示意图（用 `create-boundary-image`，见「出图」）

## 运行方式

```bash
# 一次性调用（写死版本，保证可复现）
npx --yes @liuxspro/create-boundary-cli@0.3.0 <参数>

# 或全局安装，之后直接用 create-boundary
npm install -g @liuxspro/create-boundary-cli
create-boundary <参数>
```

完整示例（Windows 下中文路径必须加引号）：

```bash
npx --yes @liuxspro/create-boundary-cli@0.3.0 "坐标_投影.csv" \
  --dkmc "铜山区某地块" --dkdm "3203122026001" \
  --xzqmc "江苏省徐州市铜山区" --xzqdm "320312" \
  -o "产出/初步调查3203122026001.zip"
```

- `--yes` 跳过首次下载的交互确认，脚本/CI 必加
- 不传 `-o` 时输出到**第一个输入文件所在目录**，命名 `{阶段}{DKDM}.zip`；`-o` 的父目录会自动创建
- 正常信息走 stdout，报错走 stderr
- 脚本消费时加 `--json`：成功输出一行 `{"ok":true,"dry_run":false,"stage":"初步调查","ydmj":130241.33,"dh":39,"output":"初步调查T1.zip","bytes":1470,"warnings":[]}`；失败时同结构 JSON 写到 **stderr**（`{"ok":false,"code":1,"error":"…"}`）

以上安装的是 npm 工具（需要 Node.js）。出图用的是另一个工具 `create-boundary-image`，发布在 PyPI、需要 Python，安装和参数见「出图」一节，两者不要混用。

### 自带脚本

| 脚本                      | 用途                 | 用法                                                                 |
| ------------------------- | -------------------- | -------------------------------------------------------------------- |
| `scripts/check_fields.py` | 生成前校验字段合法性 | `python scripts/check_fields.py --dkmc … --dkdm … --coords 坐标.csv` |
| `scripts/batch.py`        | 按清单批量生成       | `python scripts/batch.py 清单.csv [--dry-run]`                       |
| `scripts/fix_two_cols.py` | 两列坐标补编号列     | `python scripts/fix_two_cols.py <输入.csv> [输出.csv]`               |
| `scripts/check_bands.py`  | 批量前预检跨带       | `python scripts/check_bands.py <文件...>`                            |

路径相对本 SKILL.md 所在目录。四个脚本都只用标准库，无需装依赖。CLI 0.3.0 已内置同类校验，脚本的作用是**在花时间调 npx 之前先挡住问题**，批量场景尤其值得先跑。

## 必填参数

| 参数      | DBF 字段 | 说明       |
| --------- | -------- | ---------- |
| `--dkmc`  | DKMC     | 地块名称   |
| `--dkdm`  | DKDM     | 地块代码   |
| `--xzqmc` | XZQMC    | 行政区名称 |
| `--xzqdm` | XZQDM    | 行政区代码 |

位置参数 `<file...>` 是边界数据文件，可以传多个；传 `-` 从标准输入读取（自动识别格式），可与文件混用，但 `-` 只能出现一次。

四项取值**必须来自用户或项目资料，不要自行编造**——代码写错不会报错，只会产出能上传但归属错误的边界文件。按地块数量分两种拿法。

### 单个地块：直接问用户

一次问全，不要逐条追问。必须问到的：

| 项               | 说明                                                                                                  |
| ---------------- | ----------------------------------------------------------------------------------------------------- |
| 地块名称 DKMC    | 项目里的正式名称，≤254 字节                                                                           |
| 地块代码 DKDM    | 系统内已有编码；用户没有就按当地规则编。≤100 字节，不能含 `/ \ : * ? " < > \|`（会写入 ZIP 内文件名） |
| 行政区名称 XZQMC | 到区县一级，≤100 字节                                                                                 |
| 行政区代码 XZQDM | **按当地编码规则，不固定 6 位**；只要 ≤12 字节即可（中文按 3 字节算）                                 |
| 坐标文件         | CSV 或 KML/KMZ 的路径                                                                                 |

可选项不问也能出图，但要在提问时说清默认值：调查阶段（默认 `初步调查`）、生产单位 SCDW 与备注 BZ（默认留空，**不要填占位符或「暂无」**）、用地面积（默认按多边形算，只有用户给了人工核定值才传 `--ydmj`）。

提问模板：

> 请提供：① 地块名称 ② 地块代码 ③ 行政区名称和行政区代码 ④ 坐标文件（CSV/KML/KMZ）路径。
> 可选：调查阶段（默认初步调查）、生产单位、备注、生产日期、人工核定的用地面积。

拿到取值后可以先用脚本体检（尤其要一次生成多个时）：

```bash
python scripts/check_fields.py --dkmc "铜山区某地块" --dkdm "3203122026001" \
  --xzqmc "江苏省徐州市铜山区" --xzqdm "320312" --coords 坐标_投影.csv
```

按 `.dbf` 宽度算 UTF-8 字节（中文 3 字节），检查：必填非空、DKDM 文件名非法字符、阶段取值、生产日期格式、面积为正且整数位 ≤14、带号 25~45 且与坐标文件一致。退出码 0 通过、1 有错误、2 缺参数。

### 批量：让用户填表，用 batch.py 跑

地块超过 3 个时，先生成清单模板让用户填，再批量跑。表头固定：

| 列                                            | 必填 | 说明                     |
| --------------------------------------------- | ---- | ------------------------ |
| 地块名称 / 地块代码 / 行政区名称 / 行政区代码 | 是   | 对应四个必填参数         |
| 坐标文件                                      | 是   | 相对清单的路径或绝对路径 |
| 调查阶段                                      | 否   | 空则 `初步调查`          |
| 生产单位 / 备注                               | 否   | 空则留空                 |
| 生产日期                                      | 否   | `YYYY-MM-DD`，空则今天   |
| 用地面积                                      | 否   | 空则按多边形算           |

```csv
地块名称,地块代码,行政区名称,行政区代码,坐标文件,调查阶段,生产单位,备注
铜山区某地块,3203122026001,江苏省徐州市铜山区,320312,data/3203122026001.csv,初步调查,,
```

```bash
python scripts/batch.py 地块清单.csv              # 生成到 清单目录/产出
python scripts/batch.py 地块清单.csv --dry-run    # 只校验，不出图
python scripts/batch.py 地块清单.csv --out D:/成果
```

- **只吃 `.csv`**；用户给 `.xlsx` 就请其另存为「CSV UTF-8」，脚本不做转换
- 逐行做字段校验、跨带检查、DKDM 重复检查，全部通过才调 CLI；内部用 `--json` 解析结果
- 某行失败不影响其他行，末尾汇总 `成功 N / 失败 M`，退出码 0 全部成功、1 存在失败行
- 跑完抽检一两个 ZIP（字段、面积、带号）

## 输入格式

### CSV（外业测量坐标）

```csv
编号,经度,纬度
1,117.513070,34.307738
2,117.513274,34.309178
```

- 每行 3 列：编号、X、Y；**首行可以是标题行，也可以直接是数据**
- 分隔符支持逗号、制表符、分号、竖线、连续空格（Word/Excel 粘贴出来的制表符数据可以直接用）
- 编码按 UTF-8 读取，失败回退 GB18030；带不带 BOM、CRLF 换行都可
- 坐标 X/Y 两列顺序可互换，按位数自动判断（`编号,X,Y` 与 `编号,Y,X` 结果一致）
- 经纬度（数值 < 200）会自动投影到 3 度带；投影坐标必须是 8 位且前两位为带号（25~45），例如 `39547228.491`
- 首尾坐标不必相同，会自动闭合
- **至少 3 个点**，且不能三点共线（面积必须大于 0）

只有两列（缺编号）会直接报错 `第 N 行只有 2 列`，先补编号列：

```bash
python scripts/fix_two_cols.py 两列.csv            # 输出 两列_补编号.csv
python scripts/fix_two_cols.py 两列.csv 修正.csv   # 指定输出路径
```

脚本把每行最后两个数值当作 X、Y（前面的编号、点号、高程列忽略），不足两列数值的行跳过并打印行号。网页版有自动补序号的兼容，CLI 没有。

### KML / KMZ（红线）

- WGS84 经纬度，支持 `Polygon`、`MultiPolygon`、`LineString`、`MultiLineString`，孔洞（`innerBoundaryIs`）会正确扣除
- 只有 `Point` 的文件无法生成边界，直接报错退出
- KMZ 是 ZIP 压缩包，内部需有 `.kml` 文件（优先 `doc.kml`）

### 多文件

传多个文件时，所有多边形合并为同一个地块的边界，即**一条记录、多个部件**，面积与带号按合并后的几何计算。

## 选项

| 选项                           | 说明                               | 默认                                      |
| ------------------------------ | ---------------------------------- | ----------------------------------------- |
| `-s, --stage`                  | 调查阶段：`初步调查` \| `详细调查` | `初步调查`                                |
| `-o, --output`                 | 输出路径                           | 第一个输入文件同目录的 `{阶段}{DKDM}.zip` |
| `--ydmj`                       | 用地面积（m²），须为正数           | 按多边形自动计算                          |
| `--dh`                         | 带号 25~45，与坐标带号冲突会报错   | 按坐标自动计算                            |
| `--scrq`                       | 生产日期，严格 `YYYY-MM-DD`        | 今天                                      |
| `--scdw`                       | 生产单位                           | 空                                        |
| `--bz`                         | 备注                               | 空                                        |
| `--json`                       | 输出一行 JSON 供脚本消费           | 关                                        |
| `--dry-run`                    | 只校验、不写文件                   | 关                                        |
| `-v, --version` / `-h, --help` | 版本 / 帮助                        |                                           |

## 输出

一个 ZIP，内含边界文件的五个组成部分：`{阶段}{DKDM}.shp / .shx / .dbf / .prj / .cpg`。

`.prj` 固定为 `CGCS2000_3_Degree_GK_Zone_{带号}`（`False_Easting` = 带号×1e6+500000，中央经线 = 带号×3−75）。`.dbf` 用 UTF-8 编码（`.cpg` 内容为 `UTF-8`），字段固定为：

| 字段                            | 类型    | 说明                          |
| ------------------------------- | ------- | ----------------------------- |
| DKMC / DKDM / XZQMC / SCDW / BZ | C       | 文本                          |
| XZQDM                           | C(12)   | 行政区代码                    |
| YDMJ                            | N(17,2) | 用地面积                      |
| DH                              | N(16,0) | 带号                          |
| SCRQ                            | D       | 生产日期，DBF 内存 `YYYYMMDD` |

## 出图（地块示意图）

`create-boundary-image` 是独立的 **Python 命令行工具**，发布在 PyPI（包名 `create-boundary-image`，项目页 <https://pypi.org/project/create-boundary-image/>），与 `create-boundary`（npm）**分开安装**，不在本技能的 `scripts/` 里。它读取边界文件（`.zip` 或 `.shp`），生成带 Esri 卫星底图、红色边界线、指北针、比例尺和地块标注的图片。

### 安装

该包要求 **Python 3.14 或更高**（依赖 geopandas、matplotlib、contextily 等），当前版本 0.1.0。机器上已有 3.15、3.16 时**直接可用，不要为了它另装 3.14**。

```bash
# 1. 先看当前版本；3.14 及以上都行
python --version        # 或 uv python list

# 2. 已经 >= 3.14：直接装，uv 自动选用满足条件的解释器
uv tool install create-boundary-image

# 3. 只有当前版本 < 3.14 时，才需要装一个新解释器（3.14、3.15 均可）
uv python install 3.15
uv tool install --python 3.15 create-boundary-image

# 或用 pipx；只在默认 Python < 3.14 时才需要 --python
pipx install create-boundary-image
pipx install --python 3.15 create-boundary-image

# 一次性运行，不常驻安装（等价于 npx；首次会解析依赖，较慢）
uvx create-boundary-image 初步调查3203122026001.zip
```

**别看到「3.14」就另装一个版本。** 要求是 ≥3.14：机器上已有 3.15 时，直接 `uv tool install create-boundary-image`，或指定 `uv tool install --python 3.15 create-boundary-image`，**不要再装一个 3.14**。只有所有现成解释器都低于 3.14 时才需要新装。

不建议 `pip install` 到系统环境：依赖较重，且 Python 版本不够会直接装不上。安装后确认命令可用：

```bash
create-boundary-image --help
```

报「找不到命令」就是没装好或没进 PATH，先 `uv tool update-shell` 并重开终端。安装阶段报 `requires-python >=3.14`（或找不到兼容解释器）说明当前 Python 低于 3.14：先看机器上有没有 3.15+，没有才装一个不低于 3.14 的版本。不要因为装不上就改用截图等其他方式凑图。

### 基本用法

```bash
# 不传 -o：输出到「当前目录」，文件名与输入相同
create-boundary-image 初步调查3203122026001.zip
# → ./初步调查3203122026001.jpg

# 输出到指定目录，文件名仍取输入名
create-boundary-image 初步调查3203122026001.zip -o 成果/
# → 成果/初步调查3203122026001.jpg

# 指定文件名和格式（扩展名决定编码）
create-boundary-image 地块.zip -o 成果/地块示意图.png
```

**默认落在当前工作目录，不是输入文件所在目录**。批量出图时要么先 `cd` 到目标目录，要么每条都带 `-o`。中文路径可直接用，但 Windows 下要加引号。

> **正常流程不要传标注参数。** 图面标注只能是「调查阶段 + 地块代码」，例如 `初步调查4312283940021`、`详细调查4312283940021`，也就是与边界文件同名。`create-boundary-image` 默认就取输入文件名，正好是这个形式；不要用 `--label`、`--label-field`、`--no-label` 把标注改成地块名称或其他文字，也不要随意改输入文件名。

### 参数

| 参数                  | 说明                                                   | 默认                  |
| --------------------- | ------------------------------------------------------ | --------------------- |
| `input`               | 边界文件路径，`.zip` 或 `.shp`                         | 必填                  |
| `-o, --output PATH`   | 输出路径；给目录则命名为 `<输入名>.jpg`                | 当前目录              |
| `--dpi N`             | 输出分辨率                                             | `200`                 |
| `--figsize WxH`       | 图幅上限（英寸），如 `10x8`；高度按数据比例自动适配    | `8x8`                 |
| `--label TEXT`        | 覆盖标注文字（**正常不用**）                           | 取文件名（阶段+DKDM） |
| `--label-field FIELD` | 按属性字段逐图斑标注，优先于 `--label`（**正常不用**） | —                     |
| `--no-label`          | 不添加标注（**正常不用**）                             | —                     |
| `--basemap NAME`      | 底图源，如 `Esri.WorldImagery`、`OpenStreetMap.Mapnik` | Esri 卫星影像         |
| `--no-basemap`        | 不叠加底图，可离线使用                                 | —                     |
| `--edge-color COLOR`  | 边界线颜色                                             | `red`                 |
| `--line-width N`      | 边界线宽                                               | `2`                   |
| `--inner NAME`        | ZIP 内有多个 shp 时指定内层文件名                      | 自动定位              |
| `-q, --quiet`         | 成功时不打印提示                                       | —                     |

### 常见组合

```bash
# 离线：只画红色边界线，不叠卫星底图
create-boundary-image 地块.zip --no-basemap

# 提高分辨率
create-boundary-image 地块.zip --dpi 300

# 批量：-q 关掉成功提示，输出集中到同一目录
for f in 产出/*.zip; do create-boundary-image "$f" -o 出图/ -q; done
```

标注保持默认即可，上面的命令都**没有**传 `--label` / `--label-field` / `--no-label`。

### 输出图面

- 保存格式由输出扩展名决定：默认 `.jpg`（JPEG 质量 95、白底），也可写 `.png`
- Web 墨卡托下等比例绘制，边界线默认红色（`--edge-color` / `--line-width` 可调）
- 标注固定为「调查阶段 + 地块代码」，如 `初步调查4312283940021`、`详细调查4312283940021`；默认取输入文件名，与 `create-boundary` 的打包命名一致，正常流程不需要任何标注参数。标注居中放在最大图斑内部，凹多边形质心落在外部时自动改用内部代表点
- 右上角指北针，左下角比例尺（按图幅中心纬度校正墨卡托长度变形，取 1/2/5×10ⁿ 的整数距离）
- 四周按数据较长边的 45% 等距留白，图幅比例贴合数据，没有多余白边
- 同名文件**直接覆盖**

### 输入约定

- 支持 `.zip` 与 `.shp`。ZIP 内层带不带目录都能自动定位 `.shp`，例如 `初步调查xxx/初步调查xxx.shp` 或直接 `地块.shp`
- ZIP 里有多个 `.shp` 时用 `--inner 内层文件名.shp` 指定
- 直接传 `.shp` 时，同目录的 `.shx/.dbf/.prj/.cpg` 必须齐全；拿不准就改传 CLI 产出的 ZIP
- 按文件自带的 `.prj` 重投影到 EPSG:3857 出图，不假设坐标系（`create-boundary` 的 ZIP 已带 `.prj`）

### 底图与网络

- 默认 Esri World Imagery 全球卫星影像，无需密钥
- 它属 WGS84 / Web 墨卡托体系，与 CGCS2000 在厘米级一致，**不需要纠偏**
- 高德 / 腾讯 / 百度等国内底图使用 GCJ-02，直接叠加会有 100~700 m 系统偏移，因此未做默认
- 瓦片必须联网。下载失败会**报错退出**，不会静默生成一张没底图的图；离线场景要显式加 `--no-basemap`

### 作为库使用

```python
from create_boundary_image import plot_boundary, read_boundary

gdf = read_boundary("初步调查33042432609438.zip")  # 也接受 .shp 路径
plot_boundary(
    "初步调查33042432609438.zip",
    "出图/边界图.jpg",
    dpi=300,
    label_field="DKMC",
    # padding=0.45,      # 四周留白比例（相对数据较长边）
    # basemap=None,      # 不叠加底图
    # scale_bar=False,   # 不画比例尺
    # north_arrow=False, # 不画指北针
)
```

导出 `plot_boundary`、`read_boundary`、`boundary_name`、`shp_uri`、`add_scale_bar`、`add_north_arrow`、`DEFAULT_BASEMAP`、`PLOT_CRS`、`BasemapError`；`add_scale_bar(ax, latitude)` / `add_north_arrow(ax)` 可单独调用。

### 出图排错

| 现象                                             | 原因                 | 处理                                                                |
| ------------------------------------------------ | -------------------- | ------------------------------------------------------------------- |
| 报「找不到命令」/ command not found              | 没装或没进 PATH      | `uv tool install`，`uv tool update-shell` 后重开终端                |
| 安装提示 `requires-python >=3.14` / 无兼容解释器 | 当前解释器 < 3.14    | 机器上有 3.15+ 就 `uv tool install --python 3.15 …`；确实没有才新装 |
| 底图下载失败 / 超时                              | 瓦片网络不可达       | 检查网络或代理；先 `--no-basemap` 出线稿                            |
| 提示 ZIP 中存在多个 shp                          | 打包了多个 shapefile | `--inner 目标.shp`                                                  |
| 打开 `.shp` 失败 / 缺少文件                      | 只拷了 `.shp`        | 补齐同名 `.shx/.dbf/.prj/.cpg`，或改传 CLI 产出的 ZIP               |
| 找不到生成的图片                                 | 默认输出到当前目录   | 到执行命令时的目录找，或用 `-o` 指定                                |
| 图里有底图但看不到边界                           | 几何或配色问题       | 加 `--no-basemap` 看线稿，确认数据非空、范围合理                    |

出图工具退出码与主工具语义一致：`0` 成功、`1` 运行错误（文件不存在、数据无效、底图下载失败等）、`2` 参数错误。

## 生成后自检

v0.3.0 已把两列、跨带、退化几何、日期格式、带号冲突、字段超宽、必填为空全部前置拦住（exit ≠ 0）。出图成功后只需人眼核对三件事：

| 看什么      | 合理值                  | 不合理说明                        |
| ----------- | ----------------------- | --------------------------------- |
| `YDMJ` 量级 | 与地块实际范围相符      | 比预估大一个量级 → 坐标或带号写错 |
| `DH`        | 与项目所在地 3 度带一致 | 不符 → 检查东坐标前两位           |
| 部件数      | 多文件时应为输入的份数  | 少了 → 某个文件没被解析           |

投影坐标批量出图前，可先整体预检一次：

```bash
python scripts/check_bands.py a.csv b.csv c.csv
```

输出 `单带 39（6 点）OK` / `跨带（38 带 2 点、39 带 2 点）` / `带号 19 不在 25~45 范围`；KML/KMZ 与经纬度 CSV 自动跳过。退出码 0 可合并、1 有问题。

## 字段宽度（按 UTF-8 字节，中文占 3 字节）

`DKMC` 254、`DKDM` 100、`XZQMC` 100、`XZQDM` 12、`SCDW` 254、`BZ` 254。

`XZQDM` 的 12 字节是**上限不是位数要求**：填 6 位数字、8 位数字、4 个汉字都合法，只要非空且不超 12 字节。行政区代码的实际位数按当地编码规则来，不要替用户补零或截断。

文本超宽在参数解析阶段就被拦下（exit 2）；`--ydmj` 整数位达 15 位时仍会在生成阶段报 `String length exceeds limit`（exit 1），这是唯一没有前置校验的数值字段。

## 退出码

| 码  | 含义                                                                                    |
| --- | --------------------------------------------------------------------------------------- |
| `0` | 成功（`--json` 时 `ok:true`）                                                           |
| `1` | 数据 / 几何 / 读写失败：解析失败、跨带、退化图形、逐行不是 3 列、字段值超长、写文件失败 |
| `2` | 参数错误：选项未知、必填缺失或为空、字段超宽、日期格式、带号范围、阶段取值、面积非正    |

## 常见报错

| 报错                                                 | 原因                         | 处理                             |
| ---------------------------------------------------- | ---------------------------- | -------------------------------- |
| `<文件> 第 N 行只有 2 列，CSV 需要 3 列：编号, X, Y` | 缺编号列                     | `scripts/fix_two_cols.py` 补列   |
| `坐标跨越多个 3 度带（38, 39）`                      | 跨带                         | 按带拆分，分批出图               |
| `无法得到有效面积（YDMJ=0.02）`                      | 三点共线或面积近似 0         | 检查坐标，补齐真实边界点         |
| `<文件> 坐标点不足 3 个（当前 2 个）`                | 点太少                       | 补点                             |
| `解析 <文件> 失败: X 缺失带号`                       | 投影坐标不是 8 位            | 补带号，或改用经纬度             |
| `解析 <文件> 失败: 带号不在范围内(25~45)`            | X 前两位不是合法带号         | 检查 X 是否写错                  |
| `解析 <文件> 失败: KML 文件中为点数据`               | KML 只有 Point               | 重新导出面状要素                 |
| `解析 <文件> 失败: KMZ 文件中未找到 .kml 文件`       | 压缩包结构不对               | 重新导出 KMZ                     |
| `<文件> 中没有坐标数据`                              | 空文件                       | 检查文件内容                     |
| `不支持的文件类型: xxx`                              | 扩展名不是 `.csv/.kml/.kmz`  | 改扩展名或换文件                 |
| `--dkdm 含文件名非法字符 […]`                        | DKDM 有 `/ \ : * ? " < > \|` | 换编码规则                       |
| `--xzqdm 超出 XZQDM 字段宽度（最多 12 字节…）`       | 文本超过 DBF 宽度            | 缩短取值                         |
| `--dh 38 与坐标自带带号 39 冲突`                     | 手工指定带号与坐标不符       | 去掉 `--dh`                      |
| `参数 --scrq 需为 YYYY-MM-DD 格式`                   | 日期写法不对                 | 改 `YYYY-MM-DD`                  |
| `用地面积必须为正数`                                 | 传了 0 或负数                | 检查取值                         |
| `String length exceeds limit: 17`                    | `--ydmj` 整数位达 15 位      | 检查面积取值（唯一未前置的校验） |

## 注意

- **跨带数据**会直接报错，不再静默生成；拆分时注意每份数据都要重新补 `--dkmc/--dkdm`（同一地块分带时建议加带号后缀区分）
- **`--dh` 一般不要传**：交给自动计算，手工指定只在与坐标完全一致时才有意义
- `DKDM` 会拼进 ZIP 内文件名，不要带非法字符
- `--json` 模式下成功在 stdout、失败在 stderr，脚本要两边都读；`--dry-run` 的 JSON 里 `bytes` 字段仍会给出预估字节数，文件并未写出
- 未知选项的报错文案来自参数解析库，是英文的
