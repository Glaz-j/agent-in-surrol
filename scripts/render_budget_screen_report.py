"""Render the completed, audited fixed-budget screen without inferring prices."""
from __future__ import annotations

import argparse
import json
from pathlib import Path


def token(arm, key):
    item = arm['tokens'][key]
    return f"{item['known_sum']:,}" + (f"（另{item['unknown_records']}次未知）" if item['unknown_records'] else '')


def change(old, new):
    return f'{(new / old - 1) * 100:+.1f}%' if old else '不适用'


def render(audit):
    if not audit['complete'] or audit['new_episodes'] != 60:
        raise ValueError('render only the complete 60-episode comparison')
    high, low = (audit['arms'][m] for m in ('native_high', 'native_low'))
    comp = audit['comparisons']['native_low']
    pairs = comp['pairs']
    lines = ['# 原生在线 PyRUA：固定 high/low 的30场景配对筛选', '',
             '2026-11-16。10个任务 × 3个预留新场景 × 2种固定推理等级，共60次全新在线执行。'
             '场景未参与GEPA或先前预算小试；这是路线筛选，不是最终确认测试。', '',
             '完整[审计](audit.json)与[冻结协议](protocol.json)对应原始目录`runs/native-budget-screen-v1-20261116`。'
             '每局都由Astra在线生成、执行、读取反馈与修订，原生提示、工具、预算和finish协议保持一致。', '',
             '| 指标 | 原生high | 固定low |', '|---|---:|---:|',
             f"| 环境成功 | {high['successes']}/30 | {low['successes']}/30 |",
             f"| 协议完成 | {high['protocol_completions']}/30 | {low['protocol_completions']}/30 |",
             f"| 模型调用 | {high['model_calls']} | {low['model_calls']} |"]
    labels = {'input_tokens': '输入tokens', 'cached_input_tokens': '缓存输入tokens',
              'uncached_input_tokens': '未缓存输入tokens', 'output_tokens': '输出tokens（含推理）',
              'reasoning_output_tokens': '已报告推理tokens', 'total_tokens': '总tokens'}
    for key, label in labels.items():
        lines.append(f'| {label} | {token(high, key)} | {token(low, key)} |')
    for key, label in (('all_attempt_protocol_time_s', '全部尝试协议返回'), ('all_attempt_process_time_s', '全部尝试进程')):
        for field, title in (('sum', '合计'), ('median', '中位数'), ('p90', 'P90')):
            lines.append(f"| {label}{title}，秒 | {high[key][field]:.2f} | {low[key][field]:.2f} |")
    lines += ['', f"调用变化{change(high['model_calls'], low['model_calls'])}；"
              f"输出变化{change(high['tokens']['output_tokens']['known_sum'], low['tokens']['output_tokens']['known_sum'])}；"
              f"未缓存输入变化{change(high['tokens']['uncached_input_tokens']['known_sum'], low['tokens']['uncached_input_tokens']['known_sum'])}。"
              '百分比基于已报告用量；缺失项若存在，会在上表单列。推理已含在输出内，不能重复计费。', '',
              '## 配对质量与继续研究门槛', '',
              f"相对同场景high，low新增环境失败{sum(p['environment_loss'] for p in pairs)}局，"
              f"新增协议失败{sum(p['protocol_loss'] for p in pairs)}局。",
              f"预登记门槛：**{'通过' if comp['gate_passed'] else '未通过'}**。要求无新增失败，并满足以下之一：调用至少减少10%；"
              '或输出至少减少10%且调用与总输入不增加。完整布尔判定保留于audit.json。', '',
              '小样本无新增失败不能证明成功率不下降。每个任务只有3个场景，'
              '不得将筛选结果称为成功率非劣或跨环境通用算法证据。', '',
              '| 任务 | high成功 | low成功 | high调用 | low调用 | high输出 | low输出 |',
              '|---|---:|---:|---:|---:|---:|---:|']
    tasks = ('NeedleReach', 'NeedlePick', 'GauzeRetrieve', 'PegTransfer', 'NeedleRegrasp',
             'BiPegTransfer', 'ECMReach', 'MisOrient', 'StaticTrack', 'ActiveTrack')
    for task in tasks:
        arms = [[r for r in audit['rows'] if r['case']['task'] == task and r['case']['method'] == method]
                for method in ('native_high', 'native_low')]
        if any(len(rs) != 3 for rs in arms):
            raise ValueError('per-task scene coverage differs')
        hs, ls = arms
        values = [f'{sum(r["success"] for r in rs)}/3' for rs in arms]
        values += [str(sum(r['model_calls'] for r in rs)) for rs in arms]
        values += [str(sum(r['tokens']['output_tokens']['known_sum'] for r in rs)) for rs in arms]
        lines.append('| ' + task + ' | ' + ' | '.join(values) + ' |')
    lines += ['', '## 成本与时间如何解释', '']
    delta = comp['reported_cost_bucket_deltas']
    if delta is not None:
        coefficients = [delta[k] for k in ('uncached_input_tokens', 'cached_input_tokens', 'output_tokens')]
        expression = ' '.join(f'{v:+d}*{p}' for v, p in zip(coefficients, ('p_u', 'p_c', 'p_o')))
        lines += [f'若三类每百万tokens单价分别为p_u、p_c、p_o，则low减high的已报告用量费用差为 `({expression})/1e6`。', '']
        if comp['componentwise_cost_nonincrease']:
            lines += ['三个计费桶均不增加，因此在非负线性单价下，这部分已报告token费用不增加；'
                      '下降项单价为正时才有严格节省。这不是完整上游账单。', '']
        else:
            lines += ['三个计费桶并非均下降，是否省钱取决于实际价格与缓存计价；不能只凭总tokens下降宣布账单节省。', '']
    else:
        lines += ['存在未知计费用量，不能给出完整价格敏感比较。', '']
    lines += ['当前代理内部重试、账户路由与完整账单不可见，8192是客户端请求值而非已验证上游硬token上限。'
              '当前比较支持已报告用量结论，不支持无条件的实际费用结论。', '',
              '| 物理终点面板 | high | low |', '|---|---:|---:|']
    for key, label in (('successful_goal_time_s', '成功目标完成任务'),
                       ('all_attempt_goal_time_failure_penalized_at_900s', '全部目标任务，失败按900秒惩罚')):
        lines.append(f"| {label}：n | {high[key]['n']} | {low[key]['n']} |")
        for field, title in (('sum', '合计'), ('median', '中位数'), ('p90', 'P90')):
            a, b = high[key][field], low[key][field]
            lines.append(f"| {label}：{title}，秒 | {a:.2f} | {b:.2f} |" if a is not None and b is not None else f'| {label}：{title} | 未知 | 未知 |')
    lines += ['', 'ActiveTrack为固定500步存活，独立列出完成时间：', '',
              '| 场景seed | high成功/时间秒 | low成功/时间秒 |', '|---|---:|---:|']
    for seed in (860010, 860011, 860012):
        cells = []
        for arm in (high, low):
            r = next(r for r in arm['active_track'] if r['seed'] == seed)
            value = '未完成' if r['horizon_time_s'] is None else f"{r['horizon_time_s']:.2f}"
            cells.append(f"{r['success']} / {value}")
        lines.append(f'| {seed} | ' + ' | '.join(cells) + ' |')
    lines += ['', '每个场景连续配对，high先15次、low先15次；共享服务与后台负载仍可能波动。'
              '上述合计、中位数与尾部耗时是本轮观察，不能将差异全归因于模型内部推理。'
              '终点失败惩罚按预定900秒截断，同时保留原始协议/进程时间，避免只挑共同成功局。', '',
              '## 完整开销与后续决定', '',
              f"全部60次尝试合计{high['model_calls'] + low['model_calls']}次模型请求；"
              f"重新核验{sum(r['sealed_files'] for r in audit['rows']):,}个封存文件，30对初始状态、观测、图像/轨迹和原生提示一致。"
              '没有客户端重采、程序回放或隐藏替换；代理内部额外尝试仍未知。', '']
    for key, label in labels.items():
        lines.append(f'- {label}：{token({"tokens": audit["all_attempt_tokens"]}, key)}。')
    lines += ['', ('固定low达到筛选门槛，保留为有效候选。下一步应先判断成本/时间收益是否值得正式确认；'
                   '当前没有证据要求新增模型路由器，也不由此自动融合GEPA或启动最终100场。'
                   if comp['gate_passed'] else
                   '固定low未达到筛选门槛，暂不扩大到最终100场或直接融合。优先检查逐场景损失与返工；'
                   '不得为了通过而删除失败场景或重调同一测试集。'), '',
              '## 逐场景配对', '',
              '| 任务 | seed | high环境/协议 | low环境/协议 | high/low调用 | low−high协议时间秒 |',
              '|---|---:|---|---|---|---:|']
    for p in sorted(pairs, key=lambda p: (tasks.index(p['task']), p['seed'])):
        lines.append(f"| {p['task']} | {p['seed']} | {p['native_success']}/{p['native_protocol_complete']} | "
                     f"{p['candidate_success']}/{p['candidate_protocol_complete']} | {p['native_calls']}/{p['candidate_calls']} | {p['protocol_time_delta_s']:+.2f} |")
    return '\n'.join(lines) + '\n'


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--audit', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    result = render(json.loads(args.audit.read_bytes()))
    with args.out.open('x', encoding='utf-8', newline='\n') as stream:
        stream.write(result)
