# fusion-terms 文档交付（2026-11-18）

三份 docx + 生成工具 + 机检脚本。全部数字可在本目录内复算，命令与判据见文末。

## 1 交付物

| # | 文件 | 规模（实测） | 内容 |
|---|---|---|---|
| 01 | `01-fusion-terms-用户使用说明书.docx` | **78 页 A4**、10 张图、47 张表、16 章 | 全链路使用说明：语料提取→审定→Registry→词表→导出→Rime→发布→质量门禁→CLI 参考→排障→贡献 |
| 02 | `02-fusion-terms-源代码打印版.docx` | **298 页**、82 个源文件、**20353 行**代码 | 文件清单目录（含真实起始页）、每文件独立起页、行号、SHA256(16)、页眉页脚 |
| 03 | `03-fusion-terms-无图形界面使用说明.docx` | **20 页**、17 张表、12 节 | 无桌面环境的做法：环境矩阵、离线安装、headless 全链路、无头 Rime、文档转换、自动化、编码、验收集、排障、权限 |

配套：`figures/`（10 张 PNG + `FIGURES.md` 图册 + `build_figures.py`）、`src/manual/part-01..16.md`（正文源）、`src/HEADLESS.md`、`src/SRC-PRINT-STATS.json`、`build/`（PDF 渲染件与统计 JSON）、三个构建脚本与一个机检脚本。

**源与快照**：`src/manual/` 是唯一正文源（`build_docx.py --src` 的默认输入）。`src/manual.bak-20261120/` 是 2026-11-20 12:37 的定稿前旧快照（18 篇中 16 篇与源不同），仅留盘上备查，**不入版本库**（`.gitignore` 已忽略；git 历史本身即为备份）。

## 2 事实口径（写进文档的每个数字都来自这里）

| 项 | 值 | 采集命令 | 日期 |
|---|---|---|---|
| Registry 四表 | 3075 concepts / 10251 aliases / 3202 evidence / 6150 definitions | `python3 -m pipeline.validate_registry` | 2026-11-18 |
| 测试基线 | 211 passed | `python3 -m pytest -q` | 2026-11-18 |
| 词表 | 6530 条（zh 3904 + en 2626） | `artifacts/domain_terms_build_stats.json` | v2026.11.08 产物 |
| 导出产物 | vale accept 8102 / reject 2147 / substitute 2154；translation_dict en2zh 4676·en2zh_short 396·zh2en 3419；query_expansions alias_index 10251·concepts 3075；tag_rules 10251；substitutions 2149 | `wc -l` / `python3 -c json` | 2026-11-18 |
| 代码规模 | pipeline 6880 行 / scripts 5596 行 / tests 7759 行 | `wc -l` | 2026-11-18 |

`wc -l` 与校验器口径的差额来源已在说明书 7.5 节写明（文件内含 `#` 注释块：concepts 200 行、aliases 580 行、evidence 2 行、definitions 4 行；aliases 另有 19 行重复不计数）。

## 3 复算三条命令

```bash
cd /home/gw/opt/fusion-terms
python3 deliverables/build_docx.py --src deliverables/src/manual \
  --out deliverables/01-fusion-terms-用户使用说明书.docx \
  --title "fusion-terms 用户使用说明书" \
  --meta "版本 v2026.11.08 · 编制日期 2026-11-18 · 读者：使用者、维护者、下游集成方" \
  --two-pass --stats deliverables/build/manual-stats.json

python3 deliverables/build_src_print.py

python3 deliverables/verify_deliverables.py     # 59 项机检，期望 FAIL 0
```

`build_docx.py` 是两遍法：先排一遍拿真实页码，再把页码写回目录，最后复核页码未漂移（`stable: true` 即未漂移，漂移会迭代一次或降级为"无页码"说明）。

## 4 排版约定（三份文档共用）

- A4，页边距上下 2.5 cm / 左右 2.6 cm（打印版 1.8 / 2.0）；正文 Noto Serif CJK SC 10.5 pt，行距 1.45，首行缩进 2 字符。
- 标题 Noto Sans CJK SC；每章另起页；页眉文档名、页脚「第 X 页 / 共 Y 页」（域代码，非手写）。
- 代码块 Consolas 8.5 pt + 浅灰底 + 左侧竖线；表格固定布局、表头加粗 + 底纹 + 跨页重复表头。
- 图片宽度收敛到 15.8 cm 版心宽度并居中，图注居中 9.5 pt。
- PDF 字体全部嵌入（说明书 19/19，打印版 7/7，`pdffonts` 复核）。

## 5 已知限制（不掩饰）

| 限制 | 说明 | 影响 |
|---|---|---|
| 表格无编号题注 | report-lint `r024`（suggestion 级）未逐表补「表 N …」 | 47 张表靠所在小节与表头识别；不影响内容 |
| `r015` 管道表建议改网格表 | docx 由 pandoc 渲染 pipe table，改 grid table 会错位 | 有意保留；`r015` 为 suggestion |
| 部分耗时未实测 | 说明书 15.3 节已逐项标「未实测」 | 下游别把未实测当已知 |
| 正文汉字密度 | 23.4k 汉字 / 78 页 ≈ 300 字/页（表格、代码、图占版心） | 页数指标（≥45）达标，但"密度"低于纯文字报告 |

## 6 文风与结构门禁

- `report-lint`（`/home/gw/opt/report-lint/.venv/bin/report-lint`）：合册与无界面册 **无 🔴 阻塞项**；`r026`（表格列数不符，会丢单元格）已在 part-05 / part-15 修掉。
- 图内无标题、无图表标题；配色语义固定（数据=蓝、人工裁决=橙、门禁=绿、风险=红）。
