# 第 2 章 概念与数据模型

## 2.1 四层数据产品

fusion-terms 把「一个术语从语料里出现」到「成为别人能用的词表条目」拆成四层，每层有自己的输入、产物和责任人。拆层的目的是让机器可重跑的部分与必须由人决定的部分彼此不混：机器产出候选与校验结果，人产出清单与决策。

表 2-1 四层数据产品的输入、产物与责任人
| 层 | 输入 | 产物 | 责任人 | 可重跑性 |
|---|---|---|---|---|
| 语料层 | pdf2md／OCR 输出的 Markdown | 只读文本，不入库 | 语料生产者 | 与本仓库无关 |
| 候选层 | 语料 + `[extract]` 参数 | `artifacts/candidates_zh*.tsv`、`candidates_en*.tsv` | 工具（`extract_candidates`） | 完全可重跑 |
| 审阅层 | 候选 TSV + 现有清单 | `artifacts/review_pack/`、`decisions.tsv` | 术语维护者 | 半可重跑（决策是人写的） |
| 产物层 | `terms/` 清单与注册表 | `artifacts/domain_terms.txt`、各类导出、发布包 | 工具 + 维护者确认 | 完全可重跑 |

可重跑性的差别决定了出错时先怀疑谁。候选层数字对不上，先怀疑参数（`min_zh_len`、`exclude_globs`）。产物层词表缺词，先怀疑清单优先级（denylist 与 synonyms 谁先应用）。审阅层漏词，怀疑审阅包基线是否被覆盖。`review_pack` 默认会在生成后更新基线，这一点在第 6 章展开。

## 2.2 数据模型：从概念到可消费产物

![图 2-1 注册表模型：concepts 为身份锚点，aliases／evidence／definitions 挂在 concept_id 上，导出层把四表投影成各消费方格式](../../figures/fig03-registry-model.png)

图 2-1 的关键是「一个身份、多种写法」。`concepts.tsv` 的每一行是一个概念，用 `concept_id` 作为唯一锚点。`aliases.tsv` 把同一个概念的各种写法（中文、英文、缩写、混合形式）挂在这个锚点上。`evidence.tsv` 与 `definitions.tsv` 也以 `concept_id` 为外键。三条外键指向同一列，是这四张表能互相校验的前提。

这张图还说明了导出的方向：导出只读四表，从不写回。因此「产物与注册表不一致」永远只能有两种原因：产物是旧的，或者导出参数不同。修法也就两种：重跑导出，或改参数。

## 2.3 人是最终裁决者

机器能做的是校验与放大，不能做的是取舍。判断标准很直接：任何进入 `terms/` 的字符串，都必须有一个能说清来源的人的决定。任何只由脚本事后推导出来的偏好，都不能替代这个决定。

表 2-2 人工决策与机器校验的分工
| 动作 | 由谁做 | 落到哪里 | 判断标准 |
|---|---|---|---|
| 判断某个候选是否是真术语 | 维护者 | `terms/allowlist_zh.txt`／`allowlist_en.txt` | 能在语料中找到稳定用法 |
| 判断某个写法该被禁 | 维护者 | `terms/denylist.txt` | 该写法会误导读者或破坏排版 |
| 归一多个写法到一个首选 | 维护者 | `terms/synonyms.tsv` | 首选形式在注册表里有对应 concept |
| 判断专名是否进输入法词表 | 维护者 | `terms/proper_names.txt` | 见 2.7 的两段语义 |
| 校验引用完整、编码合法 | 工具 | 退出码与错误行号 | `validate_registry` 通过 |

这条分工有个现实后果：注册表能通过全部校验，同时语义仍然错。例如把一个缩写标成 `preferred` 而把全称标成 `deprecated`，校验器不会反对，它只检查引用是否存在、语言标签是否合法、禁用别名有没有漏进输入法白名单。语义层面的对错，只能靠审阅规则（第 6 章）与人的判断。

决策落盘有两条通道，选哪条取决于改动量。少量改动直接编辑清单文件，一次提交一处。成批审阅结果走 `decisions.tsv` 加 `pipeline.apply_decisions`，它在默认模式下只做演练、不写盘，加 `--apply` 才真正改 `terms/`。两条通道的差别在于可回滚粒度：逐个编辑能用 `git checkout --` 回滚单文件，批量应用只能整体回滚。

机器侧还有一条隐性职责：拒绝。`build_terms` 遇到含空白字符的词条会直接退出并打印违规词预览，而不是悄悄跳过。这类硬失败比静默修正好。词表里混进带空格的短语，会在输入法侧表现为「这条词永远打不出来」，而且很难查。

## 2.4 四张表与字段

四张表都在 `terms/registry/`，都是以 `#` 开头的注释块加 TSV 数据行。注释块不是装饰：它写明了列含义与取值约束，字段字典应当以它和校验器实现为准，而不是以历史文档为准。

表 2-3 注册表四表的列与含义
| 表 | 列（制表符分隔） | 含义要点 |
|---|---|---|
| `concepts.tsv` | concept_id, category, preferred_zh, preferred_en, preferred_abbr, status, notes, source | 概念身份与首选形式；`status` 取 active／deprecated／draft |
| `aliases.tsv` | alias, concept_id, lang, kind, comment | 同一概念的多种写法；`lang` 取 zh／en／abbr／mixed／unknown |
| `evidence.tsv` | concept_id, source, quote, added_by, added_at | 溯源；`source` 为 URL 或来源标识，`quote` 可为空 |
| `definitions.tsv` | concept_id, lang, definition, source | 定义文本；同一概念同一语言只能有一条 |

四表的行数与取值分布（2026-11-18 实测，口径为「非空且非注释行」，未去重）：

表 2-4 四表的行数与取值分布（2026-11-18 实测）
| 量 | 数值 | 口径说明 |
|---|---|---|
| concepts 数据行 | 3075 | 与 `validate_registry` 输出一致 |
| concept category 取值数 | 16 | 最大三类为 concept 1745、nuclear-fusion 348、metric 266 |
| aliases 数据行 | 10270 | 其中 10251 个不同 alias 字符串，19 行重复 |
| alias kind 分布 | preferred 5446、alias 2675、deprecated 595、forbidden 1554 | 同一 alias 可同时出现在多个 concept 的不同 kind |
| alias lang 分布 | zh 5100、en 4754、abbr 386、mixed 28、unknown 2 | 校验器允许这五个取值 |
| evidence 数据行 | 3202 | 与校验器输出一致 |
| definitions 数据行 | 6150 | 与校验器输出一致 |

`aliases.tsv` 的 19 行重复不会被校验器计入总数，这就是「文件行数 10270、对外报 10251」的差额来源。任何对外引用这组数字时必须带口径，否则与 `wc -l` 的结果对不上，读者会以为算错了。

四份文件的行构成可以逐项对上，差额不是「算错」而是注释、空行与重复：`concepts.tsv` 共 3408 行 = 200 注释 + 133 空行 + 3075 数据行。`aliases.tsv` 共 11569 行 = 580 注释 + 719 空行 + 10270 数据行。`evidence.tsv` 共 3251 行 = 2 注释 + 47 空行 + 3202 数据行。`definitions.tsv` 共 6154 行 = 4 注释 + 0 空行 + 6150 数据行。校验器口径与「数据行去重后」一致，所以只有 aliases 的两个数字不相等。

## 2.5 四种 alias kind 的语义

`kind` 决定这条写法在下游被怎么用，四种取值不是同义词分级，而是不同用途。

表 2-5 四种 alias kind 的语义与下游用途
| kind | 语义 | 下游用途 | 常见误用 |
|---|---|---|---|
| preferred | 该概念在此语言下的首选写法 | 翻译词典的主键、输入法词条、检索扩展的锚 | 把缩写也标 preferred，导致同概念两个主键 |
| alias | 合法但不首选的变体 | 检索扩展、同义词命中 | 把过时写法留在这里（应降级为 deprecated） |
| deprecated | 曾用、现不推荐 | 写作检查提示替换 | 只标 deprecated 而没提供替换目标 |
| forbidden | 明确禁止使用 | 写作检查拒绝、输入法黑名单 | 把「不推荐」写成 forbidden，过严 |

一条硬约束：`forbidden` 与 `deprecated` 的别名不得出现在输入法白名单里，校验器会直接失败并打印违规行号。这条规则就是为了防止「记入了禁用形式、词表里却还在用」。

另一个容易被忽略的点是缩写。缩写常被写成 `kind=preferred` 且 `lang=abbr`（如 `ITER`、`EAST`、`NBI`），这没问题。但同一个概念的英文全称通常应为 `kind=alias`，因为它不是输入法要打的形态。`aliases.tsv` 的注释块对这一点有明说：缩写展开类概念（如 `tokamak-exhaust-processing-system`）的全称是 `preferred`，缩写本身是 `alias`。两种方向都存在，取决于「这个概念的规范名是全称还是缩写」。判断标准是 `concepts.tsv` 的 `preferred_en` 填了什么。

## 2.6 concept_id 的命名约束

`concept_id` 是全套数据的锚点，格式约束写在 `validate_registry.py` 里：正则 `^[a-z0-9]+(?:-[a-z0-9]+)*$`，即小写字母数字加连字符，不能有下划线、空格、大写或连续连字符。校验器会拒绝不合规 id，也会拒绝重复 id。

三条实践规则。第一，id 描述概念而不是写法：`beta-n` 对应 `beta_N` 与 `β_N` 两个别名，id 取 ASCII 形式是为了跨工具链安全。第二，id 一旦发布就不再改名，改名等于换概念，会让历史产物与引用断链。确实要换时保留旧 id 为 `status=deprecated` 的概念，或让旧 id 继续当别名。第三，id 与 `preferred_en` 可以不同：`w` 概念的 `preferred_en` 是元素符号 `W`，id 却取 `tungsten`，因为 id 要可读、要能被检索到。

## 2.7 专名清单：EXCLUDE_FROM_IME 与 ALLOW_IN_IME

`terms/proper_names.txt` 只有一件事要做：把「属于注册表但不属于输入法」的字符串挡在词表之外。这条边界来自输入法的物理约束：词表禁止空白字符，机构名、设施名、公司名多是拉丁缩写或多词短语，即使进了词表也打不出来。

两段语义不同。`EXCLUDE_FROM_IME` 是精确整串匹配的剔除清单，每条格式为 `<字符串>\t<理由>`，理由通常写成 `registry:<concept_id>:<字段> (<category>)`。`ALLOW_IN_IME` 是人工豁免，必须写明保留理由，且校验时要求该串仍在 `allowlist_{zh,en}.txt` 里、仍在构建后的词表中。

剔除发生在归一之后。构建时先做 synonyms 归一与 denylist 过滤，再应用 EXCLUDE_FROM_IME，所以一个别名无法把已被剔除的首选串「偷带」回词表。

清单还有一个完整性不变量：每个 category 属于 company／organization／facility 的概念，其 `preferred_zh` 与 `preferred_en` 必须在两段之一出现且只出现一次。该不变量由 `scripts/check_proper_names_ledger.py` 检查，并被接进 `release_pack`，所以清单漏项会在打发布包时失败，而不是在使用输入法时才发现。

## 2.8 两级真相与数字口径

仓库里有两种「真相」，优先级不同。`terms/registry/*.tsv` 是身份与写法的事实来源。`terms/allowlist_*.txt`、`denylist.txt`、`synonyms.tsv` 是「收不收进词表」的事实来源。注册表可以有大量词条不进词表，反过来不行：词表里的每个串都应当能在 allowlist 或注册表里找到依据。

产物目录 `artifacts/` 里的一切都是推导结果，可以重建。判断依据很简单：删掉 `artifacts/` 后能否按文档命令重生成。能，则它不是真相。唯一的例外是历史快照（带日期后缀的发布物），它们承担对账职责，删了就没有基线可对比。

数字口径统一取校验器输出。`concepts.tsv` 里含 200 行注释、`aliases.tsv` 含 580 行注释，所以 `wc -l` 的结果比校验数大。`aliases.tsv` 另有 19 行重复别名，也不计入。对外表述时应写成「3075 concepts、10251 aliases（校验器口径，2026-11-18）」，而不是「文件 3275 行」。

## 2.9 本章检查命令

以下命令只读，用来确认你读到的数字与本章一致。

```bash
# 1 校验四表并得到官方口径数字
python3 -m pipeline.validate_registry

# 2 按数据行数（排除注释与空行）复核 concepts
grep -v '^#' terms/registry/concepts.tsv | grep -c .

# 3 复核 aliases 数据行与重复行
grep -v '^#' terms/registry/aliases.tsv | grep -c .
grep -v '^#' terms/registry/aliases.tsv | grep . | cut -f1 | sort | uniq -d | wc -l

# 4 看 alias kind 分布
grep -v '^#' terms/registry/aliases.tsv | cut -f4 | sort | uniq -c | sort -rn

# 5 看 alias lang 分布
grep -v '^#' terms/registry/aliases.tsv | cut -f3 | sort | uniq -c | sort -rn

# 6 看 concept category 分布
grep -v '^#' terms/registry/concepts.tsv | cut -f2 | sort | uniq -c | sort -rn | head

# 7 看 concept status 分布（active／deprecated／draft）
grep -v '^#' terms/registry/concepts.tsv | grep . | cut -f6 | sort | uniq -c

# 8 看 evidence 来源域名分布
grep -v '^#' terms/registry/evidence.tsv | grep . | cut -f2 | cut -d/ -f3 | sort | uniq -c | sort -rn | head

# 9 看 definitions 语言分布
grep -v '^#' terms/registry/definitions.tsv | grep . | cut -f2 | sort | uniq -c

# 10 专名清单检查（两段完整性与白名单回指）
python3 -m pipeline.proper_names --self-test

# 11 清单段边界
grep -n '^# --- ' terms/proper_names.txt

# 12 演练批量决策（不加 --apply 不写盘）
python3 -m pipeline.apply_decisions --terms-dir terms
```

第 2、3 条给出的是文件口径，必然与第 1 条不同。差额可逐项对上：concepts 3408 行减去 3075 数据行为 333 行（200 注释 + 133 空行）。aliases 11569 行减去校验数 10251 为 1318 行（580 注释 + 719 空行 + 19 重复）。差额对不上时，先怀疑文件被改过，而不是怀疑校验器。

复跑这组命令时注意一点：`grep -vc '^#'` 会把空行计入，得到 3208 与 10989。本章的数字用的是 `grep -v '^#' | grep -c .`，两者相差的就是空行数。对外报数一律用 `validate_registry` 的输出，文件口径只用于自查。

下一章把这些概念落到一次可执行的上手流程：装环境、跑校验、构建词表、看产物、绕开三个最常见的问题。
