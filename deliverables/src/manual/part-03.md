# 第 3 章 快速上手：15 分钟跑通

## 3.1 前置条件与时间预算

三条前置条件：仓库已检出、`python3` 版本不低于 3.11、当前目录是仓库根。第三条不是建议而是硬要求：默认 `--config` 是相对路径 `config.toml`，离开仓库根就找不到配置文件，工具会退回到内置默认值，行为随之改变。

无网络环境也能完成本章全部动作，只是第 4、5 两条 `pip install` 需要提前准备好 wheel 或本地镜像源。真正必需的只有 Python 标准库与仓库自身的代码，`tomli` 在 3.11 及以上根本不会被导入。

15 分钟按六段分配，每段都有可检查的判断标准。判断标准不通过就停下排错，不要继续往下走，否则后面每一步的产物都建立在前一步的错误状态上。

表 3-1 15 分钟上手的六段动作与判断标准
| 分钟 | 动作 | 判断标准 |
|---|---|---|
| 0–2 | 确认解释器版本、确认在仓库根 | `python3 --version` 输出 ≥3.11 |
| 2–5 | 建虚拟环境并装依赖 | `pip install -r requirements.txt` 成功 |
| 5–8 | 校验注册表、跑测试 | `registry OK ...`、`211 passed` |
| 8–12 | 构建词表并看统计 | `artifacts/domain_terms.txt` 更新 |
| 12–14 | 看产物清单与构建统计 | counts 与词表行数一致 |
| 14–15 | 读三个常见易错点，逐条自测 | 三条都能对上你的环境 |

## 3.2 安装

依赖只有一项（`tomli`），所以安装几乎不会失败。失败通常出在虚拟环境的解释器版本上。

装虚拟环境的理由不是洁癖，而是隔离解释器版本。`pipeline` 在导入处写了两条分支：能 `import tomllib` 就用标准库，否则回退到 `tomli`。如果机器的 `python3` 是 3.9 或 3.10，回退路径才被真正走到。这类「在别人机器上能跑、在这台上报错」的差异，用 `.venv` 可以立刻排除掉。装完不必删，后续每次进入仓库先 `source .venv/bin/activate` 即可。

```bash
# 1 版本门
python3 --version

# 2 建虚拟环境
python3 -m venv .venv

# 3 激活（bash/zsh）
source .venv/bin/activate

# 4 装运行依赖
pip install -r requirements.txt

# 5 装开发依赖（要用 pytest 才需要）
pip install -r requirements-dev.txt

# 6 确认解释器指向虚拟环境
which python3
```

第 4 条在虚拟环境里做的事只是装 `tomli` 与它的依赖。Python 3.11 及以上自带 `tomllib`，`pipeline` 会在导入失败时才回退到 `tomli`。第 5 条是跑测试必需，但如果只想构建词表，可以跳过。

一条环境提醒：如果后续要自己把手册渲染成 Word，请用系统解释器 `/usr/bin/python3`，而不是仓库的 `.venv`。本机系统解释器装了 `python-docx` 1.2.0，仓库 `.venv` 里没有这个包（2026-11-18 实测）。这不是 `pipeline` 的依赖，不影响本章任何一步。

## 3.3 四步验证：校验、测试、构建、看产物

`pipeline` 的错误分级很清楚：校验失败给行号并退出非零，测试失败给用例名，构建失败通常给「哪个词违规」或「哪个文件不是 UTF-8」。按这个顺序排错最省时间。

四步为什么是这个顺序，而不是先构建再看结果。校验器只读四张表，代价最小。测试覆盖的是代码路径，与你的数据无关。构建把两者合起来用，一旦失败，前面两步的结果能立刻区分「数据坏了」还是「代码坏了」。跳过校验直接构建，最坏情况是拿一份引用断链的注册表导出了一份看起来很正常的词表。

每一步的失败含义都不同，值得记住。校验失败一定是数据问题，错误信息带文件名与行号。测试失败一定是代码或环境问题，与你改没改 `terms/` 无关。构建失败分两类，词表含空白字符属于输入问题，`failed to read UTF-8 wordlist` 属于编码问题。导出失败最常见的原因是 `--terms-dir` 指错了目录。

```bash
# 7 注册表发布前检查（只读）
python3 -m pipeline.validate_registry

# 8 指定清单目录再校验
python3 -m pipeline.validate_registry --terms-dir terms

# 9 测试基线
python3 -m pytest -q

# 10 构建词表（会写 artifacts/domain_terms.txt）  （会写文件）
python3 -m pipeline.build_terms

# 11 带别名构建  （会写文件）
python3 -m pipeline.build_terms --keep-aliases --output domain_terms_with_aliases.txt

# 12 指定输出目录与统计路径  （会写文件）
python3 -m pipeline.build_terms --out-dir artifacts --stats-json artifacts/domain_terms_build_stats.json

# 13 忽略专名清单（仅用于对比实验，正常构建不要用）  （会写文件）
python3 -m pipeline.build_terms --no-exclude-file

# 14 看词表行数与统计
wc -l artifacts/domain_terms.txt
python3 -c "import json;print(json.load(open('artifacts/domain_terms_build_stats.json'))['counts'])"
```

第 7 条的预期输出是 `registry OK: 3075 concepts, 10251 aliases, 3202 evidence rows, 6150 definitions`（2026-11-18 实测）。第 9 条的预期是 `211 passed`。第 10、11、12、13 条会改写 `artifacts/`，本手册未在本次环境执行，标注为示例。

第 14 条是构建后的核对。现有 `artifacts/domain_terms_build_stats.json` 记录的 counts 为：total 6530、zh 3904、en 2626、added 156、removed 1、synonyms_mapped 5、proper_name_excluded 3。这组数字与 `wc -l artifacts/domain_terms.txt` 的 6530 一致，说明词表一行一词、无空行。重跑构建时 counts 应与词表行数同变。不同变，说明有词条被去重或含空白字符被拒绝。

`added` 与 `removed` 是相对上一份统计的差集，不是绝对值。构建统计没有「上一份」概念时，这两个字段只反映本次运行自身的归一结果，所以不要把 `added 156` 读成「词表只加了 156 个词」。

词表行数与 counts 应当逐项对齐，理由是词表一行一词、不含表头、不含注释。若两者不等，按三个方向查：词条里含空白字符（构建会拒绝，通常直接报错而非静默）、多条 aliases 归一成同一个首选（`synonyms_mapped` 会大于 0）、专名清单剔除（`proper_name_excluded` 会大于 0）。三个数字在任何一次构建后都能在统计 JSON 里看到，不需要额外脚本。

## 3.4 产物在哪里

产物全部在 `[artifacts] out_dir` 下，默认 `artifacts/`。表 3-2 只列本章会碰到的文件，完整清单见附录 A。

`artifacts/README.md` 是这些产物的消费方说明，随产物一起发布。它写的是「给谁用、怎么用」，与本章的「谁生成、何时变」互补。两处冲突时以本手册为准，因为手册对着当前版本的源码与帮助档案校对过。

表 3-2 常用产物的生成者与消费者
| 产物 | 由谁生成 | 给谁用 | 是否随构建变化 |
|---|---|---|---|
| `domain_terms.txt` | `build_terms` | 输入法、检查包 | 是 |
| `domain_terms_build_stats.json` | `build_terms` | 对账、发布 manifest | 是 |
| `candidates_zh.tsv`、`candidates_zh.filtered.tsv` | `extract_candidates` | 人工审阅 | 是（语料变才变） |
| `candidates_en.tsv`、`candidates_en.filtered.tsv` | `extract_candidates` | 人工审阅 | 是 |
| `extract_stats.json`、`extract_delta.json` | `extract_candidates` | 增量排查 | 是 |
| `review_pack/`、`review_baselines/` | `review_pack` | 审阅流程 | 是 |
| `translation_dict.json` | `export_registry --translation-dict` | 翻译 | 注册表变才变 |
| `query_expansions.json` | `export_registry --query-expansions` | 检索 | 注册表变才变 |
| `tag_rules.jsonl` | `export_registry --tag-rules` | 打标/图谱 | 注册表变才变 |
| `terminology_substitutions.tsv` | `export_registry --substitutions` | 写作检查 | 注册表变才变 |
| `vale/accept.txt`、`vale/reject.txt`、`vale/terminology_substitute.yml` | `export_registry` | Vale 发布前检查 | 注册表变才变 |
| `registry_exports.json` | `export_registry` | 下游一站式读取 | 注册表变才变 |

判断某文件该不该进版本库，用同一把尺子：能按命令重建的（候选、导出）不必提交。承担对账职责的（发布包、带日期的快照）必须保留。`artifacts/` 下同时存在这两类，所以「artifacts 要不要提交」这个问题没有统一答案，逐文件判断。

重建的代价差别很大，这决定了删除策略。`domain_terms.txt` 与统计文件几秒内可重建（构建只读本地清单，本机实测在数秒量级，未计时）。导出产物依赖注册表，重建同样很快。所以清盘时先删「快重建」的，最后才考虑候选层。

产物目录里还有一类容易被忽略的东西：历史运行目录（如 `run-2026-02-05`）与备份目录（如 `rime_backups`）。前者是对账用的快照，后者是导入输入法之前的安全网。两者都不该被自动清理，删除前先确认它们对应的发布版本是否还有人引用。

## 3.5 五条速查

表 3-3 五条速查
| 我想做的事 | 命令 | 产物 |
|---|---|---|
| 确认数据没坏 | `python3 -m pipeline.validate_registry` | 退出码 + 一行统计 |
| 重建输入法词表 | `python3 -m pipeline.build_terms` | `artifacts/domain_terms.txt` |
| 从语料找新候选 | `python3 -m pipeline.extract_candidates --min-count-zh 3` | `candidates_zh.filtered.tsv` |
| 导出翻译/检索/写作检查产物 | `python3 -m pipeline.export_registry --translation-dict --query-expansions --vale-substitute` | 对应 JSON／TSV／YAML |
| 本地验一遍发布包 | `python3 -m pipeline.verify_release_contract --root dist/stage/v2026.11.08` | 契约校验结果 |

速查表只覆盖「一条命令出结果」的路径。需要备份、回滚或改输入法状态的操作不在此表，见第 10 章。需要先在候选里取舍的操作见第 6 章。

表里的命令都带默认参数，因此在仓库根执行才有意义。想在别的目录跑，要么显式给 `--config /path/to/config.toml`，要么给足 `--source-root`、`--out-dir`、`--terms-dir` 三个路径参数。只给其中一个通常会得到「一半产物在新目录、一半还在仓库里」的混合结果。

## 3.6 三个常见易错点

第一个易错点是工作目录。`--config` 默认值是字符串 `config.toml`，按当前目录解析。配置不存在时 `load_config` 返回空字典，于是 `[sources] root` 退回代码内默认 `.`、`[artifacts] out_dir` 退回 `artifacts`。表现是：校验照样通过（`validate_registry` 的 `--terms-dir` 默认值锚在仓库根，不受工作目录影响），但构建的输入语料变成了当前目录的 Markdown，产物也落在当前目录。判断标准：`python3 -m pipeline.build_terms` 打印的输入路径不是仓库内的 `tests/fixtures/corpus`。处置是回到仓库根重跑，或把 `--config` 写成绝对路径。

第二个易错点是「以为在写、没写」。`apply_decisions` 不加 `--apply` 只做演练。`rime_import_safe` 不加 `--import` 只生成导入文件，而 `--dry-run` 会覆盖 `--import`，两者同时给等于明确不导入。判断标准：命令回显里出现 `dry-run` 字样，或目标文件 mtime 未变。处置是先看回显再决定是否补开关，不要凭「命令没报错」推断写入成功。

第三个易错点是编码。`validate_registry` 读到非 UTF-8 的 TSV 会直接失败，提示 `re-save this TSV as UTF-8 without BOM`。`build_terms` 读到非 UTF-8 词表会退出并提示重生成。Excel 另存、Windows 记事本保存、从网页复制粘贴都可能引入 BOM 或 GBK 编码。判断标准：`file -i terms/registry/concepts.tsv` 应显示 UTF-8，且行首不应出现不可见字符。处置是用编辑器另存为无 BOM UTF-8，不要用脚本自动「修」编码，转换过程里出现的 U+FFFD 替换字符会被下游当成术语内容，见第 5 章。

还有一个容易被误判为「词丢了」的现象：专名清单。`EXCLUDE_FROM_IME` 段的字符串被构建剔除，现有统计里 `proper_name_excluded` 为 3（`ENN`、`EUROfusion`、`ICRP`）。这些串在注册表里存在、在词表里没有，是设计意图而不是缺陷。要它们进词表，改清单而不是改构建参数。

三个易错点的共同点是「工具没报错、结果不是你要的」。排错时优先取证而不是改参数：先看回显里的路径，再看文件 mtime，最后才看内容。改参数属于第三步，前两步能解决大部分常见易错点。

下一章把 `config.toml` 的每一段、每一个键讲清楚，包括哪些键能被命令行覆盖、哪些键只影响某个模块。
