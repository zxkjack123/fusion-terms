# 第 15 章 运维与故障排查

本章按"症状 → 最可能根因 → 取证命令 → 处置"给一张表，再补规模与耗时的实话。

## 15.1 症状速查表

| # | 症状 | 最可能根因 | 取证命令 | 处置 |
|---|---|---|---|---|
| 1 | `registry validation failed: ... is not valid UTF-8` | 文件是 GBK 或混入 BOM | `iconv -f UTF-8 -t UTF-8 <file> >/dev/null` | 转码为 UTF-8 无 BOM 后重跑 |
| 2 | 校验报 `unknown concept_id` | 别名/证据引用了不存在的概念 | `grep -n "<id>" terms/registry/concepts.tsv` | 补概念行或改 id |
| 3 | 校验报 `forbidden/deprecated aliases must not appear in IME allowlists` | 禁用写法又进了白名单 | `grep -rn "<别名>" terms/allowlist_*.txt` | 从白名单删该行 |
| 4 | `build_terms` 报 token-only 错误 | 词里有空格/全角空格/不可见字符 | `python3 -c "print([hex(ord(c)) for c in '词'])"` | 去空格；不可见字符整行重写 |
| 5 | 词表少了某词，但 allowlist 里有 | 顺序链被 denylist/proper_names 拦掉 | 第 8 章排查树 Q2/Q4 | 按对应分支处理 |
| 6 | 词表条数与 `zh + en` 对不上 | 有既非中文也非英文的条目 | `python3 -c` 逐行判 `_is_zh_term` | 清掉符号/混排串 |
| 7 | 导出产物缺失 | 对应开关没开 | `ls artifacts/` 与 9.2 表比对 | 加 `--translation-dict` 等开关重跑 |
| 8 | `tag_rules.jsonl` 行数与 aliases 不符 | 导出前四表已变、或导出时读错目录 | `wc -l` 两处比对 | 重跑 `export_registry` |
| 9 | 导入 Rime 报 userdb 被锁 | fcitx5 正占用用户词库 | `ls ~/.local/share/fcitx5/rime/*.userdb` | 退出输入法；或 `--no-restart-fcitx` 后重试 |
| 10 | 导入报 DBus 连接失败 | 无桌面会话（SSH/容器/CI） | `echo $DBUS_SESSION_BUS_ADDRESS` | 只做 `--dry-run`；导入交给本机 |
| 11 | 回滚后输入法反而更乱 | 回滚清单与导入快照不匹配 | 读 `manifest.json` 的路径与时间 | 找对应快照重回滚；不要跨快照混用 |
| 12 | `verify_release_contract` 报缺文件 | `--files` 漏列，或包被裁剪 | `tar -tzf <包> \| sort` | 重新打包，不手工补文件 |
| 13 | sha256 校验不符 | 打包后被改动或 manifest 过期 | `sha256sum -c <侧车>` | 重算 manifest 或退回原包 |
| 14 | 提交被 `validate-registry` 拒 | 暂存区有 `terms/` 改动未过校验 | `git diff --cached --stat` | 跑一次校验，修完再提交 |
| 15 | CI 覆盖范围不足 45% | 新代码未覆盖 | 本地 `pytest --cov=pipeline --cov-fail-under=45` | 补用例，不用 `# pragma: no cover` 糊 |
| 16 | `ruff format --check` 失败 | 有文件会被格式化改写 | `ruff format --check .` | `ruff format .` 后重跑 |

## 15.2 取证的三条纪律

1. **先拿现场再改东西**：报错原文、退出码、文件与行号，缺一项就别动手。
2. **一次只改一个变量**：改完立刻用同一条命令复验；两次不收敛就停下来换路。
3. **改数据前先留副本**：`terms/` 与 `artifacts/` 的改动都走原子写，但人工 `sed -i` 不在保护范围内。

## 15.3 规模与耗时（实话版）

| 环节 | 规模 | 耗时 |
|---|---|---|
| `validate_registry` | 3075 / 10251 / 3202 / 6150 | 秒级（本地实测，2026-11-18） |
| `pytest -q` | 211 个用例 | 十秒级（本地实测） |
| `build_terms` | 6530 条输出 | 秒级（本地实测） |
| `export_registry`（全量） | 六类产物，最大 10251 行 | 视环境而定 |
| `extract_candidates` | 取决于语料量 | 视语料规模而定 |
| `rime_import_safe --import` | 取决于用户词库大小 | 视词库规模而定 |
| `release_pack` | 暂存 + tar.gz | 秒级（本地实测） |

需要对外给出耗时数据时，按实际语料规模与机器配置单独计时并记录。

## 15.4 备份与清理

| 目录 | 内容 | 能否删 |
|---|---|---|
| `artifacts/.cache/extract_v1/` | 增量缓存 | 可删（删了下次全量重算） |
| `artifacts/rime_backups/` | 导入备份快照 | 保留最近 5 个；更早的可删 |
| `artifacts/registry-evidence/<时间戳>/` | 证据快照 | 保留（追溯用），体积大时可归档到冷存储 |
| `dist/` | 历史发布包 | 保留 tag 对应的，临时实验包可删 |
| `terms/` | **事实源** | 不可删，不可绕过校验直接改 |

删除动作先在终端打印目标清单，确认路径无误再执行；不要在变量展开的路径上做递归删除。

## 15.5 排障顺序

遇到一小时内解不掉的故障，按这个顺序走，而不是从最熟的模块开始猜：

1. **判层级**：是数据问题（校验报错、计数不符）、代码问题（测试失败、类型错误）、环境问题（DBus、字体、locale）还是流程问题（开关没开、目录错）？
2. **找最小复现**：能用 `--terms-dir /tmp/...`、`--out-dir /tmp/...` 复现的，就别在真实目录上试。
3. **查既有**：仓库里有没有同症状的历史提交、脚本或 `docs/dev/` 记录；有就复用，不要新写一个。
4. **改一处、验一处**：同一条命令复验，两次不收敛就换层。

## 15.6 三个典型事故的复盘要点

| 事故 | 教训 |
|---|---|
| 词表少词但查不出原因 | 链路上有四层过滤（deny / synonym / 专名 / 白名单），必须按第 8 章顺序逐层排除 |
| 导入后输入法词库损坏 | 备份是导入的前置条件，不是可选项；回滚必须按同一快照 |
| 发布包与 manifest 不一致 | `--files` 与包内容必须同一次生成，不能手工补 |
