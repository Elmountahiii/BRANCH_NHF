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
| coverage accuracy | 100.0% (20/20) |
| route accuracy | 100.0% (20/20) |
| human review rate | 65.0% (13/20) |
| invalid citation rate | 10.0% (2/20) |
| required clause recall | 100.0% (26/26) |
| expected error state recall | 100.0% (6/6) |
| Fraud precision | 100.0% (5/5) |
| Fraud recall | 100.0% (5/5) |
| Fraud f1 | 100.0% (10/10) |
| Agent failure rate | Unmeasured |

### Coverage confusion

| Expected / predicted | covered | failed | not_covered | undetermined |
| --- | --- | --- | --- | --- |
| covered | 3 | 0 | 0 | 0 |
| not_covered | 0 | 0 | 4 | 0 |
| undetermined | 0 | 0 | 0 | 13 |

### Route confusion

| Expected / predicted | automatic | failed | fraud_review | human_review |
| --- | --- | --- | --- | --- |
| automatic | 7 | 0 | 0 | 0 |
| fraud_review | 0 | 0 | 5 | 0 |
| human_review | 0 | 0 | 0 | 8 |

### Latency and model usage

| Step | Mean (ms) | p95 (ms) | Samples |
| --- | ---: | ---: | ---: |
| runner_wall | 202.56 | 488.00 | 20 |
| load | 68.02 | 108.30 | 20 |
| validate | 66.27 | 251.40 | 20 |
| form | 1.53 | 2.50 | 20 |
| document:repair-estimate.txt | 7.46 | 12.20 | 14 |
| agents | 25.69 | 55.60 | 20 |
| store | 13.15 | 29.60 | 20 |
| clauses | 7.37 | 10.70 | 20 |
| decide | 4.23 | 0.90 | 20 |
| image:damage-left-side.svg | 12.49 | 55.10 | 14 |
| image:blank.png | 296.10 | 296.10 | 1 |
| document:repair-estimate.pdf | 55.00 | 55.00 | 1 |
| image:damage-front-bumper.svg | 12.00 | 12.00 | 1 |

| Provider metric | Mean per claim | Total | Samples |
| --- | ---: | ---: | ---: |
| calls | 0 | 0 | 20 |
| tokens | 0 | 0 | 20 |
| cost eur | 0.0 | 0.0 | 20 |

Mock explanation calls recorded separately (4).

API cost €0 for local execution. The pipeline uses local hardware.

## Frozen test

Returned decisions 40/40. Recorded failures 0.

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
| coverage accuracy | 100.0% (40/40) |
| route accuracy | 100.0% (40/40) |
| human review rate | 72.5% (29/40) |
| invalid citation rate | 7.5% (3/40) |
| required clause recall | 100.0% (48/48) |
| expected error state recall | 100.0% (15/15) |
| Fraud precision | 100.0% (10/10) |
| Fraud recall | 100.0% (10/10) |
| Fraud f1 | 100.0% (20/20) |
| Agent failure rate | Unmeasured |

### Coverage confusion

| Expected / predicted | covered | failed | not_covered | undetermined |
| --- | --- | --- | --- | --- |
| covered | 4 | 0 | 0 | 0 |
| not_covered | 0 | 0 | 7 | 0 |
| undetermined | 0 | 0 | 0 | 29 |

### Route confusion

| Expected / predicted | automatic | failed | fraud_review | human_review |
| --- | --- | --- | --- | --- |
| automatic | 11 | 0 | 0 | 0 |
| fraud_review | 0 | 0 | 10 | 0 |
| human_review | 0 | 0 | 0 | 19 |

### Latency and model usage

| Step | Mean (ms) | p95 (ms) | Samples |
| --- | ---: | ---: | ---: |
| runner_wall | 158.57 | 349.00 | 40 |
| load | 67.20 | 107.60 | 40 |
| validate | 33.02 | 93.30 | 40 |
| form | 1.40 | 2.90 | 40 |
| document:repair-estimate.txt | 7.90 | 12.90 | 27 |
| image:damage-left-side.svg | 14.71 | 58.10 | 26 |
| agents | 16.72 | 58.30 | 40 |
| store | 13.54 | 28.80 | 40 |
| clauses | 6.86 | 10.60 | 40 |
| decide | 2.28 | 1.20 | 40 |
| image:damage-front-bumper.svg | 11.10 | 11.10 | 1 |
| image:blank.png | 67.70 | 186.40 | 3 |
| document:repair-estimate.pdf | 53.23 | 62.90 | 3 |

| Provider metric | Mean per claim | Total | Samples |
| --- | ---: | ---: | ---: |
| calls | 0 | 0 | 40 |
| tokens | 0 | 0 | 40 |
| cost eur | 0.0 | 0.0 | 40 |

Mock explanation calls recorded separately (6).

API cost €0 for local execution. The pipeline uses local hardware.
