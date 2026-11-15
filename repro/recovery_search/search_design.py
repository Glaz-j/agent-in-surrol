"""Enumerate discovery calls and conservative native budgets before execution.

The schedule retains the historical fixed-policy acquire routine, including
its model action probes. This is a candidate design, not an admitted experiment.
Confirmation/deployment executions require their own explicit budget addition.
"""
from repro.recovery_search.feedback_controls import MODES, donor_repetition

FEEDBACK_ARMS = MODES[:-1]
RESAMPLING_ARM = MODES[-1]
PROPOSAL_ROUNDS = 2
CANDIDATES_PER_CALL = 2
SOURCES = 3
WARM_CONDITIONS = 3
ACQUISITION_ROUNDS = 3
CHECKPOINT_CAP = 2
NON_MODEL_ACTIONS = 3


def resource_bounds():
    warm_cases = SOURCES * WARM_CONDITIONS
    acquired_cases = SOURCES * ACQUISITION_ROUNDS
    warm_probes = warm_cases * CHECKPOINT_CAP * NON_MODEL_ACTIONS + SOURCES
    acquired_probes = acquired_cases * CHECKPOINT_CAP * NON_MODEL_ACTIONS
    # none, unsplit parity, fixed and auxiliary matrices; each new condition
    # gets a paired none/fixed execution. Refresh probes may be omitted, so
    # these counts are ceilings, not promised expenditures or retry slots.
    per_candidate = 4 * warm_cases + warm_probes + 2 * acquired_cases + acquired_probes
    primary_calls = PROPOSAL_ROUNDS
    primary_candidates = primary_calls * CANDIDATES_PER_CALL
    physical_ceiling = per_candidate * primary_candidates
    model_ceiling = primary_calls + primary_candidates * SOURCES
    # Resampling evaluates none, unsplit and fixed on the same nine warm cases,
    # omits diagnostic probes, and spends freed capacity on fresh proposals.
    resampling_per_candidate = 3 * warm_cases
    resampling_calls = min(model_ceiling,
                           physical_ceiling // (CANDIDATES_PER_CALL * resampling_per_candidate))
    # Shared original/maximal parity, followed by the historical seed acquire:
    # three warm matrices + warm probes. Its learned auxiliary policy can make
    # one extra model call in each warm case, in addition to three model probes.
    common_physical = 5 * warm_cases + warm_probes
    common_models = SOURCES + warm_cases
    return {'per_search_limits': {'rollout': physical_ceiling, 'model_call': model_ceiling},
            'matched_schedule': {'proposal_calls': primary_calls, 'candidates': primary_candidates,
                'candidate_rollouts_max': per_candidate, 'candidate_model_probes_max': SOURCES,
                'rollouts_max': physical_ceiling, 'model_calls_max': model_ceiling},
            'budgeted_resampling': {'proposal_calls': resampling_calls,
                'candidates': resampling_calls * CANDIDATES_PER_CALL,
                'candidate_rollouts_max': resampling_per_candidate,
                'rollouts_max': resampling_calls * CANDIDATES_PER_CALL * resampling_per_candidate,
                'model_calls_max': resampling_calls},
            'shared_initialization_max': {'rollout': common_physical, 'model_call': common_models}}


def proposal_schedule(repetitions=3):
    donor_repetition(0, repetitions)  # Validate the supported three -> ten design.
    schedule = []
    # Complete all source packets of a round before beginning the next round.
    # Mismatched arms only read matched-random donors, never one another.
    for rnd in range(PROPOSAL_ROUNDS):
        for repetition in range(repetitions):
            # Rotate host execution order, without revealing arm labels in prompts.
            offset = (repetition + rnd) % len(FEEDBACK_ARMS)
            arms = FEEDBACK_ARMS[offset:] + FEEDBACK_ARMS[:offset]
            for arm in arms:
                donor = (None if rnd == 0 or arm in ('no_feedback', 'static_guidance') else
                         donor_repetition(repetition, repetitions) if arm == 'mismatched_random' else repetition)
                schedule.append({'repetition': repetition, 'arm': arm, 'round': rnd,
                    'proposal_candidates': CANDIDATES_PER_CALL,
                    'acquisition_mode': 'adaptive' if arm == 'matched_active' else 'random',
                    'feedback_round': rnd - 1 if arm not in ('no_feedback', 'static_guidance') else None,
                    'feedback_repetition': donor})
    for rnd in range(resource_bounds()['budgeted_resampling']['proposal_calls']):
        for repetition in range(repetitions):
            schedule.append({'repetition': repetition, 'arm': RESAMPLING_ARM, 'round': rnd,
                'proposal_candidates': CANDIDATES_PER_CALL, 'acquisition_mode': None,
                'feedback_round': None, 'feedback_repetition': None})
    return schedule


def discovery_design(repetitions=3):
    schedule = proposal_schedule(repetitions)
    resources = resource_bounds()
    # Each arm must receive a separate ledger with the same hard limits, so one
    # branch cannot silently spend another branch's unused slots.
    limits = resources['per_search_limits']
    shared = resources['shared_initialization_max']
    return {'status': 'design_only_not_admitted', 'repetitions': repetitions,
            'arms': list(MODES), 'schedule': schedule, 'resources': resources,
            'total_hard_ceiling': {k: shared[k] + repetitions * len(MODES) * limits[k] for k in limits},
            'planned_attempt_upper_bound': {
                'rollout': shared['rollout'] + repetitions * (
                    len(FEEDBACK_ARMS) * resources['matched_schedule']['rollouts_max'] +
                    resources['budgeted_resampling']['rollouts_max']),
                'model_call': shared['model_call'] + repetitions * (
                    len(FEEDBACK_ARMS) * resources['matched_schedule']['model_calls_max'] +
                    resources['budgeted_resampling']['model_calls_max'])},
            'confirmation_budget_included': False,
            'provider_sampling_seed_supported': False,
            'shared_seed_cost_charged_once': True,
            'mismatch_repetitions_independent': False}
