# AppWorld 隔离环境与无模型接口预检

2026-11-16。**接口预检通过，模型调用为 0。** 这不是智能体性能实验，也不计入 SurRoL 成功率。下一步可实现在线 PyRUA 流程适配，再冻结有界的 high/low 开发比较；尚未启动 AppWorld 模型实验或预算路由训练。

## 安装与范围

- 独立 WSL 环境：`/home/robotics/projects/pyrua-appworld-env`，Python 3.11.17、AppWorld 0.1.3.post1。
- 数据与未加密证据：`/home/robotics/projects/pyrua-appworld-preflight`，位于 Git 仓库外；SurRoL 环境未被本次安装命令修改。
- PyPI wheel SHA256：`db77f8003982502383a50fa2974983894bd1c54f64e2fd3f7e1540d5edd037eb`。具体下载地址见 [manifest.json](manifest.json)，79 个安装包见 [requirements.lock.txt](requirements.lock.txt)，`uv pip check` 通过。
- 按[官方安装流程](https://github.com/StonyBrookNLP/appworld#-installation)解包代码和下载数据。只选择 `load_task_ids("train")[0]`，即 `82e2fac_1`，没有按难度、解答或成功率挑选任务，没有运行测试分区。
- 官方下载包包含全部分区；本次执行只加载首个 train 任务，输入哈希仅覆盖其文件及共享数据库/API 文档。两个执行世界均设置 `load_ground_truth=False`。独立评分进程在执行结束后才读取评价所需数据，评分不返回执行端。

## 实际检查

| 检查 | 观察结果 | 对在线适配的要求 |
|---|---|---|
| 跨代码块变量保留 | 定义、更新和后续读取一致 | 保留持久 Python 会话 |
| 语法错误 | 返回错误文本，先前变量保留 | 把原始错误反馈给模型，不重新初始化世界 |
| 运行时异常 | 异常前的变量修改仍保留 | 不能把失败代码块视为事务回滚 |
| 应用 API 写入后异常 | 已创建的内容仍可读取 | 修订或重试前必须考虑已发生的副作用 |
| API 错误 | 错误返回后仍可继续执行 | 保留错误和后续尝试的全部成本 |
| 完成标志后异常 | 返回报错，但完成标志已经写入 | 不能仅凭最后一条输出判断终止状态 |
| 完成声明与任务正确性 | 声明完成的世界仍被外部评价判为失败 | 协议终止与任务成功分别记录 |
| 新建世界 | 旧变量不存在、探针应用内容不存在、未完成状态 | 每个比较臂从独立初始状态启动 |
| 公开上下文 | 两个新世界的公开上下文哈希一致 | 预算比较保持任务信息和接口权限一致 |

每轮包含两个世界、15 项检查。外部评分使用有意不完成任务的负对照，两者均失败是预期结果；它验证“完成声明不等于成功”，**不验证真实任务求解能力，也没有验证评价器的所有正例**。

## 计时问题及处理

第一轮 15 项接口检查均通过，但 AppWorld/freezegun 会改写 `time.perf_counter()`，世界加载时间出现约 16.84 亿秒的异常。该轮原始记录及代码完整保留，其时间字段不能用于性能分析。

第二轮只修正主机计时方式并使用新的实验目录，改用 Linux `time.clock_gettime(time.CLOCK_MONOTONIC)`。两个冻结时间的世界内分别以 30 毫秒休眠检查时钟推进，实测约 0.03008 / 0.03007 秒；15 项接口检查重新通过。观察到两个世界加载约 2.383 / 0.144 秒，代码执行合计约 0.101 / 0.028 秒。这些只是单次接口预检数据，不是在线模型延迟或 cold/warm 性能估计。

后续适配器应在主机侧或独立进程用真实单调时钟测量请求、执行和总时间，并保留进程总时长对照；不能直接复用受冻结时间影响的计时函数。

## 完整投入与证据

本次共初始化 6 个世界：前两次接口发现、第一轮预检两个、计时修正后两个；共执行 32 个手写代码块，完成 4 次外部评价，模型调用 0。接口发现与第一轮记录均保留，没有只发布最终通过的一轮。

使用官方 `pack_bundle` 加密保存任务派生内容、代码测试夹具、原始反馈和评价报告，公开目录仅含通用工具代码、摘要、依赖和哈希。此包是接口证据包，**不是官方排行榜提交**。发布方式遵循[官方受保护内容要求](https://github.com/StonyBrookNLP/appworld#-license)。

- [summary.json](summary.json)：修正计时后的结果摘要。
- [audit.json](audit.json)：从加密包解出 159 个文件核对哈希，重新检查两轮共 30 项条件，确认公开摘要和锁文件与原件逐字节一致；没有重跑世界或评分。
- [manifest.json](manifest.json)：包来源、全部归档文件哈希和完整尝试计数。
- [evidence.bundle](evidence.bundle)：官方格式加密证据。
- [预检脚本](../../scripts/preflight_appworld.py)、[只读审计脚本](../../scripts/audit_appworld_preflight.py)。

复核（在安装了上述 AppWorld 版本的独立环境中，解包目标必须不存在且位于仓库外）：

```bash
python scripts/audit_appworld_preflight.py \
  --publication results/appworld-interface-preflight-v1-20261116 \
  --extract-to /path/outside/repo/appworld-audit \
  --output /path/outside/repo/appworld-audit.json
```

重新执行预检时，在另一个全新 AppWorld 数据根目录安装/下载数据，将解出的 `evidence-v2/fixture.json` 作为输入；不要在包含已归档实验输出的目录重跑。脚本拒绝覆盖已有证据及同名实验。

```bash
python scripts/preflight_appworld.py \
  --root /path/outside/repo/fresh-appworld-root \
  --fixture /path/outside/repo/appworld-audit/evidence-v2/fixture.json \
  --evidence /path/outside/repo/fresh-appworld-root/preflight-evidence
```

## 下一关

1. 实现完整在线代码循环，明确标为“PyRUA 流程的 AppWorld 适配”。模型只获得任务、公开接口和执行反馈；终止后单独评分，保留原生在线反馈与修订能力。
2. 在首次模型调用前冻结开发任务、顺序、每局调用/时间限制、完整投入上限和失败处理；选择任务只依据开发分区与固定顺序，不使用测试难度或事后成功率。
3. 首先比较固定 high/low。只有出现预算需求差异，且执行状态能提供超出调用序号或简单阶段规则的信息，才开展动态预算研究。一次 low 失败/high 成功不能直接当作某一步“需要高预算”的标签。

SurRoL 的固定 low 确认结论保持不变。这里的接口通过不能外推为 AppWorld 预算收益，也不构成新算法贡献。
