# Two Astra responses retained with their original interface rejections

Both frozen requests completed with HTTP 200. Both were rejected by the v1
policy validator for input-field iteration through `binding.get(field, [])`.
The original validator permits subscript field iteration but does not recognize
this bounded form. No output was rewritten and no request was retried.

| Condition | Input tokens | Output tokens | Total tokens | Original disposition |
|---|---:|---:|---:|---|
| Paired execution feedback | 8,042 | 1,496 | 9,538 | Invalid proposal |
| No outcome feedback | 6,821 | 2,475 | 9,296 | Invalid proposal |

New cost is **two model calls, 18,834 provider-reported tokens, zero native
executions**. Provider routing metadata reports `gpt-6-astra`; it is not engine
attestation. Both requests have the same model/output ceilings but different
actual input and output costs. Reused development and interface costs remain
additional.

The complete original audit passes accounting, with **zero accepted requests**.
All raw responses and rejection dispositions remain immutable. A separately
versioned compatibility revision applies the same bounded-field recognition to
both unchanged responses. Its result must not be reported as a v1 pass.

[Original audit](final-audit.json) ·
[Raw calls](../../runs/recovery-binding-policy-generation-v1-20261116) ·
[Revision protocol](../../docs/recovery-binding-validation-v2.md)
