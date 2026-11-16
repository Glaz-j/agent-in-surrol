# 推理预算服务能力核查

2026-11-16。先核查本地代理及历史用量，再冻结最多8次、不执行生成代码的能力探测。此报告不是机器人成功率或效率对比。

## 当前静态核查

- 项目 WSL 桥 `scripts/wsl_proxy_bridge.py` 转发原始请求/响应实体，不改写模型字段；实验侧 `httpx_transport` 禁止自动重试。
- Windows 运行中的 `cli-proxy-api.exe` 路径与安装目录一致。安装元数据声明 v8.0.38；磁盘二进制 SHA-256 为 `9a97f1338c11502ba7ccf6f8643f1ae88a4398bc436fe0551a522c3d9c3cc48d`，与本地发行压缩包内二进制一致。嵌入的 VCS revision 为 `0db19025571684b198a2ef508f99b41c717337e8`，与远端 v8.0.38 tag 一致；已取得该源码审阅。
- 当前配置的认证文件类型为 Codex，没有在本次检查中发现其他 provider 类型；未输出、发布凭据或账户身份。只读 `/v1/models` 返回 Astra 模型条目，但未提供可验证的推理等级元数据。
- [请求转换代码](https://github.com/router-for-me/CLIProxyAPI/blob/0db19025571684b198a2ef508f99b41c717337e8/internal/translator/codex/openai/chat-completions/codex_openai_request.go#L64) 将 `reasoning_effort` 映射为 `reasoning.effort`；没有提供时设置 medium。`max_tokens` / `max_completion_tokens` 的映射被注释，因此客户端的8192不是这一路径上已验证的上游硬上限。
- [执行器](https://github.com/router-for-me/CLIProxyAPI/blob/0db19025571684b198a2ef508f99b41c717337e8/internal/runtime/executor/codex_executor_request.go#L230) 还会在 SIWC 路径移除输出上限字段。后续模型能力校验可能改写或移除推理配置，动态模型目录可刷新，所以静态转换代码不等于运行时成功应用。
- [非流式响应转换](https://github.com/router-for-me/CLIProxyAPI/blob/0db19025571684b198a2ef508f99b41c717337e8/internal/translator/codex/openai/chat-completions/codex_openai_response.go#L509) 只在上游字段存在时复制推理用量；项目用量解析也保留缺失值为 null。未发现这两个位置将缺失的推理用量自动补零。但没有逐次上游原始响应，不能证明其他层的统计完整性。
- 当前代理允许3轮请求重试，最大重试间隔30秒；请求日志关闭。客户端账本无法还原代理内部每次尝试，不能把“本地重试为零”解释为“上游重试为零”。本次不改共享服务配置。

以上是当前配置与匹配源码的核查，不是历史每次调用实际运行版本/路由的完整证明，也没有拦截其他任务流量。既有实验仍保留原始请求值和结果，新增的是对其可验证范围的说明。

[官方接口文档](https://developers.openai.com/api/docs/guides/reasoning?api-mode=chat) 区分推理强度与输出限制；模型可以根据问题复杂度自适应使用计算。因此短问题报告零或少量推理用量，不能单独证明预算参数无效。

## 有界能力探测

[protocol.json](protocol.json) 冻结脚本、依赖、历史输入哈希和次序。

- 使用已经暴露的 BiPegTransfer seed1000 两份真实公开请求：初始生成，以及接收初始观察后的下一次生成。选样只用于诊断服务行为，不作为泛化或任务成功率证据。
- 每份输入分别 high / low 两次，第一份顺序 HLLH，第二份 LHHL，共最多8次客户端请求。除推理等级外请求内容相同；保留8192请求值，不把它当硬约束。
- 每次外部进程期限180秒、HTTP操作期限150秒；发生错误即停止，不重试、不重采样。原代理内部重试未禁用，其次数和额外开销未知。
- 不执行生成代码，不调用机器人或模拟器。记录请求、响应及其哈希，报告用量、缓存、模型字段、结束原因和等待时间。
- 这是固定输入的服务敏感性检查。两次重复不足以推断统计显著提速；缓存不重置，真实命中计入。响应差异也不等于推理控制已获上游确认，更不证明完整在线任务成功率不降。
- 若出现可测差异且测量可信，再设计固定低预算/分阶段预算的在线小试；如果结果不支持，先解决可观测性，不扩展30场或100场实验。

## 执行状态

冻结前静态核查完成，尚未提交能力探测模型请求。历史正常组386次请求中385次用量已知，报告推理tokens合计3,318；所有100次初始生成均报告0。详见[研究目标 v4 的逐阶段表](../../docs/online-pyrua-research-goal-v4-20261116.md)。
