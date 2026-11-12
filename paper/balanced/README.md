# Balanced normal benchmark

Every source and offline arm covers ten tasks × ten scenes. The audited union contains 1,500 offline episodes and one shared 100-episode native online reference; 700 offline attempts were added after the original analysis. These already exposed scenes extend coverage and do not constitute a new blind test. Original algorithms and disturbance results remain unchanged.

Reconstruct tables and their SHA-256 evidence without simulator or model calls:

```bash
python paper/prepare_balanced.py results/normal-extension-v1-20261112/balanced-normal-final.json
python paper/build.py
python paper/prepare_release.py
```

[Protocol](../../docs/normal-extension-protocol-v1.md) · [Final report](../../results/normal-extension-v1-20261112/report.md) · [Progress and accounting](../../docs/normal-extension-progress-v1.md)

The original confirmation and extension audits retain exclusive output paths. Repeated audits must use fresh paths. The shared native reference is counted once, and normal and disturbed results are reported separately.
