# 第 7 章 Registry 与校验

`terms/registry/` 是这台机器上最贵的东西：四张 TSV，三千多条概念、上万条别名、上万条定义，每一条都要能追溯到出处。本章讲四表怎么读、字段怎么写、校验器会拦什么。

## 7.1 四表的分工

| 表 | 角色 | 规模（`validate_registry` 实测 2026-11-18） |
|---|---|---|
| `concepts.tsv` | 概念节点：一个概念一行，身份由 `concept_id` 锚定 | 3075 |
| `aliases.tsv` | 别名边：某个写法指向哪个概念，带 `kind` 语义 | 10251 |
| `evidence.tsv` | 证据边：某个概念在哪个出处被怎么写 | 3202 |
| `definitions.tsv` | 定义属性：概念的释义与语言 | 6150 |

派生比值可以直接当体检指标用：别名/概念 = 3.33、定义/概念 = 2.00、证据/概念 = 1.04。别名比过低说明同义写法没收全；证据比低于 1 说明有概念挂了定义却没有任何出处。

![图 7-1 Registry 四表规模与派生比值（数据源：validate_registry 实测）](../../figures/fig09-registry-scale.png)

## 7.2 concepts.tsv 字段

表头（实测，文件首行注释）：`concept_id  category  preferred_zh  preferred_en  preferred_abbr  status  notes  source`

| 字段 | 必填 | 规则 | 说明 |
|---|---|---|---|
| `concept_id` | 是 | **只能**小写字母/数字加连字符（如 `neutral-beam-injection`） | 校验器逐行正则检查，不合规直接报 `invalid concept_id ... (expected lowercase letters/digits with hyphens)` |
| `category` | 是 | 自由文本，常见值：device、physics、engineering、material、code | 用于导出层的分组过滤 |
| `preferred_zh` | 是 | 中文首选写法 | 为空则概念无法进中文词表 |
| `preferred_en` | 是 | 英文首选；**可以是短语** | 注册表层允许短语，IME 导出时必须再切词 |
| `preferred_abbr` | 否 | 缩写（`ITER`、`TBR`） | 进 abbr 语言别名通道 |
| `status` | 是 | `active｜deprecated｜draft` | deprecated 概念不再进 IME 白名单 |
| `notes` | 否 | 备注 | 不要放"待确认"这类临时标记 |
| `source` | 是 | 出处标识（如 `ITER-glossary`） | 与 `evidence.tsv` 的 `source` 词汇表对齐 |

`concept_id` 一旦发布就不能改：别名、证据、定义、导出产物、下游引用全部挂在它上面。要改写法，改 `preferred_zh`／`preferred_en`，不要改 id。

## 7.3 aliases.tsv 字段与 kind 语义

表头：`alias  concept_id  lang  kind  comment`

| 字段 | 规则 | 说明 |
|---|---|---|
| `alias` | 非空；整行按 TSV 解析 | 空别名报 `alias is empty` |
| `concept_id` | 必须已存在于 concepts.tsv | 否则报 `unknown concept_id` |
| `lang` | 枚举 `zh｜en｜abbr｜mixed｜unknown` | 枚举外的值会被拒 |
| `kind` | 枚举 `preferred｜alias｜deprecated｜forbidden` | 枚举外的值报 `invalid kind ... (allowed: [...])` |
| `comment` | 自由文本 | 用于记录"为什么禁" |

四种 kind 的语义差别必须分清，它们决定下游行为：

| kind | 含义 | 下游效果 |
|---|---|---|
| `preferred` | 首选写法本身（同一条概念在 zh/en 各一条） | 进白名单；进翻译字典的正向键 |
| `alias` | 合法同义写法 | 进白名单；可进查询扩展 |
| `deprecated` | 旧写法，仍可能出现 | **不进** IME 白名单，只在替换规则里提示 |
| `forbidden` | 明令禁止的错写 | 进 Vale reject 与替换规则，用于纠错 |

一条跨文件约束：`forbidden` 与 `deprecated` 的写法**不得出现在任何 IME 白名单**（`terms/allowlist_*.txt`、`proper_names.txt` 的白名单段）。校验器专门检查这条，报错文案是 `forbidden/deprecated aliases must not appear in IME allowlists`。它防的是"一边禁用、一边又把错写打进输入法"这种自相矛盾。

## 7.4 evidence.tsv 与 definitions.tsv

`evidence.tsv` 表头：`concept_id  source  quote  added_by  added_at`。要点：`source` 不能为空，也不能用占位值（校验器会拒 `placeholder evidence source`）；`quote` 放原文片段，用于复核"这条概念确实出自这里"。`added_at` 用 ISO 日期（`YYYY-MM-DD`）。

`definitions.tsv` 表头：`concept_id  lang  definition  source`。`definition` 与 `source` 都不可为空。定义**只是属性**，不参与概念合并：两个概念可以有几乎一样的定义，是否合并由 `concept_id` 决定。

## 7.5 跑校验

```bash
# 1 校验默认目录 terms/
python3 -m pipeline.validate_registry

# 2 校验别的清单目录（实验分支）
python3 -m pipeline.validate_registry --terms-dir /tmp/terms-experiment

# 3 通过时长这样（实测输出，逐字）
# registry OK: 3075 concepts, 10251 aliases, 3202 evidence rows, 6150 definitions
```

这个数字是**去重后数据行**的口径，与 `wc -l` 不同：文件里嵌着文档注释块（concepts 200 行、aliases 580 行、evidence 2 行、definitions 4 行），另有空行与重复别名（aliases 19 行重复不计数）。对外报数一律用校验器口径，并说明差异来源。

```bash
# 数文件里的原始行，核对差异来源
wc -l terms/registry/*.tsv
grep -c '^#' terms/registry/concepts.tsv     # 反查注释行数
```

## 7.6 报错 → 处置对照表

校验器一律以 `registry validation failed: <文件>:<行号>: <原因>` 的形态退出（退出码非 0），并且**在第一条错误处停止**——修一条、再跑一次，是正常节奏。

| 报错文案 | 根因 | 处置 |
|---|---|---|
| `is not valid UTF-8` | 文件里有非 UTF-8 字节（常见于 Windows 回转的 GBK 文件） | 用 `iconv -f GBK -t UTF-8` 转码，或直接用编辑器另存为 UTF-8 |
| `missing or empty <表>` | 文件不存在或只有注释 | 从模板重建该表，不要靠"空表也能过" |
| `expected at least 2 columns: concept_id, category` | 行内少列（多由手写时漏 Tab 造成） | 数该行 Tab 数；疑似用空格代替了 Tab |
| `invalid concept_id ...` | 用了大写、下划线、中文 | 改成小写连字符形式 |
| `duplicate concept_id` | 同一 id 出现两行 | 保留一行，把另一行的属性并进来 |
| `unknown concept_id` | 别名/证据/定义引用了不存在的概念 | 先补 concepts 行，或改 id |
| `invalid kind ...` | kind 写成 `synonym`／`preferred_en` 之类 | 只能用四种枚举值 |
| `alias is empty` | 首列为空（常见于多余的空格行） | 删掉该行 |
| `source is empty`／`placeholder evidence source` | 出处留空或写 `TODO`／`unknown` | 补真实出处标识 |
| `definition is empty` | 定义列空 | 补定义，或整行删除 |
| `forbidden/deprecated aliases must not appear in IME allowlists` | 禁用写法又进了白名单 | 从白名单里删掉该行 |

## 7.7 原子写与不变量

写四表一律走 `pipeline.common` 的原子写（先写临时文件，再 `os.replace`）。这条不是洁癖：TSV 被截断一半时，校验器读到的是"合法但少了一半数据"的文件，报错指向完全不相干的行号。原子写把"半截文件"变成"没变化"。

四条不变量：

1. 四表是唯一事实源，`artifacts/` 下的任何东西都可由四表重算。
2. 表内 `#` 开头的行为文档注释，不参与数据计数；改注释不影响校验。
3. 引用完整性单向：aliases/evidence/definitions 可以引用 concepts，反之不行。
4. 编码严格 UTF-8，不做 BOM，不混 CRLF（混了会让 `alias` 带上 `\r`，人眼看不见但匹配不上）。

## 7.8 校验在流程里的位置

校验器是三处发布前检查的同一份实现：本地手跑、pre-commit 钩子（暂存区涉及 `terms/` 时自动跑）、发布前（`release_pack` 前置）。所以"本地过了、提交被拒"几乎只可能是暂存区里有别的 `terms/` 改动没跑过校验——先跑一次再提交，见第 12 章。
