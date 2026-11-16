# GEPA 在线 PyRUA 有界开发试验

2026-11-16。当前状态：原生预检完成并审计通过；开发搜索在13次 episode 评分和1次反思后中断，尚无完成后的候选比较结论。

反思生成的策略超过冻结的4,096字符限制，适配器在候选执行前拒绝该输出（`ValueError`）。原始 `termination.json` 记录状态为 `interrupted`，13次评分及1次反思开销全部保留；反思请求报告99,039总tokens。该中断不是GEPA效果失败，不应记为候选成功率下降。后续修复须另记版本并继承已用预算，本次目标修订没有重跑实验。

## 冻结设计

- [protocol.json](protocol.json)：实现、官方 GEPA 源码、数据划分与预算在新执行前冻结并推送。
- 固定官方 GEPA 提交 `ce5b0d6e3d6af6c6dbec6de2c54536bbb961d309`；使用其 Pareto 选择与轨迹反思机制。
- 模型为服务方声明的 `gpt-6-astra`，原生 high/8192 客户端输出限制请求值、40次调用、900秒；外部进程期限930秒。后续[代理核查](../reasoning-capability-probe-v1-20261116/report.md)发现 Codex 转换不转发该输出限制，故不能称为已验证的上游硬上限；原冻结请求不改。
- 优化训练为10任务×seed860000；优化验证为10任务×seed860001。
- 后续30场筛选预留 seeds860010–860012，不进入优化与反思。
- 上述范围已检查124,183份本地元数据，无匹配记录或解析错误；检查范围不覆盖已删除记录或其他机器。
- 开发评分最多50次，反思最多4次；每轮开始前为父子小批量和完整验证保留预算。
- 不缓存 episode 评估，不覆盖失败或自动重采样。服务/宿主故障保留并停止调度。
- 搜索分数以成功为主、调用数为小幅奖励；最终效率筛选使用实际耗时与完整成本，不用搜索分数替代。

## 原生预检：单列的开发开销

使用独立seed860002与空策略追加，验证新的执行入口仍能运行完整原生在线流程。

| 任务 | 后端成功 | 模型调用 | 总tokens（含缓存） |
|---|---:|---:|---:|
| NeedleReach | 是 | 3 | 33,631 |
| BiPegTransfer | 是 | 8 | 105,504 |
| 合计 | 2/2 | 11 | 139,135 |

[preflight-audit.json](preflight-audit.json) 验证了原生提示字节一致、无缓存程序消费、无额外本地恢复、请求/响应及文件哈希、模型配置与用量、实际终态。
这些两局不构成 GEPA 增益、非劣证明或正式测试成绩；也不并入最多50次优化评分。

## 执行与复现

原始预检：`runs/online-gepa-preflight-v1-20261116`。
开发运行：`runs/online-gepa-development-v1-20261116`。
`evaluations/eval_*/attempt.json` 记录场景和策略，`episode/` 保存真实在线执行；`reflection/` 独立计量模型反思。
宿主诊断和私有环境状态不会进入反思，只使用实际模型请求/响应中的公开交互与成功/资源反馈。

在既有 WSL 环境下，通过本地代理凭据包装器运行（凭据不进入命令行）：

```text
python scripts/run_with_local_proxy.py repro.online_methods.study preflight --freeze results/online-gepa-development-v1-20261116/protocol.json --out <全新预检目录>
python scripts/run_with_local_proxy.py repro.online_methods.study search --freeze results/online-gepa-development-v1-20261116/protocol.json --preflight <已完成预检目录> --out <全新开发目录>
```

代码或依赖变更会拒绝原冻结协议。以上命令会实际产生模型和环境开销，不应为重复已有结果而无条件重跑。

## 另一候选的投入决定

[AgentPRO 可行性检查](../agentpro-feasibility-v1-20261116/report.md) 发现主要机会与提前生成有条件代码重叠。
先完成 GEPA 小试，暂不并行搭建完整编译框架。若后续存在独立的依赖驱动变换机会，再进入适配实验。
