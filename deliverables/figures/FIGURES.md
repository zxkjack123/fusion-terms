# FIGURES — 说明书配图清单（10 张，matplotlib 生成，dpi=200，白底，无图内标题）

| 文件名 | 像素 | 字节 | 非白像素 | 图注（正文用） | 结构来源 |
|---|---|---|---|---|---|
| `fig01-architecture.png` | 1839x1120 | 164KB | 63.4% | 总体架构：语料→候选→人工裁决→产物→下游，含两条边界（人是最终裁决者、运行期离线门禁） | docs/dev/01-architecture.md + README.zh-CN.md 的四层结构与下游消费 |
| `fig02-pipeline-dataflow.png` | 1839x880 | 118KB | 22.1% | 从 Markdown 语料到发布包的单向数据流，每步标注 CLI 模块名 | docs/dev/02-pipeline.md + .dsh/facts/cli-help.txt |
| `fig03-registry-model.png` | 1839x980 | 142KB | 30.2% | Registry 四表即图模型：概念节点、别名边（四种 kind）、证据边、定义属性 | terms/registry/*.tsv 头部字段注释 + pipeline/validate_registry.py:164 |
| `fig04-review-cycle.png` | 1839x980 | 124KB | 26.0% | 审定迭代循环六步与每轮判据（先高精度后扩召回） | docs/dev/05-review-rules.md + pipeline/review_pack.py |
| `fig05-release-contract.png` | 1839x940 | 119KB | 26.1% | 发布两条路径与同一套离线校验（manifest sha256 + 计数） | pipeline/release_pack.py + pipeline/verify_release_contract.py |
| `fig06-rime-import.png` | 1839x1040 | 152KB | 39.2% | Rime 安全导入：备份→写入→校验→回滚，含 --no-restart-fcitx 透传 | docs/dev/03-rime-integration.md + pipeline/rime_import_safe.py:93,167 |
| `fig07-cli-map.png` | 1839x1000 | 113KB | 4.4% | 17 个 pipeline 模块按功能分五组，标源码行数 | .dsh/facts/FACTS.md 的模块行数表 |
| `fig08-qa-ladder.png` | 1839x980 | 139KB | 36.9% | 六级门禁与其失败形态 | .pre-commit-config.yaml + .github/workflows/ci.yml |
| `fig09-registry-scale.png` | 1839x780 | 66KB | 14.8% | 四表规模与派生比值（3.33 / 2.00 / 1.04） | pipeline.validate_registry 实测 2026-11-18 |
| `fig10-build-funnel.png` | 1839x780 | 76KB | 20.5% | 最终词表构成（zh 3904 + en 2626 = 6530）与构建期调整 | artifacts/domain_terms_build_stats.json |

生成脚本：`deliverables/figures/build_figures.py`（可复跑；中文字体 `/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc`）。
语义配色固定：数据=蓝 `#1f4e79`、人工裁决=橙 `#b4611a`、门禁=绿 `#2e6b4f`、风险/回滚=红 `#8c2f2f`。
自检：全部图片墨迹覆盖率 22%–63%，无空白图；文字与线条目视复核过（fig01/fig06/fig09 三张改版后才通过）。
