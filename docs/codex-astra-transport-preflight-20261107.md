# Codex 0.155.1 → Astra 传输预检

2026-11-07，完成 **唯一一次真实传输预检，检查通过**。两次 Responses HTTP 请求、一次本地 echo 工具调用，自动重试为 0。没有加载 Pi/SAM 权重、运行模拟器或机器人，也没有修改现有 18317 服务。此结果是传输兼容性证据，不是 LIBERO benchmark 或论文完整复现结果。

非敏感审计摘要：[codex-astra-transport-preflight-20261107.json](../results/environment/codex-astra-transport-preflight-20261107.json)。原始请求、SSE、Codex 日志和桥接记录保留在 Linux 私有目录；未复制到 Git 结果目录。目录权限不向 group/other 开放，原始 body 文件同样为私有文件。凭证由既有 token 文件进入子进程环境，未写入命令行或本报告。

## 固定条件与实际结果

| 项目 | 本次证据 |
|---|---|
| CLI | `codex-cli 0.155.1`，隔离安装的作者版本 |
| binary SHA256 | `0753dfe1d8b87a52436deb13eb1c549661ef4c84fee2c5aa688385eebeccb761` |
| 模型请求 | 两次均为 `gpt-6-astra`，`reasoning.effort=high` |
| 返回模型 | 两段 `response.completed` 均报告 `gpt-6-astra` |
| 模型 catalog | 完整未修改的 PyRUA Astra catalog，SHA256 `6cc8df067068c77a87752fb2d5bbbb592f773bf0333736ffa3b6e64728a0454b` |
| 会话与工具 | 一个 Codex turn；首段文本 `TEXT_OK`，一次本地 `preflight_echo`，实际工具结果进入第二请求，随后最终文本 |
| HTTP/SSE | 两次 HTTP 200；两段 SSE 均有唯一成功 completion、有效输出和完整必需 usage |
| 限制 | 内层 85 秒、外层 90 秒、外层 kill grace 3 秒；最多两次推理 HTTP；request/stream retries 均为 0 |
| 实际时间 | Codex 预检约 7.74 秒；含桥启动与清理约 12.39 秒 |
| 清理 | 18318 关闭，新增 Windows worker 剩余 0；两个请求 worker 均 exit 0 |

路径为 Codex → 临时回环审计/限流 guard → 独立 18318 桥 → Windows 本地代理。预检自行启动和关闭了 18318；桥退出码 143 是完成后的主动 SIGTERM，不是请求失败。既有 18317 未被重启或改写。

代码只使用空白工作目录、隔离 `CODEX_HOME` 和一个返回固定文本的 MCP stub。预检使用只读 sandbox、关闭无关工具，没有 operating guides、图片或机器人上下文。`--strict-config` 已被实际 CLI 接受。工具在请求中采用 Responses namespace，真实返回保留了可被 Codex 调用的函数表示。

## 原始证据交叉核对

审计重新读取 guard 与桥接保存的文件，而不是只相信预检的 `passed` 字段：

- 两个请求分别按原始 body SHA 匹配；guard 和桥接的请求 body **逐字节相同**。
- 两段响应 body **逐字节相同**，桥接完整捕获且请求 worker exit 0；SSE 重新解析后的 model、终态、输出和 usage 均有效。
- 共享 allowlist 中实际出现的请求头 `Content-Type`、`Originator`、`User-Agent` 值一致；响应 `Content-Type` 值一致。
- 首段 `TEXT_OK` 和最终确认同时存在于完成响应的 message output 与 SSE text deltas；不能靠 prompt 内含相同文字通过检查。
- 本地 MCP 成功记录、第二请求里的 `function_call_output` 与最终 CLI 文本相互印证；没有把模型自述当作工具执行证据。
- 每段 usage 满足 `total_tokens = input_tokens + output_tokens`，整数类型及非负检查通过；CLI 累计输入/输出与两段 provider usage 之和一致。

`x-codex-turn-metadata` 存在于 guard 侧，桥接实现会转发，但出于隐私未列入桥审计头 allowlist，因此**本次不能比较它在桥侧的值**。本次响应的可见元数据没有 request-ID 头。以上头校验只覆盖 guard/bridge 的可观测边界，不能证明上游服务器实际收到每一个头；模型 ID 也只是响应声明，不证明内部推理引擎。

## 真实 usage

| 请求 | Input | Cached input | Output | Reasoning output | Total |
|---|---:|---:|---:|---:|---:|
| 首段文本与工具调用 | 5,228 | 0 | 37 | 0 | 5,265 |
| 工具结果后的最终回复 | 5,303 | 5,120 | 19 | 0 | 5,322 |
| 合计 | **10,531** | **5,120** | **56** | **0** | **10,587** |

Cached input 是 input 子集，reasoning output 是 output 子集，不再次相加。`high` 是已核验的请求参数；零 reasoning tokens 是本次 provider 返回的明细，不能据此推断其内部实际计算过程。美元费用没有账单依据，记为 null。此传输预检成本单列，不计入机器人成功率或修复实验搜索结果。

## 假测试与边界

真实请求前完成了九项纯假测试与一次作者版完整假往返，包含 usage 加和、首段文本的完成 output/stream 双重检查、缺字段与错误输出拒绝、namespace、secret 回显拒存、header allowlist、固定工具结果和两请求上限。历史假测试数字明确为合成 usage，不与上表相加。

本次没有测试图片、`/responses/compact`、长上下文、40-model-call 记账、operating-guide 清理、Pi/SAM 推理或完整 LIBERO 控制循环。后续仍须按照[原生配置来源说明](libero-native-prompt-provenance-20261107.md)和[独立桥接合同](codex-proxy-bridge-20261107.md)记录这些差距，不能由一个成功的文本/工具往返宣布论文原生实验已完成。

所有成功和失败检查的原始记录均保留。本次真实 invocation 仅一次，没有失败后补跑或免费重试；本文件未触发新的模型或机器人调用。
