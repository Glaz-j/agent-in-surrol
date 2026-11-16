# 原生在线 PyRUA：固定 high/low 的30场景配对筛选

2026-11-16。10个任务 × 3个预留新场景 × 2种固定推理等级，共60次全新在线执行。场景未参与GEPA或先前预算小试；这是路线筛选，不是最终确认测试。

完整[审计](audit.json)与[冻结协议](protocol.json)对应原始目录`runs/native-budget-screen-v1-20261116`。每局都由Astra在线生成、执行、读取反馈与修订，原生提示、工具、预算和finish协议保持一致。

| 指标 | 原生high | 固定low |
|---|---:|---:|
| 环境成功 | 30/30 | 30/30 |
| 协议完成 | 30/30 | 30/30 |
| 模型调用 | 114 | 109 |
| 输入tokens | 1,348,839 | 1,273,534 |
| 缓存输入tokens | 839,552 | 816,896 |
| 未缓存输入tokens | 509,287 | 456,638 |
| 输出tokens（含推理） | 10,289 | 7,776 |
| 已报告推理tokens | 995 | 325 |
| 总tokens | 1,359,128 | 1,281,310 |
| 全部尝试协议返回合计，秒 | 742.80 | 681.22 |
| 全部尝试协议返回中位数，秒 | 19.39 | 19.90 |
| 全部尝试协议返回P90，秒 | 46.55 | 44.03 |
| 全部尝试进程合计，秒 | 1054.72 | 996.30 |
| 全部尝试进程中位数，秒 | 29.60 | 30.10 |
| 全部尝试进程P90，秒 | 57.81 | 54.47 |

调用变化-4.4%；输出变化-24.4%；未缓存输入变化-10.3%。百分比基于已报告用量；缺失项若存在，会在上表单列。推理已含在输出内，不能重复计费。

## 配对质量与继续研究门槛

相对同场景high，low新增环境失败0局，新增协议失败0局。
预登记门槛：**通过**。要求无新增失败，并满足以下之一：调用至少减少10%；或输出至少减少10%且调用与总输入不增加。完整布尔判定保留于audit.json。

小样本无新增失败不能证明成功率不下降。每个任务只有3个场景，不得将筛选结果称为成功率非劣或跨环境通用算法证据。

| 任务 | high成功 | low成功 | high调用 | low调用 | high输出 | low输出 |
|---|---:|---:|---:|---:|---:|---:|
| NeedleReach | 3/3 | 3/3 | 9 | 7 | 525 | 362 |
| NeedlePick | 3/3 | 3/3 | 13 | 12 | 1045 | 819 |
| GauzeRetrieve | 3/3 | 3/3 | 12 | 12 | 1103 | 775 |
| PegTransfer | 3/3 | 3/3 | 13 | 12 | 1298 | 895 |
| NeedleRegrasp | 3/3 | 3/3 | 18 | 18 | 1945 | 1581 |
| BiPegTransfer | 3/3 | 3/3 | 23 | 22 | 2828 | 1971 |
| ECMReach | 3/3 | 3/3 | 6 | 6 | 379 | 362 |
| MisOrient | 3/3 | 3/3 | 8 | 8 | 541 | 457 |
| StaticTrack | 3/3 | 3/3 | 6 | 6 | 319 | 276 |
| ActiveTrack | 3/3 | 3/3 | 6 | 6 | 306 | 278 |

## 成本与时间如何解释

若三类每百万tokens单价分别为p_u、p_c、p_o，则low减high的已报告用量费用差为 `(-52649*p_u -22656*p_c -2513*p_o)/1e6`。

三个计费桶均不增加，因此在非负线性单价下，这部分已报告token费用不增加；下降项单价为正时才有严格节省。这不是完整上游账单。

当前代理内部重试、账户路由与完整账单不可见，8192是客户端请求值而非已验证上游硬token上限。当前比较支持已报告用量结论，不支持无条件的实际费用结论。

| 物理终点面板 | high | low |
|---|---:|---:|
| 成功目标完成任务：n | 27 | 27 |
| 成功目标完成任务：合计，秒 | 541.69 | 487.83 |
| 成功目标完成任务：中位数，秒 | 16.92 | 15.55 |
| 成功目标完成任务：P90，秒 | 49.36 | 40.36 |
| 全部目标任务，失败按900秒惩罚：n | 27 | 27 |
| 全部目标任务，失败按900秒惩罚：合计，秒 | 541.69 | 487.83 |
| 全部目标任务，失败按900秒惩罚：中位数，秒 | 16.92 | 15.55 |
| 全部目标任务，失败按900秒惩罚：P90，秒 | 49.36 | 40.36 |

ActiveTrack为固定500步存活，独立列出完成时间：

| 场景seed | high成功/时间秒 | low成功/时间秒 |
|---|---:|---:|
| 860010 | True / 11.09 | True / 10.70 |
| 860011 | True / 14.10 | True / 13.53 |
| 860012 | True / 12.54 | True / 11.80 |

每个场景连续配对，high先15次、low先15次；共享服务与后台负载仍可能波动。上述合计、中位数与尾部耗时是本轮观察，不能将差异全归因于模型内部推理。终点失败惩罚按预定900秒截断，同时保留原始协议/进程时间，避免只挑共同成功局。

## 完整开销与后续决定

全部60次尝试合计223次模型请求；重新核验1,936个封存文件，30对初始状态、观测、图像/轨迹和原生提示一致。没有客户端重采、程序回放或隐藏替换；代理内部额外尝试仍未知。

- 输入tokens：2,622,373。
- 缓存输入tokens：1,656,448。
- 未缓存输入tokens：965,925。
- 输出tokens（含推理）：18,065。
- 已报告推理tokens：1,320。
- 总tokens：2,640,438。

固定low达到筛选门槛，保留为有效候选。下一步应先判断成本/时间收益是否值得正式确认；当前没有证据要求新增模型路由器，也不由此自动融合GEPA或启动最终100场。

## 逐场景配对

| 任务 | seed | high环境/协议 | low环境/协议 | high/low调用 | low−high协议时间秒 |
|---|---:|---|---|---|---:|
| NeedleReach | 860010 | True/True | True/True | 3/2 | -2.81 |
| NeedleReach | 860011 | True/True | True/True | 3/3 | -2.44 |
| NeedleReach | 860012 | True/True | True/True | 3/2 | -8.29 |
| NeedlePick | 860010 | True/True | True/True | 5/4 | -3.53 |
| NeedlePick | 860011 | True/True | True/True | 4/4 | +3.68 |
| NeedlePick | 860012 | True/True | True/True | 4/4 | +4.53 |
| GauzeRetrieve | 860010 | True/True | True/True | 4/4 | +4.57 |
| GauzeRetrieve | 860011 | True/True | True/True | 4/4 | -0.57 |
| GauzeRetrieve | 860012 | True/True | True/True | 4/4 | -1.24 |
| PegTransfer | 860010 | True/True | True/True | 4/4 | +1.48 |
| PegTransfer | 860011 | True/True | True/True | 5/4 | -6.56 |
| PegTransfer | 860012 | True/True | True/True | 4/4 | +1.97 |
| NeedleRegrasp | 860010 | True/True | True/True | 6/6 | -2.82 |
| NeedleRegrasp | 860011 | True/True | True/True | 6/6 | -1.86 |
| NeedleRegrasp | 860012 | True/True | True/True | 6/6 | -2.82 |
| BiPegTransfer | 860010 | True/True | True/True | 7/7 | -5.94 |
| BiPegTransfer | 860011 | True/True | True/True | 9/8 | -17.98 |
| BiPegTransfer | 860012 | True/True | True/True | 7/7 | -13.04 |
| ECMReach | 860010 | True/True | True/True | 2/2 | -0.17 |
| ECMReach | 860011 | True/True | True/True | 2/2 | -0.12 |
| ECMReach | 860012 | True/True | True/True | 2/2 | +1.13 |
| MisOrient | 860010 | True/True | True/True | 2/2 | -1.44 |
| MisOrient | 860011 | True/True | True/True | 3/3 | +1.21 |
| MisOrient | 860012 | True/True | True/True | 3/3 | -0.24 |
| StaticTrack | 860010 | True/True | True/True | 2/2 | +0.15 |
| StaticTrack | 860011 | True/True | True/True | 2/2 | -4.48 |
| StaticTrack | 860012 | True/True | True/True | 2/2 | -2.88 |
| ActiveTrack | 860010 | True/True | True/True | 2/2 | +0.04 |
| ActiveTrack | 860011 | True/True | True/True | 2/2 | -0.16 |
| ActiveTrack | 860012 | True/True | True/True | 2/2 | -0.94 |
