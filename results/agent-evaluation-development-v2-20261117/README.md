# Development evidence package

See [findings](findings.md), [audit](audit.json), [protocol](protocol.json), and [archive metadata](archive.json).

`evidence.tar.gz` contains the complete run directory. Extract into a new directory and rerun:

```bash
python scripts/audit_agent_evaluation_development.py --protocol PATH/TO/protocol.json --run PATH/TO/EXTRACTED_RUN --out NEW_AUDIT.json
```

Source hashes are frozen in the protocol. Development evidence does not fill formal test-table cells.
