# 第 14 章 命令行全量参考

本章按"一条命令一段"给全部入口。参数名与必选性均取自实测 `--help`；退出码统一为 0 成功、非 0 失败（具体数值未逐模块实测，判断标准只看 0 与非 0）。

![图 14-1 CLI 地图：17 个 pipeline 模块分五组，括号内为源码行数](../../figures/fig07-cli-map.png)

## 14.1 总表

| 模块 | 用途 | 必选参数 | 常用可选 | 主要产物 | 退出码 |
|---|---|---|---|---|---|
| `extract_candidates` | 语料 → 候选词 | 无 | `--source-root`、`--exclude-glob`、`--incremental`、`--topk-zh` | `candidates_*.tsv`、`extract_stats.json` | 0 / 非0 |
| `review_pack` | 候选与基线做差，出审阅包 | 无 | `--out-dir` | `review_pack/*.tsv`、`summary.json` | 0 / 非0 |
| `apply_decisions` | 决策回写 `terms/` | 无 | `--decisions`、`--apply` | 改 `allowlist_*`、`denylist`、`synonyms` | 0 / 非0 |
| `build_terms` | 清单 → 最终词表 | 无 | `--keep-aliases`、`--output`、`--exclude-file`、`--no-exclude-file` | `domain_terms.txt`、`*_build_stats.json` | 0 / 非0 |
| `export_registry` | 四表 → 消费方产物 | 无 | `--translation-dict`、`--query-expansions`、`--tag-rules`、`--substitutions`、`--vale-substitute`、`--no-vale` | `translation_dict.json` 等六类 | 0 / 非0 |
| `generate_dict_yaml` | 词表 → Rime 词典 YAML | 无 | `--input`、`--output`、`--name`、`--version`、`--rime-script` | `fusion_terms.dict.yaml` | 0 / 非0 |
| `rime_export` | 词表 → 导入载荷（可选导入） | 无 | `--import`、`--dict-name`、`--include-non-cjk`、`--no-restart-fcitx` | `.rime_import_*.txt` | 0 / 非0 |
| `rime_import_safe` | 载荷 + 备份 + 导入 + 回滚 | 无 | `--import`、`--dry-run`、`--backup-path`、`--rollback` | 载荷、`rime_backups/<快照>/` | 0 / 非0 |
| `sync_to_fcitx` | 词表复制到 fcitx wordlists | 无 | `--input`、`--dest` | `sync_dest` 目标文件 | 0 / 非0 |
| `release_pack` | 打发布包 | `--tag` | `--stage-dir`、`--out`、`--force`、`--include-registry-*` | `dist/stage/<tag>/`、`.tar.gz` | 0 / 非0 |
| `generate_manifest` | 生成 manifest | `--root`、`--version`、`--files` | `--commit`、`--generated-at`、`--counts-from`、`--output` | `fusion_terms_manifest.json` | 0 / 非0 |
| `verify_release_contract` | 发布契约校验 | `--root` | `--domain-terms`、`--manifest` | 无（只输出结论） | 0 / 非0 |
| `validate_registry` | 四表校验 | 无 | `--terms-dir` | 无（只输出结论） | 0 / 非0 |
| `ime_acceptance_pack` | 输入法检查包 | 无 | `--must-have`、`--pick-n`、`--report-date` | 4 个检查产物 | 0 / 非0 |
| `proper_names` | 专名清单检查 | 无 | `--ledger`、`--self-test` | 无（只输出结论） | 0 / 非0 |
| `paper_audit`（scripts） | 稿件术语一致性 | 无 | `--registry-dir`、`--out-json` | 审计 JSON | 0 / 非0 |
| `sample_gold`（scripts） | 抽样校对集 | `--out-dir`、`--size` | `--seed` | 样本清单 | 0 / 非0 |

## 14.2 逐模块最小示例

```bash
# 语料提取（默认配置，开箱可跑）
python3 -m pipeline.extract_candidates

# 审阅包（与基线做差）
python3 -m pipeline.review_pack

# 决策回写（先 dry-run 再 --apply）
python3 -m pipeline.apply_decisions --decisions artifacts/review_pack/decisions.tsv
python3 -m pipeline.apply_decisions --decisions artifacts/review_pack/decisions.tsv --apply

# 词表构建（保留同义别名形式）
python3 -m pipeline.build_terms --keep-aliases

# 全量导出
python3 -m pipeline.export_registry --translation-dict --query-expansions --tag-rules \
--substitutions --vale-substitute

# 词典 YAML（自定义名与版本）
python3 -m pipeline.generate_dict_yaml --name fusion_terms --version 0.1

# 导入载荷（不导入）
python3 -m pipeline.rime_export --output artifacts/.rime_import_rime_ice.txt

# 安全导入（带备份）
python3 -m pipeline.rime_import_safe --import --backup-path ~/.local/share/fcitx5/rime

# 回滚
python3 -m pipeline.rime_import_safe --rollback artifacts/rime_backups/<快照>/manifest.json

# 同步到 fcitx wordlists
python3 -m pipeline.sync_to_fcitx --dest ~/.config/fcitx/rime/wordlists/domain_terms.txt

# 发布打包（固定提交与时间戳）
python3 -m pipeline.release_pack --tag v2026.11.08 --commit "$(git rev-parse HEAD)" \
--generated-at 2026-11-18T00:00:00Z

# manifest 重算
python3 -m pipeline.generate_manifest --root dist/stage/v2026.11.08 \
--version v2026.11.08 --files domain_terms.txt

# 契约校验
python3 -m pipeline.verify_release_contract --root dist/stage/v2026.11.08

# 四表校验
python3 -m pipeline.validate_registry

# 输入法检查包
python3 -m pipeline.ime_acceptance_pack --must-have 托卡马克 --pick-n 40

# 专名清单检查与检查
python3 -m pipeline.proper_names
python3 -m pipeline.proper_names --self-test

# 稿件术语审计
python3 scripts/paper_audit.py --out-json artifacts/paper_audit.json
```

## 14.3 参数风格约定

| 约定 | 例子 | 注意 |
|---|---|---|
| 开关类无值 | `--apply`、`--import`、`--dry-run`、`--force` | 不要写成 `--apply=true`，argparse 会当成位置参数 |
| 可重复参数 | `--backup-path a --backup-path b`、`--exclude-glob '*.md'` | 重复给出是"追加"，不是覆盖 |
| 路径参数 | `--out-dir artifacts/x` | 相对路径相对**当前工作目录**，不是相对配置文件 |
| 覆盖优先级 | CLI > `config.toml` > 内置默认 | 同一项三处都有时以 CLI 为准 |
| 只输出结论的模块 | `validate_registry`、`verify_release_contract`、`proper_names` | 它们不写产物，靠退出码与标准输出判定 |

## 14.4 一次完整发布链（照着跑）

```bash
# 1 数据发布前检查
python3 -m pipeline.validate_registry

# 2 词表
python3 -m pipeline.build_terms

# 3 导出
python3 -m pipeline.export_registry --translation-dict --query-expansions --tag-rules \
--substitutions --vale-substitute

# 4 测试
python3 -m pytest -q

# 5 打包（带注册表源与导出产物）
python3 -m pipeline.release_pack --tag v2026.11.08 \
--include-registry-sources --include-registry-exports \
--translation-dict --query-expansions --tag-rules --substitutions --vale-substitute

# 6 契约校验（本地暂存目录）
python3 -m pipeline.verify_release_contract --root dist/stage/v2026.11.08

# 7 侧车哈希核对
sha256sum -c dist/fusion-terms-artifacts-v2026.11.08.tar.gz.sha256
```

七步全绿才算发布完成。任一步非 0 就停下修，不要"先打包后补校验"——包一旦出去就没有回头路。

## 14.5 常见用法组合

| 场景 | 命令组合 |
|---|---|
| 只更新输入法词表 | `build_terms` → `generate_dict_yaml`（不碰用户目录） |
| 只更新 Vale 规则 | `export_registry`（默认即 Vale） |
| 复现某个历史版本 | `git checkout <tag>` → `release_pack --tag <tag>` → `verify_release_contract` |
| 实验新候选阈值 | `extract_candidates --out-dir /tmp/x --topk-zh 200` → `review_pack --out-dir /tmp/x` |
| 改了清单要验证没写坏 | `validate_registry` → `build_terms` → `pytest -q` |
