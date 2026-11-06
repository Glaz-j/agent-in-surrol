# 原生 Codex–SurRoL 假链路验证

日期：2026-11-07。本次验证使用本地假 Responses endpoint 和假 backend，**0 次真实模型/API 请求、0 次真实仿真步数，未加载 Pi/SAM 权重**。这是传输、执行机制和监督流程的合成验证，不是 SurRoL 成功率、Astra 能力测试或原论文 benchmark 复现。包内 usage 数字是人为 fixture 值，不是账单。

[公开报告](../results/environment/native-codex-synthetic-validation-20261107/report.json)与[逐文件字节/哈希索引](../results/environment/native-codex-synthetic-validation-20261107/index.json)对应最小公开包。最终版本的执行证据是 **buffered03**；buffered01/02 保留为开发历史，不能用其结果为最终代码背书。

## 验证了什么

链路使用现有 `play_episode → SurrolRobot → ArmToolkit → 原生 MCP server → Codex CLI 0.155.1`。仅在 host 侧替换 boot/card 为合成数据，另外给两个 backend 构造器和六个 PyBullet 构建/步进入口安装拒绝 tripwire。原生工具实现、持久 Python cell、提示词构建、ledger 与结果写入代码未在磁盘改写。

| 检查 | 观察结果与公开证据范围 |
|---|---|
| 最终正例 | 四次假 Responses；两个持久 Python cell、一次 finish；一个公开 state 查询和一次 mock move，仿真步数为 0。guard 与假上游请求/响应原字节一致。 |
| 最终五个负例 | wrong model、缺 usage、非法 usage、缺 completed SSE、辅助工具调用都携带 mock 动作；全部在释放前拒绝，**0 个 MCP started、0 个 backend primitive**。conclude/close 是 host 清理。 |
| 原生预算/错误语义 | 历史第三个 Python cell 被拒；finish 不占两个 cell 的预算。429、坏 SSE 与截断 SSE 均只有一次 HTTP/一次 planner startup。各代汇总保留，不冒充全部历史 raw 已公开。 |
| 资源监督 | 原始记录使用单独 systemd cgroup、内存/截止限制；挂起 cell/tool、OOM、两种 heartbeat 丢失均有历史汇总。最终六例公开 cleanup 与三个端口关闭记录；密集采样轨迹仍在私有完整归档。 |
| 源码与纯测试 | 最终 guard 的 14 项测试与 wire 的 7 项测试在 WSL 通过；最终 guard 的 14 项在 Windows 通过。最终 run plan 固定全部 harness 与 111 个 native/adapter Python 文件；关闭检查未发现漂移。 |

四个辅助 schema 实际暴露：`list_mcp_resources`、`list_mcp_resource_templates`、`read_mcp_resource`、`request_user_input`。guard 不允许它们被调用。配置中只有 `pyrualean` MCP；它只声明 tools 能力，resources/templates 查询返回 `-32601`，并非返回空数组。实际请求 schema 没有 shell/file/app/browser/search 工具；这也不是论文原样的完整 builtin 环境。

## 旧失败与修复边界

未缓冲版本有一个重要失败：**缺最终 completed/usage 的 SSE 已执行第一次 Python，随后 CLI 才报错**。wrong model 和 missing usage 还可能被 CLI 标为 completed，后者的 native usage 甚至显示 0。因此不能用进程 exit 0、native status 或事后审计代替动作前完整性检查。三种情况的请求/响应与执行记录已单独公开于 [历史直接证据](../results/environment/native-codex-synthetic-validation-20261107/verification/history/negatives01)。

buffered01/02 虽证明缓冲可以阻止动作，后续审查还发现端到端 header 丢失、校验结束后的截止未复查，以及嵌套 JSON/Unicode 转义凭证漏检。最终代码修复这些问题，新的 buffered03 才与当前哈希对应。早期 Windows 断连测试的 1 秒证据等待存在竞态；最终测试使用 2.5 秒等待，没有抹掉旧执行历史。

最终 guard 先收完整 HTTP entity EOF，再校验 SSE 顺序/身份、工具名、参数与输出一致性、模型及整数 usage，最后复查截止后原字节释放。它**改变流式时序**，工具不能提前执行；未覆盖事件类型直接拒绝，不承诺兼容全部 Responses 扩展。请求/响应正文不重写；重复端到端 headers 保留，移除 hop-by-hop/Connection 指定字段，重建 Host/Authorization/framing，并显式要求 `Accept-Encoding: identity`。

请求上限为 4 MiB bytes，响应为 16 MiB bytes。秘密扫描上限为八层 escape 解码、累计 64 Mi Unicode 字符、100000 个节点，不能把字符数说成 bytes/tokens。深层或无法完成检查的内容拒存，只留长度/hash。公开材料中的凭证仅为源码中固定的 `FAKE_ONLY_NOT_A_REAL_CREDENTIAL`。打包未读取真实代理配置或 token 文件；内容扫描未发现其它凭证候选，但这不是对任意未知秘密的数学保证。

**scanner 只保护 guard 的 archive。** 已有 18318 桥的可选私有 raw audit 在另一层，不自动获得这项脱敏；真实运行仍须保持其私有权限，不能直接公开。真实成本也不能因 guard 拒绝而记零，应记录上游实际 usage 或 unknown。

最终假配置为 guard 单请求 5 秒、CLI stream idle 8 秒、host 外截止 30 秒。guard 在已接受连接的 handler setup 时开始绝对计时；header timer 覆盖读头，POST 继续使用同一截止，覆盖请求 body、上游连接/响应、校验和释放前检查。外层监督仍负责整个 episode 与服务生命周期。此处依据最终冻结源码更正了早期“从 POST handler 开始”的描述，没有更改代码或实验记录。真实单局须另行冻结连贯的时限、attempt cap、零重试、来源/环境/知识/观测身份；本包不自动启动真实单局。

## 从 Git 可复核的内容

包内包含未经改写的最终 harness/test 源文件、最终六例最小 raw、三个旧失败的直接 raw、各代 plan/summary、纯测试日志及完整私有归档索引。未复制 Codex home 数据库、系统 skills、session rollouts、密集资源采样和所有旧版 raw。私有文件位置或哈希只能标识它们，**不等于那些字节已在 Git 中可复核**。

首个 unbuffered success 当时只冻结 binary/catalog/harness；不能事后宣称它已冻结后来 111 项源码。Python 哈希也不涵盖所有知识 Markdown/资产；最终六例保存了实际 prompt 及其 result hash。此前两份真实传输 SSE 在最终 validator 上的离线兼容记录仅保留原哈希与检查报告，真实 raw 未纳入此包，复核该项仍需私有原文件；本次没有新真实请求。

在仓库根目录执行以下命令，只读取公开产物，不启动模型、Codex 或模拟器：

```bash
python -B results/environment/native-codex-synthetic-validation-20261107/verification/verify_public.py
```

以下命令只运行纯 Python/本地假 HTTP 测试，不调用真实 provider：

```bash
python -B -m unittest discover -s results/environment/native-codex-synthetic-validation-20261107/source -p 'test_*.py' -v
```

`source/` 中其余 launcher 是当时使用的冻结副本，包含机器特定路径；不要把它们当自动执行下一实验的入口。子目录 `.gitattributes` 禁用换行改写，以保留原始文件 SHA256。

最终 guard SHA256：`95f850ff1031d8e9a7e9c2ce78a161ef4b4213f66772d964a32ea032cbc8d2ee`。Codex 0.155.1 binary SHA256：`0753dfe1d8b87a52436deb13eb1c549661ef4c84fee2c5aa688385eebeccb761`。二进制未随包分发；它的版本、哈希、实际 argv 与结果可查，重新运行完整原生假链路还需要相应本地环境。
