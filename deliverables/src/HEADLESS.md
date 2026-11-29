版本对应 v2026.11.08（CalVer）｜编制日期 2026-11-18｜读者：在无桌面 Linux 服务器、容器、CI runner、SSH 会话上使用本软件的人

本册只回答一件事：**没有图形界面时，每个环节具体怎么做、会在哪里失败。** 软件本身没有 GUI（全部能力为 `python3 -m pipeline.<模块>` 与 `scripts/` 脚本），所以这里讲的不是"如何启动界面"，而是"哪些环节仍会碰到桌面组件、以及怎么绕开"。

# 1 什么算"无图形界面"

## 1.1 天生不需要 GUI 的部分

| 环节 | 入口 | 是否需要桌面 | 说明 |
|---|---|---|---|
| 语料提取 | `pipeline.extract_candidates` | 否 | 纯文件读写 |
| 审阅包与决策 | `pipeline.review_pack`、`pipeline.apply_decisions` | 否 | 纯 TSV 读写 |
| 四表校验 | `pipeline.validate_registry` | 否 | 只读四表，输出结论 |
| 词表构建 | `pipeline.build_terms` | 否 | 集合运算 + 写盘 |
| 导出 | `pipeline.export_registry` | 否 | 写 JSON/TSV/YAML |
| 词典生成 | `pipeline.generate_dict_yaml` | 否 | 调用外部脚本产 YAML |
| 发布打包 | `pipeline.release_pack`、`pipeline.generate_manifest` | 否 | 调用 git + 写 tar.gz |
| 发布校验 | `pipeline.verify_release_contract` | 否 | 只读包与 manifest |
| 验收包 | `pipeline.ime_acceptance_pack` | 否 | 生成 JSON/MD |

## 1.2 默认会碰桌面组件的环节

| 环节 | 为什么碰桌面 | 无头替代路径 | 失败长什么样 |
|---|---|---|---|
| `rime_import_safe --import` | 写入 fcitx5 用户词库（`*.userdb`），并可能重启 fcitx | 只用 `--dry-run` 生成载荷，导入交本机用户 | userdb 锁报错，或 DBus 连接失败（`echo $DBUS_SESSION_BUS_ADDRESS` 为空即可判定） |
| `rime_export --import` | 同上（薄封装） | 不加 `--import`，只产载荷文件 | 同上 |
| `sync_to_fcitx` | 直接写 `[rime] sync_dest` 目录 | 用 `--dest /tmp/...` 写到临时目录再分发 | 目标目录不存在则写入失败 |
| `generate_dict_yaml` | 默认调用 `~/.local/bin/rime_import_wordlist.py` | 用 `--rime-script` 指向仓库内副本，或只取产出的 YAML | 脚本不存在 → 报错退出 |
| 文档转换（本册排版、页数统计） | libreoffice 常需 `--headless` 且依赖字体 | 显式 `soffice --headless`；缺字体先补 CJK 字体 | 中文变方块 / 豆腐块，`pdffonts` 无 CJK 字体 |

判定口径：**"碰桌面"不等于"必须有人看着"。** 只有"要写入用户词库"这一类才真的需要颁布会话；生成文件、转换文档都可以无头执行。

# 2 环境矩阵

| 环境 | 能做什么 | 缺什么 | 绕过办法 |
|---|---|---|---|
| 无桌面 Linux 服务器 | 提取/构建/导出/打包/校验全链路 | fcitx 用户词库、DBus 会话 | 不导入，只产载荷与词典 YAML |
| 容器（CI 常用） | 同上；可跑 pytest 与 validate | git（打包用 `--commit` 显式给出） | 用 `--commit "$GIT_SHA"` 避免依赖 git |
| CI runner（GitHub Actions 等） | pytest、mypy、ruff、validate、导出 | 无 fcitx、无字体包 | 断言产物行数与计数，不渲染文档 |
| SSH 会话（有桌面但未转发） | 全链路只读；导入会失败 | DBus 会话地址 | `--dry-run`；需要导入时提醒用户在本机执行 |
| WSL | 文件链路全可用 | 输入法在 Windows 侧 | 导出的载荷交给 Windows 侧输入法 |

矩阵用法：先定位自己在哪一行，再看"缺什么"这一列。缺的东西如果不在你的任务路径上，就不必解决它。

# 3 安装与离线

## 3.1 解释器与依赖

| 项 | 值 | 说明 |
|---|---|---|
| Python | 3.11+（CI 矩阵 3.10 / 3.11 / 3.12） | 本册示例统一用 `python3` |
| 运行依赖 | `requirements.txt` 仅 `tomli` | 用于低版本 Python 的 TOML 解析 |
| 开发依赖 | `requirements-dev.txt`（pytest、ruff 等） | 只有跑测试与 CI 时才需要 |
| 可选外部脚本 | `~/.local/bin/rime_import_wordlist.py`（`[rime] import_script`） | 只在生成 Rime 词典/导入时用到 |

## 3.2 离线安装

```bash
# 1 建虚拟环境（有 venv 模块即可，不需要联网）
python3 -m venv .venv && . .venv/bin/activate

# 2 有内网镜像时
pip install -r requirements.txt

# 3 完全无网时：用预先下载的 wheel（venv 里 pip 可直接装本地 wheel）
pip install --no-index --find-links /path/to/wheels -r requirements.txt

# 4 确认装好（不联网也能跑的一次自检）
python3 -m pipeline.validate_registry
```

`tomli` 单依赖的好处是离线成本极低：wheel 只有一个文件，放 U 盘即可。真正需要"有网"的只有两处——`scripts/fetch_iter_glossary.py`（抓 ITER 术语表）与 pip 装包；这两处都可以事先在联网机器上做完，把结果带进离线环境。

## 3.3 只用标准库就能跑的部分

以下模块的行为不依赖第三方包（判据：本册写作时逐个 `import` 核对过顶层导入；`tomli` 在 Python 3.11+ 由 `tomllib` 兜底）：

| 模块 | 顶层依赖 |
|---|---|
| `validate_registry`、`build_terms`、`apply_decisions`、`review_pack` | 标准库 + 仓内 `common` |
| `export_registry`、`generate_manifest`、`verify_release_contract` | 标准库 + 仓内 `common` |
| `rime_import_safe`、`sync_to_fcitx` | 标准库（外部导入脚本另算） |
| `tests/` | 需要 pytest（开发依赖） |

`extract_candidates` 也未引入第三方 NLP 库；`--en-phrases rake` 是仓内实现。**未逐模块核验** 的只有"是否间接依赖 tomli 以外的包"，请在自己的环境里用 `python3 -c "import pipeline.<模块>"` 逐个确认。

# 4 纯命令行全链路五步

```bash
# ① 提取（写 artifacts/candidates_zh.tsv 等）
python3 -m pipeline.extract_candidates --source-root /data/pdf2md/out

# ② 审阅包 + 决策（②a 产审阅包，②b 人填 decisions.tsv，②c 回写）
python3 -m pipeline.review_pack
#    （人工编辑 artifacts/review_pack/decisions.tsv，可脚本生成初稿）
python3 -m pipeline.apply_decisions --decisions artifacts/review_pack/decisions.tsv --apply

# ③ 构建词表
python3 -m pipeline.build_terms

# ④ 导出消费方产物
python3 -m pipeline.export_registry --translation-dict --query-expansions --tag-rules \
  --substitutions --vale-substitute

# ⑤ 打包 + 校验
python3 -m pipeline.release_pack --tag v2026.11.08 --commit "$(git rev-parse HEAD)"
python3 -m pipeline.verify_release_contract --root dist/stage/v2026.11.08
```

| 步骤 | headless 注意点 | 判据 |
|---|---|---|
| ① | `--source-root` 用绝对路径；增量缓存默认落在 `artifacts/.cache/` | 退出码 0，`extract_stats.json` 文件数 >0 |
| ② | 决策回写默认 dry-run，CI 里不要带 `--apply` | dry-run 退出码 0 即"格式合法" |
| ③ | 会覆盖 `artifacts/domain_terms.txt`，并发跑会互踩 | 退出码 0，`total = zh + en` |
| ④ | 只写文件，不联网 | 六个产物齐（缺哪个看开关） |
| ⑤ | git 不可用时用 `--commit` 显式给 SHA | 契约校验退出码 0 |

**跳过 Rime 相关步骤是正常选择**：CI/容器里不要跑 `rime_import_safe --import`，也不要跑 `sync_to_fcitx`。要交付输入法侧产物，只跑 `generate_dict_yaml` 与 `rime_export`（不带 `--import`）。

# 5 无头 Rime / fcitx

## 5.1 只产文件、不导入

```bash
# 1 生成词典 YAML（纯文件，不碰用户目录）
python3 -m pipeline.generate_dict_yaml --name fusion_terms --version 0.1 \
  --output artifacts/fusion_terms.dict.yaml

# 2 生成导入载荷（不带 --import）
python3 -m pipeline.rime_export --output artifacts/.rime_import_rime_ice.txt

# 3 生成载荷且强制不导入（dry-run 语义，覆盖 --import）
python3 -m pipeline.rime_import_safe --dry-run --output artifacts/.rime_import_rime_ice.txt

# 4 统计载荷规模（交付给本机用户前先自查）
wc -l artifacts/.rime_import_rime_ice.txt artifacts/fusion_terms.dict.yaml
```

## 5.2 `--no-restart-fcitx` 的真实语义

这个标志**不是本仓自己实现的重启开关**，而是原样传递给外部导入脚本 `~/.local/bin/rime_import_wordlist.py` 的参数（源码：`pipeline/rime_import_safe.py:93-94`，构造 `cmd.append("--no-restart-fcitx")` 后再调用外部脚本）。

推论三条：

1. 外部脚本不存在或版本不认这个参数时，`--no-restart-fcitx` 无效——先看外部脚本的 `--help`。
2. 本仓不会自己重启 fcitx；"重启"完全发生在外部脚本里。
3. 无桌面环境中即便加上该标志，写入仍会失败（没有 DBus、userdb 不存在），所以正确做法是不导入。

## 5.3 userdb 锁与 DBus 缺失

| 现象 | 判据 | 处置 |
|---|---|---|
| userdb 被锁 | `ls ~/.local/share/fcitx5/rime/*.userdb` 存在且被进程占用 | 让用户退出输入法；或 `--no-restart-fcitx` 后重试 |
| DBus 缺失 | `echo $DBUS_SESSION_BUS_ADDRESS` 为空 | 不导入；只产载荷 |
| 备份失败 | `artifacts/rime_backups/` 下无新快照 | 检查 `--backup-path` 是否存在；无备份时脚本拒绝导入 |
| 回滚失败 | `rollback failed: manifest not found` | 用正确的快照路径；不要跨快照混用 |

导入的前置条件是备份：脚本在没有 `--backup-path` 且没有任何可备份路径时会拒绝导入（源码：`pipeline/rime_import_safe.py:167`，报 `no existing backup paths found; refusing to import`）。这条在无头环境里表现为"我没给备份路径，它直接不干了"——这是设计意图，不是 bug。

## 5.4 CI 里完全不碰 Rime 的理由

```bash
# CI 允许的命令（只读或只写 artifacts/）
python3 -m pipeline.generate_dict_yaml
python3 -m pipeline.rime_export --output /tmp/import-payload.txt
python3 -m pipeline.rime_import_safe --dry-run --output /tmp/import-payload.txt

# CI 禁止的命令（写用户目录，需要桌面会话）
python3 -m pipeline.rime_import_safe --import --backup-path ~/.local/share/fcitx5/rime
python3 -m pipeline.sync_to_fcitx
```

理由：CI 的容器是一次性的，写入用户词库既不持久也无意义；更糟的是把"导入成功"当成验收结论，会让真正的本机导入风险被掩盖。

# 6 无头文档转换

本册与《用户使用说明书》的排版、页数机检都在无桌面环境里完成，用的是同一条链：Markdown → docx（pandoc + python-docx）→ PDF（libreoffice）→ 页数（pdfinfo）。

```bash
# 1 Markdown → docx（需要 pandoc；参考样式用 --reference-doc）
pandoc merged.md -o out.docx --reference-doc ref.docx --resource-path .

# 2 docx → PDF（无头，必须显式 --headless）
soffice --headless --convert-to pdf --outdir build/render out.docx

# 3 页数统计
pdfinfo build/render/out.pdf | grep Pages

# 4 字体是否嵌入（中文未嵌入就会在别的机器上变方块）
pdffonts build/render/out.pdf | head

# 5 逐页文本抽查
pdftotext -layout -f 1 -l 2 build/render/out.pdf - | head -40
```

| 症状 | 根因 | 取证 | 处置 |
|---|---|---|---|
| 转换后中文全是方块 | 容器缺 CJK 字体 | `fc-list :lang=zh | head` 为空 | 装 Noto CJK（或把字体目录挂进容器），重启转换 |
| 转换进程静默失败 | 用户配置目录不可写（`~/.cache` 只读） | stderr 里 `dconf-CRITICAL ... Read-only file system` | 用 `-env:UserInstallation=file:///tmp/lo-prof` 指定独立配置目录 |
| 页数统计为 0 / 无输出 | 输出目录不存在或文件名不匹配 | `ls build/render` | 先 `mkdir -p`，再按输出文件名找 |
| 图片在 docx 里缺失 | pandoc 相对路径解析失败 | 转换时 `--resource-path` 指向图片目录 | 用绝对路径或显式 resource-path |
| pandoc 报 `--no-wol` 之类参数无效 | 该参数不属于 soffice | `soffice --help` | 只传 `--headless`，不要凭印象加参数 |
| 字体名与内容不符 | 参考样式里未设定 `w:eastAsia` | 生成的 docx 用 python-docx 检查 `rFonts` | 在样式层显式设 eastAsia，不要只设 `font.name` |

无头转换的三条纪律：`soffice` 只传 `--headless`（不要臆造参数）；字体缺失要当**阻断**处理（不是警告）；每次转换后都要用 `pdfinfo` 与 `pdftotext` 复核，不能因为"命令退出码 0"就认定渲染正确。

# 7 自动化集成

## 7.1 cron / systemd timer

```bash
# 1 每周一 02:00 增量提取 + 构建 + 导出（crontab -e）
# 0 2 * * 1 cd /home/gw/opt/fusion-terms && . .venv/bin/activate && \
#   python3 -m pipeline.extract_candidates --incremental && \
#   python3 -m pipeline.build_terms && python3 -m pipeline.export_registry --translation-dict

# 2 用 systemd 更可控（示例 unit 片段，落地时补 ExecStart 与日志）
# [Service]
# WorkingDirectory=/home/gw/opt/fusion-terms
# ExecStart=/bin/bash -lc '. .venv/bin/activate && python3 -m pipeline.validate_registry'

# 3 手动触发同一条链（先在终端验证一遍再上定时）
python3 -m pipeline.validate_registry && python3 -m pipeline.build_terms
```

## 7.2 幂等与并发

| 操作 | 是否幂等 | 并发风险 | 处置 |
|---|---|---|---|
| `validate_registry` | 是（只读） | 无 | 随便并发 |
| `build_terms` | 同名输入 → 同名输出（内容确定） | 两个进程写同一 `domain_terms.txt` 会互相覆盖 | 串行；或 `--out-dir` 分开 |
| `export_registry` | 是（覆盖写） | 同上 | 串行 |
| `extract_candidates --incremental` | 是（缓存 + 原子写） | 两个进程同时写缓存目录会损坏 | 同一缓存目录不要并发 |
| `release_pack` | 否（含时间戳与 tar.gz） | 同一 stage 目录并发会互相删 | 加 `--force` 时尤其危险，串行 |
| `rime_import_safe --import` | 否（写用户词库） | 并发会破坏备份一致性 | **只允许串行** |

实践建议：同一 `artifacts/` 目录同时只有一个进程在写。需要并行实验就各自 `--out-dir`。

## 7.3 退出码

| 码 | 含义 | 判据 |
|---|---|---|
| 0 | 成功 | 可继续下一步 |
| 非 0（由 `SystemExit(<消息>)` 触发） | 本次执行被拒绝或失败 | 读标准错误的最后一行消息，按消息去查章节 |

跨模块统一：`validate_registry`、`verify_release_contract`、`proper_names` 这三个"只输出结论"的模块也遵守 0 / 非 0，脚本里可以直接 `if ! python3 -m pipeline.validate_registry; then exit 1; fi`。

```bash
# 1 在 shell 脚本里做硬门禁
python3 -m pipeline.validate_registry || { echo "registry 校验失败，中止"; exit 1; }

# 2 在 Makefile 里串联（伪代码）
# publish: validate build export test pack verify

# 3 在 CI 里显式列出（参考 .github/workflows/ci.yml 的步骤顺序）
python3 -m pytest --cov=pipeline --cov-fail-under=45
python3 -m pipeline.validate_registry

# 4 pytest 的额外退出码：2 被中断、5 没收集到用例（配置错时常见）
python3 -m pytest -q; echo "pytest exit=$?"
```

# 8 编码与 locale

## 8.1 三条必须显式设定

```bash
# 1 locale（无桌面环境常缺）
export LANG=C.UTF-8 LC_ALL=C.UTF-8

# 2 Python 的 UTF-8 模式（防 open() 默认编码漂移）
export PYTHONUTF8=1

# 3 禁止隐式换行转换（写 TSV 时尤其重要）
#    用 Python 侧 newline="" 打开，本仓的原子写已处理；外部脚本要注意
```

| 变量 | 作用 | 不设的后果 |
|---|---|---|
| `LANG` / `LC_ALL` | 决定文本工具（`sort`、`grep`）的字符类 | 中文排序与字符类判断异常 |
| `PYTHONUTF8` | 让 `open()` 默认 UTF-8 | 某些容器 locale 下默认 Latin-1，读中文文件直接乱 |
| `PYTHONIOENCODING` | 标准输出编码 | 日志里中文变 `\ufffd` |

## 8.2 三类坏字节与处置差异

`pipeline.common` 对语料与清单的处理**故意不同**（源码：`pipeline/common.py:200-231`、`239-246`）：

| 读取对象 | 行为 | 理由 |
|---|---|---|
| 外部语料（Markdown） | 严格 UTF-8 失败后回退为 `errors="replace"`，并输出告警（含替换条数） | 外部语料质量不可控，宁可带 U+FFFD 继续跑，也要给出可定位的告警 |
| 人工清单（`allowlist`/`denylist` 等） | 严格 UTF-8，失败即 `SystemExit` | 清单是自己写的，容错等于把错误写进词表 |

```bash
# 1 找语料里的 U+FFFD（替换符）
git grep -n $'\ufffd' -- '*.md' | head -20

# 2 找清单里的非 UTF-8
for f in terms/allowlist_zh.txt terms/denylist.txt terms/synonyms.tsv; do
  iconv -f UTF-8 -t UTF-8 "$f" >/dev/null 2>&1 || echo "非UTF-8: $f"; done

# 3 找 CRLF（CRLF 会让 alias 列带上 \r，匹配不上）
git grep -lI $'\r' -- 'terms/*' | head
```

判据：`U+FFFD` 出现在**产物**里说明上游已坏，必须回原始来源重抄；出现在**语料**里只需记录并排除该文件。

# 9 无头最小验收集

| # | 命令 | 通过长什么样 | 失败去哪查 |
|---|---|---|---|
| 1 | `python3 -m pipeline.validate_registry` | `registry OK: 3075 concepts, 10251 aliases, 3202 evidence rows, 6150 definitions` | 手册第 7 章 |
| 2 | `python3 -m pytest -q` | 全点、退出码 0（基线 211 passed） | 手册第 12 章 |
| 3 | `python3 -m pipeline.build_terms` | 退出码 0；`total = zh + en` | 手册第 8 章 |
| 4 | `python3 -m pipeline.verify_release_contract --root <目录>` | 退出码 0，无缺文件/哈希不符 | 手册第 11 章 |
| 5 | `sha256sum -c <包>.sha256` | `OK` | 手册第 11 章 |
| 6 | `python3 scripts/check_proper_names_ledger.py` | 退出码 0 | 手册第 8.3 节 |
| 7 | `python3 scripts/registry_row_audit.py --audit --expect-clean` | 退出码 0（形状干净） | 手册第 13 章 |

```bash
# 一条命令跑完前四项（无头环境最小门禁）
python3 -m pipeline.validate_registry && python3 -m pytest -q && \
python3 -m pipeline.build_terms && \
python3 -m pipeline.verify_release_contract --root dist/stage/v2026.11.08
```

注意第 4 项的隐藏判据：契约校验还会检查词表内**是否有重复条目**（源码：`pipeline/verify_release_contract.py:103`，报 `duplicate term`）。重复词条在无头环境里很难靠人眼看出来，所以这一项必须跑。

# 10 故障速查（无头环境特有）

| # | 症状 | 根因 | 取证 | 处置 |
|---|---|---|---|---|
| 1 | `soffice` 退出码 0 但没产出 PDF | 输出目录不存在 | `ls <outdir>` | 先 `mkdir -p` |
| 2 | `soffice` 报 dconf/read-only | `$HOME/.cache` 不可写 | 看 stderr | `-env:UserInstallation=file:///tmp/lo-prof` |
| 3 | PDF 中文方块 | 缺 CJK 字体 | `fc-list :lang=zh` | 装字体或挂载字体目录 |
| 4 | 语料读取出现大量 U+FFFD | 语料非 UTF-8 | 告警行的 `path=` 与 `replacements=` | 转码后重跑；或排除该文件 |
| 5 | 清单读取直接 `SystemExit` | 清单非 UTF-8（严格模式） | 报错里的文件路径 | `iconv` 转码 |
| 6 | `rime_import_safe --import` 直接报 `refusing to import` | 没有备份路径 | 看 `--backup-path` | 补备份路径或改 `--dry-run` |
| 7 | 导入报 DBus 失败 | 无桌面会话 | `echo $DBUS_SESSION_BUS_ADDRESS` | 不导入 |
| 8 | `generate_dict_yaml` 报脚本不存在 | `[rime] import_script` 指向缺失文件 | `ls ~/.local/bin/rime_import_wordlist.py` | 用 `--rime-script` 指定可用副本 |
| 9 | `release_pack` 报找不到 git | 容器无 git | `which git` | 用 `--commit <SHA>` 显式给出 |
| 10 | `pytest` 退出码 5 | 没收集到用例（路径或配置错） | `python3 -m pytest --collect-only -q | tail -3` | 修 `pyproject.toml` 的测试配置 |
| 11 | 定时任务里中文日志乱码 | 未设 `PYTHONIOENCODING` | 看日志字节 | `export PYTHONIOENCODING=utf-8` |
| 12 | 并发跑后产物互相覆盖 | 同一 `artifacts/` 目录多进程写 | 比对时间戳与计数 | 串行，或 `--out-dir` 分开 |

# 11 安全与权限

| 场景 | 建议 | 理由 |
|---|---|---|
| 只读校验（validate / verify / proper_names） | 用最低权限账号 | 这些操作不该有写盘能力 |
| 构建（build / export） | 只给 `artifacts/` 写权限 | 产物目录之外无写需求 |
| 打包（release_pack） | 需要 `dist/` 写权限与读 git | 会写暂存目录与 tar.gz |
| 导入（rime_import_safe --import） | 只允许本机用户本人执行 | 写的是用户词库，出了事只能本人回滚 |
| 以 root 跑构建 | 不要 | 产物属主变成 root，后续普通用户无法覆盖，且备份目录里会混入 root 拥有的文件 |

```bash
# 1 检查产物属主（发现 root 拥有就该修）
ls -l artifacts | head

# 2 统一 umask，避免产物权限漂移
umask 022

# 3 只读演练：把 terms/ 目录设成只读后跑校验，确认不需要写权限
python3 -m pipeline.validate_registry

# 4 备份目录不要写进仓库（.gitignore 应包含 artifacts/rime_backups/）
git check-ignore -v artifacts/rime_backups 2>/dev/null || echo "未忽略，需补 .gitignore"
```

# 12 附录

## 12.1 最小命令清单（复制即用）

```bash
export LANG=C.UTF-8 LC_ALL=C.UTF-8 PYTHONUTF8=1
python3 -m pipeline.validate_registry
python3 -m pipeline.extract_candidates --source-root /data/pdf2md/out
python3 -m pipeline.review_pack
python3 -m pipeline.build_terms
python3 -m pipeline.export_registry --translation-dict --query-expansions --tag-rules \
  --substitutions --vale-substitute
python3 -m pipeline.generate_dict_yaml
python3 -m pipeline.rime_import_safe --dry-run --output /tmp/import-payload.txt
python3 -m pipeline.release_pack --tag v2026.11.08 --commit "$(git rev-parse HEAD)"
python3 -m pipeline.verify_release_contract --root dist/stage/v2026.11.08
```

## 12.2 环境变量表

| 变量 | 建议值 | 作用 | 必需 |
|---|---|---|---|
| `LANG` / `LC_ALL` | `C.UTF-8` | 文本工具的字符类 | 推荐 |
| `PYTHONUTF8` | `1` | Python 默认 UTF-8 | 推荐 |
| `PYTHONIOENCODING` | `utf-8` | 标准输出编码 | 定时任务里必需 |
| `MPLCONFIGDIR` | `/tmp/mplconfig` | 绘图缓存（本册图表生成用） | 仅在生成图表时 |
| `DBUS_SESSION_BUS_ADDRESS` | 有桌面会话时由系统提供 | fcitx 通信 | 仅导入时 |

## 12.3 只读自检片段

```bash
# 1 结构自检（不写任何文件）
python3 - <<'PY'
import subprocess
checks = [
    ("registry", ["python3", "-m", "pipeline.validate_registry"]),
    ("tests", ["python3", "-m", "pytest", "-q"]),
]
for name, cmd in checks:
    r = subprocess.run(cmd, capture_output=True, text=True)
    print(f"{name}: exit={r.returncode} {'OK' if r.returncode == 0 else 'FAIL'}")
    if r.returncode:
        print(r.stderr[-300:])
PY

# 2 环境自检（确认无头条件）
python3 - <<'PY'
import os, shutil
print("LANG", os.environ.get("LANG"))
print("PYTHONUTF8", os.environ.get("PYTHONUTF8"))
print("DBUS", os.environ.get("DBUS_SESSION_BUS_ADDRESS") or "(无，说明当前不适合导入)")
for b in ("pandoc", "soffice", "pdfinfo", "git"):
    print(b, shutil.which(b) or "缺失")
PY
```

## 12.4 总结：本册边界与后续补齐

覆盖：无桌面环境下的全链路做法、Rime 环节的无头替代、offline 安装、自动化集成、编码处置、最小验收集、权限。

未核实项：各模块的精确耗时（缺实测语料量）；`extract_candidates` 是否间接依赖 `tomli` 之外的包（未逐模块核验）；外部导入脚本 `rime_import_wordlist.py` 的版本差异（不在本仓控制范围内）。遇到这三项请自行实测后再当结论使用。

后续补齐的三件事：① 在真实容器镜像里跑一遍第 9 节的七项验收，把每一步的实际退出码记下来，替换本册里"通过长什么样"的推断；② 给 `extract_candidates` 做一次带语料量的耗时实测（文件数、总字数、耗时三项齐了才算数）；③ 把外部导入脚本 `rime_import_wordlist.py` 的参数面固化成本仓的一份契约文档，避免 `--no-restart-fcitx` 这类透传参数将来无人负责。三件事都不在本次范围内，写在这里是为了让下一次有起点。
