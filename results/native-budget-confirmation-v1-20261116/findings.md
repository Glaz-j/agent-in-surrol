# 原生在线 PyRUA：100场景固定推理等级确认

10个任务 × 10个全新场景 × high/low，共200次在线执行。协议在执行前随提交`39a6365410`推送，配置冻结后未按确认结果调整。

完整[审计](audit.json)与[协议](protocol.json)对应原始目录`runs/native-budget-confirmation-v1-20261116`。每局均重新在线生成、执行并修订代码，原生提示、工具、调用/时间上限与finish协议一致。

**正式采用门槛：通过。** 这是固定配置的效率确认；不是新算法贡献或正式成功率非劣结论。

| 指标 | 原生high | 固定low |
|---|---:|---:|
| 环境成功 | 99/100 | 100/100 |
| 协议完成 | 100/100 | 100/100 |
| 模型调用 | 397 | 361 |
| 输入tokens | 4,723,280 | 4,201,774 |
| 缓存输入tokens | 3,093,632 | 2,629,632 |
| 未缓存输入tokens | 1,629,648 | 1,572,142 |
| 输出tokens（含推理） | 34,811 | 25,700 |
| 已报告推理tokens | 3,855 | 842 |
| 总tokens | 4,758,091 | 4,227,474 |
| 全部尝试协议返回合计，秒 | 2742.02 | 2306.96 |
| 全部尝试协议返回中位数，秒 | 22.30 | 20.71 |
| 全部尝试协议返回P90，秒 | 52.03 | 43.96 |
| 全部尝试进程合计，秒 | 3773.19 | 3337.11 |
| 全部尝试进程中位数，秒 | 32.56 | 30.85 |
| 全部尝试进程P90，秒 | 62.79 | 54.72 |

输出变化-26.2%；未缓存输入变化-3.5%。

## 预登记采用标准

| 条件（须全部满足） | 判定 |
|---|---|
| 配对无新增环境或协议失败 | 满足 |
| 输出至少节省10%，调用与总输入不增加 | 满足 |
| 三个计费桶全部已知、均不增且至少一项下降 | 满足 |

采用判定使用确认阶段的三项联合标准；不使用较宽松的开发筛选门槛。

## 配对质量与不确定性

| 终点 | low新增失败 | low新增成功 | 成功率差，百分点 | 保守95%区间，百分点 | 新增失败率单侧95%上界 |
|---|---:|---:|---:|---|---:|
| 环境 | 0 | 1 | +1.00 | [-4.27, +6.21] | 2.95% |
| 协议 | 0 | 0 | +0.00 | [-4.29, +4.29] | 2.95% |

上述区间将新增失败与新增成功概率的两个97.5% Clopper–Pearson区间作Bonferroni组合。二项解释依赖独立、共同任务混合分布假设；固定任务分层另列于下表和audit.json。即使100对零新增失败，新增失败率的单侧95%上界仍约2.95%，不能宣称损失小于1个百分点。

| 任务 | high环境/协议 | low环境/协议 | high/low调用 | high/low输出 | 环境差95%区间，百分点 |
|---|---|---|---|---|---|
| NeedleReach | 10/10；10/10 | 10/10；10/10 | 27/22 | 1,506 / 1,101 | [-35.48, +35.48] |
| NeedlePick | 10/10；10/10 | 10/10；10/10 | 40/40 | 3,525 / 2,933 | [-35.48, +35.48] |
| GauzeRetrieve | 10/10；10/10 | 10/10；10/10 | 40/40 | 3,702 / 2,664 | [-35.48, +35.48] |
| PegTransfer | 9/10；10/10 | 10/10；10/10 | 55/40 | 4,421 / 3,087 | [-35.35, +49.06] |
| NeedleRegrasp | 10/10；10/10 | 10/10；10/10 | 61/59 | 7,124 / 4,957 | [-35.48, +35.48] |
| BiPegTransfer | 10/10；10/10 | 10/10；10/10 | 84/70 | 9,017 / 5,988 | [-35.48, +35.48] |
| ECMReach | 10/10；10/10 | 10/10；10/10 | 20/20 | 1,345 / 1,215 | [-35.48, +35.48] |
| MisOrient | 10/10；10/10 | 10/10；10/10 | 30/30 | 2,066 / 1,831 | [-35.48, +35.48] |
| StaticTrack | 10/10；10/10 | 10/10；10/10 | 20/20 | 1,080 / 990 | [-35.48, +35.48] |
| ActiveTrack | 10/10；10/10 | 10/10；10/10 | 20/20 | 1,025 / 934 | [-35.48, +35.48] |

逐任务区间分别描述每个任务，不是十个任务同时覆盖的置信区间。协议的逐任务区间完整保存在audit.json。

## 成本与时间

若每百万tokens的未缓存输入、缓存输入、输出单价分别为p_u、p_c、p_o，则low减high的已报告费用差为 `(-57506*p_u -464000*p_c -9111*p_o)/1e6`。

三项用量均不增加；非负线性单价下对应费用不增加，下降项价格为正时才严格节省。

推理tokens已包含在输出内，不重复计费。代理内部重试、账户路由与完整账单不可见；8192为客户端请求值，尚未验证为上游硬上限。报告用量差不等于完整账单差。

| 物理终点面板 | high | low |
|---|---:|---:|
| 成功目标任务：n | 89 | 90 |
| 成功目标任务：合计，秒 | 1976.92 | 1601.68 |
| 成功目标任务：中位数，秒 | 17.51 | 15.84 |
| 成功目标任务：P90，秒 | 49.42 | 37.69 |
| 全部目标任务，失败按900秒惩罚：n | 90 | 90 |
| 全部目标任务，失败按900秒惩罚：合计，秒 | 2876.92 | 1601.68 |
| 全部目标任务，失败按900秒惩罚：中位数，秒 | 17.58 | 15.84 |
| 全部目标任务，失败按900秒惩罚：P90，秒 | 49.42 | 37.69 |

ActiveTrack是固定500步存活，单独报告：

| seed | high成功/物理时间秒 | low成功/物理时间秒 |
|---|---|---|
| 860020 | True / 11.44 | True / 10.96 |
| 860021 | True / 12.24 | True / 13.36 |
| 860022 | True / 11.70 | True / 11.27 |
| 860023 | True / 14.99 | True / 12.69 |
| 860024 | True / 15.39 | True / 14.19 |
| 860025 | True / 15.97 | True / 13.99 |
| 860026 | True / 13.59 | True / 13.40 |
| 860027 | True / 12.73 | True / 13.03 |
| 860028 | True / 11.44 | True / 16.57 |
| 860029 | True / 12.24 | True / 12.11 |

每任务high先与low先各5对，总计各50对，连续串行配对。共享服务和后台负载仍可能波动；时间差是本轮观察，不能归为模型内部思考的纯因果效应。失败惩罚时间与原始时间均保留。

## 全部尝试与下一步

全部200次尝试共758次模型调用；审计核验6,512个封存文件，100对初始身份与原生提示一致。没有自动替换、客户端重采或程序回放；代理内部额外尝试仍未知。

- 输入tokens：8,925,054。
- 缓存输入tokens：5,723,264。
- 未缓存输入tokens：3,201,790。
- 输出tokens（含推理）：60,511。
- 已报告推理tokens：4,697。
- 总tokens：8,985,565。

固定low满足预定采用规则，可作为当前环境的效率配置和后续强对照。它本身不是动态预算算法；只有简单策略不足、执行信息有额外预测价值时才投入更复杂方法。

## 逐场景配对

| 任务 | seed | high环境/协议 | low环境/协议 | high/low调用 | low−high协议时间秒 |
|---|---:|---|---|---|---:|
| NeedleReach | 860020 | True/True | True/True | 3/2 | -1.91 |
| NeedleReach | 860021 | True/True | True/True | 2/2 | -0.08 |
| NeedleReach | 860022 | True/True | True/True | 3/3 | -0.81 |
| NeedleReach | 860023 | True/True | True/True | 2/3 | 4.34 |
| NeedleReach | 860024 | True/True | True/True | 3/2 | -9.32 |
| NeedleReach | 860025 | True/True | True/True | 3/2 | -4.71 |
| NeedleReach | 860026 | True/True | True/True | 2/2 | 9.17 |
| NeedleReach | 860027 | True/True | True/True | 3/2 | -6.63 |
| NeedleReach | 860028 | True/True | True/True | 3/2 | -5.67 |
| NeedleReach | 860029 | True/True | True/True | 3/2 | -11.32 |
| NeedlePick | 860020 | True/True | True/True | 4/4 | -3.20 |
| NeedlePick | 860021 | True/True | True/True | 4/4 | -0.73 |
| NeedlePick | 860022 | True/True | True/True | 4/4 | -5.14 |
| NeedlePick | 860023 | True/True | True/True | 4/4 | -8.85 |
| NeedlePick | 860024 | True/True | True/True | 4/4 | -2.90 |
| NeedlePick | 860025 | True/True | True/True | 4/4 | -3.40 |
| NeedlePick | 860026 | True/True | True/True | 4/4 | 0.66 |
| NeedlePick | 860027 | True/True | True/True | 4/4 | -9.40 |
| NeedlePick | 860028 | True/True | True/True | 4/4 | 6.89 |
| NeedlePick | 860029 | True/True | True/True | 4/4 | 0.76 |
| GauzeRetrieve | 860020 | True/True | True/True | 4/4 | -4.96 |
| GauzeRetrieve | 860021 | True/True | True/True | 4/4 | -3.13 |
| GauzeRetrieve | 860022 | True/True | True/True | 4/4 | -2.05 |
| GauzeRetrieve | 860023 | True/True | True/True | 4/4 | -9.27 |
| GauzeRetrieve | 860024 | True/True | True/True | 4/4 | -9.68 |
| GauzeRetrieve | 860025 | True/True | True/True | 4/4 | -0.15 |
| GauzeRetrieve | 860026 | True/True | True/True | 4/4 | 3.13 |
| GauzeRetrieve | 860027 | True/True | True/True | 4/4 | 6.14 |
| GauzeRetrieve | 860028 | True/True | True/True | 4/4 | -3.70 |
| GauzeRetrieve | 860029 | True/True | True/True | 4/4 | 0.24 |
| PegTransfer | 860020 | True/True | True/True | 4/4 | -1.71 |
| PegTransfer | 860021 | True/True | True/True | 5/4 | -11.56 |
| PegTransfer | 860022 | True/True | True/True | 7/4 | -21.43 |
| PegTransfer | 860023 | True/True | True/True | 5/4 | -10.71 |
| PegTransfer | 860024 | True/True | True/True | 7/4 | -21.18 |
| PegTransfer | 860025 | True/True | True/True | 5/4 | -3.76 |
| PegTransfer | 860026 | False/True | True/True | 6/4 | -24.63 |
| PegTransfer | 860027 | True/True | True/True | 7/4 | -21.21 |
| PegTransfer | 860028 | True/True | True/True | 4/4 | 4.75 |
| PegTransfer | 860029 | True/True | True/True | 5/4 | -0.41 |
| NeedleRegrasp | 860020 | True/True | True/True | 6/6 | -3.39 |
| NeedleRegrasp | 860021 | True/True | True/True | 6/6 | -4.15 |
| NeedleRegrasp | 860022 | True/True | True/True | 6/6 | -5.21 |
| NeedleRegrasp | 860023 | True/True | True/True | 6/6 | -4.82 |
| NeedleRegrasp | 860024 | True/True | True/True | 6/6 | -2.06 |
| NeedleRegrasp | 860025 | True/True | True/True | 7/6 | -9.36 |
| NeedleRegrasp | 860026 | True/True | True/True | 6/6 | 4.69 |
| NeedleRegrasp | 860027 | True/True | True/True | 6/6 | -13.36 |
| NeedleRegrasp | 860028 | True/True | True/True | 6/6 | -32.90 |
| NeedleRegrasp | 860029 | True/True | True/True | 6/5 | -14.50 |
| BiPegTransfer | 860020 | True/True | True/True | 8/8 | 5.37 |
| BiPegTransfer | 860021 | True/True | True/True | 10/6 | -26.88 |
| BiPegTransfer | 860022 | True/True | True/True | 8/8 | -5.21 |
| BiPegTransfer | 860023 | True/True | True/True | 8/7 | -9.31 |
| BiPegTransfer | 860024 | True/True | True/True | 8/7 | -6.28 |
| BiPegTransfer | 860025 | True/True | True/True | 8/6 | -17.64 |
| BiPegTransfer | 860026 | True/True | True/True | 8/6 | -24.75 |
| BiPegTransfer | 860027 | True/True | True/True | 8/8 | -16.10 |
| BiPegTransfer | 860028 | True/True | True/True | 9/6 | -26.54 |
| BiPegTransfer | 860029 | True/True | True/True | 9/8 | -13.97 |
| ECMReach | 860020 | True/True | True/True | 2/2 | 0.55 |
| ECMReach | 860021 | True/True | True/True | 2/2 | -3.21 |
| ECMReach | 860022 | True/True | True/True | 2/2 | 0.58 |
| ECMReach | 860023 | True/True | True/True | 2/2 | -0.46 |
| ECMReach | 860024 | True/True | True/True | 2/2 | 3.17 |
| ECMReach | 860025 | True/True | True/True | 2/2 | -2.68 |
| ECMReach | 860026 | True/True | True/True | 2/2 | -2.13 |
| ECMReach | 860027 | True/True | True/True | 2/2 | 1.46 |
| ECMReach | 860028 | True/True | True/True | 2/2 | -2.03 |
| ECMReach | 860029 | True/True | True/True | 2/2 | 0.80 |
| MisOrient | 860020 | True/True | True/True | 3/3 | -2.99 |
| MisOrient | 860021 | True/True | True/True | 3/3 | 0.84 |
| MisOrient | 860022 | True/True | True/True | 3/3 | -3.06 |
| MisOrient | 860023 | True/True | True/True | 3/3 | 3.95 |
| MisOrient | 860024 | True/True | True/True | 3/3 | -1.02 |
| MisOrient | 860025 | True/True | True/True | 3/3 | -0.44 |
| MisOrient | 860026 | True/True | True/True | 3/3 | -4.67 |
| MisOrient | 860027 | True/True | True/True | 3/3 | -0.54 |
| MisOrient | 860028 | True/True | True/True | 3/3 | -3.62 |
| MisOrient | 860029 | True/True | True/True | 3/3 | 2.38 |
| StaticTrack | 860020 | True/True | True/True | 2/2 | 1.82 |
| StaticTrack | 860021 | True/True | True/True | 2/2 | 0.27 |
| StaticTrack | 860022 | True/True | True/True | 2/2 | -3.78 |
| StaticTrack | 860023 | True/True | True/True | 2/2 | -6.30 |
| StaticTrack | 860024 | True/True | True/True | 2/2 | -0.68 |
| StaticTrack | 860025 | True/True | True/True | 2/2 | -5.30 |
| StaticTrack | 860026 | True/True | True/True | 2/2 | -0.12 |
| StaticTrack | 860027 | True/True | True/True | 2/2 | 0.19 |
| StaticTrack | 860028 | True/True | True/True | 2/2 | 0.69 |
| StaticTrack | 860029 | True/True | True/True | 2/2 | 1.47 |
| ActiveTrack | 860020 | True/True | True/True | 2/2 | -0.66 |
| ActiveTrack | 860021 | True/True | True/True | 2/2 | 4.66 |
| ActiveTrack | 860022 | True/True | True/True | 2/2 | -1.74 |
| ActiveTrack | 860023 | True/True | True/True | 2/2 | 1.30 |
| ActiveTrack | 860024 | True/True | True/True | 2/2 | -0.14 |
| ActiveTrack | 860025 | True/True | True/True | 2/2 | -1.68 |
| ActiveTrack | 860026 | True/True | True/True | 2/2 | -0.31 |
| ActiveTrack | 860027 | True/True | True/True | 2/2 | 0.08 |
| ActiveTrack | 860028 | True/True | True/True | 2/2 | 2.74 |
| ActiveTrack | 860029 | True/True | True/True | 2/2 | -0.53 |
