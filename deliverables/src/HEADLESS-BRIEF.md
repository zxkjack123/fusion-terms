# HEADLESS BRIEF — fusion-terms 无图形界面使用说明（写作简报）

## 事实
- 软件无 GUI：全部能力 = `python3 -m pipeline.<模块>`（17 个）+ `scripts/`（15 个）。唯一碰桌面的环节：Rime/fcitx5 输入法前端（需桌面会话/DBus）、办公文档转换（libreoffice 需 `--headless`）。
- 实测：validate_registry OK（3075/10251/3202/6150）；pytest 211 passed；requirements.txt 仅 `tomli`。
- 事实源：`.dsh/facts/FACTS.md`、`.dsh/facts/cli-help.txt`（参数只能来自这里）、`README.zh-CN.md`、`config.toml`、`docs/dev/03-rime-integration.md`、`.pre-commit-config.yaml`、`.github/workflows/ci.yml`、源码 `pipeline/rime_import_safe.py`（核 `--no-restart` 语义）、`pipeline/common.py`（核退出码/编码）。

## 铁律
- 参数只能来自 cli-help 实测；行为判断必须读源码并标 `（源码：pipeline/xxx.py:NNN）`，核不出写 `（未核实）`，不许编。
- 说明书体，每段首句实质信息；禁 AI 腔；不出现内部治理口味。
- 只写 `deliverables/src/HEADLESS.md`；不改仓库源码/配置；不 git commit；不装包；可跑只读命令，禁跑写产物命令。

## 12 节（按序，可细分小节）
1 什么算无界面 · 2 环境矩阵表 · 3 安装与离线 · 4 全链路 5 步 headless 做法 ·
5 无头 Rime/fcitx（不导入时怎么做、--no-restart、DBus 缺失、userdb 锁）· 6 无头文档转换（soffice/pandoc/字体豆腐块/pdfinfo）·
7 自动化集成（cron/systemd/CI、幂等与并发、退出码表）· 8 编码与 locale（C.UTF-8/PYTHONUTF8/U+FFFD/CRLF）·
9 最小验收集（validate_registry/pytest/verify_release_contract/manifest）· 10 故障速查 ≥10 条 · 11 安全与权限 · 12 附录（命令清单/环境变量/只读自检片段）

## 体量
汉字 ≥12000（约 12–16 页 A4）；表格 ≥8；命令示例 ≥40。**分节落盘**：每写完 3–4 节就保存一次。
