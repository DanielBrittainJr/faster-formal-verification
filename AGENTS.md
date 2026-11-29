# Implementation handoff

Read README.md and docs/experiments.md first. The Python experiments and recorded JSON are reference evidence, not production code. Preserve them when developing Rust alongside them.

- Establish warm incremental Z3 and uncached baselines; include indexing, trace acquisition and validation costs.
- Use typed, scope-aware SMT representations and exact declaration/environment matching. Do not bypass the solver on permissive syntactic matches.
- Prove subset reuse and admissible substitution conditions; independently check results and fail closed on UNKNOWN or unsupported inputs.
- Study published research and Verus AIR. Implement Cache-a-lot independently unless source reuse permission is obtained. Preserve MIT and Apache-2.0 notices for adapted code.
- Separate logical dependencies from computational dependencies. Do not treat trace ancestry as a proof of lemma portability.
- Evaluate chronological and held-out real Verus revision pairs; experiment 015 used an offline inventory with selection bias.
- Preserve negative results. No real-workload net speedup or machine-checked implementation proof has been established.

Benchmark inputs: https://zenodo.org/records/16740866 (Amar Shah, CC BY 4.0 in inspected files). Obtain inputs upstream. See THIRD_PARTY.md.
