# 第 4 章 配置参考：config.toml

## 4.1 配置文件的加载方式

`config.toml` 在仓库根，共 44 行、5 段、12 个键。它是 TOML，用标准库 `tomllib`（Python 3.11+）解析，低版本回退到 `tomli`。五个段分别是 `[sources]`、`[extract]`、`[artifacts]`、`[export]`、`[rime]`，没有 `[global]`、`[logging]` 之类未实现的段。

加载规则有三条，都会直接影响行为。第一，路径按当前工作目录解析，默认值就是字符串 `config.toml`。因此不在仓库根执行时，工具会认为配置不存在。第二，配置不存在时不报错，`load_config` 返回空字典，所有键退回代码内默认值，这意味着「配置文件丢了」和「配置文件写错了一个键」表现完全不同，前者静默降级，后者同样静默，因为未知键被忽略。第三，路径类的值会做 `~` 展开，写 `~/somewhere` 与写 `/home/<user>/somewhere` 等价。

表 4-1 配置加载规则与优先级
| 概念 | 默认 | 覆盖方式 | 依据 |
|---|---|---|---|
| 配置文件路径 | `config.toml`（相对 cwd） | `--config PATH` | 各模块 argparse 默认值 |
| 配置缺失时 | 视为空配置 | 无 | `load_config` 返回 `{}` |
| 键的优先级 | 代码默认 < `config.toml` < 命令行 | `--flag VALUE` | `args.x or cfg.get(...)` 取值形式 |
| 路径中的 `~` | 展开为用户主目录 | 无（总是展开） | `Path(...).expanduser()` |

优先级实现用的是「命令行取到值才用，否则读配置，再否则用代码默认」。这条实现带来一个副作用：`0` 是假值，写 `--min-zh-len 0` 不会生效，会继续读配置里的 2。凡是想用 0 的地方，改配置文件而不是改命令行。

## 4.2 [sources]：语料位置与排除规则

`root` 是一条目录路径，指向 Markdown 语料的根。默认值是 `tests/fixtures/corpus`，即仓库自带的极小语料，目的是让第一次运行就有输出。真实使用时应改成 pdf2md 的输出目录。该键只被 `extract_candidates` 读取，可被 `--source-root` 覆盖。

`exclude_globs` 是 glob 模式列表，用于排除 pdf2md 派生文件。默认四条：`*.qa_report.md`、`*.actionable_report.md`、`*.autofix.md`、`*_debug.md`。匹配同时作用于文件名与相对 `root` 的路径，所以写 `*/qa/*` 与写 `*.qa_report.md` 是两种粒度，前者按目录、后者按后缀。该键只被 `extract_candidates` 读取，命令行侧对应可重复的 `--exclude-glob`，两者是追加关系而不是替换关系：命令行不会清空配置里的四条。

排除列表的作用不只是「少读几个文件」。派生文件常带重复正文与 LaTeX 残留，留在语料里会把频次虚高、把 `\u` 转义序列带进候选词，属于污染源而不是噪声源。

## 4.3 [extract]：候选提取的四个参数

这一段只服务 `extract_candidates`，四个键分别控制中文候选的长度与上下文数量。

`min_zh_len` 默认 2、`max_zh_len` 默认 8，是中文候选串的长度上下界（按字符数）。下界 2 排掉单字，上界 8 防止把整句当成术语。两个值都影响正则构造，改了就会改变候选集合，所以不要为了「多抓点词」把上界拉大。上界越大，噪声比例上升得比召回快。

`max_examples` 默认 3，是每个候选保留的上下文条数。它决定 TSV 的体量与人工审阅的可读性。调大适合排查，调小适合分发。

`max_files_per_term` 默认 20，是每个候选保留的文件列表上限。作用是避免高频词把文件清单撑爆。超过上限后只保留前若干条，因此它影响的是「证据覆盖面」，不影响频次统计。

四个键都可被同名命令行参数覆盖，参数名与键名一一对应，只是连字符与下划线不同（`--min-zh-len` 对应 `min_zh_len`）。

## 4.4 [artifacts] 与 [export]

`[artifacts] out_dir` 默认 `artifacts`，是所有产物的落点。读取它的模块有五个：`extract_candidates`、`build_terms`、`review_pack`、`export_registry`、`generate_dict_yaml`。`validate_registry` 不读它（只读清单），`release_pack` 也不读它（产物路径由 `--stage-dir`、`--out` 决定）。覆盖方式统一是 `--out-dir`。

`[export] min_en_key_len` 默认 3，只被 `export_registry` 读取。它决定 `translation_dict.json` 里英文键进 `en2zh` 还是进 `en2zh_short`：长度小于该值的 ASCII 键被判为歧义风险高，单独归入短键表，由下游按上下文处理。改成 1 会把 `W`、`Be` 这类元素符号放进主表，检索时容易误命中。改成 5 会把大量三字母缩写推到短键表。

`export_registry` 没有对应的命令行开关来覆盖这个键，只能改配置文件。这一点与第 9 章的导出开关不同：`--translation-dict` 控制「导不导」，`min_en_key_len` 控制「怎么导」。

## 4.5 [rime]：输入法侧的四个键

这一段只被输入法相关模块读取，且都是「给 argparse 提供默认值」的用法：先把配置读出来，再把值塞进参数的 default，所以命令行仍然优先。

`dict_name` 默认 `rime_ice`，是导入目标词典名，被 `generate_dict_yaml`、`rime_export`、`rime_import_safe` 读取，对应命令行 `--dict-name`。用雾凇拼音的用户保持默认。换成自建词典时改这里，或每次给 `--dict-name`。

`backup_paths` 默认两项：`~/.local/share/fcitx5/rime` 与 `~/.config/fcitx5/rime`，只被 `rime_import_safe` 读取。它是导入前的备份源，两个路径对应不同安装方式（发行版包与手动安装）。命令行对应 `--backup-path`，可重复，但语义是「覆盖」而不是追加：一旦给了命令行值，配置里的两项都不再使用。写 `~` 会被展开。

`sync_dest` 默认 `~/.config/fcitx/rime/wordlists/domain_terms.txt`，只被 `sync_to_fcitx` 读取，对应 `--dest`。注意它指向 fcitx（不是 fcitx5）的目录，这是历史默认值，用 fcitx5 的环境应显式改成 `~/.local/share/fcitx5/rime/...`。`sync_to_fcitx` 写目标文件时用临时文件加 `os.replace`，因此不会出现写一半的残缺词表。

`import_script` 默认 `~/.local/bin/rime_import_wordlist.py`，是被调用的外部导入脚本路径，被 `generate_dict_yaml`、`rime_export`、`rime_import_safe` 读取，对应 `--rime-script`。该脚本不在本仓库内，缺失时这三个模块会报「找不到脚本」，而不会退化成内置实现。

## 4.6 逐字段总表

本章的核心参考是表 4-2。五列分别给出「谁读它」「能不能用命令行覆盖」「默认值」，查表时从左列找到你正在用的模块，再看对应键。

表 4-2 config.toml 逐字段参考
| 段.键 | 类型 | 默认 | 读取模块 | 命令行覆盖 |
|---|---|---|---|---|
| sources.root | 路径 | `tests/fixtures/corpus` | extract_candidates | `--source-root` |
| sources.exclude_globs | 字符串列表 | 4 条 `*.md` 模式 | extract_candidates | `--exclude-glob`（可重复，追加） |
| extract.min_zh_len | 整数 | 2 | extract_candidates | `--min-zh-len` |
| extract.max_zh_len | 整数 | 8 | extract_candidates | `--max-zh-len` |
| extract.max_examples | 整数 | 3 | extract_candidates | `--max-examples` |
| extract.max_files_per_term | 整数 | 20 | extract_candidates | `--max-files-per-term` |
| artifacts.out_dir | 路径 | `artifacts` | extract_candidates、build_terms、review_pack、export_registry、generate_dict_yaml | `--out-dir` |
| export.min_en_key_len | 整数 | 3 | export_registry | 无 |
| rime.dict_name | 字符串 | `rime_ice` | generate_dict_yaml、rime_export、rime_import_safe | `--dict-name` |
| rime.backup_paths | 字符串列表 | 2 条用户目录 | rime_import_safe | `--backup-path`（覆盖） |
| rime.sync_dest | 路径 | `~/.config/fcitx/rime/wordlists/domain_terms.txt` | sync_to_fcitx | `--dest` |
| rime.import_script | 路径 | `~/.local/bin/rime_import_wordlist.py` | generate_dict_yaml、rime_export、rime_import_safe | `--rime-script` |

没有出现在表 4-2 的键一律不起作用：`config.toml` 不认识的键被静默忽略，不报错也不提示。这既是灵活性也是陷阱：拼错一个键名不会有任何反馈，只有当你发现「改了没反应」时才会回头检查拼写。

反过来，代码里有、配置里没有的默认值同样重要。`build_terms` 的 `--output` 默认 `domain_terms.txt`、`generate_dict_yaml` 的 `--name` 默认 `fusion_terms`、`--version` 默认 `0.1`，这些都不在 `config.toml` 里，也就无法通过配置改。要改只能每次给命令行参数。判断一个默认值能不能进配置，看它是否与「这台机器」有关：与运行环境有关的（路径、目录、备份源）才进配置。

## 4.7 严格 UTF-8

工具链对编码的默认姿态是「严格读、显式降级」。四类文件的行为不同，报错信息与处置方式的对应关系见表 4-3。

表 4-3 编码相关的报错与处置
| 对象 | 读不到合法 UTF-8 时 | 报错或提示 | 处置 |
|---|---|---|---|
| `config.toml` | 解析失败，直接异常退出 | TOML 解析错误（含行号） | 另存为 UTF-8，检查是否有 BOM |
| `terms/registry/*.tsv` | 校验失败 | `is not valid UTF-8` + 行号 + `re-save this TSV as UTF-8 without BOM` | 另存为无 BOM UTF-8 |
| `terms/allowlist_*.txt` 等词表 | 构建失败 | `failed to read UTF-8 wordlist` | 重新生成或另存 |
| Markdown 语料 | 替换非法字节并警告 | `UTF-8 decode error ... replacements=N`（RuntimeWarning） | 修源文件；警告本身说明有字节被替换 |

语料侧的降级是有意的：外部语料不该让整条流程停摆，但静默丢字节更危险，所以替换成 U+FFFD 后一定打警告并给出替换计数。这个计数是排查 OCR／PDF 提取质量的入口，U+FFFD 出现在候选词里就说明上游编码坏了，见第 5 章。

UTF-8 之外还有两个隐性要求：TSV 用制表符分隔（不是空格，不是逗号），且字段内不得出现裸制表符。`#` 只在一行开头才被当作注释，行中出现的 `#` 是数据。这两条不满足时校验器不一定报错，但字段会被错位解析，症状是「某个概念的 category 变成了奇怪的值」。

## 4.8 四个配置易错点

第一个易错点是假值零。`--min-zh-len 0` 会被 `or` 短路掉，实际仍用配置里的 2。同理 `--max-examples 0`。要表达「不限制」时，看该参数的语义是否支持空值，不要试图用 0 表达。

第二个易错点是键名拼写。`[extract] min_zh_length` 这类多写几个字母的键会被静默忽略，命令跑完不报错，参数仍是默认值。判断标准是「改了配置，输出没变」。

第三个易错点是备份路径覆盖。`--backup-path` 一旦出现，配置里的两条备份源全部失效。只想多加一个备份源时，不要用命令行，改配置里的列表。

第四个易错点是相对路径。`root`、`out_dir` 都按 cwd 解析，`sync_dest`、`import_script` 是用户目录绝对路径。把 `root` 写成 `../corpus` 这类相对形式，在仓库根能跑、在别处不能跑，排查时先确认 cwd。

## 4.9 改完配置的验证流程

改配置后不要直接构建，按下面顺序验证，每步都有可判定的输出。

```bash
# 1 确认当前 cwd 与配置文件存在
pwd
ls -l config.toml

# 2 语法检查（TOML 解析，只读）
python3 -c "import tomllib;print(list(tomllib.load(open('config.toml','rb'))))"

# 3 看每个段是否齐全
python3 -c "import tomllib;d=tomllib.load(open('config.toml','rb'));print({k:list(v) for k,v in d.items()})"

# 4 确认注册表未受影响（配置不该能改注册表）
python3 -m pipeline.validate_registry

# 5 只跑提取的小样本，确认 root 与排除规则生效  （会写文件）
python3 -m pipeline.extract_candidates --max-files 5 --out-dir /tmp/extract-probe

# 6 确认命令行能覆盖配置
python3 -m pipeline.build_terms --config config.toml --out-dir /tmp/build-probe

# 7 确认 rime 默认值来自配置
python3 -m pipeline.sync_to_fcitx --help

# 8 确认备份路径来源
python3 -m pipeline.rime_import_safe --help

# 9 确认导出键长阈值只来自配置
python3 -m pipeline.export_registry --help

# 10 全量构建并核对统计  （会写文件）
python3 -m pipeline.build_terms

# 11 核对词表行数与统计 counts
wc -l artifacts/domain_terms.txt
python3 -c "import json;print(json.load(open('artifacts/domain_terms_build_stats.json'))['counts'])"

# 12 导出全部消费方产物做一次回归  （会写文件）
python3 -m pipeline.export_registry --translation-dict --query-expansions --tag-rules --substitutions --vale-substitute
```

第 2、3 条是语法与结构检查，比执行一次完整构建快得多。第 5 条把提取限制到 5 个文件并写到 `/tmp`，用于确认 `root` 指对了。探针目录用完即可删。第 7、8、9 条看 `--help` 输出的默认值，能直接确认配置是否被读到。这是最快的取证方式，不需要真的执行。

第 10、12 条会改写 `artifacts/`，本手册未在本次环境执行。改配置前后的产物差异应当只落在预期字段上，例如只改了 `min_en_key_len` 时，变化应只出现在 `translation_dict.json` 的键分布里，其他产物不应变化。其他产物也变了，说明你同时改了别的东西。

配置的作用面到此为止。下一章进入服务最多的模块 `extract_candidates`，讲语料如何变成带证据的候选词。
