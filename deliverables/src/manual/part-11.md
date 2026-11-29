# 第 11 章 发布与下游契约

发布这一步要给下游一个**可校验的承诺**：这份包里有哪几个文件、每个文件的 sha256 是多少、词表多少条、版本与提交是谁。下游拿到包只需要两件事——校验、加载。

![图 11-1 发布与消费契约：两条获取路径，同一套离线校验](../../figures/fig05-release-contract.png)

## 11.1 两条路径

| 路径 | 适合谁 | 命令 | 产物 |
|---|---|---|---|
| A：固定 tag 本地构建 | 发布者、要复现历史版本的团队 | `git checkout <tag>` → `release_pack --tag <tag>` | `dist/stage/<tag>/` + `dist/fusion-terms-artifacts-<tag>.tar.gz` |
| B：下载 release 资产 | 下游消费方 | 下载 tar.gz → `tar -xzf` → `verify_release_contract --root <目录>` | 解包目录 + 校验结果 |

两条路径的终点相同：同一个目录结构 + 同一份 `fusion_terms_manifest.json`。差别在于"谁跑构建"——A 由发布者跑，B 由消费者只读。

## 11.2 打包

```bash
# 1 打当前版本（tag 必填，且必须是已存在的发布版本号）
python3 -m pipeline.release_pack --tag v2026.11.08

# 2 带注册表源表与导出产物一起打包
python3 -m pipeline.release_pack --tag v2026.11.08 \
--include-registry-sources --include-registry-exports \
--translation-dict --query-expansions --tag-rules --substitutions --vale-substitute

# 3 不带 terms/ 源清单（只要最终词表的最小包）
python3 -m pipeline.release_pack --tag v2026.11.08 --no-terms-sources

# 4 指定暂存目录与输出路径
python3 -m pipeline.release_pack --tag v2026.11.08 \
--stage-dir dist/stage/v2026.11.08 --out dist/fusion-terms-artifacts-v2026.11.08.tar.gz

# 5 覆盖已存在的暂存目录（重跑发布时用；会先删旧的）
python3 -m pipeline.release_pack --tag v2026.11.08 --force

# 6 固定提交与时间戳，产出可复现包
python3 -m pipeline.release_pack --tag v2026.11.08 \
--commit "$(git rev-parse HEAD)" --generated-at 2026-11-18T00:00:00Z
```

| 参数 | 默认 | 说明 |
|---|---|---|
| `--tag` | 必填 | 版本号，决定 stage 目录与 tarball 名 |
| `--stage-dir` | `dist/stage/<tag>/` | 暂存目录 |
| `--out` | `dist/fusion-terms-artifacts-<tag>.tar.gz` | 输出包 |
| `--commit` | 由 git 推导 | 40 位 SHA；不给则从仓库读 |
| `--generated-at` | 当前时间 | UTC ISO8601；给固定值才可复现 |
| `--no-terms-sources` | 否 | 不含 `terms/*.txt` 与 `synonyms.tsv` |
| `--include-registry-sources` | 否 | 含 `terms/registry/*.tsv` |
| `--include-registry-exports` | 否 | 导出产物一并入包 |
| `--force` | 否 | 先删旧 stage 目录 |

## 11.3 manifest：发布包的身份证

`fusion_terms_manifest.json` 由 `generate_manifest` 生成，字段与来源：

| 字段 | 来源 | 用途 |
|---|---|---|
| `version` | `--version`（发布时等于 tag） | 版本一致性校验 |
| `commit` | `--commit` 或 git 推导 | 追溯"这份包由哪次提交产出" |
| `generated_at` | `--generated-at` 或当前时间 | 复现性；固定值才能生成逐字节相同的包 |
| `sha256` | 对 `--files` 逐个文件计算 | 下游校验文件未被改动 |
| `counts` | `--counts-from`（默认自动探测 `domain_terms_build_stats.json`） | 词表规模证据 |

```bash
# 1 在暂存目录上手工重算 manifest（打包后补跑也可）
python3 -m pipeline.generate_manifest --root dist/stage/v2026.11.08 \
--version v2026.11.08 --files domain_terms.txt

# 2 显式指定提交与时间戳
python3 -m pipeline.generate_manifest --root dist/stage/v2026.11.08 \
--version v2026.11.08 --commit "$(git rev-parse HEAD)" \
--generated-at 2026-11-18T00:00:00Z --files domain_terms.txt

# 3 指定 counts 来源
python3 -m pipeline.generate_manifest --root dist/stage/v2026.11.08 \
--version v2026.11.08 --files domain_terms.txt \
--counts-from domain_terms_build_stats.json
```

`--files` 是必填（一个或多个，相对 `--root`）。漏列一个文件，manifest 就少一条 sha256，下游 `verify_release_contract` 会把它当成"未声明文件"——这是设计意图，不是缺陷。

## 11.4 下游校验

```bash
# 1 校验契约（词表 + manifest sha256）
python3 -m pipeline.verify_release_contract --root dist/stage/v2026.11.08

# 2 文件名不是默认值时显式给出
python3 -m pipeline.verify_release_contract --root dist/stage/v2026.11.08 \
--domain-terms fusion_terms.txt --manifest fusion_terms_manifest.json

# 3 校验 tarball 的侧车哈希（dist 下与包同名的 .sha256）
sha256sum -c dist/fusion-terms-artifacts-v2026.11.08.tar.gz.sha256
```

判断标准：校验通过的输出不报缺文件、不报 sha256 不符、不报版本不一致。三类失败的含义分别是：

| 失败 | 含义 | 处置 |
|---|---|---|
| 缺文件 | 包里少东西，或 `--files` 漏列 | 重新打包，不要手工补文件 |
| sha256 不符 | 打包后被改过，或 manifest 过期 | 重算 manifest，或退回原包 |
| 版本不一致 | manifest 的 `version` 与目录名/tag 不符 | 用正确的 `--version` 重生成 |

## 11.5 输入法检查包

发布前通常还要一份"人可执行"的检查清单：

```bash
# 1 生成检查包（JSON + 打字词表 + 提示 TSV + Markdown 报告）
python3 -m pipeline.ime_acceptance_pack

# 2 指定必检词（可重复）与抽样条数
python3 -m pipeline.ime_acceptance_pack --must-have 托卡马克 --must-have 偏滤器 \
--pick-n 40

# 3 固定报告日期，便于对比两次检查
python3 -m pipeline.ime_acceptance_pack --report-date 2026-11-18
```

产物：`ime_acceptance_pack.json`、`ime_acceptance_terms.txt`（要打的词）、`ime_acceptance_terms_hints_tsv`（每词的提示）、`ime_acceptance_report.md`（人读版）。`--pick-n` 默认 30，且会被提升到至少 `--must-have` 的条数，避免必检词被截断。

## 11.6 离线发布前检查原则

运行期只读本地文件，这条原则的推论是：**下游不得在运行时联网取词表、不得在运行时重算词表。** 集成期（装包、建索引、部署词库）可以跑 Python、可以下载资产；运行期只做文件校验与加载。把这条写进下游的部署文档，比在发布说明里强调"请勿修改包内容"有效得多。
