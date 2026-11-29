# 第 9 章 Registry 导出：一份事实源，多种消费形态

同一份 Registry 要被翻译、检索、输入法、报告检查、知识图谱同时消费，而每个消费方要的格式都不一样。`export_registry` 负责把四表投影成各消费方的产物。

## 9.1 一次全量导出

```bash
# 1 默认导出（Vale 接受/拒绝词表，其他产物不生成）
python3 -m pipeline.export_registry

# 2 全量导出六个产物
python3 -m pipeline.export_registry --query-expansions --tag-rules \
--substitutions --vale-substitute --translation-dict

# 3 跳过 Vale（只做别的产物）
python3 -m pipeline.export_registry --no-vale --translation-dict

# 4 换输出目录做实验
python3 -m pipeline.export_registry --out-dir /tmp/exports
```

取消注释式开关是本模块的设计：默认只做最常用的一件事（Vale），其余按需打开，避免"跑一条命令就写满整个 artifacts 目录"。

## 9.2 产物一览（实测规模）

| 产物 | 开关 | 行数/规模（实测） | 消费方 |
|---|---|---|---|
| `artifacts/vale/accept.txt` | 默认 | 8102 行 | Vale 拼写检查白名单 |
| `artifacts/vale/reject.txt` | 默认 | 2147 行 | Vale 错写拦截 |
| `artifacts/vale/terminology_substitute.yml` | `--vale-substitute` | 2154 行 | Vale 替换建议 |
| `artifacts/translation_dict.json` | `--translation-dict` | en2zh 4676 / en2zh_short 396 / zh2en 3419 | 自动翻译与双语检索 |
| `artifacts/query_expansions.json` | `--query-expansions` | alias_index 10251 / concepts 3075 | 检索查询扩展 |
| `artifacts/tag_rules.jsonl` | `--tag-rules` | 10251 行 | 文档打标签 |
| `artifacts/terminology_substitutions.tsv` | `--substitutions` | 2149 行（含表头） | 强语义替换表 |
| `artifacts/registry_exports.json` | 总汇总 | 各产物计数与路径 | 审计与下游检查 |

`translation_dict.json` 有三个顶层字典，用法不同：

| 键 | 方向 | 规模 | 备注 |
|---|---|---|---|
| `en2zh` | 英文 → 中文 | 4676 | 键长度 ≥ `[export] min_en_key_len`（默认 3） |
| `en2zh_short` | 短英文键 → 中文 | 396 | 长度 <3 的键，如 `BB`、`Ti`，需上下文判断，故单列 |
| `zh2en` | 中文 → 英文 | 3419 | 反向检索与英译产出 |

`en2zh_short` 的存在理由：`Ti`（钛/氚指数？）这类两三字符的键在多义词场景下几乎必然误匹配，把它们分出去让消费方自行决定是否使用，比混在主字典里安全。

## 9.3 产物字段与消费注意

`terminology_substitutions.tsv` 与 `vale/terminology_substitute.yml` 承载的是"强语义替换"：`forbidden`／`deprecated` 写法 → 首选写法。它们**不是**同义词表——同义词表（`synonyms.tsv`）用于归一，替换表用于纠错提示，二者不可互换。

`tag_rules.jsonl` 一行一条规则，由别名行投影而来，规模与 aliases 相同（10251）。注意它是 JSONL：一行一条完整 JSON，不要按 JSON 数组解析。

`query_expansions.json` 的结构是"别名索引 + 概念表"：`alias_index` 的键是别名，值是概念 id；`concepts` 是概念 id → 首选写法。检索侧先用 `alias_index` 把查询词归一到概念，再用 `concepts` 取出规范表达。

## 9.4 导出后的三件核对

```bash
# 1 产物是否齐（缺哪个就是对应开关没开）
ls -lh artifacts/vale artifacts/translation_dict.json artifacts/query_expansions.json \
artifacts/tag_rules.jsonl artifacts/terminology_substitutions.tsv

# 2 行数与 aliases 对得上（tag_rules 应与 aliases 数据行数一致）
wc -l artifacts/tag_rules.jsonl terms/registry/aliases.tsv

# 3 汇总检查
python3 -c "import json;print(json.load(open('artifacts/registry_exports.json'))['counts'])"
```

判断标准：`tag_rules.jsonl` 的行数与 `validate_registry` 的 aliases 计数（10251）相等；`accept.txt` + `reject.txt` 大致覆盖概念 + 别名的白/黑划分；`translation_dict` 的三个字典规模与上表同量级。对不上时先重跑 `validate_registry`——导出是四表的纯函数，四表有问题必然先在导出侧体现。

## 9.5 下游怎么接

| 消费方 | 接哪个产物 | 集成期做法 | 运行期做法 |
|---|---|---|---|
| Vale | `vale/*.txt`、`terminology_substitute.yml` | 复制到 `.vale/styles/` | 只读本地文件 |
| 自动翻译 | `translation_dict.json` | 载入进程内存 | 只读、不联网 |
| 双语检索 | `query_expansions.json` | 建索引 | 只读索引 |
| 知识图谱 | `tag_rules.jsonl`、`query_expansions.json` | 导入图库 | 查询期只读 |
| 输入法 | `domain_terms.txt` → 第 10 章 | 生成词典并导入 | 无 |

原则与第 11 章一致：**产物在集成期生成，运行期只做本地读取。** 运行期再去算一遍，等于把可复现性交给了环境。
