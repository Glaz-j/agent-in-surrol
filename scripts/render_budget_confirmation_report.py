"""Render the full audited 100-scene confirmation, without changing its verdict."""
from __future__ import annotations

import argparse
import json
from pathlib import Path


TASKS = ('NeedleReach', 'NeedlePick', 'GauzeRetrieve', 'PegTransfer',
         'NeedleRegrasp', 'BiPegTransfer', 'ECMReach', 'MisOrient',
         'StaticTrack', 'ActiveTrack')
LABELS = {'input_tokens': '输入tokens', 'cached_input_tokens': '缓存输入tokens',
          'uncached_input_tokens': '未缓存输入tokens', 'output_tokens': '输出tokens（含推理）',
          'reasoning_output_tokens': '已报告推理tokens', 'total_tokens': '总tokens'}


def usage(item):
    unknown = item['unknown_records']
    return f"{item['known_sum']:,}" + (f'（另{unknown}次未知）' if unknown else '')


def number(value):
    return '未知' if value is None else f'{value:.2f}'


def percent_delta(high, low):
    if high['unknown_records'] or low['unknown_records'] or not high['known_sum']:
        return '无法完整计算'
    return f"{(low['known_sum'] / high['known_sum'] - 1) * 100:+.1f}%"


def uncertainty_row(label, stats):
    lo, hi = stats['conservative_95_interval']
    return (f"| {label} | {stats['losses']} | {stats['gains']} | "
            f"{stats['risk_difference_low_minus_high'] * 100:+.2f} | "
            f"[{lo * 100:+.2f}, {hi * 100:+.2f}] | "
            f"{stats['one_sided_95_upper_new_loss_rate'] * 100:.2f}% |")


def render(audit):
    if (audit.get('schema') != 'native-fixed-budget-confirmation-audit-v1'
            or audit.get('complete') is not True or audit.get('new_episodes') != 200
            or audit.get('final_confirmation_test') is not True):
        raise ValueError('requires the complete audited 200-episode confirmation')
    rows = audit['rows']
    high, low = (audit['arms'][m] for m in ('native_high', 'native_low'))
    comp = audit['comparisons']['native_low']
    pairs = comp['pairs']
    expected = {(t, s) for t in TASKS for s in range(860020, 860030)}
    if (len(rows) != 200 or len(pairs) != 100
            or {(p['task'], p['seed']) for p in pairs} != expected
            or any(a['n'] != 100 for a in (high, low))):
        raise ValueError('confirmation coverage differs')
    for method in ('native_high', 'native_low'):
        rs = [r for r in rows if r['case']['method'] == method]
        if len(rs) != 100 or {(r['case']['task'], r['case']['seed']) for r in rs} != expected:
            raise ValueError('arm coverage differs')
    passed = audit['adoption_gate_passed']
    if type(passed) is not bool or passed != all(audit['adoption_gate'].values()):
        raise ValueError('inconsistent adoption verdict')
    lines = ['# 原生在线 PyRUA：100场景固定推理等级确认', '',
             '10个任务 × 10个全新场景 × high/low，共200次在线执行。'
             '协议在执行前随提交`39a6365410`推送，配置冻结后未按确认结果调整。', '',
             '完整[审计](audit.json)与[协议](protocol.json)对应原始目录'
             '`runs/native-budget-confirmation-v1-20261116`。'
             '每局均重新在线生成、执行并修订代码，原生提示、工具、调用/时间上限与finish协议一致。', '',
             f"**正式采用门槛：{'通过' if passed else '未通过'}。** "
             '这是固定配置的效率确认；不是新算法贡献或正式成功率非劣结论。', '',
             '| 指标 | 原生high | 固定low |', '|---|---:|---:|',
             f"| 环境成功 | {high['successes']}/100 | {low['successes']}/100 |",
             f"| 协议完成 | {high['protocol_completions']}/100 | {low['protocol_completions']}/100 |",
             f"| 模型调用 | {high['model_calls']} | {low['model_calls']} |"]
    for key, label in LABELS.items():
        lines.append(f"| {label} | {usage(high['tokens'][key])} | {usage(low['tokens'][key])} |")
    for key, label in (('all_attempt_protocol_time_s', '全部尝试协议返回'),
                       ('all_attempt_process_time_s', '全部尝试进程')):
        for field, title in (('sum', '合计'), ('median', '中位数'), ('p90', 'P90')):
            lines.append(f"| {label}{title}，秒 | {number(high[key][field])} | {number(low[key][field])} |")
    lines += ['', '输出变化' + percent_delta(high['tokens']['output_tokens'], low['tokens']['output_tokens'])
              + '；未缓存输入变化' + percent_delta(high['tokens']['uncached_input_tokens'], low['tokens']['uncached_input_tokens']) + '。', '',
              '## 预登记采用标准', '',
              '| 条件（须全部满足） | 判定 |', '|---|---|']
    gates = {'no_new_environment_or_protocol_losses': '配对无新增环境或协议失败',
             'output_savings_with_no_more_calls_or_input': '输出至少节省10%，调用与总输入不增加',
             'all_reported_cost_buckets_nonincreasing_and_one_decreases': '三个计费桶全部已知、均不增且至少一项下降'}
    for key, label in gates.items():
        lines.append(f"| {label} | {'满足' if audit['adoption_gate'][key] else '未满足'} |")
    lines += ['', '采用判定使用确认阶段的三项联合标准；不使用较宽松的开发筛选门槛。', '',
              '## 配对质量与不确定性', '',
              '| 终点 | low新增失败 | low新增成功 | 成功率差，百分点 | 保守95%区间，百分点 | 新增失败率单侧95%上界 |',
              '|---|---:|---:|---:|---|---:|']
    for key, label in (('environment', '环境'), ('protocol', '协议')):
        lines.append(uncertainty_row(label, audit['paired_binary_uncertainty'][key]))
    lines += ['', '上述区间将新增失败与新增成功概率的两个97.5% Clopper–Pearson区间作Bonferroni组合。'
              '二项解释依赖独立、共同任务混合分布假设；固定任务分层另列于下表和audit.json。'
              '即使100对零新增失败，新增失败率的单侧95%上界仍约2.95%，不能宣称损失小于1个百分点。', '',
              '| 任务 | high环境/协议 | low环境/协议 | high/low调用 | high/low输出 | 环境差95%区间，百分点 |',
              '|---|---|---|---|---|---|']
    for task in TASKS:
        rs = [[r for r in rows if r['case']['task'] == task and r['case']['method'] == m]
              for m in ('native_high', 'native_low')]
        endpoints = [f"{sum(r['success'] for r in a)}/10；{sum(r['protocol_complete'] for r in a)}/10" for a in rs]
        calls = '/'.join(str(sum(r['model_calls'] for r in a)) for a in rs)
        outputs = []
        for arm_rows in rs:
            values = [r['tokens']['output_tokens'] for r in arm_rows]
            outputs.append(usage({k: sum(v[k] for v in values) for k in ('known_sum', 'unknown_records')}))
        lo, hi = audit['paired_binary_by_task'][task]['environment']['conservative_95_interval']
        lines.append(f"| {task} | {endpoints[0]} | {endpoints[1]} | {calls} | {' / '.join(outputs)} | [{lo*100:+.2f}, {hi*100:+.2f}] |")
    lines += ['', '逐任务区间分别描述每个任务，不是十个任务同时覆盖的置信区间。协议的逐任务区间完整保存在audit.json。', '',
              '## 成本与时间', '']
    delta = comp['reported_cost_bucket_deltas']
    if delta is None:
        lines += ['计费用量存在未知项，不给出完整费用差。', '']
    else:
        expression = ' '.join(f'{delta[k]:+d}*{p}' for k, p in
                              zip(('uncached_input_tokens', 'cached_input_tokens', 'output_tokens'), ('p_u', 'p_c', 'p_o')))
        lines += [f'若每百万tokens的未缓存输入、缓存输入、输出单价分别为p_u、p_c、p_o，则low减high的已报告费用差为 `({expression})/1e6`。', '']
        lines += [('三项用量均不增加；非负线性单价下对应费用不增加，下降项价格为正时才严格节省。'
                   if comp['componentwise_cost_nonincrease'] else
                   '三项用量并非均不增加，实际方向取决于计费价格，不能仅凭总tokens判断省钱。'), '']
    lines += ['推理tokens已包含在输出内，不重复计费。代理内部重试、账户路由与完整账单不可见；'
              '8192为客户端请求值，尚未验证为上游硬上限。报告用量差不等于完整账单差。', '',
              '| 物理终点面板 | high | low |', '|---|---:|---:|']
    for key, label in (('successful_goal_time_s', '成功目标任务'),
                       ('all_attempt_goal_time_failure_penalized_at_900s', '全部目标任务，失败按900秒惩罚')):
        lines.append(f"| {label}：n | {high[key]['n']} | {low[key]['n']} |")
        for field, title in (('sum', '合计'), ('median', '中位数'), ('p90', 'P90')):
            lines.append(f"| {label}：{title}，秒 | {number(high[key][field])} | {number(low[key][field])} |")
    lines += ['', 'ActiveTrack是固定500步存活，单独报告：', '',
              '| seed | high成功/物理时间秒 | low成功/物理时间秒 |', '|---|---|---|']
    for seed in range(860020, 860030):
        cells = []
        for arm in (high, low):
            r = next(r for r in arm['active_track'] if r['seed'] == seed)
            cells.append(f"{r['success']} / {number(r['horizon_time_s'])}")
        lines.append(f"| {seed} | {' | '.join(cells)} |")
    lines += ['', '每任务high先与low先各5对，总计各50对，连续串行配对。共享服务和后台负载仍可能波动；'
              '时间差是本轮观察，不能归为模型内部思考的纯因果效应。失败惩罚时间与原始时间均保留。', '',
              '## 全部尝试与下一步', '',
              f"全部200次尝试共{high['model_calls'] + low['model_calls']}次模型调用；"
              f"审计核验{sum(r['sealed_files'] for r in rows):,}个封存文件，100对初始身份与原生提示一致。"
              '没有自动替换、客户端重采或程序回放；代理内部额外尝试仍未知。', '']
    for key, label in LABELS.items():
        lines.append(f"- {label}：{usage(audit['all_attempt_tokens'][key])}。")
    lines += ['', ('固定low满足预定采用规则，可作为当前环境的效率配置和后续强对照。'
                   '它本身不是动态预算算法；只有简单策略不足、执行信息有额外预测价值时才投入更复杂方法。'
                   if passed else
                   '固定low未满足预定采用规则，暂不作为无条件替代。分析具体损失或成本回归；'
                   '不在本确认集上调参后重新宣称独立验证。'), '',
              '## 逐场景配对', '',
              '| 任务 | seed | high环境/协议 | low环境/协议 | high/low调用 | low−high协议时间秒 |',
              '|---|---:|---|---|---|---:|']
    for p in sorted(pairs, key=lambda p: (TASKS.index(p['task']), p['seed'])):
        lines.append(f"| {p['task']} | {p['seed']} | {p['native_success']}/{p['native_protocol_complete']} | "
                     f"{p['candidate_success']}/{p['candidate_protocol_complete']} | {p['native_calls']}/{p['candidate_calls']} | "
                     f"{number(p['protocol_time_delta_s'])} |")
    return '\n'.join(lines) + '\n'


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--audit', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    result = render(json.loads(args.audit.read_bytes()))
    with args.out.open('x', encoding='utf-8', newline='\n') as stream:
        stream.write(result)
