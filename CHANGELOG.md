# Changelog

本项目的变更记录与版本策略。

## 版本策略（CalVer）

- 采用 **CalVer**（日历版本）：`vYYYY.MM.DD`。
- 若同一天需要多次发布：`vYYYY.MM.DD.N`（从 1 开始递增）。
- “发布（release）”的最小动作：
  1) 更新本文件的 *Unreleased* 区块（把条目移动到新版本号下）。
  2) 确保质量门禁全绿：`python -m compileall` + `pytest`。
  3) 打 Git tag：`vYYYY.MM.DD`（或 `vYYYY.MM.DD.N`）。

> 说明：导出产物中的 `schema_version`（例如 `*_build_stats.json`、registry 导出 manifest 等）用于 **数据格式/兼容性**；它与项目的 CalVer tag 不同维度，按需要独立演进。

## Unreleased

### Added

- scripts/collector：修复 `registry_status()` 残余失效——可接受 alias 不再误标 `alias(deprecated/forbidden)`，明确返回 `已为 alias`；查询原/建议写法时去首尾空白；`promote_approved_candidates` 对 `已为 alias` 视为已在库跳过；定向测试 50 passed，4 个语义变异全 KILLED。 #T-6471
- docs：新增术语候选周期报告 2026-12-27（第 5 期）——窗口内采集 2898 会话 / 14 办公文档，过滤后 5 条候选，全部为 2026-12-24 重复（B 2 / C 3，A 0），未改动 registry。 #T-6471
- definitions/review：用户裁决 MHD 口径采用库内首选「磁流体力学」，7 行定义（1011/1128/1164/1177/1179/1186/1270）统一，并刷新 1186 的 `扰动` 语境豁免；review 7→0、strict 0。 #T-6929
- definitions/review：review 队列第 3 批——14 行定义改正（锯齿振荡、该回路、粉尘产生机制、磁化惯性聚变、离子注入、可用率、壁处理、维护窗口、模块化线圈、换热器、择优溅射等），77 条合法语境豁免；review 100→7，剩余 7 条均为「磁流体动力学」口径组；strict 0。 #T-6929
- definitions/review：review 队列第 2 批——36 行定义改正（等离子体、真空室、中心螺管、内输运垒、三角形变、低杂波、电流猝灭、窗口插件等），34 条合法语境豁免；review 176→100、strict 0。 #T-6929
- definitions/review：处理 review 队列第 1 批高频 6 组（扰动/回收/热流/间隙/穿透/供电，85 条命中）：热流 11 条改定义为「热流密度」，其余 74 条登记 73 条子句级语境豁免；review 261→176、strict 0。 #T-6196
- definitions/registry：处理 #6196 最后 6 条 strict：6 行定义改用首选词（输运垒、同步辐射、磁流体力学、热流密度、燃料丸）；并纠正两条方向写反的判废——`parametric-instability` 首选改为 GB/T 的「参量不稳定性」（「参数不稳定性」降 alias），`fuel-pellet` 首选改为 GB/T 的「燃料丸」（「燃料芯块」降 deprecated 并为其裂变义加语境豁免，「燃料弹丸」转 alias）；strict 6→0、review 262。 #T-6196
- definitions：按用户批准把 5 行定义中 6 处过程义「中性束注入」统一为 preferred「中性粒子束注入」，保留「中性束注入器」装置名；strict 从 10 降到 6。新增 `docs/notes/术语候选周期报告-2026-12-24.md`（11 条候选分诊：B 7 / C 4，无 A 档新增）。 #T-6196 #T-6471
- cli：`fusion-term-lint` 取得可执行权限并安装到 `~/.local/bin/fusion-term-lint`（系统 PATH 软链）；`pipeline/term_lint.py` 新增 `merge_substitutions`——每次运行从 registry 现读术语，派生 substitutions 表只补建议、不能复活已删除词（防止陈旧产物报错）；新增 2 条回归测试（陈旧 substitutions、可执行入口/异目录运行）。 #T-6196
- terms：按用户裁决将 `gyro-bohm-scaling` 首选中文由「旋回Bohm标度」改为「回旋玻姆标度」，旧写法降为 forbidden，「回旋Bohm标度」转为 alias，定义/白名单/导出件同步。 #T-6196
- terms：按用户裁决将 `wetted-area` 首选中文由「湿润面积」改为「润湿面积」，旧词降为 deprecated，同步 allowlist/导出件；定义 4585 采用新首选词。 #T-6196
- definitions/scope：按四家族审阅方案处理 74 条定义严格错误——修正 22 条高共识措辞（端口塞→窗口插件、三角度→三角形变、等效剂量→当量剂量、真空容器→真空室等），`scope_exceptions.tsv` 扩到 44 条窄语境，strict 从 74 降到 11；剩余 11 条为 GB/T/IAEA 引文或领域口径挂起项。 #T-6196
- scanner：`pipeline/term_lint.py` 新增上下文作用域判定——`terms/registry/scope_exceptions.tsv` 登记合法复合词（热流密度、封闭磁面、中性束注入器等）直接豁免；未登记的粘连复合词降为 `scope_decision="review"` 人工复核；仅独立出现时保持 `strict`。新增 `scripts/audit_definition_terms.py` 对定义表输出 strict/review 清单；不修改 aliases.tsv 列结构。 #T-6196
- registry：2026-12-24 按用户裁定将 `separatrix-power` 中文首选名由「过圈功率」改为「分界面功率」（与上位概念 `separatrix` 的「分界面」构词一致），「过圈功率」保留为别名；同批确认 `diamagnetic-stored-energy`、`estimated-loss-power`、`taudia` 三条首选名不变。定义措辞同步为「穿过分界面的功率」，公式与 P_rad 口径未变。审阅由 Kimi/Qwen/Claude 三家族完成。 #T-6764
- registry / tooling：2026-12-24 清理规则债：明确英文 allowlist 短语名口径并补齐 807 条 hyphenated concept id（跳过 deprecated `port-plugs`）；回填 106 条中文首选词到 `allowlist_zh` 并修正空/短语 `preferred_zh` 与 deprecated 概念的门禁判定；采集器 `registry_status` 同时查询建议写法 `right` 并增加领域闸（保留全量明细，统计过滤行数）；修正 2 条定义中把过程写成 deprecated「中性束注入」的用法。审阅由 Kimi/Qwen/Claude 三家族完成，GLM 审阅失败记入裁定记录。明细见[规则债修复裁定记录](docs/notes/规则债修复裁定记录-20261224.md)。#T-6442 #T-6471 #T-6196
- registry：2026-12-24 明确 VDS/ADS 命名分工：`atmosphere-detritiation-system` 的 preferred 保持「厂房去氚系统 / ADS」（依 ITER EBH），项目侧（tritium-cycle）沿用「通风除氚系统（VDS）」；VDS/通风除氚系统等继续保留为 alias，并在 notes 记录项目口径。明细见[命名对齐说明](docs/notes/通风除氚系统与厂房去氚系统命名对齐-20261224.md)。#T-6764
- registry：2026-12-23 补「渗透器」上位概念 `permeator`（渗透器 / permeator，device），并将 `front-end-permeator`（前端渗透器）标注为其下位概念；复核「年均供料速率」后不并入 `fueling-rate`（项目派生指标，口径不同）。明细见[渗透器上下位补充记录](docs/notes/聚变术语补充-渗透器上下位-20261223.md)。#T-6764
- registry：2026-12-23 按氚燃料循环下一批候选与四家族模型审阅裁定入库 **8 个概念**：`three-level-containment`（三级包容/3LC）、`off-pulse-period`（脉冲间隙）、`separation-factor`（分离因子）、`final-clean-up`（终端净化单元/FCU）、`front-end-permeator`（前端渗透器）、`impurity-processing`（杂质处理）、`tritium-loss-fraction`（不可回收氚损失份额/R_loss）、`direct-internal-recycling-ratio`（直接内循环比/DIR）。同批将 VDS/通风除氚系统并入既有 `atmosphere-detritiation-system`，平均停留时间/MRT 并入 `tritium-processing-time`，氚衰变常数并入 `decay-constant`；共补 44 条别名。明细见[氚燃料循环裁定记录](docs/notes/聚变术语下一批（氚燃料循环）裁定记录-20261223.md)。#T-6764
- registry：2026-12-23 清理遗留项：新增 `stellarator-symmetry`（仿星器对称性，按 Landreman §12.3 定义）与 `divertor-primary-heat-transfer-system`（偏滤器一回路传热系统 / DV PHTS，据 ITER RPrS）；给 `poloidal-flux` 补 `poloidal flux linkage`/`极向磁链` alias（不另立概念）；将 `beyond design basis accident` alias 从 `beyond-design-basis-event` 移至 `beyond-design-basis-accidents`，并保留 `BDBA` 在该事故条。明细见[遗留项清理记录](docs/notes/聚变术语遗留项清理-20261223.md)。#T-6764
- registry：2026-12-23 按「机-堆」跨域/事故分析下一批候选与四家族模型审阅裁定入库 **6 个概念**：`tritiated-water`（含氚水）、`activated-dust`（活化粉尘）、`aerosol`（气溶胶）、`pui`（场内应急计划）、`orsec`（ORSEC 计划）、`release-fraction`（释放份额）。同批补 30 条别名：`真空室破损`/`vacuum vessel breach` 并入 `loss-of-vacuum-accident`；`粉尘再悬浮`/`dust resuspension`/`dust mobilization` 并入 `dust-transport`；`BDBA` 挂 `beyond-design-basis-accidents`；`水载旁路释放` 并入 `wet-bypass`；`应急计划` 补 `emergency-plan` 的 zh preferred 行。明细见[机-堆裁定记录](docs/notes/聚变术语下一批（机-堆跨域）裁定记录-20261223.md)与[缺口清单](docs/notes/机-堆跨域术语缺口清单-20261223.md)。#T-6764
- registry：2026-12-23 按下一批候选审阅与四家族模型审阅裁定入库 **8 个概念**：硼烷同系物 `triborane-7`（丙硼烷(7)）、`tetraborane-10`（丁硼烷(10)）、`pentaborane-9`（戊硼烷(9)）、`decaborane-14`（癸硼烷(14)）；聚变术语 `exb-shear`（E×B剪切）、`shear-flow`（剪切流）、`slowing-down`（慢化）、`molten-salt`（熔盐）。同批新增 46 条别名：`三硼烷`/`四硼烷`/`五硼烷`/`十硼烷`/`十硼氢` 入 forbidden（与「二硼烷」同口径，ICSC 别名事实写入注释）；`拾取线圈`/`pickup coil` 并入 `magnetic-probe`；`科技咨询委员会`/`理事会科技咨询委员会` 并入 `stac`；`itpea` preferred_zh 改为「国际托卡马克物理与工程活动」，「ITPEA组织」降为 alias；`slowing-down-time` preferred_zh「滑脱时间」误译改为「慢化时间」，「滑脱时间」deprecated、「减速时间」forbidden 注释同步改正（allowlist 同步）。明细见[下一批裁定记录](docs/notes/聚变术语下一批裁定记录-20261223.md)。#T-6764
- registry：2026-12-23 按第 3 期候选调研第二批入库 **9 个概念**（中子反射层、占空比、抽气流量、流导、螺旋堆、极向旋转、随机性、X点靶板辐射器/XPTR、贯穿件），并补别名 `blob`/`团块`→filament、`magnet quench`/`磁体失超`→quench、`X点辐射器`→x-point-radiator；`levelized cost of electricity`/`平准化度电成本` 并入既有 `levelized-cost`（已有 LCOE）；同批新增 12 条直译 forbidden（丢失锥、通过粒子、主循环、次级循环、盾块、生物盾、责任周期、能力因子、用过的燃料、地质处理、再处理、面向等离子体组件）。#T-6764
- registry：按 2026-12-23 用户指正，中文稿中 `diborane` 统一写「乙硼烷」；「二硼烷」加入本库禁用写法。ICSC 0432 同时收录后者为别名，本条是行文约定。见[审校笔记](docs/notes/乙硼烷与聚变成分误译-20261223.md)。
- registry：2026-12-22 按用户指令将 2026-12-21 周期报告 A 档 2 条 `gas-injection-system`（气体注入系统 / GIS）与 `nuclide`（核素 / nuclide）入库；审阅并落库 ITER Engineering Basis Handbook Vol.1 八批术语（PM #6824/#6825/#6826/#6827/#6828/#6831/#6832/#6838）：新增 59 个 EBH 概念（工程基准手册、停工待检点、配置控制、装置分解结构、设计变更/项目变更请求、设计验证与确认、设计评审、技术规格书、研究运行开始、系统需求、集成产品团队、项目基线、变更控制委员会、托卡马克综合设施、核安全、ASN、INB、ITER文档管理、ITER管理与质量计划、屏蔽包层、装配大厅、中性束注入器、设计集成、不符合项、第一壁铠装、紧凑型仿星器、平面线圈、螺旋线圈、电流共享温度、卡匣盒体、设计验证、公众咨询、系统集成、示范聚变堆、ITER协定、详细设计、装置系统、质量管理、中子辐照、采购分担、等离子体诊断、除氚系统、ITER理事会、STAC、MAC、线圈绕制、低温系统、环境影响、设立法令、真空室压力抑制系统、项目要求、机器总装、ITER协作平台、JCT、FEAT、接口单、压力抑制、技术咨询委员会），并入既有概念 20 条（IVC、DA、PA、CM、Monoblock、EDA/CDA、LH/EC/IC/惯性约束、氚渗透、核许可、纠正措施、Breeder Blanket、NBTF、QC、Radiological Zoning、Manufacturing Readiness、D-T Operation 等）并补别名/证据；13 条不入库（FDR/CDR 评审节点缩写、通用项目管理/IT 词、Seismic 通用形容词、Concession 证据不足等，理由见报告）。同步 allowlist、proper-name ledger、`artifacts/terminology_sources/iter_ebh_vol1_review_2026-12-22.tsv` 与 `artifacts/translation_dict.json`。明细见 `docs/notes/ITER工程基准手册术语审阅与入库-2026-12-22.md`。
- registry：2026-12-21 按第 3 期候选调研第一批入库 **20 个概念**（极向/环向磁通、间歇性、ELM起搏、脱靶窗口、辐射幔、交换模、理想/电阻扭曲模、极化漂移、经典输运、新经典电导率、投掷角、投掷角散射、碰撞算子、偏振仪、减速场能量分析仪、发射探针、活化诊断、氦滞留），各配中英定义、preferred/别名与 evidence；同批将 20 条直译写法加入 `forbidden`（核融合、当前驱动、中性梁注入、壁条件、原子护套等）。明细见 `docs/notes/聚变术语候选调研-2026-12-21.md`。#T-6764
- registry：2026-12-20 从 pB-Fuel-Cycle 与新奥（ENN）沟通语料补 18 个概念 / 57 条别名 / 36 条定义 / 19 条证据：`axuv`、`hcn-interferometer`、`gitr`、`heat`、`ascot5`、`rustbca`、`xolotl`、`freegs`、`torax`、`ehl-2`（和龙二号装置）、`diborane`（乙硼烷）、`nuclear-reaction-analysis`（核反应分析）、`diamagnetic-stored-energy`（抗磁储能 W_dia）、`estimated-loss-power`（损失功率 PL）、`separatrix-power`（过圈功率 P_sep）、`taudia`、`pburn`、`line-integrated-density`；`exl-50u` 补 `玄龙-50U`/`玄龙50U` 中文名别名。明细见 `docs/notes/与新奥沟通术语补充-2026-12-20.md`。
- registry：2026-12-20 新增概念 `cross-section-view`（截面图 / cross-sectional view）——几何模型输出的平面截面视图，不指核反应截面；`切片`、`切片图` 入 forbidden 替换（建议→截面图），`剖视图` 记 alias；evidence 记 2026-12-20 用户指正（几何图不称「切片」；x-y 截面 z 值须与 BEST 数据提取楼层一致）。重新导出 `artifacts/terminology_substitutions.tsv` 与 `artifacts/translation_dict.json`。
- registry：2026-12-10 待裁定清单（P1–P5、N1/N3/N6）落库——P1 统一到「脱附」（`激光诱导脱附光谱` 升 preferred，
  `allowlist_zh.txt` 同步）；P3 补 `贝可` 别名（GB 3100-1993 规范简称）；P4 `thomson-scattering` 补 `preferred_zh=汤姆逊散射`；
  P5 `清解 → 清洁解控` 进替换表；新增 6 概念：`wet-bypass`、`integral-dose`、`latent-failure`、`activated-failure`、
  `rprs`、`ppi`（含中英定义与证据行，证据 `added_by=lead`、`added_at=2026-12-18`）；N2/N4/N5 否决记入
  `docs/notes/术语候选否决记录-2026-12-18.md`。#T-6653
- registry：2026-12-15 裁决批次——SDDR 中文正名「停机剂量率」、`port-plug` 正名「窗口插件」、A 档 6 条
  （`data-card` / `shield-block` / `specular-reflecting-surface` / `neutron-emission-tomography` /
  `sector-truncation-artifact` / `stochastic-orbit`）与 pB-Fuel-Cycle 3 条入库。
- `fusion-term-lint`：新增确定性术语检查 CLI（`scripts/fusion_term_lint.py` + `pipeline/term_lint.py`）。
  只读 `terms/registry/aliases.tsv` 与 `artifacts/terminology_substitutions.tsv`，可选 `--profile`
  （`terms/profiles/<name>.yaml`）与 `--audience internal|external`，输出 `fusion-term-lint/v1`
  结构化 JSON findings（term/rule/suggestion/concept_id/source/scope/severity/line/column/snippet）。
  误报防护四项：行内代码、围栏代码块、文件名 token、registry 已知好词的长串遮蔽（`ITER 记账单位`
  不会因 `记账` 报警）。新增 `terms/profiles/pB-Fuel-Cycle.yaml`（覆盖 记账/等离子体守恒/氢坍缩）与
  `tests/fixtures/term_lint/` 三份样本、`tests/test_fusion_term_lint.py`（25 条）（来源 PM #6653）。
- registry：从 Fitzpatrick《Tearing Mode Dynamics in Tokamak Plasmas》中英对照本的术语表
  导入 **30** 个撕裂模/磁流体稳定性概念（岛宽、岛半宽、已重联磁通、磁扩散率、临界稳定、
  本征值/本征函数、径向模方程、撕裂层、撕裂稳定性指数 Δ′、极向/环向模数、电流片、离子声速、
  电阻壁/导体壁、反馈稳定、撕裂模方程、Rutherford 方程、准线性、种子岛、极化电流、
  抗磁漂移频率、黏性、无碰撞、饱和、托卡马克平衡、边界层、波数），
  新增 61 条别名与 29 条证据行；源标识 `FITZPATRICK-tearing-book`（来源 PM #6179）。
  差分清单留档：`artifacts/terminology_sources/fitzpatrick_tearing_book_diff.tsv`。
  `阿尔芬速度` 不另立概念——GB/T-4960.9 已有 `alfven-velocity`，只补 `Alfvén speed` 英文别名。
- `pipeline/validate_registry.py`：源前缀白名单增加 `FITZPATRICK-`（外部书籍术语来源）。
- registry：以 Campbell 2025《Nucl. Fusion 65 093002》中译本为语料探针反查，落库 **97 个概念**
  （输运/通量/无量纲数/诊断/方程面族内基础成员缺口）**+ 323 条别名 + 239 条定义**（中英各 97 条，
  另含撕裂模批次定义）。语料里的错误写法按政策降为 `deprecated` 而非 `alias`，不冒充规范译名。
  来源标识 `corpus` / `Campbell2025-NF65-093002-ch1-zh`（来源 PM #6184 / #6185）；批次说明
  `docs/notes/术语入库批次-2026-12-02-T6184-T6185.md`。
- registry：`rational-surface` 拆为 `有理面` / `共振面`（`resonant-surface`），并补 7 个 P0 概念与
  5 条别名（来源 PM #6194）。此前一个 id 同时承担两种物理，导出侧无法区分。
- `scripts/collect_terminology_signals.py`：会话日志与 office 文档的术语信号采集器。只做线索收集、
  不做候选推荐——输出四件（`术语候选待审.tsv` / `候选明细全量.tsv` / `采集统计.json` / `采集说明.md`），
  `degraded` 与 `truncated` 是常态而非故障。定时入口每周一 12:00，窗口 8 天。
- `scripts/promote_approved_candidates.py`：把 `审核结论` 列已填的行转成 `import_approved_terms.py`
  可吃的批次，空表与全否决一律拦下（不产生空批次）。**不替用户填结论、不自己跑入库**。
- 两者合计 49 项测试（`tests/test_collect_terminology_signals.py`、`tests/test_promote_approved_candidates.py`）。

### Changed

- `scripts/import_approved_terms.py`：新增审核结论→registry 的导入通道与 `deprecated` 落点，
  空表/全否决一律拦下（+279 行测试覆盖）。
- `scripts/registry_batch_verify.py`：批次核验增加来源列与证据行一致性检查。

### Fixed

- registry：`ceramic-breeders` preferred_zh「陶瓷：增殖层」改「陶瓷增殖层」（`陶瓷增殖剂` 仍归 `ceramic-breeder`；2026-12-21 用户确认无冒号）；port 类术语统一用「窗口」：`port-cell`→窗口室、`upper-port`→上窗口、`diagnostic-port`→诊断窗口、`equatorial-port-extension`→赤道窗口延伸、`port-axis-direction`→窗口轴向，旧写法转 forbidden/deprecated，定义与 allowlist 同步。#T-6764
- registry：`plasma-radiation` 的 zh 定义中「符合辐射」改为「复合辐射」（GB/T 4960.9—2013 2.1.228 原文错字；同标准 2.1.250 为「复合辐射 recombination radiation」）；`符合辐射` 进入 `recombination-radiation` 的 forbidden，防再误用。#T-6764
- registry：`low-field-side` 的 preferred_zh 由「低能磁场区」改为「低场侧」（GB/T 定名保留为 alias，补 LFS）；`bremsstrahlung` 正字改为「轫致辐射」（原「韧致辐射 forbidden」行改「韧致辐射 deprecated」），定义与 allowlist 同步。#T-6764
- `fusion-term-lint`：英文坏词改为大小写不敏感匹配（46/54 条英文坏词首字母小写，句首大写原本漏报）；
  ≤2 字中文坏词不再给 error、降为 warning（无上下文，如「扰动」在一般物理语境属正常用词）。
- `fusion-term-lint`：registry 好词遮蔽同步改为 ASCII 大小写不敏感；新增 3 条单测。
- （待发布）

## v2026.11.08

2026-11-08 · 物理溅射归属修正 + W1 语义缺陷修复 + validator 首选名/缩写护栏；registry **3075 concepts / 10251 aliases / 3202 evidence / 6150 definitions**

### Added

- **validator 首选名一致性规则**（`#T-5315`）：`aliases.tsv` 的 `zh/preferred` 行必须等于该概念的 `concepts.preferred_zh`（概念侧为空时跳过），阻止「一个概念两个中文首选名」类缺陷重现。
- **translated-zh 缩写反向断言**（`#T-5315`）：`source=translated:*` 的 zh 定义不得引入 `en` 定义与 `concepts.preferred_en` 之外的缩写（此前该门禁只存在于一次性 `/tmp` 脚本且为单向）。
- **IME 词表覆盖补齐**（`#T-5290`）：`terms/allowlist_zh.txt` 补入 **160** 条 token-only 的 `preferred_zh`（205 条缺口中的合规子集；其余 45 条按政策排除：37 条专名 `EXCLUDE_FROM_IME`、3 条纯 ASCII 装置名、5 条含空格短语）。

### Changed

- **`物理溅射产额` / `物理溅射率` / `physical sputtering yield` 改指 `sputtering-yield`**（`#T-5322`）：与「溅射」家族（溅射产额/溅射率/溅射系数…）对齐；写作门禁的替换目标与中英词典同步修正。
- **计划库治理**：归档 19 份已完成/被取代计划；`terminology-coverage-and-definition-quality`（M1–M4 全绿）与 `5072` 收口；`5184` 修复计划入库归档。

### Fixed

- **M3 A′**（`#T-5257`）：`物理溅射` 从 `sputtering` 的 alias 迁为 `physical-sputtering` 的 zh preferred；重建全部发布投影。
- **M1 D1–D9**（`#T-5259`）：`turbulent-transport`、`debye-shielding`、`rupture-disc`、`nuclide-inventory`（`核素产额`→`核素存量`）、`lawson-criterion`、`plasma-termination`（并入 `plasma-shutdown`）六项已修；`poloidal-field-coil`、`pfirsch-schlueter-regime`、`nuclear-fusion` 三项以 `UNDECIDABLE` 书面归档（阻断在授权边界之外）。
- **O-6 祖父名单清零**（`#T-5326`）：删除 5 条「一概念两个 zh preferred」重复声明（同义形式保留为 `alias`），validator 的豁免机制随之移除。
- **`bolometry/bolometer`** 重复别名行删除（`#T-5332`）。

## v2026.10.30

2026-10-30 · 专名台账 + 机械门禁；IME 词表 6378 → **6375**（移除 3 条拉丁专名串），覆盖率口径更正为 **98.54%**

### Added

- **专名台账与机械门禁**（`#T-5110`）：
  - `terms/proper_names.txt` —— registry 中全部 `company` / `organization` /
    `facility` 类的 `preferred_zh` / `preferred_en` 逐条登记，分为
    `EXCLUDE_FROM_IME`（**83** 条）与 `ALLOW_IN_IME`（**9** 条中文机构名，逐条写明保留理由）两段。
  - `pipeline/proper_names.py` —— 台账解析 + 6 项一致性检查
    （`LEDGER_MISSING_ENTRY` / `LEDGER_UNKNOWN_ENTRY` / `LEDGER_SECTION_OVERLAP` /
    `WORDLIST_LEAK` / `ALLOW_NOT_IN_ALLOWLIST` / `ALLOW_NOT_IN_WORDLIST`），
    `--self-test` 自带正反样例。
  - `scripts/check_proper_names_ledger.py` —— 门禁 CLI（exit 0 通过 / 1 违规 /
    2 输入错误），已接入 `pipeline.release_pack` 第 1b 步：台账与词表不一致时发布会直接失败。
  - `tests/test_proper_names_ledger.py` —— 11 个用例：台账应用、`--no-exclude-file`、
    同义词目标侧排除、6 类违规、release 阻断、仓库数据级校验。

### Changed

- `pipeline.build_terms`（`#T-5110`）—— 新增 `--exclude-file` / `--no-exclude-file`；
  默认读取 `<terms-dir>/proper_names.txt` 的 `EXCLUDE_FROM_IME` 段，在 denylist / synonyms
  归一**之后**做整串精确排除，同义词目标侧同样受限（别名无法把被排除的首选形式带回词表）。
  build stats 新增 `proper_name_exclude_file`、`counts.proper_name_excluded`、
  `proper_name_excluded_terms`。
- `pipeline.release_pack`（`#T-5110`）—— 发布包新增 `terms/proper_names.txt` 源文件；
  构建后强制执行台账门禁。
- **IME 词表 6378 → 6375**（`#T-5110`）—— 实际移除 `ENN`、`EUROfusion`、`ICRP`
  三条拉丁专名串；其余 80 条台账条目为多词英文或未进入 allowlist，天然不命中词表。
  9 条中文机构名（新奥 / 欧洲聚变能组织 / 聚变能源机构 / 等离子体物理研究所 /
  联邦聚变系统 / 通用原子能 / 国际原子能机构 / 马克斯·普朗克等离子体物理研究所 /
  核工业西南物理研究院）按裁决保留。

### Fixed

- **覆盖率口径更正**（`#T-5110`）—— `registry_coverage_report` 由
  covered 3032 / uncovered 44 / **98.57%** → covered **3031** / uncovered **45** /
  **98.54%**。唯一原因是 `ICRP` 此前仅靠拉丁串命中而计入 covered，现进入
  `proper_excluded`（36 条 = organization 8 / company 25 / facility 3；另 9 条为 W2 denylist）。
  **此前"排除专名后覆盖率不变"的判断有误，以本行为准。**
- **provenance 更正**（`#T-5110`）—— 触发本台账的 12 条专名串来自批量 alias 同步
  （`5f3a808` 2026-03-19 一次同步 +561 zh / +573 en，`d0bfe48` 2026-04-04 补 `ICRP`），
  **不是**逐条人工裁决。

## v2026.10.29

2026-10-29 · 术语覆盖率 98.57%（47.11% → 98.57%）、W3a 854 个中文首选名、IME 词表 6378 条

### Added

- **Registry 数据质量工具链**（`#T-4973`）：`scripts/registry_coverage_report.py`（覆盖率口径固化；输出 W1/W2/W3 工作集与总覆盖率）、`scripts/registry_row_audit.py`（结构审计：畸形列 / 错位行 / 6 列行 / evidence 列数 / zh 占位污染 / 套话计数，双门禁剖面 `--expect-clean` 与 `--expect-clean-all`）、`scripts/registry_batch_verify.py`（批次机械门禁；当前 `--self-test` 实测 **27/27**，PM 5072 修复漂移并新增 evidence 模式断言）。
- **W3a 中文首选名与 IME 词表覆盖**（`#T-4973`）：854/854 个 `preferred_zh` 已写入并通过命名门禁；812 条中文名与 664 个英文短语 concept_id 已按用户授权分 43 批进入 allowlist；`domain_terms.txt` **6378** 条，覆盖率 **98.57%**。121 条 1–2 字短词保留为已裁决 known-issue，后续做误召回评估；747 条占位释义（431 翻译 + 316 交叉引用按方案甲补 `见 X。`）与 854 条 evidence quote 已由 PM 5072 补齐。
- **工作集与依据文件**（`#T-4973`）：`.github/plans/t4973-batches/` —— 112 个批文件 + 5 个集合清单 + README，附映射表 `category-map-shift99.tsv`、`category-map-sixcol80.tsv` 与依据文件 `names-basis-t0_6.tsv`、`defs-basis-t0_7.tsv`。
- **门禁 RED→GREEN 可复跑记录**（`#T-4973`）：`.github/plans/t4973-batches/red-green.md`（含受控对比：旧 validator 对三类畸形语料静默通过 exit 0，加严后 exit 1）。
- **严格结构门禁**（`#T-4973`）：`pipeline/validate_registry.py` 新增 16 类 `category` 白名单，以及 concepts 恰 8 列 / evidence 恰 5 列的列数断言；配套 3 个真实语料锚定用例（`tests/test_registry_validator.py` 共 15 用例）与 2 个 history fixture。
- **只读校验证据打包**（`#T-4973`）：`scripts/registry_evidence_bundle.py`（`--profile {w0,all}` / `--compare` / `--reuse <bundle>`）把 registry 机械校验的输入、快照哈希、证据哈希与比对结果落成机器本地 bundle，复用前校验执行指纹与全部哈希；缺失证据文件显式拒绝。配套 `tests/test_registry_evidence_bundle.py`（指纹漂移 / 篡改 / 缺失 / w0-vs-all 范围 / 比对失败）。产物目录 `artifacts/registry-evidence/` 按 `.gitignore` 仅保留 `README.md`，历史 bundle 只作留档、不声明为当前验收证据。证据哈希只发现意外改动，不证明作者身份，**不替代**双语语义复核。

### Changed

- **导出链全量重建**（`#T-4973`）：`translation_dict.json` 中值为 `'en'` 的占位条目 **166 → 0**；`query_expansions.json` 非 ASCII `category` **99 → 0**；`tag_rules.jsonl` 非 16 类 `category` **720 → 0**；`domain_terms.txt` 恒为 **3462** 条。
- **`--expect-clean` 门禁剖面**（`#T-4973`）：收敛为 W0 结构门禁（与计划 Phase 0 完成定义一致），新增 `--expect-clean-all` 覆盖含定义质量指标的全集；`--audit` 报告的指标集不变，未削弱任何检查。

### Fixed

- **179 行畸形 concept 行**（`#T-4973`）：99 行 `category` 左移（`bad_category 99 → 0`）与 80 行 6 列（丢失 `category`/`status`/`source`；`malformed_cols 80 → 0`）全部修复为 8 列规范行；`concept_ids_sha256` 修复前后逐字一致（`c1c4e359…`），证明未增删任何 concept。
- **80 行丢失的 `preferred_zh`**（`#T-4973`）：按 `aliases.tsv` 中既有的 `lang=zh kind=preferred` 别名逐字回填（80/80 一致）。
- **48 条 zh 释义语言标签占位**（`#T-4973`）：字面 `指“en”` 占位内容全部改写（计数 48 → 0），来源标记为仓内依据（`corpus`）。
- **`evidence.tsv` 列结构污染**（`#T-4973`）：**429 行**归一为 5 列（213 行 4 列 + 2 行 2 列 + 214 行 `source` 列粘连）；66 个 domain 标签保留入 `quote` 列；粘连来源计数 427 → 0。


## v2026.10.25

### Added

- **辐射防护/屏蔽度量术语**：`half-value-layer`（半值层，HVL）、`tenth-value-layer`（十分之一值层，TVL）—— 补齐 `expand-terminology-coverage` 计划最后 2 个未落地概念。含 12 条别名（缩写、连字符/非连字符变体、同义短语）+ 双语定义 + 可溯源证据（Wikipedia Half-value layer 条目，HTTP 200 实测）；同步进入 `translation_dict.json` 与 IME 词表输入。
- **CATE / ACP 源项与输运系数术语**（`#T-4486`）：新增 10 个概念（`cate`、`pactole`、`pactiter`、`tract`、`oscar`、`acp-source-term`、`acp-deposition-coefficient`、`acp-erosion-coefficient`、`dissolution-precipitation-coefficient`、`acp-filter-model`）+ 25 条别名 + 10 条证据行。
- 计划文档：新增 `fix-rime-mixed-term-encoding` 执行计划（#2825）；README 拆分为英文（默认）与中文（`README.zh-CN.md`）双版本。

### Changed

- **开源发布**：新增 MIT `LICENSE`（Copyright (c) 2026 Xiaokang Zhang）；清理机器本地状态（`traces/`、smoke baselines）并脱敏内部路径；确认 IME 验收并归档已完成计划（#2825）。
- **下游产物全量重建**：`translation_dict.json`（en2zh 3825 / zh2en 3221）、`domain_terms.txt`（**3462** terms，含 batch 87–90 氚安全/包容术语）、fcitx/Rime 词表同步到本机。
- Registry 规模：**3076** concepts、**10249** aliases、**3168** evidence rows、**6132** definitions。

### Fixed

- **CI 连续红灯（run #39–#42，自 2026-08-12 起）**：`requirements-dev.txt` 声明 `ruff>=0.15.0` 无上界，而 ruff ≥0.16 起会重排 Markdown 内的 fenced code block；CI 装到 0.17.2 后 `Ruff format check` 在 3 个 Python 版本上全部失败（本地 0.15.0 仍绿）。已固定 `ruff==0.17.2`（与 pre-commit `ruff-pre-commit` rev 同步）并重排受影响的 3 份计划文档。
- Rime 导出混排词过滤（`pipeline/rime_export.py`）+ `rime_import_safe` 复用该过滤（#2825）。
- 恢复被开源清理误删的 extract 回归基线（`artifacts/_smoke_run/*.tsv`）。

## v2026.08.12

### Added

- **氚安全/包容术语 batch 90**：新增 26 组中英术语，覆盖级包容体系（三级/二级/一级）、氚安全核心概念（静态/动态/负压包容、事故释放、源项评估、剂量评估、缓解、防氚涂层、渗透降低因子 PRF）、去氚工艺（手套箱去氚、氚废气/废水处理、职业照射）
- synonyms: 废弃术语映射（三层围包→三级包容、二层围包→二级包容、一层围包→一级包容、3-Loop-Confinement→3-Level-Confinement、containment→confinement 标准化）
- denylist: 禁用旧术语（三层围包、二层围包、一层围包、3-Loop-Confinement）

### Changed

### Fixed

## v2026.04.17

### Added

- **COOL / sCO2 / Tritium Breeding 术语补充**（10 新概念 + 别名 + 证据行）：
  - Coolant 系统：`coolant`（冷却剂）、`first-wall-cooling`（第一壁冷却）。
  - sCO2 动力转换：`supercritical-co2`（超临界二氧化碳）、`recuperator`（回热器）、`recompression-brayton-cycle`（再压缩布雷顿循环）。
  - 氚增殖：`tritium-breeding`（氚增殖）、`lithium-6-enrichment`（锂-6富集）、`packing-fraction`（填充率）、`tritium-production-rate`（产氚速率/TPR）。
  - 对已有 `supercritical-co2-cycle` 补充 `SCO2 cycle` 别名。
- VS Code task **"fusion-terms: rebuild all downstream"**：一键按序重建所有下游产物（export_registry → build_terms → sync_to_fcitx → rime_import_safe）。
- Registry 规模：**2706** concepts、**8408** aliases、**2738** evidence rows、**1549** definitions。

### Changed

- 全部下游产物已同步重建：`translation_dict.json`（zh2en 2665 / en2zh 3000 / en2zh_short 335）、`query_expansions.json`（2706 concepts）、`tag_rules.jsonl`、`terminology_substitutions.tsv`、Vale accept/reject/substitute、`domain_terms.txt`（3404 terms）、Rime import payload（2188 entries）、fcitx wordlist。

### Fixed

### Added

- **权威术语源导入**（authoritative-terminology-import 计划, 6 任务）：
  - `concepts.tsv` 新增 `source` 列，支持溯源至标准/词汇表来源。
  - 抓取 ITER Fusion Glossary（142 条术语 + 定义），导入 registry。
  - 抓取 IAEA Safety Glossary（876 条术语 + 定义），导入 registry。
  - OCR 提取 GB/T 4960.9-2013 核科学技术术语（561 条），导入 registry。
  - 批量导入脚本 `scripts/import_approved_terms.py` 支持 TSV→registry 自动写入。
- **仓库质量加固**（repo-hardening-2026-04-14 计划, 13 任务, 4 阶段）：
  - Phase 1: `rime_import_safe.py` 备份/回滚操作改为原子写入（build-in-temp + `os.rename`），新增 3 个 partial-failure 测试。
  - Phase 2: CI 门禁收紧（覆盖率阈值 30→45%, 移除 `|| true`）；`definitions.tsv` 校验增强（4 列 schema、source 非空、`(cid,lang)` 唯一性）；`export_registry` 新增跨概念冲突检测。
  - Phase 3: `export_registry.py` 覆盖率从 16%→76%，新增 14 个单元测试（单元函数 + 直接调用）。
  - Phase 4: `release_pack` / `rime_import_safe` 增加 `TimeoutExpired` 处理；`generate_dict_yaml` / `rime_export` 替换静默异常为 `warnings.warn` + 上下文错误信息；新增 `[tool.mypy]` 配置。
- Batch 90: 5 条替代规则（伸长比/拉伸比/轫致辐射/裸线规/反磁信号）。
- Registry 规模：**2697** concepts、**8373** aliases、**2729** evidence rows、**1549** definitions。

### Changed

- 全仓 `ruff format` 统一代码风格（71 文件）。
- 整体测试覆盖率 47%→**54%**，149 测试全部通过。

### Fixed

- GB/T 4960.9 OCR 残留错误修正（2 轮迭代）。
- Registry 审计与数据清理（comprehensive registry audit）。

## v2026.04.14

### Added

- **PWI 反模式大规模扩充**（Phase 2–5, 4 轮迭代）：registry 从 1465→**1491** concepts、6236→**6800** aliases、1465→**1491** evidence rows。
  - Phase 2 (+6 概念, ~95 反模式)：net-erosion, gross-erosion, self-sputtering, thermal-desorption, ion-implantation, surface-recombination；系统性补充 plasma→血浆、wall→墙、exhaust→废气、seeding→播种、prompt→提示、sputtering→飞溅 等 AI 误译陷阱。
  - Phase 3 (+6 概念, ~84 反模式)：preferential-sputtering, particle-reflection-coefficient, hydrogen-trapping, displacement-energy, melt-layer, impurity-screening；扩展 血浆 误译集合与材料/辐照损伤反模式。
  - Phase 4 (+3 概念, ~136 反模式)：castellation (切槽结构), leading-edge (前缘), surface-morphology (表面形貌)；覆盖 committed→承诺、armor→盔甲、hydraulic→液压、cycle→循环、indent→缩进、expansion→扩展、multiplier→乘法器、accounting→会计、dome→圆顶、removal→去除 等 AI 误译。
  - Phase 5 (+1 概念, ~97 反模式)：hydrogen-embrittlement (氢脆)；覆盖 yield→产量、ultimate→终极、fracture→骨折(医学义)、joint→关节(医学义)、plant→植物、building→建筑、release→发布、breakdown→崩溃、coolant→冷却液、breeding→繁殖、Young's→扬氏(错别字) 等 AI 误译。
- **AI 误译反模式专项扩展**（ai-mistranslation-antipattern-expansion 计划, 8 任务）：新增 ~60 条 forbidden/deprecated 别名，覆盖 MHD 不稳定性、破裂阶段、等离子体运行、中子学/辐照、氚处理、工程/PSI 等 6 大领域。
- **PWI-偏滤器-加料术语扩展**（pwi-divertor-fuelling-terminology-expansion 计划, 10 任务）：新增 wall-pumping preferred_zh 修正、chemical-sputtering 等 PWI 核心概念、偏滤器物理概念、加料 forbidden 别名、壁处理/烘烤/锂化/涂层退化概念、加热/电流驱动与标度/约束别名。
- `allowlist_zh.txt` 同步更新（+新 preferred_zh, -已标记 deprecated/forbidden 的条目）。

### Changed

- 无。

### Fixed

- **workspace-bugfix 系列**（4 轮, ~30 commits）：
  - 原子写入保护（build_terms, extract_candidates, export_registry, sync_to_fcitx, dict.yaml）。
  - Rime 备份路径穿越防护、rollback 超时保护、rollback 失败保护。
  - 缓存 SHA-256 校验、配置值类型强转、文件扫描异常守卫。
  - TSV 导出字段转义、YAML name 引号保护、forbidden 大小写泄漏检查。
  - Manifest schema 验证、stats 路径创建、UTF-8 截断修复、mypy 类型修复。
  - ime_acceptance_pack 注释行跳过、terms_dir 默认值路径解析修复。

### Added

- 术语库大规模扩充：经 9 轮批量扩展计划（expand-terminology-coverage, fix-translation-dict-gaps, expand-registry-batch3–batch9, mcp-dict-improvements-2026-04），registry 从 987→**1465** concepts、4718→**6236** aliases、987→**1465** evidence rows。
  - 新增覆盖领域：通用科学方法学、HPC/并行计算、MC 与确定论输运、核数据处理与燃耗、CAD 与几何建模、辐射防护与剂量学、材料科学与力学、热工水力、软件工程、数据格式与可视化。
  - 新增 deuterium-tritium（氘氚）核心概念及 D-T 复合概念（D-T 聚变、D-T 中子源、D-T 反应等）。
  - 新增 CFETR 设计概念（CFETR设计 / CFETR总体设计）。
  - 新增独立 mitigation（缓解）概念。
  - 修复翻译字典缺失条目、无连字符英文别名、Nb₃Sn 缺 preferred_zh 等问题。
- `allowlist_zh.txt` / `allowlist_en.txt` 同步新增 1056 条术语。
- `.github/reviews/` 纳入版本跟踪：保留结构化评审报告作为决策审计 trail，忽略临时文件（`tmp/`、`*.tmp`、`*.bak`）。

### Changed

- TBM preferred_zh 由"测试包层模块"更正为"实验包层模块"。
- `en2zh_short` 缩写路由策略扩展：所有 `kind=abbreviation` 别名均路由至 `en2zh_short`，不再仅限 ≤2 字符键。
- `translation_dict.json` 重新生成：zh2en / en2zh / en2zh_short 全量更新至 1465-concept 基线。

## v2026.04.03

### Changed

- `translation_dict.json` schema 升级至 v2：≤2 字符的 ASCII 英文短键（如 A、D、T、CS 等 36 条）从 `en2zh` 隔离至新增的 `en2zh_short` 节（附 `concept_id` 消歧），防止下游子串匹配产生误命中（"DAGMC" → "氘-纵横比-氚"）。
- 新增 `config.toml [export] min_en_key_len = 3` 配置项，控制短键隔离阈值（设为 0 可恢复旧行为）。
- 新增测试 `test_translation_dict_short_en_keys_segregated`，覆盖单字母、双字母、阈值边界（3 字母）及非 ASCII 短键四种场景。


## v2026.03.29

### Added

- 术语库翻译增强：新增 25 个原子粘合词概念（设计/聚变/系统/计算/分析/材料 等）和 13 个复合词概念（聚变堆/中子输运/冷却系统/安全分析 等），总计 38 个 concept、80 条 alias、38 条 evidence，registry 从 949→987 concepts、4637→4718 aliases。
- 新增 `--translation-dict` CLI flag（`pipeline/export_registry.py`），导出 `artifacts/translation_dict.json`（zh2en 1551 对 / en2zh 1919 对），供下游翻译辅助工具消费。
- 新增 `tests/test_export_registry_translation_dict.py`（7 个测试用例），覆盖基本导出、确定性、forbidden/deprecated 跳过、缺失 preferred 处理、abbr 别名映射及 CLI flag。
- `terms/allowlist_zh.txt` 补充"启动氚投料量"。


## v2026.03.25.1

### Changed

- 发布文档口径对齐：README 中示例 tag 从 `v2026.03.24.1` 更新为 `v2026.03.25.1`。
- 历史计划文档 `next-improvement-cycle.md` 增加归档状态说明，避免与已执行完成的 2026-03-25 计划混淆。


## v2026.03.25

### Added

- 新增 `tests/test_extractor_signature.py`，覆盖 `_extractor_signature()` 的确定性与参数敏感性，防止缓存签名回归。
- 新增 `tests/test_rime_export.py`，补齐 `pipeline/rime_export.py` 的配置默认值与 CLI 覆盖行为测试。
- 新增 `tests/test_extract_regression.py` 与基线快照（`artifacts/_smoke_run/baseline_extract_{zh,en}_head.tsv`），用于 `extract()` 重构等价性回归。
- 新增 `CONTRIBUTING.md`，提供环境搭建、测试、pre-commit、registry 入库与发布流程指引。

### Changed

- `pipeline/rime_export.py` 支持 `--config` 并读取 `[rime]` 配置，统一与其他 Rime 脚本的默认值来源。
- `pipeline/rime_import_safe.py` 与 `pipeline/generate_dict_yaml.py` 的 `--rime-script` 默认值改为优先读取 `[rime].import_script`。
- CI 升级为 Python 3.10/3.11/3.12 矩阵，并加入 coverage、mypy、format 检查步骤（当前按仓库基线采用渐进式门禁）。
- `pipeline/extract_candidates.py` 完成大规模结构化重构：`extract()` 从 542 行降至 138 行，缓存、单文件处理、合并与输出写入逻辑拆分为可测试模块级函数。
- README 术语快照改为显式版本锚定（`v2026.03.24.1`），历史计划文档补充“已实现/已完成”状态标记。

### Fixed

- `pipeline/validate_registry.py` 增加数据质量硬约束：拒绝 `internal:TODO` 占位来源，并要求每个概念至少包含一条 `preferred` 别名。
- `pipeline/extract_candidates.py` 与 `pipeline/review_pack.py` 的异常回退路径补充 `warnings.warn`，避免静默吞错。
- 开发工具链版本对齐：`requirements-dev.txt` 中 ruff 下限同步至与 pre-commit 一致的版本区间。


## v2026.03.24.1

### Changed

- CI 工作流 YAML 统一为 2-space 缩进风格，提升可读性并与仓库其余配置文件风格对齐（行为无变更）。
- 发布文档示例 tag 更新为 `v2026.03.24.1`，便于下游按最新版本执行构建/验收流程。


## v2026.03.24

### Added

- `sync_to_fcitx.py` 测试覆盖补齐：新增 `tests/test_sync_to_fcitx.py`（复制成功、缺失输入失败、自动创建父目录 3 个场景）。
- CI 新增 `Validate registry` 步骤（`python3 -m pipeline.validate_registry`），将 registry 完整性检查纳入默认门禁。
- `config.toml` 新增 `[rime]` 配置区块（`dict_name`、`backup_paths`、`sync_dest`），并在导入/同步脚本中接入默认值。
- `README.md` 新增 `## Terminology Registry` 章节，补充 registry 结构、统计与文档入口。

### Changed

- 候选词过滤优化：扩充 `terms/stopwords_en.txt`（Batch02）并补充 `terms/denylist.txt` 中的英文通用噪声词，降低 review pack 英文非术语候选。
- 带停用词重跑抽词与 review pack：使用 `--zh-stopwords terms/stopwords_zh.txt` 与 `--en-stopwords terms/stopwords_en.txt` 后，review pack 结果为 `new_zh=0`、`new_en=0`（`--exclude-known-terms`）。
- Registry 稀疏概念充实（Batch 55）：新增 40 条正确别名，稀疏概念数降至 `79`（目标 `<=80`），registry 别名数提升至 `4464`。
- Forbidden 覆盖提升（Batch F11）：新增 24 条 `forbidden` 别名，覆盖率提升至 `879/925 = 95.03%`（达到 `>=95%` 目标）。
- 清理 `terms/registry/evidence.tsv` 中 4 条 `internal:TODO` 占位符，全部替换为可追溯 URL 来源。
- 本地输入法同步：重建 `domain_terms.txt` 并导入 Rime（`1676` 条），生成可回滚备份 `artifacts/rime_backups/20260323-222157/`。
- Registry 质量持续提升：新增 Batch F12 + Batch 56 后，forbidden/deprecated 覆盖率提升至 `909/949 = 95.79%`，稀疏概念数降至 `55`。
- Ruff 规则集升级为 `E/F/W/B`（保留 `E501` 例外），并配套修复新规则触发的问题；pre-commit 全量激活并纳入日常门禁。

### Fixed

- 安全修复：`pipeline/review_pack.py` 的 `_resolve_under()` 现拒绝 `..` 相对路径逃逸，修复路径穿越风险。
- 安全修复：`pipeline/rime_import_safe.py` rollback 过程新增 manifest 路径边界校验，拒绝越界恢复。
- Pipeline 健壮性修复：移除死代码、补充截断 warning、修复 `expanduser` 与相对 `artifacts` 路径问题。
- 子进程调用稳定性修复：5 处 `subprocess.run()` 增加 `timeout`，避免外部工具异常卡死。
- Registry 一致性修复：`validate_registry` 增加 concept↔evidence 完整性检查；`export_registry` 对短行跳过改为告警而非静默。

## v2026.03.23.7

### Changed

- **Batch 脚本归档**
  - 将 25 个 `_batch*.py` 脚本从仓库根目录迁移到 `scripts/batches/`，统一归档一次性批处理脚本。

## v2026.03.23.6

### Added

- **Release pack v2026.03.23.5**
  - 完整发布包：`dist/fusion-terms-artifacts-v2026.03.23.5.tar.gz` (388 KB, 17 files)
  - 包含：domain_terms (2496 terms), registry TSVs, Vale rules, query expansions, tag rules, substitutions
  - 合约验证通过：`verify_release_contract OK`
- **Review pack 更新**
  - 基线从 2026-02-05 推进到 2026-03-23
  - 排除已知术语 3113 条后，new_en=1605 待审阅候选（new_zh=0, removed=0）
  - `artifacts/review_pack/summary.json` 已更新

## v2026.03.23.5

### Added

- **Batch 54：稀疏概念别名充实**
  - +38 correct aliases for 33 sparse concepts (≤2 existing correct aliases)
  - Categories: 11 device, 16 concept, 5 method/concept, 1 organization, 2 material, 1 metric, 1 system, 1 diagnostic, 2 code
  - Sparse concepts reduced: 138 → 111
  - Registry: 925 concepts, 4434 aliases, 925 evidence

## v2026.03.23.4

### Added

- **Batch F10：forbidden 覆盖补充**
  - +49 forbidden/deprecated aliases for 30 concepts (10 concept, 4 device, 4 method, 1 material, 3 system, 2 metric, 1 diagnostic, 5 code)
  - Forbidden coverage: 825 → 855 / 925 concepts (89% → 92%)
  - Registry: 925 concepts, 4396 aliases, 925 evidence

## v2026.03.23.3

### Added

- **Batch 53 P2：新增概念 + 别名充实 + Forbidden aliases**
  - 新增 4 概念：occupational dose, mean free path, cyclotron frequency, magnetic pressure
  - 新增 32 条正确别名（含 3 个已有概念充实：decay-heat +afterheat/residual heat, plasma-equilibrium +MHD equilibrium, availability +plant availability）
  - 识别并合并 30 个与现有概念重复的 P2 候选（34 候选中仅 4 真正缺失）
  - 新增 15 条错误形式别名（13 forbidden + 2 deprecated），覆盖全部 4 个新概念
  - Registry：925 concepts, 4347 aliases, 925 evidence

## v2026.03.23.2

### Added

- **Batch 52 P1：新增概念 + 别名充实 + Forbidden aliases**
  - 新增 8 概念覆盖 3 个子领域：
    - 加热/电流驱动（2）：helicon wave, wave-plasma interaction
    - 诊断（3）：hard X-ray, magnetic probe, Faraday rotation
    - 材料/PMI（3）：material migration, radiation damage, embrittlement
  - 新增 52 条正确别名（含 5 个已有概念充实：interferometry, reflectometry, far-infrared-polarimetry, plasma-control, plasma-surface-interaction）
  - 识别并合并 33 个与现有概念重复的 P1 候选
  - 新增 31 条错误形式别名（29 forbidden + 2 deprecated），覆盖全部 8 个新概念
  - Registry：921 concepts, 4300 aliases, 921 evidence

## v2026.03.23.1

### Added

- **Batch 51F：Forbidden aliases for 27 P0 concepts**
  - 新增 89 条错误形式别名（72 forbidden + 17 deprecated），覆盖全部 27 个 P0 新概念
  - 典型 AI 误译类型：gyro→回旋/陀螺, Bohm→波姆/玻尔姆, pinch→挤压/捏缩, filament→灯丝/细丝, divertor→分流器/偏转器, getter→吸附剂/吸收剂, recovery→恢复/复原 等
  - Registry：913 concepts, 4217 aliases, 913 evidence

## v2026.03.23

### Added

- **Batch 51 P0：新增概念 + 别名充实**
  - 新增 27 概念覆盖 4 个子领域：
    - 输运/微观不稳定性（4）：gyro-Bohm scaling, turbulent diffusion, particle pinch, thermodiffusion
    - MHD 稳定性（7）：external kink, sausage instability, pressure-driven mode, current-driven mode, ideal MHD stability, resistive instability, global Alfvén eigenmode (GAE)
    - SOL/偏滤器物理（6）：parallel heat flux, filament, divertor leg, flux tube, connection length, wetted area
    - 燃料循环（10）：fuel cycle, isotope separation, hydrogen isotope, protium, tritium storage/recovery/processing, palladium membrane, getter bed, glovebox
  - 新增 128 条别名（含 6 个已有概念的充实别名：kink-mode, internal-kink-mode, kbm, rsae, sol-width, divertor-target）
  - 识别并合并 7 个与现有概念重复的候选（kink-instability→kink-mode, internal-kink→internal-kink-mode, kinetic-ballooning-mode→kbm, reversed-shear-alfven-eigenmode→rsae, lambda-q/power-fall-off-length→sol-width, target-plate→divertor-target）
  - Registry：913 concepts, 4128 aliases, 913 evidence

## v2026.03.22.1

### Added

- **Batch 50b：别名充实**
  - 为 249 个稀疏概念（此前仅有 preferred_zh + preferred_en 两条正确别名）批量补充同义/变体/缩写别名
  - 覆盖全部 6 大 category：concept (151)、method (34)、metric (41)、system (34)、diagnostic (8)、material (11)、effect/limit (2)
  - 新增 **294 条正确别名**（302 写入 - 8 冲突移除）
  - 别名类型：中文简称/变体/全称、英文 plural/synonym/abbreviation (MTM/DiD/TS/HCD/TMA/CR 等)、公式符号 (βN/ln Λ/nTτ)
  - 修复 8 组跨概念别名冲突（bootstrap-current, sputtering, bremsstrahlung, recycling-coefficient, VDE, detritiation, greenwald-density）
  - 稀疏概念数 281 → 32（88.6% 消解率）

### Changed

- Registry: 886 概念, 3706 → 4000 别名 (+294)

## v2026.03.22

### Added

- **Batch 50：新增概念 + 别名充实**
  - 新增 **20 个概念**（实际入库，去重后）：等离子体物理基础（debye-shielding、plasma-resistivity、flux-coordinate、field-line-tracing、current-drive）、加热/驱动（lower-hybrid-heating、neutral-beam-current-drive）、约束（ignition-condition）、偏滤器/SOL（high-recycling）、包层（ceramic-breeder、wcll）、安全（loss-of-vacuum-accident）、中子学（neutron-activation、neutron-camera）、仿星器（helias、quasi-symmetric-stellarator）、电厂（coolant-loop、power-conversion-system、maintenance-period）、模拟（gyrokinetic-simulation）
  - 新增 **97 条正确别名**（含缩写 CD/NBCD/LHH/WCLL/LOVA/PCS/QSS/HCSB 等）
  - **别名充实**：为 ~15 个已有概念补充 23 条同义/扩展别名（hccb→HCSB、eccd→full name、fuel-capsule→capsule、bolometer→bolometry 等）
  - 清理 13 组历史重复别名行，修复 5 组跨概念别名冲突

### Changed

- Registry: 866 → 886 概念, 3620 → 3706 别名, 866 → 886 evidence 行
- `domain_terms.txt`: 2496 terms
- `rime_import`: 1676 entries

## v2026.03.21.9

### Added

- **误译禁用别名 Batch 9（最终扫尾）**：新增 52 条 `forbidden`/`deprecated` 别名，覆盖 5 大类 50 概念：
  - A. 机构名（eurofusion, f4e, swip, asipp, iaea, general-atomics 等 12 家）
  - B. 中国/国际装置名（cfetr, ifmif, sg-iii, laser-megajoule, enn-compact-fusion 等）
  - C. 英文装置名保留纠偏（east, jet, diii-d, sparc, arc, step, wendelstein-7x, nif 等 23 台）
  - D. 材料名（tungsten, nb3sn, eurofer, clf-1, clam, f82h 等）
  - E. 剩余概念（thermal-power, marfe）

### Fixed

- 清理 allowlist_zh.txt 中 1 条泄漏的禁用文本。
- 移除 3 个与已有别名冲突的条目（EXL50, EXL50U, 铜铬锆）。

## v2026.03.21.8


### Fixed

## v2026.03.21.8

### Added

- **误译禁用别名 Batch 8**：新增 98 条 `forbidden`/`deprecated` 别名，覆盖 8 大类 85 概念：
  - A. 仿星器·磁镜·先进概念（stellarator-optimization, theta-pinch, mirror-machine, traveling-wave-direct-energy-converter 等）
  - B. 包层缩写（HCCB, WCCB, HCLL, HCPB, fusion-neutron 等）
  - C. 诊断·测量（soft-x-ray, spectroscopy, ece-imaging, waveguide 等）
  - D. 超导·材料（low-temperature-superconductor, carbon-fiber-composite, graphite, siliconization 等）
  - E. 物理量·模式·不稳定性（pfirsch-schlueter-current, rsae, bae, z-effective, continuum-radiation 等）
  - F. 运行·控制（real-time-control, iter-to-demo, laser-energy-balance 等）
  - G. 数值方法·AI（computational-fluid-dynamics, bayesian-inference, uncertainty-quantification 等）
  - H. 工程·经济（steam-turbine 类已在 B7；本批 thermal-efficiency, hvac, icrf-antenna, large-helical-device 等）

### Fixed

- 清理 allowlist_zh.txt 中 1 条泄漏的禁用文本。
- 移除与 `thermal-force` 冲突的 `热力→thermal-power` 重复别名。
- 移除与已有别名冲突的 `铅锂→lithium-lead` 重复条目。

## v2026.03.21.7

### Added

- **误译禁用别名 Batch 7**：新增 137 条 `forbidden`/`deprecated` 别名，覆盖 8 大类 100 概念：
  - A. 等离子体·参数·控制（plasma-current, heat-load, advanced-tokamak, gas-puffing 等）
  - B. 惯性约束·先进聚变（fuel-capsule, target-fabrication, proton-boron-fusion, beam-target-fusion 等）
  - C. 包层·系统·冷却（tokamak-exhaust-processing-system, fuel-pellet, swirl-tube 等）
  - D. 安全·剂量·核数据（dose-limit, nuclear-data-library, photon-transport 等）
  - E. 壁·粉尘·材料·侵蚀（dust, elm-induced-erosion, runaway-electron-damage, recycling 等）
  - F. 碰撞区·新经典·输运（banana-regime, plateau-regime, bootstrap-generation, actuator 等）
  - G. 数值方法·AI·建模（finite-element-method, taylor-relaxation, radiation-dominated-regime 等）
  - H. 堆设计·经济（steam-turbine, gas-turbine, electrical-grid-connection 等）

### Fixed

- 移除与已有别名冲突的 `蒙特卡洛方法→monte-carlo-method` 重复条目。

## v2026.03.21.6

### Added

- **误译禁用别名 Batch 6**：新增 123 条 `forbidden`/`deprecated` 别名，覆盖 8 大类 ~100 概念：
  - A. 等离子体物理·运行模式（hybrid-scenario, steady-state-operation, ignition 等）
  - B. 波·加热·数理（ray-tracing, cross-section, coulomb-barrier, particle-in-cell 等）
  - C. 磁场·几何·对称性（magnetic-helicity, flux-expansion, quasi-axisymmetry 等）
  - D. 偏滤器·SOL·粒子（divertor-baffle, passing-particle, pedestal-width 等）
  - E. 中子·辐射防护·安全（activation-analysis, high-level-waste, ALARA 等）
  - F. 材料·包层·冷却（liquid-metal-coolant, TCAP, thermal-shock, FRC-merging 等）
  - G. 诊断·建模·控制（surrogate-model, digital-twin, slowing-down-time 等）
  - H. 堆设计·经济（prototype-reactor, synchrotron-radiation, spin-polarized-fuel 等）

### Fixed

- 清理 allowlist_zh.txt 中 2 条泄漏的禁用/废弃文本。
- 移除与 `energy-gain` 冲突的 `聚变增益→fusion-gain` 重复别名。

## v2026.03.21.5

### Added

- **误译禁用别名 Batch 5**：新增 157 条 `forbidden`/`deprecated` 别名，覆盖 8 大类 100 概念：
  - A. MHD·平衡·稳定性（理想/电阻/约化MHD、锯齿崩塌、负三角形变、双/单零位形 …）
  - B. 输运·湍流·动理学（漂移动理学、团块输运、湍流抑制/饱和、临界梯度 …）
  - C. 边界·偏滤器·等离子体壁（脱靶控制、破裂侵蚀、物理溅射、蒸汽屏蔽 …）
  - D. 超导·磁体·电工（绕组包、接头电阻、涡流、环向场纹波 …）
  - E. 中子学·辐射防护·蒙卡（中子通量/能谱/产额、权窗、方差缩减 …）
  - F. 材料·制造·部件（钨单块、等离子喷涂、铰接臂、吹扫气 …）
  - G. 堆系统·经济·许可（厂用电、平准化成本、首台堆、综合调试 …）
  - H. 聚变方案·特殊概念（α粒子能量导引、无中子聚变、球马克 …）
  - 累计：866 概念，3210 别名（含 823 条 forbidden/deprecated）。

### Fixed

- 移除 allowlist_zh 中 2 条误收录的禁用词。

## v2026.03.21.4

### Added

- **误译禁用别名 Batch 4**：新增 120 条 `forbidden`/`deprecated` 别名，覆盖 7 大类 ~100 概念：
  - A. MHD 不稳定性（内扭曲模、磁岛、磁阱、交换不稳定性、锁模、误差场、TEM、ETG、KBM …）
  - B. 输运·漂移·动理学（新经典输运、动量输运、自举电流、瓦尔箍缩、E×B漂移、抗磁漂移 …）
  - C. 诊断·光谱（电子回旋辐射、复合辐射、汤姆逊散射、运动斯塔克效应、反射仪 …）
  - D. 堆工程（一/二回路、热工水力、遥维护、真空室、低温恒温器、偏滤器卡匣 …）
  - E. 中子学·屏蔽·剂量（中子学、中子倍增剂、氚增殖比、比释动能、天空反照 …）
  - F. 材料·钨·粉尘（钨绒毛、钛酸锂、粉尘存量、产氚包层 …）
  - G. 聚变方案·先进概念（惯性约束聚变、热核聚变、聚变电站、仿星器、球形托卡马克 …）
  - 累计：866 概念，3053 别名（含 666 条 forbidden/deprecated）。

### Fixed

- 移除 allowlist_zh 中 8 条误收录的禁用/弃用词。

## v2026.03.21.3

### Added

- **误译禁用别名 Batch 3**：新增 132 条 `forbidden`/`deprecated` 别名，覆盖 7 大类 ~95 概念：
  - A. 运行模式/物理（约束标度律、内输运垒、剥离-气球模、电阻壁模、鱼骨模、反场箍缩 等 20 组）
  - B. 加热/波/电流驱动（ECCD、少数粒子加热、螺旋波电流驱动、天线耦合、螺旋度注入 等 15 组）
  - C. 诊断/控制（多普勒背散射/展宽、合成诊断、米尔诺夫/罗戈夫斯基线圈、抗磁环 等 10 组）
  - D. 堆工程/系统（冷屏、赤道窗口、偏滤器穹顶/靶板、纵场线圈、朗肯循环 等 15 组）
  - E. 材料/辐照（辐照硬化/偏析、再结晶、Frenkel缺陷对、失超检测/保护、应变敏感性 等 15 组）
  - F. 氚/安全/许可（氚自持/存量、设计基准事故、安全论证/分级、停堆剂量率 等 15 组）
  - G. ICF/先进概念（场反位形、串列磁镜、μ子催化聚变、示范堆、聚变试验电站 等 10 组）

### Fixed

- 允许列表清洗：从 `allowlist_zh.txt` 移除 4 条新增 forbidden/deprecated 泄漏

### Stats

- 概念 866 | 别名 2933（其中 forbidden 382 + deprecated 164 = 546）
- domain_terms 2510 | Rime 1690

## v2026.03.21.2

### Added

- **误译禁用别名 Batch 2**：新增 149 条 `forbidden`/`deprecated` 别名，覆盖 6 大类 ~80 概念：
  - A. 等离子体物理基础量（阿尔芬本征模、香蕉轨道、碰撞率、密度极限、交换不稳定性 等）
  - B. 加热·诊断·控制（束发射光谱、辐射计、汤姆逊散射、运动斯塔克效应、反射仪 等）
  - C. 堆工程·结构（装甲瓦、转运容器、冷却歧管、铍中子倍增层、布雷顿循环 等）
  - D. 材料·辐照·损伤（级联损伤、蠕变、辐照蠕变、辐照脆化、REBCO带材、临界电流 等）
  - E. 氚·燃料循环·安全（硼化、氚衡算、低温蒸馏、辉光放电清洗、水除氚系统 等）
  - F. ICF / 惯约（烧蚀前沿、靶丸内爆、收敛比、激波点火、Z箍缩 等）

### Fixed

- 允许列表清洗：从 `allowlist_zh.txt` 移除 4 条新增 forbidden/deprecated 泄漏

### Stats

- 概念 866 | 别名 2801（其中 forbidden 274 + deprecated 140 = 414）
- domain_terms 2514 | Rime 1694

## v2026.03.21.1

### Added

- **误译禁用别名（Forbidden aliases batch）**：新增 206 条 `forbidden`/`deprecated` 别名，
  覆盖 AI 常见中文误译（5 大类 100+ 概念）：
  - 概念名词直译（刮离层→刮削层、引导电流→自举电流、恒星器→仿星器、分流器→偏滤器 等 40 组）
  - 装置/系统误译（低温容器→低温恒温器、端口塞→窗口模块、工厂余额→电站辅助系统 等 15 组）
  - 物理量/参数误译（能量封闭时间→能量约束时间、氚繁殖率→氚增殖比、展弦比→纵横比 等 15 组）
  - 过程/方法误译（等离子体分离→等离子体脱靶、杂质运输→杂质输运、中断减缓→破裂缓解 等 15 组）
  - 材料/安全/工程误译（空洞膨胀→辐照肿胀、源术语→源项、解除委任→退役 等 15 组）
  - 高频补充（新古典→新经典、撕裂模式→撕裂模、气球模式→气球模、氚保留→氚滞留 等）

### Fixed

- **允许列表-禁用别名交叉清洗**：从 `allowlist_en.txt`（-19）和 `allowlist_zh.txt`（-25）中
  移除所有 `forbidden`/`deprecated` 条目，修复 `validate_registry` 长期未通过的桥接检查。

### Stats

- 概念 866 | 别名 2652（其中 forbidden 162 + deprecated 103 = 265）
- domain_terms 2518 | Rime 1698

## v2026.03.21

### Added

- **术语扩充（Batch 48–49）**：新增 20 个概念、51 条别名（含 3 条已有概念补充别名），覆盖等离子体-壁相互作用领域：
  - Batch 48: PWI核心过程（presheath, co-deposition, impurity source/influx, fuel recycling, wall pumping, deposition, graphite, surface roughening, cracking 等 10 项）
  - Batch 49: 壁面损伤、瞬态载荷与粉尘（thermal shock, disruption erosion, ELM-induced erosion, runaway electron damage, prompt redeposition, lithium coating, siliconization, dust generation/transport/inventory 等 10 项）
  - 补充别名：PWI / plasma-wall interaction / 等离子体壁相互作用 → plasma-surface-interaction
- 注册表总计：866 concepts, 2456 aliases, 866 evidence rows
- allowlist 同步：+22 中文、+7 英文 token-only 别名
- domain_terms.txt 从 2531 → 2560 条

## v2026.03.19.2

### Added

- **术语扩充（Batch 45–47）**：新增 26 个概念、64 条别名（+3 条合并到已有概念），覆盖 3 个主题领域：
  - Batch 45: 磁螺旋度、重联与弛豫物理（magnetic helicity, helicity injection, CHI, Taylor relaxation/state, magnetic reconnection, tilt instability 等 10 项）
  - Batch 46: 球马克/CT装置与形成技术（SSPX, coaxial plasma gun, spheromak merging, flux conserver, plasma sustainment, EXL-50U 等 8 项新概念；4 项已存在跳过）
  - Batch 47: 氢硼聚变与先进燃料物理（ignition temperature, three-alpha reaction, laser-boron fusion, HB11 Energy, LPP Fusion, power density 等 9 项新概念；plasma focus 合并到已有 dense-plasma-focus）
- 注册表总计：846 concepts, 2405 aliases, 846 evidence rows
- allowlist 同步：+24 中文、+5 英文 token-only 别名
- domain_terms.txt 从 2502 → 2531 条

## v2026.03.19.1

### Added

- **术语扩充（Batch 36–44）**：新增 90 个概念、198 条别名，覆盖 9 个主题领域：
  - Batch 36: ICF物理与内爆（convergence ratio, areal density, RM instability, ablation front, hot-spot ignition 等 10 项）
  - Batch 37: 等离子体辐射与光谱（line radiation, recombination radiation, Z_eff, Doppler/Stark broadening 等 10 项）
  - Batch 38: 等离子体湍流与非线性物理（turbulence saturation, avalanche transport, predator-prey oscillation 等 10 项）
  - Batch 39: 辐照损伤与材料科学（cascade damage, Frenkel pair, He bubble, W fuzz, radiation hardening 等 10 项）
  - Batch 40: PFC工程与热管理（armor tile, heat sink, hypervapotron, braze joint, TBC 等 10 项）
  - Batch 41: 先进偏滤器与液态金属（liquid metal divertor, vapor shielding, detachment control, Li wall 等 10 项）
  - Batch 42: 碰撞输运与新经典物理（banana/plateau/PS regime, collisionality, bootstrap generation 等 10 项）
  - Batch 43: 遥操作与维护工程（articulated boom, cask system, in-bore welding, remote inspection 等 10 项）
  - Batch 44: AI与数字技术（digital twin, surrogate model, ML disruption prediction, Bayesian inference, UQ 等 10 项）
- 注册表总计：820 concepts, 2331 aliases, 820 evidence rows
- allowlist 同步：+103 中文、+33 英文 token-only 别名
- domain_terms.txt 从 2369 → 2502 条

## v2026.03.19

### Fixed

- **同步注册表别名到 allowlist**：Batch 9–35 新增的 559 条中文 + 571 条英文 token-only 别名已补充到 allowlist_{zh,en}.txt
- domain_terms.txt 从 1241 → 2369 条
- Rime 输入法导入从 1018 → 1575 条（仅 CJK 条目）

## v2026.03.18.1

### Added

- **术语扩充（Batch 27–35）**：新增 90 个概念、211 条别名，覆盖 9 个主题领域：
  - Batch 27: RF加热与电流驱动物理（minority heating, mode conversion, multipactor, Faraday screen 等 10 项）
  - Batch 28: 粒子轨道物理（passing/trapped particle, E×B drift, grad-B drift, orbit loss 等 10 项）
  - Batch 29: 约束标度与性能指标（confinement scaling, H-factor, Troyon limit, density limit 等 10 项）
  - Batch 30: 等离子体控制与执行器（vertical stability, burn control, MPC, plasma ramp-up/down 等 10 项）
  - Batch 31: 包层工程细节（Be multiplier, breeding zone, purge gas, irradiation creep 等 10 项）
  - Batch 32: 真空与加料技术（vacuum pumping, bakeout, pellet ablation, CT injection 等 10 项）
  - Batch 33: 核分析细节（nuclear data library, neutron flux, contact dose rate, deep penetration 等 10 项）
  - Batch 34: 聚变经济与项目管理（FOAK/NOAK, learning rate, supply chain, regulatory approval 等 10 项）
  - Batch 35: 约束模态与输运现象（I-mode, super H-mode, density peaking, W accumulation, pedestal width 等 10 项）
- 注册表总计：730 concepts, 2133 aliases, 730 evidence rows

## v2026.03.18

### Added

- **术语扩充（Batch 18–26）**：新增 88 个概念、220 条别名，覆盖 9 个主题领域：
  - Batch 18: 磁平衡与等离子体几何（magnetic-axis, LCFS→separatrix, elongation, triangularity, aspect-ratio 等 12 项）
  - Batch 19: L-H 转换与边缘输运（L-H transition, power threshold, blob transport, SOL width 等 10 项）
  - Batch 20: 等离子体波（lower hybrid wave, EBW, IBW, Alfvén continuum, RSAE, BAE, EPM 等 10 项）
  - Batch 21: 聚变反应与核物理（D-T, D-D, D-³He reaction, triple product, Coulomb logarithm 等 9 项）
  - Batch 22: 先进托卡马克与运行场景（current hole, sawtooth crash, NTV, intrinsic rotation, critical gradient 等 10 项）
  - Batch 23: 超导磁体工程（AC loss, strain sensitivity, demountable joint, winding pack 等 10 项）
  - Batch 24: 等离子体-壁相互作用细节（chemical erosion, physical sputtering, dust, GDC, boronization 等 10 项）
  - Batch 25: 计算物理方法（Fokker-Planck, Vlasov, ray tracing, δf/full-f, extended MHD 等 10 项）
  - Batch 26: 安全、法规与标准（defense in depth, IAEA, source term, EPZ 等 8 项）
- LCFS/14 MeV neutron 概念合并到既有 separatrix/fusion-neutron，新增交叉别名
- 注册表总计：640 concepts, 1922 aliases, 640 evidence rows

## v2026.03.17

### Added

- **术语大幅扩充（Batch 9–17）**：新增 89 个概念、221 条别名，覆盖 9 个主题领域：
  - **Batch 9 — 等离子体物理基础**（14）：德拜鞘、德拜长度、拉莫尔半径、库仑碰撞、斯皮策电阻率、玻姆扩散、香蕉轨道、瓦尔箍缩、沙弗拉诺夫位移、等离子体频率、锁模、误差场、等离子体旋转、反常输运
  - **Batch 10 — 微观不稳定性 & 湍流输运**（7）：ITG 模、TEM、ETG 模、漂移波、剥离-气球模、微撕裂模、KBM
  - **Batch 11 — 加热与电流驱动硬件**（9）：回旋管、速调管、负离子源、波导、ICRF 天线、ECCD、电流驱动效率、功率沉积分布、螺旋波电流驱动
  - **Batch 12 — 偏滤器构型 & 先进偏滤器**（11）：偏滤器靶板、打击点、双零/单零位形、雪花偏滤器、Super-X 偏滤器、长腿偏滤器、挡板、私有磁通区、MARFE、磁通膨胀
  - **Batch 13 — 材料与辐照损伤**（10）：辐照脆化、辐照肿胀、氦脆、蠕变、疲劳寿命、活化产物、CuCrZr、钨单块、F82H、等离子喷涂钨
  - **Batch 14 — 氚循环 & 燃料处理**（9）：低温蒸馏、氚衡算、氚渗透阻挡层、燃烧份额、钯膜反应器、金属氢化物床、TCAP、燃料芯块、加料效率
  - **Batch 15 — 诊断系统**（10）：罗戈夫斯基线圈、米尔诺夫线圈、磁通环、抗磁环、BES、红外热成像、DBS、NAS、PCI、ECEI
  - **Batch 16 — 堆工程与中子学**（10）：中子学、热工水力、晕电流、涡流、窗口模块、赤道窗口、低温泵、包层模块、偏滤器卡匣、电磁力
  - **Batch 17 — 聚变组织与项目**（9）：EUROfusion、F4E、SWIP、ASIPP、CFS、TAE Technologies、Helion Energy、General Atomics、IPP Garching

### Changed

- Registry: 463 → 552 concepts, 1487 → 1702 aliases, 552 evidence rows。
- `anomalous transport` 别名从 `turbulent-transport` 移交至新概念 `anomalous-transport`。

## v2026.03.16.3

### Fixed

- 移除 2 条语义不等价的 substitution 规则（审计发现）：
  - `环型磁约束` → `托卡马克`：环型磁约束是上位概念（涵盖 tokamak / stellarator / RFP），不能自动替换为单一装置类型。
  - `divertor plate` → `divertor`：divertor plate（偏滤器靶板）是 divertor 系统的子部件，两者范围不等。

### Changed

- Substitution 规则：61 → 59 条。Registry: 463 concepts, 1487 aliases。

## v2026.03.16.2

### Fixed

- **substitution 规则质量修订**：响应 de-ai-fier 下游反馈，全面复核并修正 v2026.03.16.1 中语义不等价的替换规则。
  - 根因：deprecated 别名被映射到了不相关的 concept_id，导出管线解析 preferred form 时产生语义错误的替换建议。
  - 新增 8 个基础概念（deuterium, tritium, plasma, superconducting-magnet, radioactive-waste, fishbone-instability, poloidal-field, toroidal-field）作为 substitution 规则的正确锚点。
  - 修正 10 条语义不等价替换：
    - deutrium → ~~fusion reactivity~~ → deuterium
    - trittium / Trittium → ~~tritium retention~~ → tritium
    - 电浆 / 等离子 → ~~等离子体约束~~ → 等离子体
    - 超导磁铁 / 超导磁石 → ~~超导接头~~ → 超导磁体
    - 放射性废料 / 核废料 → ~~废物分级~~ → 放射性废物
    - 中性束注入 → ~~NBI~~ → 中性粒子束注入
    - 铍石 → ~~Be~~ → 铍
  - 移除 7 条过于宽泛或概念不等价的规则：
    - 扰动→破裂（泛词，非等同 disruption）
    - 中性束→NBI（zh→en 缩写，过宽）
    - 鱼骨模→高能粒子（概念完全不等）
    - superconducter/supraconductor→superconducting magnet（材料→装置）
    - 极向场/环向场→线圈名（字段→部件）
  - 修复 neutral-beam-injection 概念缺少 zh preferred 的问题（添加"中性粒子束注入"）。
  - 修复 beryllium 概念缺少 zh preferred 的问题（添加"铍"）。
  - 修复重复的 deprecated 条目（neutral-beam injection 出现两次）。
  - 最终规则集：61 条 substitution（全部为严格等价替换或拼写/格式修正）。

### Changed

- Registry: 463 concepts (+8 base), 1489 aliases, 463 evidence rows。

## v2026.03.16.1

### Added

- 术语纠错规则大幅扩充：新增 60+ deprecated/forbidden 别名，驱动 Vale substitution 规则（2 → 68 条）。
  - 英文常见拼写错误：tokomak, stellerator, bremstrahlung, disrution, Langmuire, trittium 等
  - 英文风格规范：H mode → H-mode, magneto-hydrodynamics → magnetohydrodynamics, scrapeoff → scrape-off 等
  - 中文非规范用词：等离子→等离子体, 电浆→等离子体, 超导磁铁→超导磁体, 中性束→中性粒子束注入, 边界局域模→边缘局域模 等
  - ITER 全称拼写错误检测（Research→Reactor, Internation→International）
- de-ai-fier 已同步更新：`fusion_terms_substitute.yml` 包含 68 条 swap 规则。

## v2026.03.16

### Added

- 术语库大规模扩充（32 → 455 concepts, 197 → 1408 aliases）：
  - 等离子体物理（磁约束基础、等离子体不稳定性、输运与湍流）
  - 等离子体—壁相互作用（溅射、再沉积、杂质输运、偏滤器物理）
  - 等离子体诊断（Thomson散射、ECE、干涉仪、Langmuir探针等）
  - 超导磁体（CICC、失超、HTS/LTS、磁体系统）
  - 仿星器 / 反场箍缩 / 场反位形 / 惯性约束聚变
  - p-B11 / 氢硼聚变（ENN 新奥装置、FRC 技术）
  - 聚变工程系统（真空/结构、氚系统、包层材料、冷却剂、中子学、主要装置 18 台）
  - 等离子体控制与运行（磁控/加热/粒子/位形控制）
  - 理论与模拟（MHD、漂移动理学、蒙特卡罗方法等）
  - 模拟工具与核数据（54 codes: ITER codes, CFD, MHD, PIC, 中子学, 活化, 停堆剂量率）
  - 数值方法（有限元/体/差分、自适应网格、并行计算等 15 条）
  - 聚变经济与路线图（FPP, COE, TRL, LCOE, Q, Qeng 等 20 条）
  - 聚变安全与废物（LOCA, LOFA, LLW/ILW/HLW, DBA 等 15 条）
  - 功率转化与电厂辅助系统（Rankine/Brayton/sCO2 循环, BOP, IHX 等 24 条）
- 术语库校验：455 concepts, 1408 aliases, 455 evidence rows，全部通过 validate_registry。
- 输入法导入：1018 entries 已导入 Rime (rime_ice)。

## v2026.03.02

### Changed

- 纯风格层清理：批量修复 `pipeline/` 与 `tests/` 中的行宽/格式噪音（仅重排与折行，不改变运行行为）。
- 文档更新：`README.md` 中 release 示例 tag 更新为 `v2026.03.02`。

### Fixed

- 解释器一致性：`pipeline.generate_dict_yaml`、`pipeline.rime_export`、`pipeline.rime_import_safe` 的子进程调用统一使用当前解释器（`sys.executable`），避免环境漂移。
- Rime 回滚健壮性：`pipeline.rime_import_safe` 在目标路径类型漂移（文件/目录互换）场景下可稳定恢复备份。
- `pipeline.review_pack` 返回类型收紧为 `TypedDict`，消除 `summary['counts'][...]` 的静态类型噪音。

## v2026.02.11.2

### Added

- 术语库扩充：补充氚燃料循环系统常用缩写及全称（TEP/TES/ISS/WDS/SDS/CPS），中英文 token-only。
- registry：为上述缩写补充 concept/alias 映射（缩写作为 alias，全称作为 preferred），便于下游做规范化建议。
- 术语库扩充：补充安全分析报告缩写及全称（PSAR/FSAR），中英文 token-only；并在 registry 中增加 acronyms→preferred 映射。
- 术语库扩充：补充辐射防护与屏蔽相关术语（ALARA、剂量约束/限值、屏蔽穿透、天空反照、串流、迷宫通道等），并在 registry 中增加规范化映射。
- 术语库扩充：补充辐射防护口径相关中文术语（职业照射、公众照射、有效剂量、当量剂量、导出空气浓度/DAC）并补齐 registry 映射。

## v2026.02.11.1

### Added

- 术语库扩充：补充 MCNP/FISPACT 及相关核数据/方差缩减/活化清单与停堆剂量率等中英文 token-only 术语。

## v2026.02.11

### Added

- v1.1 substitution 导出增强：在 registry 中补齐最小 deprecated 映射种子，使 `artifacts/terminology_substitutions.tsv` 与 `artifacts/vale/terminology_substitute.yml` 的 swap 非空；同时在 `fusion_terms_manifest.json` 的 counts 中增加 substitution 计数字段，便于下游验收。

## v2026.02.10

### Added

- 术语库扩充：补充仿星器相关术语（装置/磁几何/新古典）中英文词条。

## v2026.02.09.1

### Added

- 术语库扩充：补充 p-11B（氢硼 / HB11）聚变相关中英文术语种子。

## v2026.02.09

### Added

- 对外交付（de-ai-fier 接口 v1/v1.1）核心产物：
  - manifest 生成器：`pipeline/generate_manifest.py`（生成 `fusion_terms_manifest.json`，包含 sha256 + counts）。
  - 契约校验器：`pipeline/verify_release_contract.py`（校验 `domain_terms.txt` + manifest sha256 + counts 自洽）。
  - release 打包器：`pipeline/release_pack.py`（生成 `fusion-terms-artifacts-<tag>.tar.gz`，可用于离线门禁接入）。
- registry 强语义 substitution 导出（v1.1）：
  - `pipeline.export_registry --substitutions`：导出 `artifacts/terminology_substitutions.tsv`。
  - `pipeline.export_registry --vale-substitute`：导出 `artifacts/vale/terminology_substitute.yml`。
- 文档：`README.md` 增加 de-ai-fier 接入示例（方式 A 固定 tag 构建 / 方式 B 下载 Release 资产包）。

### Changed

- release 包构建可选纳入 registry 导出产物（query expansions/tag rules/substitutions/Vale YAML），并由 manifest 的 sha256 覆盖校验。

## v2026.02.07

### Added

- 术语库扩充：补齐聚变装置工程体系的关键中文术语，覆盖仪控/联锁/DAQ、辐射监测细分、氚形态与取样、真空子部件、热工水力测量、辐照效应与制造连接工艺等。
  - 默认配置下，`pipeline.build_terms` 生成的 `artifacts/domain_terms.txt` 词条规模提升到 **1066**。

### Changed

- Rime 导入/导出脚本增强：为调用 `rime_import_wordlist.py` 增加参数透传，支持指定 `dict_name`、覆盖 `rime_user_dir`、可选包含非 CJK 词条，以及在 userdb 锁定时禁用自动重启 fcitx。
- 停用词与噪声治理：补充一批在语料中稳定出现的噪声 token（如章节编号、OCR/LaTeX 伪词等），降低候选抽取污染。


## v2026.02.05

### Added

- 构建统计报表：`pipeline.build_terms` 默认写出 `*_build_stats.json`（新增/删除/总数、zh/en 拆分、synonyms 归一化计数）。
- Rime 集成加固：安全导入包装器（dry-run/备份/失败回滚）与 baked dict 生成器（`fusion_terms.dict.yaml`）。
- 审核工具化：review pack（候选增量 diff）与 decisions apply（将审阅决定确定性写入 allow/deny/synonyms）。
- registry 升级：validator + 多消费者导出（Vale accept/reject、query expansions、tag rules）与 IME 兼容回归保障。
- 抽词增强：支持按 glob 排除派生/噪声 Markdown 文件（`config.toml [sources].exclude_globs` + `--exclude-glob`）。

### Changed

- 构建门禁更严格：拒绝 whitespace 词条、不可见/控制字符、以及冲突 synonyms 映射。
- 抽词流水线：增量 cache + delta report；提供 filtered candidates 输出与 stopwords 种子支持。
- 编码策略收紧：对 `terms/`、registry、decisions 等人工维护输入采用 UTF-8 strict（坏编码直接报错）；对外部语料 Markdown 读取在遇到坏字节时用 U+FFFD 替换并发出告警，避免静默丢字节。
- 工作流更可移植：Rime importer 默认路径使用 `~/.local/bin/rime_import_wordlist.py`（不写死用户名/家目录）。

### Fixed

- 抽词文件遍历兼容：`iter_markdown_files()` 不再漏掉 `.MD`（大写扩展名）的 Markdown 文件。
