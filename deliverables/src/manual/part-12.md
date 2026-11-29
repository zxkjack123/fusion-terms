# 第 12 章 质量保障：六级发布前检查与本地复现

本章把散落在各章的检查收成一条链：编码门 → 校验器 → 测试 → 提交钩子 → 发布契约 → manifest。越靠前的层越便宜，同一类缺陷要尽量在最便宜的那层拦住。

![图 12-1 质量阶梯：六级发布前检查与每一级的失败形态](../../figures/fig08-qa-ladder.png)

## 12.1 六级发布前检查

| 级 | 发布前检查 | 触发点 | 失败形态 | 典型耗时 |
|---|---|---|---|---|
| ① 编码门 | 严格 UTF-8 读取，非 UTF-8 立即失败 | 读 `terms/`、TSV 产物 | 抛错并给出文件路径与解码位置 | 毫秒 |
| ② 校验器 | `validate_registry` | 本地手跑 / pre-commit / 发布前 | `registry validation failed: <文件>:<行号>: <原因>` | 秒级 |
| ③ 测试 | `pytest -q` | 本地 / pre-commit / CI | 断言失败 + fixture 名 | 十秒级 |
| ④ 提交钩子 | pre-commit（8 个 hook） | `git commit` | 钩子拒绝本次提交 | 十秒级 |
| ⑤ 发布契约 | `verify_release_contract` | 打包后 / 下游首次加载 | 缺文件 / sha256 不符 / 版本不一致 | 秒级 |
| ⑥ manifest | `generate_manifest` 的计数与哈希 | 打包时 | 计数与 stats 不符 | 秒级 |

## 12.2 提交时到底跑哪些钩子

`.pre-commit-config.yaml` 实测配置：

| hook | 来源 | 作用 | 备注 |
|---|---|---|---|
| `trailing-whitespace` | pre-commit-hooks v4.6.0 | 去行尾空白 | TSV 里的行尾空格会让整词匹配失败，这条很关键 |
| `end-of-file-fixer` | 同 | 保证文件以单换行结尾 | 防止 diff 噪声 |
| `check-merge-conflict` | 同 | 拦下冲突标记 | — |
| `check-yaml` / `check-toml` | 同 | 语法校验 | `config.toml` 坏了会静默读默认值，这条拦它 |
| `ruff` | ruff-pre-commit v0.17.2 | 代码检查（`args: ["."]`，全仓） | 与 `requirements-dev.txt` 的 ruff pin 保持同步 |
| `validate-registry` | local | `python3 -m pipeline.validate_registry` | 只在暂存区涉及 `^terms/` 时跑 |
| `pytest` | local | `pytest -q` | 可用 `SKIP=pytest git commit` 临时跳过 |

判断标准：提交被拒时读钩子名。`validate-registry` 被拒 → 去第 7 章查报错；`ruff` 被拒 → 是代码风格问题，不是数据问题；`pytest` 被拒 → 先看失败用例，别急着 `SKIP`。

## 12.3 CI 跑什么

`.github/workflows/ci.yml` 实测步骤，矩阵为 Python 3.10 / 3.11 / 3.12：

```
pytest --cov=pipeline --cov-fail-under=45
mypy pipeline/ --ignore-missing-imports --no-error-summary
ruff check .
ruff format --check .
python -m compileall -q pipeline tests
python3 -m pipeline.validate_registry
```

这条门槛的含义是"覆盖底线"，不是"覆盖等于质量"——数值逻辑的正确性靠 fixture 与断言，不靠行覆盖。

## 12.4 本地复现 CI 一次跑完

```bash
# 1 依赖（与 CI 同一份清单）
python3 -m pip install -r requirements-dev.txt

# 2 测试 + 覆盖范围门槛
python3 -m pytest --cov=pipeline --cov-fail-under=45

# 3 类型检查
python3 -m mypy pipeline/ --ignore-missing-imports --no-error-summary

# 4 风格与格式
python3 -m ruff check .
python3 -m ruff format --check .

# 5 编译检查（拦语法错误与循环导入之外的坏件）
python3 -m compileall -q pipeline tests

# 6 数据发布前检查
python3 -m pipeline.validate_registry

# 7 提交钩子全跑（不提交）
pre-commit run --all-files
```

判断标准：七条命令全部退出码 0。`ruff format --check` 失败说明有文件会被格式化改写，直接 `ruff format .` 后重跑；`mypy` 失败先看是否是新代码引入的类型错误，别用 `# type: ignore` 糊过去。

## 12.5 编码门与坏字节

编码门不是"要不要做"的选择题，它是数据链的物理前提：一个 GBK 文件混进 `terms/`，校验器会在读入阶段失败，而报错信息会指向 `.tsv` 而不是原始来源。

```bash
# 1 找出非 UTF-8 文件（合同 ls 递归太危险，只在仓库内定点扫）
git ls-files 'terms/*' | while read -r f; do iconv -f UTF-8 -t UTF-8 "$f" >/dev/null 2>&1 || echo "非UTF-8: $f"; done

# 2 找 U+FFFD（解码失败留下的替换符）
git grep -n $'\ufffd' -- 'terms/*.txt' 'terms/registry/*.tsv' | head -20

# 3 找 CRLF
git grep -lI $'\r' -- 'terms/*' | head -20
```

三类问题的处置各不相同：非 UTF-8 → 转码后重新校验；U+FFFD → 该行内容已坏，必须回到原始来源重抄，不能"猜"；CRLF → 统一转 LF 后重跑（`\r` 会让 `alias` 列匹配不上，人眼完全看不出）。

## 12.6 Vale 与报告侧检查

`artifacts/vale/` 下的 `accept.txt`（8102 行）与 `reject.txt`（2147 行）是给报告写作侧用的词表：前者让 Vale 放过领域词，后者让 Vale 拦下错写。`terminology_substitute.yml`（2154 行）给出替换建议。

```bash
# 1 导出 Vale 词表（默认行为）
python3 -m pipeline.export_registry

# 2 单独重出替换规则
python3 -m pipeline.export_registry --vale-substitute

# 3 核对规模
wc -l artifacts/vale/accept.txt artifacts/vale/reject.txt
```

判断标准：`reject.txt` 的条目数与 Registry 中 `forbidden` kind 的别名数同量级；如果差一个数量级，说明 kind 标注有系统性错误，先跑一次别名分布统计（第 2 章的统计命令）。

## 12.7 检查基线

| 基线项 | 当前值 | 采集方式 |
|---|---|---|
| 测试 | 211 passed | `pytest -q`（2026-11-18 复跑） |
| 注册表 | 3075 / 10251 / 3202 / 6150 | `validate_registry` |
| 词表 | 6530 条（zh 3904 / en 2626） | `build_stats.json` |
| 覆盖范围门槛 | 45% | `ci.yml` |
| 钩子数 | 8（含 2 个 local） | `.pre-commit-config.yaml` |

这五项任一项变化都要在变更记录里写清原因；只写"数字变了"无法追溯（第 16 章附录 D）。
