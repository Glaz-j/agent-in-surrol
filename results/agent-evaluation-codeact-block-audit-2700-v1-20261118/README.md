# CodeAct response and execution audit

The [audit](audit.json) examines all 540 CodeAct attempts among the 2,700 formal attempts. It compares received text, parsed executable blocks and recorded cells in order. In 291 episodes at least one response included multiple blocks. In 112 episodes at least one response included byte-identical blocks. Of those 112, 66 completed and 46 did not.

The response-to-execution mapping was available for 539 episodes, with zero observed mismatches. One host startup failure had no mapping. Two episodes have incomplete response coverage, including the interrupted request. These coverage quantities overlap. The audit locates repetition at the received-payload boundary. Attribution to model generation or upstream conversion requires additional evidence.

The [outcome records](../agent-evaluation-outcomes-2700-v1-20261118/README.md) and the [paper](../../paper/evaluation/main.pdf) connect individual blocks to state-changing events. The [full analysis](../agent-evaluation-analysis-2700-v1-20261118/README.md) includes the reconstruction command.
