# 第 16 章 贡献流程与附录

## 16.1 术语贡献五步

```bash
# 1 建分支（一条改动一个分支，别在同一分支叠三件事）
git switch -c terms/add-divertor-target

# 2 改清单：手工精修写在托管块之外（第 6.4 节）
$EDITOR terms/allowlist_zh.txt

# 3 校验（必须在提交前跑，钩子会再跑一遍）
python3 -m pipeline.validate_registry

# 4 重建词表并核对计数
python3 -m pipeline.build_terms
python3 -c "import json;print(json.load(open('artifacts/domain_terms_build_stats.json'))['counts'])"

# 5 测试与提交（提交信息带任务号）
python3 -m pytest -q
git add terms/ artifacts/domain_terms_build_stats.json
git commit -m "terms: 补入偏滤器靶板等 3 条 (#T-5400)"
```

五步的判断标准：第 3 步退出码 0；第 4 步 `total = zh + en`；第 5 步测试全绿。任一步不绿都不要提交。

## 16.2 提交与分支约定

| 约定 | 例子 | 说明 |
|---|---|---|
| 提交信息带任务号 | `terms: ... (#T-5400)` | 与任务系统对齐；缺失时追溯困难 |
| 一条提交一件事 | 只改清单 / 只改代码 | 混合提交无法回滚 |
| 不手工改产物 | `artifacts/domain_terms.txt` 由构建产生 | 手改会在下次构建被覆盖 |
| 提交前跑校验 | `validate_registry` + `pytest` | 钩子会拦，但不要把钩子当第一道防线 |
| 不夹带未声明文件 | `git diff --stat` 只含声明范围 | 夹带是评审最常见的退件原因 |

`CHANGELOG.md` 的更新时机是发布前：把 `Unreleased` 区块的条目移到新版本号下（见附录 D）。

## 16.3 PR 检查清单

- [ ] `validate_registry` 退出码 0
- [ ] `pytest -q` 全绿（211 基线不变或增加）
- [ ] 改了清单 → 已重跑 `build_terms` 且 stats 随之更新
- [ ] 改了四表 → 已核对有无 `forbidden`／`deprecated` 混入白名单
- [ ] 提交信息带任务号
- [ ] `git diff --stat` 只含声明范围
- [ ] 未手工修改 `artifacts/` 下的产物

## 16.4 附录 A：产物清单

| 产物 | 路径 | 生成者 | 是否入库 |
|---|---|---|---|
| 最终词表 | `artifacts/domain_terms.txt` | `build_terms` | 是（发版时） |
| 构建统计 | `artifacts/domain_terms_build_stats.json` | `build_terms` | 是 |
| 候选（全量/短名单） | `artifacts/candidates_*.tsv` | `extract_candidates` | 是（可追溯） |
| 增量差 | `artifacts/extract_delta.json` | `extract_candidates --incremental` | 否 |
| 审阅包 | `artifacts/review_pack/*.tsv`、`summary.json` | `review_pack` | 是（批次留痕） |
| 翻译字典 | `artifacts/translation_dict.json` | `export_registry --translation-dict` | 是 |
| 查询扩展 | `artifacts/query_expansions.json` | `export_registry --query-expansions` | 是 |
| 标签规则 | `artifacts/tag_rules.jsonl` | `export_registry --tag-rules` | 是 |
| 替换表 | `artifacts/terminology_substitutions.tsv` | `export_registry --substitutions` | 是 |
| Vale 词表 | `artifacts/vale/accept.txt`、`reject.txt`、`terminology_substitute.yml` | `export_registry` | 是 |
| 导出汇总 | `artifacts/registry_exports.json` | `export_registry` | 是 |
| Rime 词典 | `artifacts/fusion_terms.dict.yaml` | `generate_dict_yaml` | 否 |
| 导入载荷 | `artifacts/.rime_import_<dict>.txt` | `rime_export` / `rime_import_safe` | 否 |
| 备份快照 | `artifacts/rime_backups/<快照>/` | `rime_import_safe` | 否 |
| 发布包 | `dist/fusion-terms-artifacts-<tag>.tar.gz`（+ `.sha256`） | `release_pack` | 否（发 release） |
| manifest | `dist/stage/<tag>/fusion_terms_manifest.json` | `generate_manifest` | 否（随包） |

## 16.5 附录 B：字段字典（速查）

| 表／文件 | 列或键 |
|---|---|
| `concepts.tsv` | `concept_id` `category` `preferred_zh` `preferred_en` `preferred_abbr` `status` `notes` `source` |
| `aliases.tsv` | `alias` `concept_id` `lang`(`zh,en,abbr,mixed,unknown`) `kind`(`preferred,alias,deprecated,forbidden`) `comment` |
| `evidence.tsv` | `concept_id` `source` `quote` `added_by` `added_at` |
| `definitions.tsv` | `concept_id` `lang` `definition` `source` |
| 候选 TSV | `term` `count` `examples` `files` |
| `build_stats.json` | `total` `zh` `en` `added` `removed` `synonyms_mapped` `proper_name_excluded` |
| `translation_dict.json` | `en2zh` `en2zh_short` `zh2en` |
| `query_expansions.json` | `schema_version` `alias_index` `concepts` |
| `manifest.json` | `version` `commit` `generated_at` `sha256` `counts` |
| `summary.json`（审阅包） | `baseline_dir` `inputs` `counts` `exclude_known_terms` `known_terms_excluded` `baseline_updated` |

## 16.6 附录 C：错误信息索引

| 报错片段 | 出处 | 去哪一章 |
|---|---|---|
| `registry validation failed: ... not valid UTF-8` | `validate_registry` | 7.6 / 12.5 |
| `missing or empty <表>` | `validate_registry` | 7.6 |
| `expected at least 2 columns` / `at least 4 columns` | `validate_registry` | 7.6 |
| `invalid concept_id` | `validate_registry` | 7.2 / 7.6 |
| `duplicate concept_id` | `validate_registry` | 7.6 |
| `unknown concept_id` | `validate_registry` | 7.6 |
| `invalid kind ...` | `validate_registry` | 7.3 |
| `forbidden/deprecated aliases must not appear in IME allowlists` | `validate_registry` | 7.3 / 15.1 |
| `decisions apply failed: ... must be token-only` | `apply_decisions` | 6.3 |
| userdb locked / DBus 相关 | `rime_import_safe` | 10.4 / 15.1 |
| 缺文件 / sha256 不符 / 版本不一致 | `verify_release_contract` | 11.4 |

## 16.7 附录 D：版本与变更摘要（v2026.11.08）

CalVer 策略：`vYYYY.MM.DD`，同日多次发布用 `vYYYY.MM.DD.N`。发布最小动作三步：更新 `CHANGELOG.md` 的 Unreleased 区块、跑 `compileall` + `pytest` 全绿、打 tag。

v2026.11.08（2026-11-08）真实条目摘要：

| 类别 | 条目 |
|---|---|
| 口径 | registry 3075 concepts / 10251 aliases / 3202 evidence / 6150 definitions |
| 新增 | validator 首选名一致性规则：`aliases.tsv` 的 `zh/preferred` 行必须等于该概念的 `concepts.preferred_zh`，阻止"一个概念两个中文首选名" |
| 新增 | translated-zh 缩写反向断言：`source=translated:*` 的 zh 定义不得引入 `en` 定义与 `preferred_en` 之外的缩写 |
| 新增 | IME 词表覆盖补齐：`allowlist_zh.txt` 补入 160 条 token-only 的 `preferred_zh`（205 条缺口中的合规子集；其余 45 条按政策排除——37 条专名 `EXCLUDE_FROM_IME`、3 条纯 ASCII 装置名、5 条含空格短语） |

这两条 validator 规则解释了一个常见现象：概念侧改了 `preferred_zh`，若不同步改 `aliases.tsv` 的 preferred 行，校验会直接失败。这是**故意的**——它把"两个中文首选名"这类隐性缺陷变成显性报错。

## 16.8 总结与展望：覆盖边界与后续工作

覆盖：语料提取、审阅决策、四表与校验、词表构建、导出、Rime 集成、发布契约、质量发布前检查、权威表导入、CLI 参考、排障、贡献流程。

未覆盖：上游 pdf2md 的转换质量（属另一套工具）；下游各消费方（翻译引擎、检索引擎、图谱库）的集成细节；

② 给四表加"概念间关系"（上位/下位、装置—部件），当前 registry 只有别名与证据两种边，关系图还画不出来；③ 把第 12 章的六级发布前检查前移一级：在 PR 模板里内置一个 `validate_registry` 检查清单，让"忘跑校验"这件事在提交前就被挡住。

三条都不在本次交付范围内，列在这里是为了让下一版有明确起点。
