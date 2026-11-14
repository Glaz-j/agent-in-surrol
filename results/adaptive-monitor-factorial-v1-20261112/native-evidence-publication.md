# Restoring the complete native monitor evidence

The frozen native run contains 153,735 evidence files. Of these, 4,212 have
Windows-reserved path components such as `aux`. Those files are distributed
in [native-aux-final-001.tar.gz](native-aux-final-001.tar.gz), with a sealed
[member manifest](native-aux-final-001.tar.gz.json). Other study files are
published directly under `runs/adaptive-monitor-factorial-v1-20261112`.
The experiment's original names and file bytes are preserved.

From a checkout with the project's native Python environment, restore the
archive **inside Linux/WSL** before replaying the study audit:

```bash
python scripts/package_adaptive_monitor_factorial.py --restore \
  results/adaptive-monitor-factorial-v1-20261112/native-aux-final-001.tar.gz.json
```

The restorer verifies the archive and every member hash, rejects unexpected
paths and links, and refuses to overwrite differing files. Existing matching
files are only verified. An [actual restoration check](archive-restore-verification-001.json)
created all 4,212 files in an isolated native directory and then verified an
idempotent repeat with zero files rewritten. Four tests additionally cover
exact/idempotent restoration, differing existing evidence, foreign-study
paths, path traversal and symbolic links.

The [full publication coverage check](full-index-byte-coverage-001.json)
verifies 149,523 directly indexed files and 4,212 archive members against the immutable
[complete-audit input map](mirror-inputs-001.json), including every archive
member and every directly indexed study blob. The map was independently
audited on a native filesystem; its [verification record](mirror-verification-001.json)
binds a byte-identical copy of the [complete audit](final-audit.json). The
source and mirror were checked unchanged after that audit. The excluded
`.suite.lock` is an execution lock, not study evidence.

The mirror copied 154,430 files including dependencies, totaling 2,175,663,589
bytes. Recorded copy and audit times were 2,669.93 and 1,459.89 seconds;
discovery was not timed and other activity was concurrent. These numbers are
an operational record, not a controlled speedup measurement or an algorithmic
contribution. Neither packaging nor restoration makes model calls or executes
robot trajectories.
