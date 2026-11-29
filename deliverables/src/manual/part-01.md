# 第 1 章 引言

## 1.1 这份说明书解决什么问题

fusion-terms 是一个纯命令行工具链：输入是 Markdown 语料和人工维护的清单，输出是输入法词表、术语注册表导出的多消费方产物，以及带 sha256 的发布包。说明书按「先怎么做、再为什么」组织：第 3 章用 15 分钟把流程跑通，第 4 章逐字段讲配置，第 5 至 11 章按任务给参数与产物，第 12 至 15 章处理质量门与失败现场。

读这份文档的前提只有一个：你手上有仓库的一份检出，并且能在仓库根目录执行 `python3`。其余依赖（语料、输入法目录、Vale 配置）都是可选的，缺失时只有对应章节不可用，不影响第 3 章的跑通。

判断这份文档是否对你有用，看三件事：是否要把术语变成输入法词库，是否要用它做翻译、检索或写作检查，是否要往里贡献新术语。三者任一为是，从第 2 章读起。三者皆否时，本说明书并不适用。

## 1.2 软件定位：数据产品加生成工具链

fusion-terms 的价值一半在数据、一半在可复现的生成过程。数据指 `terms/` 下的人工清单与 `terms/registry/` 下的四张 TSV 表。生成过程指 `pipeline/` 下 17 个 Python 文件（15 个带命令行入口，另有 `common.py` 与 `__init__.py`，合计 6880 行）。工具链保证同一份输入在任何机器上产出同一份词表，产物差异可以追到具体一次提交。

这个工具链不做三件事。第一，不抓取语料：Markdown 从 pdf2md 一类的流程来，仓库里只放一份极小的测试语料（`tests/fixtures/corpus`）供开箱即用。第二，不含图形界面：全部能力是模块入口，唯一与「界面」有关的是 Rime 输入法前端与 fcitx5，那属于使用端而不是本仓库。第三，不替代人做判断：候选词怎么取舍、专名要不要进词表，最终由维护者写进清单，机器只负责校验和放大。

![图 1-1 fusion-terms 总体架构：语料、候选、人工审阅、产物四层，以及注册表到多消费方产物的导出路径](../../figures/fig01-architecture.png)

图 1-1 把一次完整流程的四个落点画在了一起。左边是仓库之外的可读文本，中间两层是本仓库真正维护的东西（候选 TSV 与 `terms/` 清单），右边是下游可直接使用的产物。读这张图只要抓住一条：箭头只会从左往右，任何一层的产物都不能反过来改写上游真相。改真相必须改 `terms/`，再重跑构建。

四层之间靠文件名而不是靠隐式状态衔接，所以每一步都可以单独重跑。候选层的 `candidates_zh.filtered.tsv`、审阅层的 `review_pack/`、产物层的 `domain_terms.txt`，都能在磁盘上看到，也都能删掉重生成。删掉不会丢信息，因为真正的信息在 `terms/`。

把四层拆开的直接收益是可审计。一次词表变动能追到三处：哪份语料贡献了频次（候选 TSV 的 files 列）、哪次审阅把它收进清单（决策 TSV 与提交记录）、哪次构建改变了最终形态（`domain_terms_build_stats.json` 的 counts 与 added 列表）。这三处都以文本形式落盘，用 diff 就能看，不需要额外的数据库。

代价是中间产物会占磁盘。候选 TSV 随语料线性增长，`artifacts/` 里出现历史快照时尤其明显。清理由人决定，工具不自动删，这一点与「可复现」是同一个取舍：能重生成的东西不该被自动回收，否则下次对账时找不到现场。

## 1.3 六个使用场景

六个场景共用同一份注册表，区别只在导出哪一个消费方产物。表 1-1 给出每个场景的入口与关键约束，参数细节分散在第 5、6、9、10 章。

表 1-1 六个使用场景的准备、入口与约束
| 场景 | 你要准备什么 | 主要入口与产物 | 关键约束 |
|---|---|---|---|
| 聚变领域自动翻译 | 注册表中的中英对照与首选词 | `pipeline.export_registry --translation-dict` → `artifacts/translation_dict.json` | `[export] min_en_key_len` 默认 3，短键进 `en2zh_short` |
| 双语术语检索 | 别名与查询扩展规则 | `pipeline.export_registry --query-expansions` → `artifacts/query_expansions.json` | 依赖 aliases 表的 lang/kind 标注 |
| Rime／雾凇输入法词库 | 构建好的 `domain_terms.txt` | `pipeline.generate_dict_yaml`、`pipeline.rime_import_safe` | 词表禁空白字符；专名清单先剔除 |
| 报告术语检查与替换 | Vale 可用环境 | `pipeline.export_registry --vale-substitute`、`--substitutions` | accept/reject 两套列表口径一致 |
| 术语知识图谱 | 概念、别名、定义、证据四表 | `--tag-rules` 导出 + 直接读 TSV | concept_id 稳定且不复用 |
| OCR／PDF 提取质量检查 | Markdown 语料 | `pipeline.extract_candidates` → 候选 TSV | 频次与上下文决定可信度，见第 5 章 |

场景之间不是互斥的。同一次 `export_registry` 可以用多个开关一次导出多份产物，这也是推荐做法：一次导出、一份时间戳、便于对账。

六个场景里只有输入法词库需要「装」到别人的软件里，其余五个都是把文件交给下游程序。这个差别决定了风险：词库导入会改动 `userdb`（有状态、要备份、可回滚），而导出产物只是文件，重跑覆盖即可。

场景的成熟度也不一样。双语检索与知识图谱依赖四张表齐全（概念、别名、证据、定义），缺证据行时导出照样成功但溯源断链。自动翻译与写作检查依赖首选词与禁用词的口径一致，口径不一致时产物会互相矛盾却仍然通过校验。这类「校验通过但语义错」的问题不会由工具报错，只能靠第 6 章的审阅规则发现。

## 1.4 三类读者与阅读路径

说明书假设三类读者，各自的路径不同。按你的角色选一条，不要通读。

表 1-2 三类读者的阅读路径
| 读者 | 先读 | 之后 | 你最终要产出的东西 |
|---|---|---|---|
| 术语维护者（决定收哪些词） | 第 2 章、第 3 章 | 第 5、6、7 章 | 审阅后的 `terms/` 改动与通过的校验 |
| 输入法使用者（只想打字有词） | 第 3 章 | 第 10、11 章 | 一份装进 Rime 的词库与检查记录 |
| 下游集成者（翻译/检索/写作门） | 第 2 章、第 9 章 | 第 11、14 章 | 稳定的产物文件与版本号 |

上游集成者常问的一个问题是「产物会不会变」。会变，但只在两种情况：`terms/` 改了，或导出参数改了。版本号（CalVer）和 manifest 里的 sha256 就是用来把这两种变化区分开的，见第 11 章。

## 1.5 版本、许可与运行环境

版本号是日历版本 `vYYYY.MM.DD`，当前发布标签是 `v2026.11.08`。仓库在 2026-11-18 的 HEAD 为 `0195e19`。日期版本的好处是能直接和目标语料的时间对齐，代价是没有语义化版本的「破坏性变更」信号。升级前请读 `CHANGELOG.md` 与第 16 章的变更摘要。

许可为 MIT，见仓库根 `LICENSE`（Copyright (c) 2026）。这意味着你可以把词表与导出产物并入商业产品，保留版权声明即可。但数据本身的出处（`evidence.tsv` 里的 source 列）仍需按各来源的条款单独处理，第 2 章会讲这一列怎么用。

运行环境是 Python 3.11 及以上。`requirements.txt` 只有 `tomli` 一项，用于 3.11 以下回退到 TOML 解析器。开发依赖在 `requirements-dev.txt`，测试基线为 211 passed（2026-11-18 复跑，`python3 -m pytest -q`）。

版本升级的最小检查清单有三步：跑一次 `validate_registry` 确认四表自洽，跑一次 `pytest -q` 确认行为未退化，用 `release_pack` 生成一份新包并跑 `verify_release_contract` 做离线校验。三步都不通过时不要动输入法侧，因为词库一旦导入就落进了 `userdb`，回滚要走第 10 章的备份清单。

跨机器复现依赖两件事：语料不要放在仓库里（体积大且带版权问题），产物要能按参数重建。仓库因此只提交 `terms/` 与小体量 `artifacts/`，大语料留在各自主机。这条约定也解释了为什么默认 `[sources] root` 指向 `tests/fixtures/corpus`：让新用户第一次就能跑通，而不是先去找语料。

注册表当前规模以校验器输出为准：3075 concepts、10251 aliases、3202 evidence 行、6150 条 definitions（2026-11-18 实测，`python3 -m pipeline.validate_registry`）。这组数字与 TSV 的 `wc -l` 不一致，因为文件头部含 `#` 注释块、aliases 另有重复别名不计入。对外报数一律用校验器口径，第 7 章解释差额来源。

## 1.6 文档约定

手册中的写法统一，以下五条约定可减少误读。

表 1-3 文档写法约定
| 约定 | 含义 | 例 |
|---|---|---|
| 命令在仓库根执行 | 所有相对路径（含默认 `config.toml`）以仓库根为基准 | `python3 -m pipeline.build_terms` |
| 产物路径相对仓库根 | 文档不写绝对路径，除非是用户主目录下的输入法目录 | `artifacts/domain_terms.txt` |
| 退出码即判断标准 | 0 视为通过；非 0 表示校验失败或参数错误 | 见各章「失败含义」 |
| 命令示例与当前版本一致 | 示例中的路径、参数与仓库当前状态相符 | 见各章命令块 |

`（会写文件）` 不是免责声明，而是提示：这条命令会改写文件或改动输入法状态，执行前请先读该章的回滚段落。

参数写法全册统一为长选项、双连字符、值与选项之间留空格（`--out-dir artifacts`）。可重复选项在帮助文本里标 `(repeatable)`，例如 `--exclude-glob`、`--backup-path`、`--must-have`。重复时按出现顺序追加，不覆盖。`--` 之后的写法在本工具链里一律没有实现，不要凭习惯使用。

布尔开关只表达「开」，没有 `--no-<flag>` 形式的取反（`--incremental`、`--apply`、`--import`、`--keep-aliases` 均如此），例外是少数几个名字自带 `no-` 的覆盖开关，如 `--no-vale`、`--no-exclude-file`、`--no-restart-fcitx`、`--no-update-baseline`。这三类开关的默认值都不写进 `config.toml`，因此配置文件无法替你把它们打开。

## 1.7 装好之后的第一组命令

以下 15 条命令全部只读，可以立刻执行，用来确认你的环境与文档口径一致。预期输出按 2026-11-18 的本机实测给出。

```bash
# 1 确认解释器版本不低于 3.11
python3 --version

# 2 确认仓库版本与提交
git rev-parse --short HEAD
git describe --tags --abbrev=0

# 3 校验注册表四表（发布前发布前检查，只读）
python3 -m pipeline.validate_registry

# 4 指定其他清单目录再校验一次
python3 -m pipeline.validate_registry --terms-dir terms

# 5 跑测试基线
python3 -m pytest -q

# 6 逐个确认模块入口存在
python3 -m pipeline.build_terms --help
python3 -m pipeline.extract_candidates --help
python3 -m pipeline.review_pack --help
python3 -m pipeline.apply_decisions --help
python3 -m pipeline.export_registry --help
python3 -m pipeline.generate_dict_yaml --help
python3 -m pipeline.rime_export --help
python3 -m pipeline.rime_import_safe --help
python3 -m pipeline.release_pack --help
python3 -m pipeline.verify_release_contract --help

# 7 专名清单检查
python3 -m pipeline.proper_names --self-test

# 8 看现有产物
ls artifacts/
```

预期：第 1 条输出 `Python 3.11.x` 或更高。第 3 条输出 `registry OK: 3075 concepts, 10251 aliases, 3202 evidence rows, 6150 definitions`。第 5 条输出 `211 passed`。其余 `--help` 只打印用法。任何一条报「模块不存在」，说明你不在仓库根，或没有把仓库加进 `sys.path`。`python3 -m` 的形式要求当前目录可见 `pipeline/`。

## 1.8 本说明书边界

下一章讲数据模型。如果你只想尽快跑通，可以跳过第 2 章直接读第 3 章。但第 3 章的第 3 个常见易错点（专名与别名口径）无法在不读第 2 章的情况下讲清。
