# MANUAL BRIEF — fusion-terms 用户使用说明书（写作简报）

> 读我，然后按分派写你的章。不要另起目录结构、不要改章号。
> 上游失败记录：前两批子代理 0 产出早退。因此**每写完一章立刻落盘一个文件**，写完一章算一章。

## 1 软件事实（引用时带口径）
- fusion-terms：聚变/核/等离子体工程**术语数据产品 + 生成工具链**；CalVer `vYYYY.MM.DD`（当前 v2026.11.08）；Python 3.11+；MIT；**纯命令行、无 GUI**。
- 六大场景：聚变自动翻译、双语检索、Rime/雾凇输入法词库、报告术语检查替换（Vale）、知识图谱、OCR 提取质量检查。
- 实测口径（父级 2026-11-18 实测，可直接引用）：
  - `python3 -m pipeline.validate_registry` → `registry OK: 3075 concepts, 10251 aliases, 3202 evidence rows, 6150 definitions`
  - `pytest -q` → 211 passed
  - pipeline 17 个可执行模块 + `common.py`（6880 行）；scripts 15 个（5596 行）；tests 7759 行
  - 工具链：pandoc 3.8.2.1、libreoffice、pdfinfo 可用；python-docx 1.2.0（系统 python3；**仓库 .venv 里没有**）
- 事实源文件（按需读，优先读前四份）：
  `/home/gw/opt/fusion-terms/.dsh/facts/FACTS.md`、`.dsh/facts/cli-help.txt`、
  `README.zh-CN.md`、`config.toml`、`CONTRIBUTING.md`、
  `docs/dev/01-architecture.md`、`02-pipeline.md`、`03-rime-integration.md`、`05-review-rules.md`、`07-de-ai-fier-interface-contract.md`、
  `.pre-commit-config.yaml`、`.github/workflows/ci.yml`、
  源码：`pipeline/*.py`、`terms/registry/*.tsv` 头部注释块。

## 2 铁律
- 参数名/必选性**只能**来自 `.dsh/facts/cli-help.txt`，不得凭印象补 flag。
- 数字带口径；没实测的写 `（未实测）`，**不许编数**。
- 说明书体：先"怎么做"再"为什么"；每段首句是实质信息（动作/判据/字段/数字）。
- 禁 AI 腔：不要"让我们""综上所述""值得注意的是""在当今快速发展的"；不要排比抒情；不要出现 PM 编号、内审人、待确认清单、AI/agent 字样。
- 只写 `deliverables/src/manual/part-XX.md`；不改仓库源码/配置/terms/artifacts；不 git commit；不装包。
- 可跑只读命令（`--help`、`python3 -m pipeline.validate_registry`、`pytest -q`）；**禁止**跑会写产物的命令（`build_terms`、`rime_import_safe`、`sync_to_fcitx`）。要举例就写"预期输出"，标 `（示例，未实跑）`。

## 3 章与文件对应（16 章 → 16 文件，章号固定）
| 文件 | 章 | 主题 | 必含图 |
|---|---|---|---|
| part-01.md | 第 1 章 | 引言：软件定位、六大场景、读者、版本与许可、文档约定 | fig01-architecture |
| part-02.md | 第 2 章 | 概念与数据模型：四层数据产品、人是最终裁决者、Registry 四表与四种 alias kind、专名台账 | fig03-registry-model |
| part-03.md | 第 3 章 | 快速上手 15 分钟：安装、validate/build/pytest、产物在哪、5 条速查、3 个首坑 | — |
| part-04.md | 第 4 章 | 配置参考：config.toml 逐字段表、CLI 覆盖优先级、严格 UTF-8 | — |
| part-05.md | 第 5 章 | 语料提取 extract_candidates：参数全表、TSV 字段、跨度/短语策略、exclude_globs、增量缓存、U+FFFD | fig02-pipeline-dataflow |
| part-06.md | 第 6 章 | 审阅与决策：review_pack、apply_decisions、import_approved_terms、优先级与冲突 | fig04-review-cycle |
| part-07.md | 第 7 章 | Registry 与校验：四表字段字典、concept_id 规则、校验规则清单（按报错→怎么改）、原子写 | — |
| part-08.md | 第 8 章 | 词表构建：denylist→synonyms→allowlist→EXCLUDE_FROM_IME 优先级链、build_stats 读法、"词没进词表"排查树 ≥8 分支 | — |
| part-09.md | 第 9 章 | Registry 导出：translation_dict（min_en_key_len/en2zh_short）、substitutions(forbidden 纠错)、tag_rules、query_expansions、vale、registry_exports | — |
| part-10.md | 第 10 章 | Rime/fcitx：generate_dict_yaml、rime_export、rime_import_safe（备份/回滚/userdb 锁/--no-restart）、sync_to_fcitx | fig06-rime-import |
| part-11.md | 第 11 章 | 发布与契约：release_pack、verify_release_contract、generate_manifest、ime_acceptance_pack、方式 A/B | fig05-release-contract |
| part-12.md | 第 12 章 | 质量保障：pytest 211、pre-commit validate-registry 钩子、CI、Vale、编码门、本地复现 CI | fig08-qa-ladder |
| part-13.md | 第 13 章 | 权威术语表提取与差异审校：GB/T 4960.9、IAEA、ITER、OCR、diff_terminology_source、registry 审计脚本 | — |
| part-14.md | 第 14 章 | 命令行全量参考：17 模块表格（用途/必选/常用可选/产物/退出码）+ 每模块最小示例 | fig07-cli-map |
| part-15.md | 第 15 章 | 运维与故障：≥12 条症状表（症状/根因/取证命令/处置）+ 性能与规模 | — |
| part-16.md | 第 16 章 | 贡献与附录：术语贡献 5 步、`#T-<id>` 提交约定、PR 清单、附录 A 产物清单/B 字段字典/C 错误索引/D 变更摘要 | — |

## 4 图片引用写法（路径由父级改写为绝对路径，照抄即可）
```
![图 1-1 总体架构](../figures/fig01-architecture.png)
```
图下紧跟 2–4 句"这张图说明什么"，不要只贴图。
可用文件：fig01-architecture / fig02-pipeline-dataflow / fig03-registry-model / fig04-review-cycle / fig05-release-contract / fig06-rime-import / fig07-cli-map / fig08-qa-ladder（`.png`，位于 `deliverables/figures/`）。

## 5 体量指标（整册 ≥45 页 A4，硬门槛）
- 全册汉字 ≥42000（不含代码块与表格）；每章 ≥2000 汉字；第 14、16 章 ≥2600。
- 全册表格 ≥18；命令示例 ≥60；跨章引用 ≥15（"见第 X 章"）。
- 写完在 `MANIFEST.txt` 追加一行：`part-XX.md | 标题 | 汉字数`。
