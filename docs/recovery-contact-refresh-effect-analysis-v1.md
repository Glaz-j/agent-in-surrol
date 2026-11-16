# Observed contact-target effects

`scripts/analyze_contact_refresh_effects.py` describes the actual targets used
by the complete, audited 24-attempt screen. This analysis does not change its
frozen proposals, allocation, execution, success definition or expansion gate.
It is added while the complete experiment is running, not as a preregistered
efficacy endpoint. It incurs no extra model or robot calls.

For every positive-step repair, exclude all other recorded recovery calls and
locate the preceding source move. Require its end clock and the repair's start
clock to match the recorded monitor event. Separate the missing-grasp body from
endpoint continuation using the fixed body's initial public-state condition.
An endpoint must contain one same-arm move with unchanged jaw, orientation,
tolerance and speed arguments. Its target must equal either the source target
or the current public grasp point; untracked controls must retain the former.
Keep zero-step repairs explicit rather than inventing a target transition.

Report actual target changes, distances to the current grasp point, positional
arrival, holding and remaining steps, together with final task completion for
all 24 cases. Arrival does not certify grasp attachment or downstream success.
Whole-controller trajectories may differ before these boundaries; these records
are not matched local treatment effects or learned applicability labels.

Two focused tests separate arrival from holding and reject clock, target and
action-parameter mismatches. The real analysis requires the complete primary
audit and verifies every bound native evidence file before producing results.
