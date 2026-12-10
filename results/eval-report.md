# VeriClaim pipeline evaluation

Accuracy includes failures. Review and recorded citation-error rates use returned decisions. Clause recall uses all required clauses. Fraud positives are expected fraud-review routes, and failures on those cases count as false negatives. Direct evidence-ID validation and per-agent failure rates require telemetry beyond the returned Decision.

## Development

Returned decisions 20/20. Recorded failures 0.

| Run configuration | Value |
| --- | --- |
| seed | 1729 |
| llm model | disabled |
| python | 3.10.12 |
| system | Linux |
| architecture | x86_64 |
| processor | x86_64 |
| logical cpus | 8 |
| verified local only | True |

| Metric | Result |
| --- | --- |
| coverage accuracy | 85.0% (17/20) |
| route accuracy | 85.0% (17/20) |
| human review rate | 80.0% (16/20) |
| invalid citation rate | 10.0% (2/20) |
| required clause recall | 76.9% (20/26) |
| expected error state recall | 100.0% (6/6) |
| Fraud precision | 100.0% (5/5) |
| Fraud recall | 100.0% (5/5) |
| Fraud f1 | 100.0% (10/10) |
| Agent failure rate | Unmeasured |

### Coverage confusion

| Expected / predicted | failed | not_covered | undetermined |
| --- | --- | --- | --- |
| covered | 0 | 0 | 3 |
| not_covered | 0 | 4 | 0 |
| undetermined | 0 | 0 | 13 |

### Route confusion

| Expected / predicted | automatic | failed | fraud_review | human_review |
| --- | --- | --- | --- | --- |
| automatic | 4 | 0 | 0 | 3 |
| fraud_review | 0 | 0 | 5 | 0 |
| human_review | 0 | 0 | 0 | 8 |

### Latency and model usage

| Step | Mean (ms) | p95 (ms) | Samples |
| --- | ---: | ---: | ---: |
| runner_wall | 76.09 | 166.28 | 20 |
| load | 24.93 | 28.30 | 20 |
| validate | 19.32 | 46.00 | 20 |
| form | 1.09 | 1.40 | 20 |
| document:repair-estimate.txt | 3.85 | 6.40 | 14 |
| agents | 11.33 | 20.10 | 20 |
| store | 7.40 | 10.70 | 20 |
| clauses | 3.25 | 3.50 | 20 |
| decide | 2.25 | 1.00 | 20 |
| image:damage-left-side.svg | 6.21 | 19.90 | 14 |
| image:blank.png | 117.90 | 117.90 | 1 |
| document:repair-estimate.pdf | 19.90 | 19.90 | 1 |
| image:damage-front-bumper.svg | 4.90 | 4.90 | 1 |

| Provider metric | Mean per claim | Total | Samples |
| --- | ---: | ---: | ---: |
| calls | 0 | 0 | 20 |
| tokens | 0 | 0 | 20 |
| cost eur | 0.0 | 0.0 | 20 |

Mock explanation calls recorded separately (4).

API cost €0 for local execution. The pipeline uses local hardware.
