# 第 13 章 权威术语表提取与差异审校

Registry 的概念不能凭印象写。本章对应 `scripts/` 侧的六条入口：从权威来源抽词、与既有别名比对、按批准结果导入、以及 registry 自身的审计。

## 13.1 四个来源，三种处理

| 来源 | 形态 | 抽取入口 | 特点 |
|---|---|---|---|
| GB/T 4960.9 | 扫描版 PDF（中文国标） | `scripts/ocr_gbt4960.py` → `scripts/extract_gbt4960_md.py` | 需 OCR；中文术语 + 英文对应词 |
| IAEA Safety Glossary 2018 | 结构化文本 | `scripts/extract_iaea_glossary.py` | 定义可整段取；概念密度高 |
| ITER Glossary | 网页 | `scripts/fetch_iter_glossary.py` | 需联网抓取；抓完落 `artifacts/terminology_sources/` |
| 论文与报告 | Markdown | `pipeline.extract_candidates`（第 5 章） | 候选而非术语表，须经审阅 |

```bash
# 1 扫描版国标：先 OCR 再解析（两步可分开跑）
python3 scripts/ocr_gbt4960.py --ocr-only
python3 scripts/ocr_gbt4960.py --parse-only

# 2 OCR 结果转 Markdown 术语表
python3 scripts/extract_gbt4960_md.py --md artifacts/terminology_sources/gbt4960.md \
--out artifacts/terminology_sources/gbt4960_raw.tsv

# 3 IAEA 术语表抽取
python3 scripts/extract_iaea_glossary.py

# 4 ITER 术语表抓取（联网；抓完即为本地文件，后续离线可复算）
python3 scripts/fetch_iter_glossary.py
```

原则：**抓取只做一次，之后一律离线。** 抓下来的原始文件进 `artifacts/terminology_sources/`，作为证据留在本地；发布与复算不再联网。

## 13.2 差异审校：新词、变更、无变化

```bash
# 1 与既有别名比对，产出差异 TSV（new / changed / unchanged）
python3 scripts/diff_terminology_source.py \
--source artifacts/terminology_sources/iter_glossary_raw.tsv \
--output artifacts/terminology_sources/iter_glossary_diff.tsv

# 2 指定比对用的别名表（实验分支）
python3 scripts/diff_terminology_source.py \
--source artifacts/terminology_sources/gbt4960_raw.tsv \
--aliases terms/registry/aliases.tsv \
--output artifacts/terminology_sources/gbt4960_diff.tsv
```

差异表的价值在于"只审变化"：与第 6 章的审阅包同一个思路。判断标准是三条：差异表里 `unchanged` 占绝大多数（说明来源与仓库大体一致）；`changed` 行的旧值能在仓库里找到（说明比对没跑偏）；`new` 行数量与该来源规模同量级（少得离谱通常意味着解析漏了列）。

## 13.3 按批准结果导入

导入只做一次，且必须带证据。第 6.6 节给了完整命令；这里补三条判断标准：

| 判断标准 | 检查方式 |
|---|---|
| 每条导入都有出处 | `evidence.tsv` 新增行的 `source` 非空、`quote` 非空 |
| 分类不为空 | `concepts.tsv` 新增行 `category` 有值（用 `--category` 或差异表列） |
| 导入后立即校验 | `python3 -m pipeline.validate_registry` 退出码 0 |

## 13.4 Registry 审计四件套

| 脚本 | 回答什么问题 | 典型用法 |
|---|---|---|
| `registry_row_audit.py` | 行级形状是否干净（列数、空值、重复） | `python3 scripts/registry_row_audit.py --audit --expect-clean` |
| `registry_coverage_report.py` | 概念覆盖到哪些分类、哪些缺失 | `python3 scripts/registry_coverage_report.py` |
| `registry_evidence_bundle.py` | 证据包是否完整、可否对比历史 | `python3 scripts/registry_evidence_bundle.py --profile all` |
| `registry_batch_verify.py` | 批量导入后的一致性复核 | `python3 scripts/registry_batch_verify.py` |

`--expect-clean` 是给 CI 用的语义：发现形状问题就以非零退出码结束。`registry_evidence_bundle.py` 会在 `artifacts/registry-evidence/<时间戳>/` 下留快照（仓库里已有历史快照目录），用于"这条概念半年前是怎么写的"这类追溯。

## 13.5 抽样与人工校对

```bash
# 1 抽 pilot 样本（小批量，先练流程）
python3 scripts/sample_gold.py --out-dir artifacts/sample_gold --size pilot --seed 42

# 2 抽 main 样本（正式校对规模）
python3 scripts/sample_gold.py --out-dir artifacts/sample_gold --size main --seed 7
```

`--seed` 必须记录：固定种子才能复现同一批样本，也才能比较两轮校对的一致率。

## 13.6 论文侧一致性

`scripts/paper_audit.py` 用于检查稿件里出现的术语是否与 Registry 一致（口径、写法、缩写）。

```bash
# 1 审计稿件术语（输出 JSON 报告）
python3 scripts/paper_audit.py

# 2 指定注册表目录与输出路径
python3 scripts/paper_audit.py --registry-dir terms/registry --out-json artifacts/paper_audit.json
```

它回答的是"我的稿子里有没有和词表打架的写法"，不负责改写；改写建议来自第 9 章的替换规则。
