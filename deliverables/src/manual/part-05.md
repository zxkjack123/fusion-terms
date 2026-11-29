# 第 5 章 语料提取：从 Markdown 到候选词

本章对应流水线第一段：把 `sources/` 下的 Markdown 语料切成候选词，产出两个 TSV，交给第 6 章的人工审阅。这一段的产物**不能直接进词表**，它只是「待人工审阅的候选」。

## 5.1 这一步解决什么问题

语料通常来自 pdf2md 的转换结果：一个目录几百到几千个 `.md` 文件，混着正文、公式残片、表格行、参考文献。人不可能逐文件读。提取器做三件事：按长度与停用词筛出像术语的片段、统计出现次数、把每次出现的上下文截下来，让审阅者判断"这个词该不该进词表"。

判断标准只有一条：**提取器的输出是候选，不是结论。** 任何"提取出来就直接用"的流程都会把 OCR 断字、LaTeX 残片、半截短语一起带进词表。

![图 5-1 从语料到发布包的单向数据流：每步产物可复算，候选与词表之间隔着人工审定](../../figures/fig02-pipeline-dataflow.png)

上图把候选与词表之间的边界画在"审阅包 → 审定清单"之间。第 5 章的产物停在左数第二个框；越过橙色那一格必须有人签字（第 6 章）。

## 5.2 一次最小运行

```bash
# 1 用默认配置指向 tests/fixtures/corpus（开箱可跑的小样例语料）
python3 -m pipeline.extract_candidates

# 2 指向真实语料目录，并显式排除 pdf2md 的派生文件
python3 -m pipeline.extract_candidates --source-root ~/pdf2md/out \
--exclude-glob '*.qa_report.md' --exclude-glob '*.autofix.md'

# 3 先跑 20 个文件看形状，再决定要不要全量
python3 -m pipeline.extract_candidates --source-root ~/pdf2md/out --max-files 20

# 4 只保留出现次数 ≥3 的中文候选，按次数取前 500
python3 -m pipeline.extract_candidates --min-count-zh 3 --topk-zh 500

# 5 打开英文短语发现（会额外写 candidates_en_phrases.tsv）
python3 -m pipeline.extract_candidates --en-phrases rake

# 6 增量跑：只处理变更过的文件，并写 artifacts/extract_delta.json
python3 -m pipeline.extract_candidates --incremental
```

产物落在 `artifacts/`（由 `[artifacts] out_dir` 控制）：

| 文件 | 什么时候出现 | 用途 |
|---|---|---|
| `candidates_zh.tsv` | 每次运行 | 中文候选全量（含低频） |
| `candidates_en.tsv` | 每次运行 | 英文候选全量 |
| `candidates_zh.filtered.tsv` | 给 `--min-count-zh` 或 `--topk-zh` | 交给审阅的短名单 |
| `candidates_en.filtered.tsv` | 给 `--min-count-en` 或 `--topk-en` | 同上 |
| `candidates_en_phrases.tsv` | `--en-phrases rake` | 英文短语候选 |
| `extract_stats.json` | 每次运行 | 文件数、候选数、跳过数 |
| `extract_delta.json` | `--incremental` | 新增/变更/未变的文件清单 |

## 5.3 参数全表

参数名、缩写与说明均取自 `python3 -m pipeline.extract_candidates --help` 的实测输出；

| 参数 | 类型 | 默认 | 作用 | 改了会怎样 |
|---|---|---|---|---|
| `--config` | 路径 | `config.toml` | 配置文件 | 指向别的配置可切换语料根与阈值 |
| `--source-root` | 路径 | `[sources] root` | 语料根目录 | 覆盖配置；常用做法：配置写死项目默认，命令行临时换语料 |
| `--exclude-glob` | 可重复 | `[sources] exclude_globs` | 排除文件，匹配 basename 与相对路径 | 少排除一个派生文件，候选里就会多一批 QA 残句 |
| `--out-dir` | 路径 | `[artifacts] out_dir` | 产物目录 | 换目录可做并行实验而互不覆盖 |
| `--min-zh-len` | 整数 | 2 | 中文候选最短字数 | 设 3 会丢掉"靶丸""包层"这类二字术语 |
| `--max-zh-len` | 整数 | 8 | 中文候选最长字数 | 设 6 会把"紧凑环向场高约束模式"这类长名切碎 |
| `--max-examples` | 整数 | 3 | 每个候选保存的上下文条数 | 调大方便判歧义，但 TSV 体积线性上涨 |
| `--max-files-per-term` | 整数 | 20 | 每个候选记录的文件数上限 | 防止高频词把 files 列撑爆 |
| `--max-files` | 整数 | 不限 | 只处理前 N 个文件 | 试跑专用；全量构建不要带它 |
| `--incremental` | 开关 | 关 | 跳过未变文件，写 delta | 首次跑不省时间，第二次起显著变快 |
| `--cache-dir` | 路径 | `<out_dir>/.cache/extract_v1` | 增量缓存目录 | 删缓存等于强制全量重算 |
| `--min-count-zh` | 整数 | 不限 | 生成中文 filtered 短名单 | 阈值越高短名单越小、越省人力、越容易漏词 |
| `--min-count-en` | 整数 | 不限 | 英文 filtered 短名单 | 同上 |
| `--topk-zh` | 整数 | 不限 | 中文按次数取前 K | 与 `--min-count-zh` 可叠加使用 |
| `--topk-en` | 整数 | 不限 | 英文按次数取前 K | 同上 |
| `--zh-stopwords` | 路径 | `terms/stopwords_zh.txt` | 中文停用词表 | 换成领域停用词表可大幅降低噪声 |
| `--en-stopwords` | 路径 | `terms/stopwords_en.txt` | 英文停用词表 | 同上 |
| `--en-phrases` | `off`/`rake` | `off` | 英文短语发现模式 | 开 `rake` 会多写一个短语 TSV，同时变慢 |

三条使用纪律：`--max-files` 只用于"看一眼形状"，正式产物必须去掉；`--min-count-*` 与 `--topk-*` 只影响 filtered 短名单，不影响全量 TSV；改了 `--min-zh-len`／`--max-zh-len` 就等于换了候选的定义域，前后两次产物不可直接比较。

## 5.4 输出文件的字段级说明

`candidates_zh.filtered.tsv` 与 `candidates_en.filtered.tsv` 共用四列：

| 列 | 含义 | 读法 |
|---|---|---|
| `term` | 候选字符串（中文按原样，英文按词元） | 注意 OCR 会在字与字之间插空格，见 5.6 |
| `count` | 语料中的出现次数 | 只作排序信号，不作正确性判断标准 |
| `examples` | 上下文片段，`\|` 分隔多条 | 每条被截到固定长度，判断歧义要看这一列 |
| `files` | 出现过的文件路径，`\|` 分隔 | 用来判断候选是否只来自一本书 |

实测样例（`artifacts/candidates_zh.filtered.tsv` 首行）：`托卡马克  600`，examples 列里能直接看到 pdf2md 的典型病征——"有 限 拉 莫 尔 半 径 效 应"这种被 OCR 逐字加空格的片段，以及 `r_{L}`、`\pmb{v}_{\nabla B}` 这类未展开的公式源码。这三类噪声正是 5.6 要处理的对象。

`extract_stats.json` 用来核对"跑了多少、跳了多少"：文件总数、命中候选数、被排除数。数字对不上时先看这个文件，再去查 `--exclude-glob`。

## 5.5 中文跨度与英文短语策略

中文按 2–8 字的连续片段枚举：2 字覆盖"包层""靶丸"，3–4 字覆盖"托卡马克""偏滤器靶板"，5–8 字覆盖装置名与工艺名（"中国聚变工程实验堆"）。跨度上限设太大，产物会迅速被长句填满；设太小，装置名与工艺名全部丢失。默认 2–8 是实测可用的折中。

英文不走"连续 n 词枚举"，而是先分词与词元归一，再按停用词过滤；需要短语级候选时显式开 `--en-phrases rake`，它按共现与搭配打分，额外写一个短语 TSV。英文短语产物的召回明显高于单字，但误报也多，适合"先看"不适合"直接评"。

两条经验：中文候选优先看 count ≥3 且 files ≥2 的（跨文献复现的才像领域词）；英文候选优先看首字母大写或全大写的（多来自术语表与缩写表）。

## 5.6 噪声处置：LaTeX、OCR 空格、U+FFFD

| 症状 | 来源 | 处置 |
|---|---|---|
| 字与字之间有空格（"托 卡 马 克"） | pdf2md 按字形位置切字 | 不要用正则硬去掉空格，会把英文单词粘连；改为在提取前对文本做"中文串内空格折叠"归一，且只在候选阶段归一，不改原文 |
| `r_{L}`、`\pmb{v}` 出现在候选里 | 公式未转写 | 候选阶段按"含 `\`、`{`、`}`、`^`、`_` 的片段剔除 |
| 出现 `�`（U+FFFD） | pdf2md 编码失败 | 该文件整体降权或排除；U+FFFD 出现在候选里说明解码已坏，候选不可信 |
| 表格行残片（`\| 表 4 \| 设计参数 \|`） | Markdown 表格管道符 | 提取前剔除以 `\|` 开头或结尾的行 |
| 参考文献段整段成候选 | 参考文献区未切分 | 用 `--exclude-glob` 排除拆分出的参考文献文件，或在语料侧先切章节 |

处置原则：**噪声在候选阶段处理，不在词表阶段处理。** 一旦噪声进了 `terms/`，它会被 build_terms 当成事实源，再想清理就得改人工清单并重跑全链路。

## 5.7 增量运行与缓存

`--incremental` 的行为是：按文件内容判断是否变更，未变文件直接复用缓存中的计数，变更文件重算，最后写 `artifacts/extract_delta.json` 记录新增、变更、未变三组文件。

三条使用纪律：① 首次跑全量（不带 `--incremental`），确认基线；② 之后日常增量，缓存目录保持默认（`<out_dir>/.cache/extract_v1`）；③ 改了 `--min-zh-len`／`--max-zh-len`／停用词表后，必须清缓存重跑，否则新旧规则混在一份产物里，数字自相矛盾。

```bash
# 清缓存后全量重算（改了候选定义域之后必须做）
rm -rf artifacts/.cache/extract_v1
python3 -m pipeline.extract_candidates

# 日常增量
python3 -m pipeline.extract_candidates --incremental
```

## 5.8 结果自查六条判断标准

| 判断标准 | 怎么看 | 不通过时先查 |
|---|---|---|
| 文件数对得上 | `extract_stats.json` 的文件数与语料目录 `.md` 计数一致 | `--exclude-glob` 是否多排除 |
| 中文候选非空 | `wc -l artifacts/candidates_zh.tsv` 大于 0 | `--source-root` 是否指错 |
| 高频词像术语 | 查看前 20 行，`托卡马克`／`等离子体` 这类词在榜 | 语料是否以中文为主 |
| 噪声占比可接受 | 前 50 行里含 `\`、`{` 的候选不超过 10% | 5.6 的剔除规则是否生效 |
| 上下文可判歧义 | examples 列能看出该词在句子里的角色 | `--max-examples` 是否设成 0 |
| 增量前后可比 | 增量跑完 `count` 与上次同量级 | 缓存是否被规则变更污染 |

## 5.9 本章要点

候选不进 `terms/`；提取器的统计数不当正确性证据；`--max-files` 与 `--min-count-*` 造成的产物不得作为发布基线；改了候选定义域就要重跑并重新审阅受影响部分（见第 6 章）。词表构建的优先级链在第 8 章，导出在第 9 章。
