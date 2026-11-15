"""Outcome-isolated proposal views for independent generation/search controls.

This module prepares views, not experiments. All feedback must come from a
completed development round. Mismatched feedback exchanges whole packets,
including their actual candidate code, rather than relabelling physical traces.
"""
import copy
import json
from pathlib import Path

from repro.program_learning.artifacts import digest, read, sha, seal, verify_seal
from repro.adaptive_monitor.feedback import counterexamples


MODES = ('matched_random', 'matched_active', 'no_feedback', 'static_guidance',
         'mismatched_random', 'budgeted_resampling')
TRAINING_KEYS = {'api_reference', 'source_programs', 'native_horizon',
                 'shared_historical_candidate', 'objective'}
STATIC_GUIDANCE = (
    'Inspect the public robot API and source programs. Consider whether approach, '
    'grasp, transport and release can finish within the native physical budget. '
    'Use observable relative state and program structure, preserve time for the '
    'remaining task, and avoid intervening when continuation can already succeed. '
    'Propose distinct executable candidates; do not infer success without execution.'
)
COMMON_INSTRUCTION = (
    'Propose two distinct executable candidates under the supplied contract. '
    'Execution evidence, when present, belongs to the exact candidate and source '
    'shown inside that evidence. Preserve that association. Do not reuse any '
    'identifier in used_candidate_ids.'
)


class ProposalViewTooLarge(ValueError):
    """A planned prompt cannot fit; no model request has been reserved."""


def donor_repetition(repetition, repetitions):
    if (type(repetitions) is not int or repetitions not in (3, 10) or
            type(repetition) is not int or not 0 <= repetition < repetitions):
        raise ValueError('three or ten repetitions and a valid index required')
    # Expanding to ten preserves the first three experiments verbatim. The
    # additional seven form their own cycle; no old donor is changed post hoc.
    return (repetition + 1) % 3 if repetition < 3 else 3 + (repetition - 2) % 7


def proposal_ids(seed, submissions, proposal_round):
    """Read model submissions in birth order, never score-selected records.

    The caller supplies one entry for each schema-valid prior submission, even
    when a later compiler/parity/native check rejected its candidates. Failed
    provider submissions have no candidates and must not be invented here.
    """
    if type(proposal_round) is not int or proposal_round < 0:
        raise ValueError('invalid proposal round')
    ids = [seed['pair']['id']]
    seen_rounds = set()
    for entry in sorted(submissions, key=lambda x: x['round']):
        rnd = entry['round']
        if type(rnd) is not int or not 0 <= rnd < proposal_round or rnd in seen_rounds:
            raise ValueError('future or duplicate submission round')
        seen_rounds.add(rnd)
        # Lazy import leaves pure view auditing independent of native libraries.
        from repro.adaptive_monitor.proposal import validate_population
        validate_population(entry['submission'], used_ids=ids)
        ids.extend(c['pair']['id'] for c in entry['submission']['candidates'])
    return ids


def _development_file(root, relative):
    relative = Path(relative)
    path = (root / relative).resolve()
    if relative.is_absolute() or not path.is_relative_to(root.resolve()):
        raise ValueError('foreign evidence path')
    normalized = path.relative_to(root.resolve())
    if not normalized.parts or normalized.parts[0] not in ('learning', 'acquisition', 'development'):
        raise ValueError('only development evidence may enter a packet')
    return path


def development_packet(root, record_paths, *, repetition, branch, completed_round,
                       examples=3, chars=4000):
    """Capture every supplied birth-ordered candidate, including rejected ones.

    record_paths must be the exact submission-order list for a completed round;
    a runner/auditor must reconstruct it from immutable proposal submissions.
    This function deliberately performs no score ranking or eligibility filter.
    Whole source packets and their input hashes remain host-side provenance.
    """
    root = Path(root)
    shared = completed_round == -1
    if (type(completed_round) is not int or completed_round < -1 or
            branch not in ('shared_seed', 'matched_random', 'matched_active') or
            (shared and (branch != 'shared_seed' or repetition is not None)) or
            (not shared and (branch == 'shared_seed' or type(repetition) is not int or repetition < 0))):
        raise ValueError('invalid packet origin')
    if len(record_paths) > 2 or (shared and len(record_paths) != 1):
        raise ValueError('one seed or at most two proposed candidates required')
    if len(set(record_paths)) != len(record_paths):
        raise ValueError('duplicate evidence record')
    if not 1 <= examples <= 12 or not 1000 <= chars <= 16000:
        raise ValueError('explicit bounded feedback budget required')
    inputs = {}
    views = []

    def capture(relative):
        p = _development_file(root, relative)
        inputs[p.relative_to(root.resolve()).as_posix()] = sha(p)
        return read(p)

    for relative in record_paths:
        record = capture(relative)
        candidate = record['candidate']
        view = {'candidate': candidate, 'status': record['status']}
        if record['status'] == 'valid_candidate':
            manifest = read(root/'manifest.json')
            inputs['manifest.json'] = sha(root/'manifest.json')
            histories = capture(record['histories_path'])
            history = [h for hs in histories.values() for h in hs]
            # Bind all source pairs, not only the excerpts selected for a prompt.
            for h in history:
                pair = capture(h['pair_path'])
                pair_key = _development_file(root, h['pair_path']).relative_to(root.resolve()).as_posix()
                if inputs[pair_key] != h['pair_sha256']:
                    raise ValueError('counterexample evidence drift')
                if pair['seed'] != manifest['development_seed']:
                    raise ValueError('non-development scene in feedback history')
                for row in pair['rows'].values():
                    if 'result_path' not in row:
                        if row.get('result') is not None or row.get('valid'):
                            raise ValueError('native result lacks evidence path')
                        continue
                    result_path = _development_file(root, row['result_path'])
                    if row.get('result') is not None:
                        if capture(row['result_path']) != row['result']:
                            raise ValueError('paired native result changed')
                    for suffix in ('program.json', 'native_runtime/messages.json'):
                        path = result_path.parent/suffix
                        if path.exists():
                            relative_path = path.relative_to(root.resolve()).as_posix()
                            inputs[relative_path] = sha(_development_file(root, relative_path))
            evidence = counterexamples(root, history, limit=examples, chars_per_episode=chars)
            for example in evidence:
                control = example['paired_execution']['control']
                monitored = example['paired_execution']['monitored']
                if ('executed_source' in control and
                        control['executed_source'] == monitored.get('executed_source')):
                    control.pop('executed_source')
                    control['same_source_as_monitored'] = True
            samples = capture(record['samples_path'])
            view.update(fixed_score=record['fixed_score'], fixed_risk=record['fixed_risk'],
                        counterexamples=evidence,
                        paired_action_values=[{k: s[k] for k in ('action', 'features', 'value')}
                            for s in sorted(samples, key=lambda s: (s['value'], s['id']))[:4]])
        elif record['status'] != 'invalid_layout_parity':
            raise ValueError('unknown candidate execution status')
        views.append(view)
    return seal({'schema': 'recovery-development-feedback-v1', 'scope': 'development',
                 'origin': {'repetition': repetition, 'branch': branch,
                            'completed_round': completed_round},
                 'record_order': list(record_paths), 'inputs': inputs,
                 'limits': {'examples_per_candidate': examples, 'chars_per_episode': chars},
                 'public': {'candidate_feedback': views}})


def verify_packet(root, packet):
    """Rebuild excerpts from the pinned native evidence, not just a packet hash."""
    verify_seal(packet)
    rebuilt = development_packet(root, packet['record_order'], **packet['origin'],
                                 examples=packet['limits']['examples_per_candidate'],
                                 chars=packet['limits']['chars_per_episode'])
    if rebuilt != packet:
        raise ValueError('development packet content or evidence changed')
    return packet


def proposal_view(training, seed, submissions, *, mode, proposal_round, repetition,
                  repetitions=3, packet=None):
    """Return public content and separate host provenance for one planned call.

    No-feedback/static views cannot depend on native outcomes or on a selected
    winning candidate. A mismatched view receives another repetition's complete
    matched-random packet from the same previous round. First-round evidence is
    the common seed packet for all feedback arms; no mismatch is possible yet.
    """
    if mode not in MODES:
        raise ValueError('unknown feedback control')
    donor = donor_repetition(repetition, repetitions)
    if set(training) != TRAINING_KEYS or training['shared_historical_candidate'] != seed:
        raise ValueError('common training context differs')
    used_ids = proposal_ids(seed, submissions, proposal_round)
    public = {'training': copy.deepcopy(training), 'used_candidate_ids': used_ids,
              'instruction': COMMON_INSTRUCTION, 'candidate_feedback': []}
    origin = None
    if mode in ('no_feedback', 'static_guidance', 'budgeted_resampling'):
        if packet is not None:
            raise ValueError('outcome-free controls must not receive an evidence packet')
        if mode == 'static_guidance':
            public['static_guidance'] = STATIC_GUIDANCE
    else:
        if packet is None:
            raise ValueError('completed development packet required')
        verify_seal(packet)
        if packet.get('schema') != 'recovery-development-feedback-v1' or packet.get('scope') != 'development':
            raise ValueError('non-development packet')
        origin = packet['origin']
        expected = ({'repetition': None, 'branch': 'shared_seed', 'completed_round': -1}
                    if proposal_round == 0 else
                    {'repetition': donor if mode == 'mismatched_random' else repetition,
                     'branch': 'matched_active' if mode == 'matched_active' else 'matched_random',
                     'completed_round': proposal_round - 1})
        if origin != expected:
            raise ValueError('feedback donor, branch or round mismatch')
        public['candidate_feedback'] = copy.deepcopy(packet['public']['candidate_feedback'])
    host = seal({'mode': mode, 'repetition': repetition, 'proposal_round': proposal_round,
                 'feedback_origin': copy.deepcopy(origin),
                 'feedback_packet_sha256': packet['sha256'] if packet is not None else None,
                 'public_view_sha256': digest(public),
                 'mismatch_effective': mode == 'mismatched_random' and proposal_round > 0})
    return public, host


def plan_request(training, seed, submissions, *, mode, proposal_round, repetition,
                 repetitions=3, evidence_root=None, record_paths=None):
    """Size the actual structured request before reserving a model-call slot.

    Exact source-code references are deduplicated within a paired example.
    If necessary, use the historical predeclared excerpt ladder. Never truncate
    source code, alter an outcome, change the candidate set or silently exceed
    the transport ceiling. This function has no HTTP or ledger side effects.
    """
    from repro.adaptive_monitor.proposal import SYSTEM, TOOL
    from repro.program_learning.proposals import request_bytes
    from repro.repair.generation import MAX_REQUEST_BYTES

    feedback = mode not in ('no_feedback', 'static_guidance', 'budgeted_resampling')
    if feedback and (evidence_root is None or record_paths is None):
        raise ValueError('feedback source required')
    if not feedback and (evidence_root is not None or record_paths is not None):
        raise ValueError('outcome-free request cannot access an evidence source')
    donor = donor_repetition(repetition, repetitions)
    origin = ({'repetition': None, 'branch': 'shared_seed', 'completed_round': -1}
              if proposal_round == 0 else
              {'repetition': donor if mode == 'mismatched_random' else repetition,
               'branch': 'matched_active' if mode == 'matched_active' else 'matched_random',
               'completed_round': proposal_round - 1})
    sizes = []
    for examples, chars in ((3, 4000), (2, 2500), (1, 1200)):
        packet = (development_packet(evidence_root, record_paths, **origin,
                                     examples=examples, chars=chars) if feedback else None)
        view, host = proposal_view(training, seed, submissions, mode=mode,
            proposal_round=proposal_round, repetition=repetition,
            repetitions=repetitions, packet=packet)
        raw = request_bytes([{'role': 'system', 'content': SYSTEM},
                             {'role': 'user', 'content': json.dumps(view, ensure_ascii=False)}], TOOL)
        sizes.append({'examples_per_candidate': examples if feedback else 0,
                      'chars_per_episode': chars if feedback else 0,
                      'request_bytes': len(raw)})
        if len(raw) <= MAX_REQUEST_BYTES:
            return {'request': raw, 'view': view, 'host': host, 'packet': packet,
                    'sizing_attempts': sizes, 'request_byte_limit': MAX_REQUEST_BYTES}
        if not feedback:
            break
    raise ProposalViewTooLarge('proposal view exceeds transport ceiling before model reservation: ' +
                     ','.join(str(s['request_bytes']) for s in sizes))
