# Astra cells／直接工具配对 pilot：完整结果

2026-11-07。10 个任务 × seed 0 × 2 个接口，20 局全部有效终态，10 对初态/观测/图像/共享提示及外生轨迹核验通过。
**两侧均为 10/10；cells 使用 37 次模型回复，直接工具使用 71 次。** 无缺失、超时、模型身份审计错误或基础设施错误。

独立审计：[report.json](report.json)；[原始产物](../../runs/astra-paired-pilot-20261107)；[冻结协议](../../docs/paired-mechanism-protocol-20261107.md)。

Manifest：`41f599667fcfba98f925cf90ca60de869fc78d68183cdfaa3a1689770de9c664`。执行源码：`eb804508596fb3223be0f0acdd5d16dc6236fe36`。
108 个有效响应的 provider 返回 model 字段均为 `gpt-6-astra`；这是服务方声明，不是对底层引擎的独立验证。

## 汇总

| 指标 | cells | primitive_tools |
|---|---:|---:|
| 环境成功（目标任务 + 存活任务） | 10/10（9/9 + 1/1） | 10/10（9/9 + 1/1） |
| 有效模型回复 / HTTP 尝试 | 37 / 37 | 71 / 71 |
| 输入 tokens（包含缓存） | 436,786 | 850,790 |
| 其中缓存输入 | 273,408 | 666,112 |
| 未缓存输入 | 163,378 | 184,678 |
| 输出 tokens（包含 reasoning） | 3,467 | 2,998 |
| 其中 reasoning 输出 | 426 | 383 |
| 总 tokens | 440,253 | 853,788 |
| 非 finish 接口调用 | 27 | 61 |
| 底层原语 / 有状态原语 | 83 / 42 | 61 / 41 |
| 总仿真步数（其中 ActiveTrack 500） | 706 | 706 |

cells 的模型回复少 47.9%，总 tokens 少 48.4%。
输入包含重复上下文和缓存；未缓存输入的差距明显更小。未核验实际账单或价格，不能把 token 降幅当成已确认的美元节省。

## 逐任务配对

每行两侧均成功。模型回复含 finish；仿真步数不含查询。

| 任务 | 回复 cells / tools | 总 tokens cells / tools | 仿真步 cells / tools |
|---|---:|---:|---:|
| NeedleReach | 2 / 3 | 22,152 / 33,351 | 6 / 6 |
| NeedlePick | 4 / 8 | 47,101 / 93,960 | 31 / 31 |
| GauzeRetrieve | 4 / 9 | 47,259 / 106,638 | 37 / 37 |
| PegTransfer | 4 / 9 | 47,197 / 106,615 | 39 / 39 |
| NeedleRegrasp | 6 / 11 | 76,216 / 135,578 | 29 / 27 |
| BiPegTransfer | 8 / 18 | 103,961 / 235,447 | 39 / 41 |
| ECMReach | 2 / 3 | 21,189 / 32,510 | 4 / 4 |
| MisOrient | 3 / 4 | 32,089 / 43,624 | 7 / 7 |
| StaticTrack | 2 / 3 | 21,441 / 32,998 | 14 / 14 |
| ActiveTrack | 2 / 3 | 21,648 / 33,067 | 500 / 500 |

ActiveTrack 两侧均完整存活 500 步，同一固定轨迹的记录均值为 **1.658 px**、最大值 **96.037 px**；最大值含初始误差。
每侧均为一次覆盖完整 horizon 的 track 调用。均值来自 adapter 的 pre-step 误差摘要，末步后误差不在该指标内；原记录没有独立 sample_count，不伪造样本数。

## 能支持什么结论

- 在这 10 对已见开发实例上，代码可以把多次查询/动作组合进一次模型回复，减少往返和输入上下文。两侧成功率没有差异。
- 总仿真步数相同只是汇总巧合：NeedleRegrasp 为 29 对 27 步，BiPegTransfer 为 39 对 41 步；两侧也有参数和反馈查询差异，不能声称逐步执行完全相同。
- 信息源、初态和原语相同，不代表反馈文字逐字相同。cells 可以组织 stdout 与多次查询，直接工具逐个返回值；原生 stdout 上限 8000 字符，单个值 repr 上限 4000。
- 此处固定每任务先 cells 后 tools，未平衡执行顺序；不将延迟、缓存或货币费用差异全部归因于接口。
- 仅每任务 seed 0，一共 10 对，且 seeds 0–9 已用于开发；不宣称统计显著、未见泛化、RSI 收益或新方法贡献。下一份完整对照另预声明 200 局，不择优拼接 pilot。
- 两侧保留当前 adapter 的 exact-state 与任务专家知识。直接工具是本仓库公共原语包装，不是完整 RPent 复现。历史 99/100 使用另一协议，不能与本表直接作接口因果比较。

## 复核

```bash
python scripts/report_paired_suite.py \
  --suite runs/astra-paired-pilot-20261107 \
  --out results/astra-paired-pilot-20261107/report.json
```

报告器不导入 runner 或仿真器，重新检查 manifest、进程终态、实际消息与图像、HTTP/回复/工具事件、ledger 步数、tokens、prompt/schema 与配对 hash。
完整生产代码此前通过 110 项测试；增加 ActiveTrack 质量摘要后，35 项独立报告相关测试通过。原始产物按字节保留。
