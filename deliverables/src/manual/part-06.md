# 第 6 章 候选审阅与决策

第 5 章把候选列成一堆，本章把人的判断收进仓库。要点是：**只审增量，决策落成机器可读的文件，回写走脚本而不是手改。**

## 6.1 为什么审阅必须分批

全量候选中 90% 以上是上一轮已经处理过的词。逐轮全审既不可行，也没有新信息。正确做法是让审阅包**只显示与基线相比新增与消失的候选**，把人力集中在真正变化的部分。

![图 6-1 审定迭代循环：每轮从语料重算候选，把人的裁决沉淀回 terms/](../../figures/fig04-review-cycle.png)

上图六个环节里，第 ② 与 ③ 是人工环节，其余都可脚本化。

## 6.2 生成审阅包

```bash
# 1 生成审阅包（与 artifacts/.review_baseline 比对，只输出新增/消失）
python3 -m pipeline.review_pack

# 2 指定产物目录（实验与发布用不同目录时）
python3 -m pipeline.review_pack --out-dir artifacts/review_pack
```

产物结构（实测目录 `artifacts/review_pack/`）：

| 文件 | 内容 |
|---|---|
| `new_candidates_zh.filtered.tsv` | 本轮新增的中文候选 |
| `removed_candidates_zh.filtered.tsv` | 上轮有、本轮消失的中文候选 |
| `new_candidates_en.filtered.tsv` | 本轮新增的英文候选 |
| `removed_candidates_en.filtered.tsv` | 上轮有、本轮消失的英文候选 |
| `summary.json` | 计数、输入路径、基线路径、是否更新基线 |

`summary.json` 的字段要会读：

| 键 | 实测值示例 | 含义 |
|---|---|---|
| `baseline_dir` | `artifacts/.review_baseline` | 基线位置 |
| `inputs.candidates_zh` | `artifacts/candidates_zh.filtered.tsv` | 本轮输入（注意是 filtered，不是全量） |
| `exclude_known_terms` | `true` | 是否把已进词表的词从新增里剔掉 |
| `known_terms_excluded` | `3121` | 被剔除的已知词数量（本次实测） |
| `counts.new_zh` / `new_en` | `0` / `0` | 新增数；为 0 说明语料没变或候选定义域没变 |
| `baseline_updated` | `false` | 是否已推进基线；未推进则下次仍会看到同一批新增 |

`known_terms_excluded = 3121` 这一项说明审阅包已经会自动去掉词表里的词。审阅者要确认这个数不是 0：为 0 通常意味着词表没被读到，而不是"真的没有已知词"。

## 6.3 决策文件格式

决策文件是 TSV，至少两列：`action` 与 `value`。合法 action 只有四个，大小写不敏感，其余一律报错拒收：

| action | 第二列 | 第三列 | 效果 |
|---|---|---|---|
| `allow_zh` | 中文词 | — | 写入 `terms/allowlist_zh.txt` |
| `allow_en` | 英文词/词元 | — | 写入 `terms/allowlist_en.txt` |
| `deny` | 词 | — | 写入 `terms/denylist.txt` |
| `synonym` | 别名 | 首选词 | 写入 `terms/synonyms.tsv`（别名 → 首选） |

字段约束由脚本强制（违反即 `SystemExit` 并给出文件与行号）：`value` 必须是**单个 token**（不含任何空白），且不得包含控制字符或不可见字符（零宽空格、BOM、方向标记）。这条约束的理由很实际：一个带尾随空格的词进了 allowlist，build_terms 按"整词匹配"就永远匹配不上，而人眼看不出差别。

```tsv
allow_zh	偏滤器靶板
allow_en	divertor target
deny	托卡马克装置
synonym	托克马克	托卡马克
```

第四行是最容易出错的一种：别名写成"托克马克"（少一个"卡"），首选写成规范的"托卡马克"。synonym 行的目标词必须已经存在或在同一决策文件里被 allow，否则回写后 aliases 指向一个不存在的概念。

## 6.4 应用决策：先 dry-run，再写入

`apply_decisions` 默认是 dry-run，只有带 `--apply` 才真的改 `terms/`：

```bash
# 1 看会发生什么（不写盘）
python3 -m pipeline.apply_decisions

# 2 指定决策文件
python3 -m pipeline.apply_decisions --decisions artifacts/review_pack/decisions.tsv

# 3 真写盘
python3 -m pipeline.apply_decisions --decisions artifacts/review_pack/decisions.tsv --apply

# 4 回写后立刻校验与重建（两步都跑）
python3 -m pipeline.validate_registry
python3 -m pipeline.build_terms
```

`terms/allowlist_*.txt` 里有一个**托管块**，起始标记是 `# --- AUTO-INBOX (managed by pipeline.apply_decisions)`。托管块内由脚本整段重写；块外的手工内容脚本不会动。因此：

- 手工精修过的词，写在托管块**之外**；写进块内会被下一次 `--apply` 覆盖。
- 脚本一旦发现托管块之后还有手工内容，会给出告警提示（`_warn_if_manual_content_after_marker`），这是正常行为，不是错误。
- 想让某条决策"永久生效"，就把对应词挪到托管块外，或直接改 `denylist.txt` 这类不托管的手工清单。

## 6.5 冲突与优先级

| 冲突 | 结果 | 处置 |
|---|---|---|
| 同一词既 `allow_zh` 又 `deny` | deny 胜（build_terms 先做 deny 过滤） | 明确一条为准，删掉另一条 |
| synonym 的目标词在 denylist 里 | 该别名整条丢弃 | 先修 denylist，再重跑 |
| 同一别名指向两个首选词 | 后写覆盖前者（TSV 里出现两行同别名） | 用 `registry_row_audit` 查重复别名 |

## 6.6 从权威术语表批量导入

人工逐条录入不适合"整本术语表"的场景。这类走 `scripts/import_approved_terms.py`：先做差异比对（`scripts/diff_terminology_source.py`），人工勾选后批量导入四表。

```bash
# 1 与既有别名比对，产出差异报告（new / changed / unchanged）
python3 scripts/diff_terminology_source.py \
--source artifacts/terminology_sources/iter_glossary_raw.tsv \
--output artifacts/terminology_sources/iter_glossary_diff.tsv

# 2 先演练，不写盘
python3 scripts/import_approved_terms.py \
--diff artifacts/terminology_sources/iter_glossary_diff.tsv \
--source ITER-glossary \
--evidence-url "https://www.iter.org/fusion-glossary" --dry-run

# 3 只导入已批准的条目（差异表里 approved 列标定的）
python3 scripts/import_approved_terms.py \
--diff artifacts/terminology_sources/iter_glossary_diff.tsv --source ITER-glossary \
--evidence-url "https://www.iter.org/fusion-glossary"

# 4 一次性全部导入（仅在整表可信时用）
python3 scripts/import_approved_terms.py --import-all \
--diff artifacts/terminology_sources/iter_glossary_diff.tsv --source ITER-glossary \
--evidence-url "https://www.iter.org/fusion-glossary"

# 5 指定分类与冲突映射
python3 scripts/import_approved_terms.py \
--diff artifacts/terminology_sources/gbt4960_diff.tsv --source GB-T-4960.9 \
--evidence-url "https://std.samr.gov.cn/" --category device \
--conflict-map artifacts/terminology_sources/conflict_map.tsv
```

导入脚本会同时写 `concepts.tsv`、`aliases.tsv`、`evidence.tsv`、`definitions.tsv`，所以导入后必须跑 `validate_registry`。`--evidence-url` 是必填项：没有出处的概念等于没有证据，第 7 章的校验会把它当成弱条目。

## 6.7 审阅节奏与三条判断标准

| 判断标准 | 阈值 | 说明 |
|---|---|---|
| 每轮新增量可审 | 一轮 ≤300 条 | 超过就调 `--min-count-zh`，否则审阅质量必然下滑 |
| 误收率 | 抽检 30 条，误收 ≤3 条（10%） | 超过说明候选定义域太宽，先去第 5 章调参 |
| 决策可回溯 | 每条决策都能指回一个 revie_pack 批次 | 决策文件按批次归档，不要反复覆盖同一个文件 |

本章产出是 `terms/` 里的人工清单与 registry 四表；这两者的字段语义在第 7 章。词表构建在第 8 章，导出在第 9 章。
