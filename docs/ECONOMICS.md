# DockSuno unit economics — measured units, estimated cost

**6 December 2026. No billed-cost or ROI claim is made.** The retained synthetic runs prove completed transactions and expose retry overhead. They do not measure warehouse labor savings, shrinkage reduction, Cloud hosting charges or Enterprise seat cost. The submitted ₹2.50 net value per receipt remains a hypothesis.

## Retained resource evidence

The predeclared nine-case post-fix cohort used actual **Gemini Developer API `gemini-4-live`**, quiet prerecorded PCM, the Firestore emulator and simulated separate API role actions. It completed and reversed **7/9** synthetic receipts: English regression **5/5**, selected-language cases **2/4**. Failed Kannada and Telugu cases remain in the denominator. Earlier cohorts and later recovery/retest runs are separate, not silently pooled into this result.

| Resource or outcome | Retained measurement / derivation |
|---|---|
| Connection-to-first-audio greeting latency | Median **1,509.2 ms**, range **1,262.8–2,013.4 ms**, nine sessions; not per-turn or end-of-speech latency |
| Harness elapsed duration | Median **88.177 s**, range **68.104–128.353 s**; includes artificial silence, provider waits and automated review/post/reversal, not human active handling time |
| Input recordings plus planned silence | **259.7478 s** across all nine cases, including repeated utterances; derived from recorded 16kHz mono PCM and 3s appended silence per input |
| Received native output | **548.3319 s** from 24kHz mono 16-bit PCM bytes; includes generated audio interrupted before playback |
| Retry and exception work | Six initial-count clarification/repeat attempts across Hindi/Kannada/Telugu; one readback-busy retry and one actual interruption in the English barge-in case; zero harness reconnects in this cohort |
| Actual browser role flow | Separate [browser evidence](evidence/browser-demo.json) verifies correction, native readback, explicit operator confirmation, supervisor approval, posting, identical retry and reversal; greeting **1,772.2 ms** |

Input recordings describe prepared/sent fixture payloads, not a provider receipt acknowledgement. Output PCM is a client-observed resource, not billable token usage. Provider usage metadata, input/output text and context tokens, billing tier and invoice totals were **not retained**. A successful request does not prove it was billed at paid-tier rates. The edited demonstration video's duration is not transaction handling time.

Reproduce the allowlisted resource summary without a provider call:

```sh
python3 scripts/summarize_economics.py .local/postfix-regression-20261206 --output docs/evidence/economics-resources.json
```

[Resource summary](evidence/economics-resources.json) includes source/protocol hashes, all nine cases, retry counts and arithmetic. It contains no raw transcript, key, account detail or private filesystem path.

## Current public list prices

USD prices checked on 6 December 2026; these are published rates, not an account quote or invoice. Do not assume free tiers, credits or promotions remain available at production scale.

| Component | Rate used or explicit gap |
|---|---|
| **Actual Developer model `gemini-4-live`** | Paid audio input **$0.005/min** or $3/million audio tokens; audio output **$0.018/min** or $12/million. Text input/output **$0.75/$4.50 per million tokens**. Exact model is explicitly listed. [Developer pricing](https://aistudio.google.com/docs/pricing#gemini-4-live) |
| **Target Cloud model `gemini-3.8-live`** | Non-global text input/output **$0.75/$4.50**, audio input/output **$3/$12 per million tokens**. This is a separate deployment target, not the provider used in these reports. [Cloud model pricing](https://cloud.google.com/gemini-enterprise-agent-platform/generative-ai/pricing) |
| **Target supervisor `gemini-3.8-flash`** | Non-global input/output **$0.825/$4.125 per million tokens** through 31 December 2026; page lists **$1.65/$8.25** from 1 January 2027. Promotional treatment and account eligibility need checking. [Cloud model pricing](https://cloud.google.com/gemini-enterprise-agent-platform/generative-ai/pricing) |
| Cloud Run, request billing, us-central1 | Active **$0.000024/vCPU-s**, **$0.0000025/GiB-s**, **$0.40/million requests**, before free allowances. Open WebSockets consume active service resources; do not charge only tool execution milliseconds. [Cloud Run pricing](https://cloud.google.com/run/pricing) |
| Agent Runtime | **$0.085/vCPU-hour**, **$0.009/GiB-hour**; storage, session operations and applicable Gateway/model charges are additional. Resource configuration and actual billing duration are unmeasured. [Agent pricing](https://cloud.google.com/products/gemini-enterprise-agent-platform/pricing) |
| Firestore Standard, us-central1 | **$0.03/100k reads**, **$0.09/100k writes**, **$0.01/100k deletes**, plus storage/index/network charges. Emulator tests are not metered cloud operation counts. [Firestore pricing](https://cloud.google.com/firestore/pricing) |
| Cloud Logging | **$0.50/GiB** log storage ingestion beyond the published free allotment; retention/other observability charges can apply. [Observability pricing](https://cloud.google.com/products/observability/pricing) |
| Enterprise license allocation | Current Standard/Plus contracted seat price was **not verified**; use actual quoted monthly license amount `L`, number of allocated seats `S` and DockSuno allocation share `a`. Public FAQ directs Standard/Plus purchase enquiries to sales. [Enterprise FAQ](https://cloud.google.com/gemini-enterprise/faq) |
| Enterprise Pay-as-you-go alternative | Official docs list no subscription/license fee, **$5/GiB-month** foundational storage/indexing and usage-based model costs. This is an alternative plan, not an active DockSuno entitlement; account eligibility and applicable usage/support charges remain gates. Do not count both seat and PAYG license allocation. [Enterprise PAYG pricing](https://docs.cloud.google.com/gemini/enterprise/docs/quotas-and-pay-as-you-go-usage) |
| Optional real WMS | The verified [Odoo Community integration](WMS_INTEGRATION.md) adds a privately hosted Odoo server and PostgreSQL database. No paid service/license was purchased; production compute, database storage, backups and WMS administration remain unmeasured. Allocate existing customer WMS incremental costs or a new self-hosting budget explicitly; local Docker execution is not zero operating cost. |

## Transparent cost calculation

For the **actual model's audio-duration list-price estimate only**:

`C_audio = input_minutes × $0.005 + output_minutes × $0.018`

The nine-case cohort gives **$0.186145 total**, or **$0.026592 per completed synthetic flow** after allocating **all nine attempts**, including the two failures, over seven completions. This is not a full per-receipt price or a billed charge. It excludes all text/context tokens and every hosting, Enterprise, network, storage and operational cost. Silence accounting and token metering may differ from PCM duration. Duplicate API posting is idempotent, but retries still consume requests/reads; voice restarts and clarifications can consume model usage.

For a production month:

`C_per_completion = (sum(model usage for every attempt, retry and failed flow) + Cloud Run + Runtime + Firestore + logs/network/build/artifact/secrets + Enterprise usage + S×L×a + support/operations) / completed_receipts`

Use **actual billed modality tokens** for model usage: `Σ(tokens_by_modality × modality_rate / 1,000,000)`. Do not convert output text characters into input tokens or omit tool/context history. Use actual allocated instance seconds and request/Firestore counters. Count failed work even when it safely leaves stock unchanged. For planning only, equal-cost independent attempts with success probability `p` imply `cost_per_attempt / p`; our nine heterogeneous cases do not estimate production `p`.

## Sensitivity illustration, not forecast

One deliberately explicit example starts with the cohort's **$0.026592 audio estimate/completion**, then **assumes** 10k/1k Live input/output text tokens ($0.012), 90 allocated Cloud Run seconds at 1vCPU/1GiB ($0.002385), 20 Runtime seconds at 1vCPU/2GiB ($0.000572), 2k/500 supervisor tokens at December non-global rates ($0.003713), 50 reads/30 writes ($0.000042) and a **$0.005 assumed** allowance for requests/logs/network/build/storage/secrets/operations. That yields approximately **$0.050304 before Enterprise licensing**. Every added quantity is hypothetical, is not fitted to billing data, and must include retries when measured. The small miscellaneous allowance is not a vendor quote or completeness guarantee; real staffing/support costs can dominate.

| Completed receipts/month | Allocated license budget $30/month | $60/month | $120/month |
|---|---:|---:|---:|
| 1,000 | $0.0803/receipt | $0.1103 | $0.1703 |
| 5,000 | $0.0563/receipt | $0.0623 | $0.0743 |
| 10,000 | $0.0533/receipt | $0.0563 | $0.0623 |

These license budgets are sensitivity inputs, **not Google Standard/Plus prices**. They illustrate allocation dilution with volume; they do not show capacity or demand. The table excludes the newly demonstrated WMS deployment: add `monthly_WMS_hosting_and_operations / completed_receipts` (or actual incremental customer-WMS cost). A 50% increase in measured variable resource cost must be applied before adding license allocation. Refresh supervisor pricing after December. Use the account's INR SKU prices, tax treatment and actual exchange rate rather than assuming a current USD/INR conversion.

## Value claim and next evidence

`Net value = labor minutes saved × loaded labor rate/60 + separately evidenced avoided loss − all-in cost`

No timed human baseline, paid customer, production throughput or shrinkage experiment exists yet. Set avoided-loss benefit to **zero** until independently supported. The original illustration of **1.5 minutes at ₹180/hour = ₹4.50 gross value** is arithmetic, not measured savings; ₹2.50 net requires proving both the saved time and ≤₹2 all-in cost. In INR, break-even saved minutes are `60 × cost_INR / loaded_hourly_wage`. Compare randomized paired manual/voice tasks on the same POs, include corrections and supervisor time, retain failed attempts, measure dock noise and report median/p95 plus uncertainty before making a 50% time-saving or ROI claim.
