# 第 8 章 词表构建：从清单到最终词表

`build_terms` 把人工清单压成一份一行一个词的最终词表。它是全链路里唯一"会丢词"的一步，所以每个计数都要能解释。

## 8.1 输入、输出与计数

```bash
# 1 默认构建（读 terms/，写 artifacts/domain_terms.txt）
python3 -m pipeline.build_terms

# 2 保留同义词别名形式（默认只保留首选词）
python3 -m pipeline.build_terms --keep-aliases

# 3 换输出名与统计文件位置
python3 -m pipeline.build_terms --output fusion_terms.txt \
--stats-json artifacts/fusion_terms_build_stats.json

# 4 不做专名排除（仅用于对比实验，正常构建不要用）
python3 -m pipeline.build_terms --no-exclude-file

# 5 指定专名清单而不是默认的 terms/proper_names.txt
python3 -m pipeline.build_terms --exclude-file terms/proper_names.txt

# 6 用别的清单目录构建（实验分支）
python3 -m pipeline.build_terms --terms-dir /tmp/terms-experiment --out-dir /tmp/out
```

| 产物 | 内容 |
|---|---|
| `artifacts/domain_terms.txt` | 最终词表，一行一个词，UTF-8 无 BOM |
| `artifacts/domain_terms_build_stats.json` | 计数、增删明细、专名排除明细 |
| `artifacts/raw_allowlist_terms.txt` | 归一化后的中间集合（排查用） |

实测计数（`artifacts/domain_terms_build_stats.json`，v2026.11.08 产物）：

| 键 | 值 | 读法 |
|---|---|---|
| `total` | 6530 | 最终词条数 |
| `zh` | 3904 | 中文词条数 |
| `en` | 2626 | 英文词条数 |
| `added` | 156 | 相对上一份词表新增的条目（列表内逐条给出） |
| `removed` | 1 | 相对上一份词表消失的条目 |
| `synonyms_mapped` | 5 | 被同义词表改写的输入数 |
| `proper_name_excluded` | 3 | 被专名清单 `EXCLUDE_FROM_IME` 段排除的词数 |

`total = zh + en` 必须成立（6530 = 3904 + 2626）。不成立说明词表里有既非中文也非英文的条目，先查 `_is_zh_term` 的判定边界。

![图 8-1 最终词表构成与构建期调整：规模主要由 Registry 决定，构建期调整占比很小](../../figures/fig10-build-funnel.png)

## 8.2 优先级链

归一化按固定顺序执行，顺序本身就是语义：

```
输入词 t（来自 allowlist_zh.txt 与 allowlist_en.txt）
↓ ① deny 过滤       t ∈ denylist.txt            → 丢弃
↓ ② synonym 归一   preferred = synonyms[t]     → 换成首选词
↓ ③ 专名排除       preferred ∈ EXCLUDE_FROM_IME → 丢弃（连别名一起丢）
↓ ④ 别名保留       keep_aliases 且 t ≠ preferred → 别名与首选都保留
↓ ⑤ 字符校验       含空白 / 控制字符 / 不可见字符 → 报错退出
```

五条对应的实现位置：`normalize_terms`（①~④）、`validate_no_whitespace_terms`、`validate_no_control_or_invisible_terms`（⑤）。

第 ③ 条的细节值得单独记：专名排除同时作用于**输入词与其同义目标**，所以一个别名不能绕过它——"ITER" 被排除，"国际热核聚变实验堆" 也不会因此免检。

## 8.3 专名清单：为什么它独立存在

`terms/proper_names.txt` 是一份两段的清单：

| 段 | 语义 | 下游效果 |
|---|---|---|
| `EXCLUDE_FROM_IME` | 机构名、装置名、项目代号、标准号等"不该进个人输入法词库"的专名 | 被 `build_terms` 从词表里剔除 |
| `ALLOW_IN_IME` | 例外：确实常用、允许进输入法的专名 | 不受剔除影响 |

它独立成文件而不塞进 denylist 的理由：denylist 的语义是"错误写法"，专名的语义是"正确但不宜进输入法"。两者的处置不同——denylist 还会进 Vale reject 做纠错提示，专名排除只做"从词表移除"，不该一并让人在报告里被打叉。

```bash
# 清单检查（两段完整性 + 白名单回指）
python3 scripts/check_proper_names_ledger.py

# 指定清单路径
python3 scripts/check_proper_names_ledger.py --ledger terms/proper_names.txt
```

## 8.4 "我的词为什么没进词表"排查树

按下面八步走，基本一次定位：

```
Q1 词在 allowlist_zh.txt / allowlist_en.txt 里吗？
└─ 不在 → 它根本不在输入集合里。补进 allowlist（或在 decisions.tsv 写 allow_zh 后 --apply）

Q2 词在 denylist.txt 里吗？（整词匹配，不是子串）
└─ 在 → ① 命中，丢弃。若判断是误杀，从 denylist 移除并重跑

Q3 词是某个别名的同义目标之外的形式？synonyms.tsv 里有 `别名→首选` 行吗？
└─ 有 → ② 归一成首选词。词表里出现的是首选写法，不是它。用 `--keep-aliases` 可两者都保留

Q4 词（或其首选词）在 proper_names.txt 的 EXCLUDE_FROM_IME 段吗？
└─ 在 → ③ 专名排除。确需进词表，把它挪进 ALLOW_IN_IME，或从清单删除

Q5 词里有空格 / 全角空格 / Tab 吗？
└─ 有 → ⑤ 校验器拒绝（token-only）。中文词中间的空格必须去掉

Q6 词里有零宽空格、BOM、方向标记这类不可见字符吗？
└─ 有 → ⑤ 拒绝。用 `python3 -c` 逐字节 hexdump 定位

Q7 词表文件里是它，但 IME 里不生效？
└─ 说明卡在后段：生成词典（第 10 章 generate_dict_yaml / rime_export）与导入（rime_import_safe）

Q8 build_stats 里 `total` 与 `zh + en` 对不上？
└─ 有既非中文也非英文的条目（常见于纯符号、混排串）。逐行定位后清掉
```

判断标准：每一步都要有"能指到具体行号"的证据（`grep -n` 的行号），没有行号就不算查过。

## 8.5 词表构建的三条纪律

1. **不要手改 `domain_terms.txt`**：它是产物，下次构建就覆盖。要改就改清单。
2. **每次构建留 stats**：`build_stats.json` 是"这一版词表从哪来"的唯一证据，随发布包一起归档。
3. **改了清单就重跑下游**：词表变了，导出（第 9 章）、词典（第 10 章）、发布包（第 11 章）全部要重跑，否则产物之间版本不一致。

## 8.6 规模与耗时

真正的耗时在下游：导出 `translation_dict`／`vale`／`tag_rules` 是逐行写盘（第 9 章），Rime 词典生成依赖外部导入脚本（第 10 章）。
