# PyRUA 在线循环的 AppWorld 适配：无模型验证

2026-11-16。**适配器与真实 AppWorld 的脚本化交互检查通过；本阶段模型调用为 0。** 这不是 AppWorld 求解成绩，也不是官方 PyRUA 的 AppWorld 复现。它复用当前 SurRoL 基线的同一个 `run_openai_agent`，替换环境接口，后续 high/low 比较使用完全相同的适配。

## 保留与适配

| 环节 | 实现 |
|---|---|
| 在线决策 | 原有 PyRUA 模型循环：生成代码、执行、返回反馈、继续或修订；没有回放缓存程序 |
| 原运行时身份 | `openai_runtime.py` SHA256：`4f9acebbc66bbf28b26faab215e962f80dadf6d7be5d4e7799ee7c87d64eb8e9` |
| 执行 | 持久 AppWorld 子进程；主进程不加载 AppWorld/freezegun，使用真实主机时间记录请求和预算 |
| 信息 | 任务、监督用户资料、应用概览、文档查询与 supervisor API 文档；通过公开 API 按需获取其他契约 |
| 提示区别 | AppWorld 的完整 API 文档约 425 KB，采用明确声明的查询入口，不把所有文档塞入初始提示；两臂知识权限一致，不把这点当作优化结果 |
| 反馈 | 原始 AppWorld 输出/错误加公开完成标志；沿用原生 `ArmResult` 的 20,000 字符传输上限，完整输出另外留档 |
| 终止 | 保留 `python` 和独立 `finish(status, summary)`；应用完成声明后拒绝继续执行代码，仍允许 finish；finish 不自动代办应用操作 |
| 评分 | 执行端不加载标准答案，关闭执行进程后另起评分进程；评分不作为在线反馈 |
| 原生诊断字段 | 运行时 `_reported_success` 恒为“未报告成功”，其 `terminated` 字段不能解释为 AppWorld 正确性；以独立评分为准 |
| 计费 | 单独保存请求/响应原始字节及 usage；缺失缓存或推理用量保留 null，不采用原运行时补零后的诊断字段计费 |

首个训练任务只用于接口测试。没有参考解求解、经验库、优化提示、推理路由或反馈裁剪模型。

## 检查结果

两种 effort 的脚本化回复均经过真实 PyRUA 循环与 AppWorld 执行，覆盖跨调用变量、非法 JSON 参数反馈、执行错误反馈、报错前副作用保留、一次回复中的多个工具、完成声明后拒绝新动作，以及独立 finish。两臂五次请求逐轮比较，除 `reasoning_effort` 外完全相同；初始数据与提示哈希也一致。

两臂均完整收尾，外部评价均失败，符合这个故意不求解任务的负对照设计。额外的死循环探针被 0.15 秒主机预算中断；状态不确定时没有继续评分或编造成功/失败标签。此项用于验证计时和中断机制，不是正式模型实验的预算设置。

七项无任务数据的契约测试通过，包含未知用量、无凭据子进程、最终回复整批执行、服务错误不重试、避开全部预检场景变体，以及运行生成的 Python 字节码不会改变数据指纹。

```bash
python -m unittest discover -s tests -p test_appworld_online.py -v
python -m repro.appworld_online.smoke \
  --root /path/outside/repo/appworld-root \
  --worker-python /path/to/appworld-env/bin/python \
  --name unique-smoke-name
```

完整保留两轮共 5 个世界、21 次脚本化响应，实际模型请求 0。263 个文件以官方格式加密归档，并解包逐字节核验；最新核心执行代码与其证据中的哈希一致。早期轮次的原始响应和源码哈希也保留，不混入最新超时检查。

- [摘要](summary.json)、[审计](audit.json)、[文件清单](manifest.json)、[官方格式证据包](evidence.bundle)。
- [适配器](../../repro/appworld_online/episode.py)、[进程接口](../../repro/appworld_online/bridge.py)、[环境工作进程](../../repro/appworld_online/worker.py)。
- [下一阶段的冻结小试协议](../appworld-budget-pilot-v1-20261116/protocol.json)。

本轮仅证明在线流程可以运行。能否完成实际任务、low 是否省成本、是否存在值得研究的预算差异，要由真实在线小试回答。
