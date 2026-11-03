The episode is complete. ActiveTrack ran the full 500-step budget with the target never leaving the frame:

- **lost=False** (the pass criterion for ActiveTrack)
- Start error: 101.1 px → final error: 1.51 px
- Mean tracking error: 6.05 px (official oracle averages ~5.6 px; expert ~2 px)
- Episode ended by truncation at the step budget, as expected for this task