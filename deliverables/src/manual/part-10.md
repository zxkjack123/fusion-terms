# 第 10 章 Rime / fcitx 集成：把词表送进输入法

前九章都在仓库里做事，本章第一次碰仓库外的世界：用户输入法的词库。这一段的失败代价不对称——词表写坏了可以重算，把用户的用户词库写坏了很难赔。所以本章的流程是"先备份、再写入、失败必回滚"。

![图 10-1 Rime / fcitx 安全导入：备份 → 写入 → 校验 → 成功可选重启 / 失败回滚](../../figures/fig06-rime-import.png)

## 10.1 四个模块各管一段

| 模块 | 行数 | 职责 | 会不会碰用户目录 |
|---|---|---|---|
| `generate_dict_yaml` | 226 | 由词表生成 `.dict.yaml`（成品词典） | 不会（默认写 `artifacts/`） |
| `rime_export` | 242 | 生成"导入载荷"文件，可选触发导入 | 只有加 `--import` 才会 |
| `rime_import_safe` | 613 | 生成载荷 + 备份 + 导入 + 回滚 | 加 `--import` 才会 |
| `sync_to_fcitx` | 87 | 把词表复制到 fcitx 的 wordlists 目录 | 会（默认写 `sync_dest`） |

选择建议：日常构建只用 `generate_dict_yaml`（纯产物，零风险）；要真正进输入法时用 `rime_import_safe`（它带备份与回滚）；

## 10.2 生成成品词典

```bash
# 1 默认生成 artifacts/fusion_terms.dict.yaml
python3 -m pipeline.generate_dict_yaml

# 2 指定输入词表与输出路径、词典名与版本
python3 -m pipeline.generate_dict_yaml --input artifacts/domain_terms.txt \
--output artifacts/fusion_terms.dict.yaml --name fusion_terms --version 0.1

# 3 指定外部导入脚本（默认取 [rime] import_script）
python3 -m pipeline.generate_dict_yaml --rime-script ~/.local/bin/rime_import_wordlist.py
```

默认值来自 `config.toml` 的 `[rime]` 段：`dict_name = "rime_ice"`、`import_script = "~/.local/bin/rime_import_wordlist.py"`。`--name` 是**词典名**（写进 YAML 的 `name:` 字段），与 `dict_name` 不是同一件事：`dict_name` 是"导入到哪个已装词典"，`--name` 是"这份新词典叫什么"。

## 10.3 安全导入：备份与回滚

```bash
# 1 只看会发生什么（生成载荷，不导入）
python3 -m pipeline.rime_import_safe --dry-run

# 2 生成载荷并导入，显式备份两个位置（可重复给出，文件或目录都行）
python3 -m pipeline.rime_import_safe --import \
--backup-path ~/.local/share/fcitx5/rime \
--backup-path ~/.config/fcitx5/rime

# 3 指定备份根与快照名（快照名固定便于可复现实验）
python3 -m pipeline.rime_import_safe --import --backup-path ~/.local/share/fcitx5/rime \
--backup-root artifacts/rime_backups --backup-name manual-20261118

# 4 userdb 被占用时选择不自动重启 fcitx
python3 -m pipeline.rime_import_safe --import --no-restart-fcitx \
--backup-path ~/.local/share/fcitx5/rime

# 5 回滚：给出备份清单路径，脚本按清单一文件一文件还原后退出
python3 -m pipeline.rime_import_safe --rollback artifacts/rime_backups/<快照>/manifest.json

# 6 只生成载荷（等价于 dry-run，用于先在 CI 里产文件）
python3 -m pipeline.rime_import_safe --output artifacts/.rime_import_rime_ice.txt
```

参数要点：

| 参数 | 语义 | 不填会怎样 |
|---|---|---|
| `--import` | 真导入；**要求至少一个 `--backup-path`** | 只生成载荷（安全的默认行为） |
| `--dry-run` | 只生成载荷，覆盖 `--import` | — |
| `--backup-path` | 导入前要备份的位置，可重复 | 没有备份就不允许导入 |
| `--backup-root` | 备份根目录，默认 `artifacts/rime_backups` | 快照落在默认位置 |
| `--backup-name` | 快照名，默认时间戳 | 每次一个新快照，逐次累积 |
| `--rollback` | 按 `manifest.json` 还原并退出 | — |
| `--no-restart-fcitx` | userdb 锁定时不自动重启 fcitx | 默认会尝试重启 |
| `--rime-user-dir` | 覆盖 Rime 用户目录（如 `~/.config/fcitx/rime`） | 用外部脚本的默认值 |
| `--dict-name` | 导入到哪个词典，默认 `rime_ice` | 用 `rime_ice` |
| `--include-non-cjk` | 也导入非中文词条 | 非 CJK 词不导入 |

回滚的正确姿势：**先看清单再执行**。

```bash
# 看这次备份到底存了什么（几个文件、路径、字节数）
python3 -c "import json,sys;d=json.load(open('artifacts/rime_backups/<快照>/manifest.json'));print(json.dumps(d,ensure_ascii=False,indent=2)[:800])"

# 确认无误后回滚
python3 -m pipeline.rime_import_safe --rollback artifacts/rime_backups/<快照>/manifest.json
```

## 10.4 userdb 锁与 DBus：两种"预期失败"

| 症状 | 根因 | 处置 |
|---|---|---|
| 导入时报 userdb 被锁 | fcitx5 正占用 `*.userdb` | 先退出输入法或用 `--no-restart-fcitx` 观察；重启后重试 |
| `DBus` 连接失败 | 无桌面会话（SSH/容器/CI） | 属预期失败；只做 `--dry-run`，不导入 |
| 重启 fcitx 后词仍未出现 | 词典未部署或被别的 `dict_name` 覆盖 | 查 `--dict-name` 与已装词典名；确认 YAML 已落到用户目录 |
| 备份目录里出现大量快照 | 默认时间戳命名 + 每次 `--import` | 定期清理旧快照，保留最近 5 个即可 |

无桌面环境下的正确做法（第 3 份文档《无图形界面使用说明》有完整版）：只跑 `--dry-run` 生成载荷，把载荷作为发布产物，导入由本机用户自己做。

## 10.5 与 fcitx wordlists 的旧接法

```bash
# 1 同步到配置里指定的 wordlists 路径（[rime] sync_dest）
python3 -m pipeline.sync_to_fcitx

# 2 同步到指定位置
python3 -m pipeline.sync_to_fcitx --dest ~/.config/fcitx/rime/wordlists/domain_terms.txt
```

`sync_to_fcitx` 只做文件复制，不带备份也不带回滚。它适合"外部输入法自己会监视这个目录"的场景，不适合"要精确控制导入内容"的场景。

## 10.6 三条边界

1. **仓库是唯一事实源**：`artifacts/.rime_import_*.txt`、`artifacts/rime_backups/`、`*.userdb` 都是本机状态，不进 Git。
2. **导入不是构建**：构建（第 8 章）与词典生成可以进 CI；导入只能在有桌面会话的机器上做。
3. **失败要留痕**：任何一次导入失败，保留 `manifest.json` 与命令输出，那是回滚的唯一依据。
