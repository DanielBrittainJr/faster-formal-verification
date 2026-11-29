# Faster Formal Verification

Trying to make formal verification faster to improve iteration speed in CreateOS.

## Research approach

Started looking into precomputation and memory retrieval to reduce computational work in CreateOS. Applied the same idea to formal verification and found several research papers addressing different parts of the problem.

Experimented with combining their approaches to see how much work we could eliminate and what speedups we could achieve.

## Combining approaches

Caching avoids repeating verification. Structural matching increases the number of queries that can reuse cached results. Indexing reduces the cost of finding those results.

When a result cannot be reused, proof localization can reduce the remaining solver workload. Trace analysis can help identify intermediate lemmas worth retaining for future queries.

```mermaid
flowchart TD
    Q[Verification query] --> C[Reuse cached results]
    C -->|Miss| M[Match stored UNSAT cores]
    M -->|Miss| L[Localize remaining query]
    L --> Z[Z3]
    Z --> T[Analyze traces for reusable lemmas]
    T -.-> C
    C -->|Hit| R[Result]
    M -->|Hit| R
    Z --> R
```

Proposed integration, not a completed implementation. Set trie indexing was tested for exact subset retrieval, not general structural matching.

## Results

| Workload | Experimental Z3 baseline | Combined approach | Speedup |
|---|---:|---:|---:|
| Integer inequalities | 658.01 ms | 30.01 ms | **21.93×** |
| Quantified formulas | 47.28 ms | 21.12 ms | **2.24×** |

Synthetic workloads, not optimized warm incremental baselines.

### Verus workloads

- 90.3% reduction in assertions and 77.7% reduction in declarations across 19 UNSAT queries.
- 310 recurring intermediate expression signatures identified using restricted syntactic matching.
- 284 intermediate lemma instances reused and independently audited.
- Reproduced a lurking-axiom example from SMTScope.

A net verification speedup on real Verus workloads has not yet been established.

## Research

- [Fine-grained Caching (2015)](https://pm.inf.ethz.ch/publications/LeinoWuestholz2015.pdf)
- [Cache-a-lot (2025)](https://arxiv.org/abs/2504.07642)
- [Axolocl (2025)](https://ilyasergey.net/assets/pdf/papers/axolocl-cav25.pdf)
- [SMTScope (2026)](https://pm.inf.ethz.ch/publications/FialaMueller26.pdf)

## Current status

17 exploratory experiments using Python, Z3 and Verus-generated verification conditions. These are experimental adaptations, not complete reproductions or formally verified implementations. The next step is to develop and evaluate a combined Rust implementation.

## Explore

- [Experiments](experiments/) — original Python implementations.
- [Results](results/) — recorded measurements and reproduction results.
- [Documentation](docs/experiments.md) — methods and limitations.
- [Agent handoff](AGENTS.md) — continuing the work in Rust.

## License

[MIT](LICENSE) for original work. See [third-party attribution](THIRD_PARTY.md) and [references](REFERENCES.md).
