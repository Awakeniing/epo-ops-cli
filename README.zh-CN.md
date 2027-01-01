# epo-ops-cli（中文说明）

**面向 AI Agent 的 EPO OPS 3.2 官方接口命令行工具**——检索专利、读权利要求、
查同族、看法律事件、盯配额。内置防错护栏，不浪费你的配额；每条命令都支持
JSON 输出。

[English](README.md) · 国内镜像：[Gitee](https://gitee.com/research-society/epo-ops-cli)（与 GitHub 同步）

## 为什么做这个

EPO 通过 OPS 接口开放了全球最全的专利数据，却一直没有官方命令行工具；现有开源
方案多是库而不是 CLI。`epo-ops-cli` 为 Agent 时代而生：**把本仓库发给任何 AI
助手（Claude Code、Codex、Cursor、Copilot、WorkBuddy 等），说一句"按 AGENTS.md
安装"，剩下的全自动**——当然，自己敲命令也完全可以。

## 快速开始

```bash
pip install epo-ops-cli  # 或从克隆目录安装: pip install .
epo setup                # 粘贴一次免费申请的 Consumer Key/Secret
epo search "txt=coffee" --n 5
```

凭据在 [developers.epo.org](https://developers.epo.org) → My Apps 免费注册获取。
凭据只存本机 `~/.epo/ops_config.json`，除登录接口外不会发往任何地方。
如需更换凭据，请再次运行 `epo setup`。输入完整的新密钥对之前，原有配置保持不变。

## 命令一览

| 命令 | 作用 |
|---|---|
| `epo search "<CQL>" --n 10` | 检索（带标题和摘要） |
| `epo citations <公开号>` | 谁引用了这件专利（前向引用） |
| `epo abstracts <公开号>...` | 批量取摘要（一次最多 20 件） |
| `epo claims <公开号>` | 权利要求（仅 EP/WO） |
| `epo description <公开号>` | 说明书（仅 EP/WO） |
| `epo family <公开号>` | 同族专利 |
| `epo legal <公开号>` | 法律事件 |
| `epo usage` | 今日官方配额用量 |

检索式字段：`ti=` 标题、`ab=` 摘要、`pa=` 申请人、`in=` 发明人、`txt=` 全文
（多词要加引号）、`pd=` 公开日、`ct=` 被引。支持通配符（`spher*`）、`AND/OR/NOT`、
`pd within "2020"` 和官方邻近算子 `prox`。完整字段手册见
[docs/CQL-FIELDS.md](docs/CQL-FIELDS.md)。

## 防错护栏（替你的配额把关）

- **请求前白名单**——写错的字段（`abs=`、`NEAR`……）在本地就被拦下，报错信息里
  给出正确写法；请求根本不会发出，配额一分不花。
- **覆盖感知**——权利要求/说明书只有 EP/WO 有；查中国专利会得到明确的 `skipped`
  说明，而不是冷冰冰的 404。
- **公平使用礼貌**——批量摘要每 10 件一个请求、批间停顿；检索范围封顶；绝不盲目
  自动重试。
- **凭据卫生**——通行证缓存复用（你的密钥只发往 EPO 登录接口）；每次请求都记入
  本地用量日志。

## 给 Agent 和脚本

每条数据命令都支持 `--json`。输出契约是冻结的：退出码 `0` 成功 / `1` 业务错误
（输出 JSON `error` 对象带 `hint`）/ `2` 用法错误；stdout 只出数据、stderr 只出
诊断；JSON 字段名只增不改。详见
[docs/OUTPUT-CONTRACT.md](docs/OUTPUT-CONTRACT.md)。

AI 助手请从 [AGENTS.md](AGENTS.md) 开始——那里有完整的"安全审查→安装→验证"协议。

## 作为库使用

```python
from epo_ops_cli.core.client import OpsClient
from epo_ops_cli.services.search import SearchService

c = OpsClient()                       # 自动读 ~/.epo/ops_config.json
hits = SearchService(c).search_with_abstracts('ti="ice maker"', 100)
print(hits["total"], len(hits["refs"]))
```

## 姊妹项目

[espacenet-cli](https://github.com/Awakeniing/espacenet-cli) 走 Espacenet 网页通道，
**无需 Key**，还带 PDF 下载和 CSV 导出——Key 没批下来时的保底工具；两个项目共享
设计约定。

## 合规

OPS 是 EPO 的免费注册制服务，受[公平使用](docs/QUOTA-AND-FAIR-USE.md)约束。
本项目是独立的非官方工具，与 EPO 无隶属关系。大规模检索请用
[官方批量数据集](https://data.epo.org)，不要循环调用本工具。

## 参与贡献

检索师（不需要会编程）、文档、测试、代码都欢迎——见
[CONTRIBUTING.md](CONTRIBUTING.md) 与 [ROADMAP.md](ROADMAP.md) 中的可认领任务；
AI 助手也可以按 AGENTS.md 的协议贡献。

## 许可证

[Apache-2.0](LICENSE)
