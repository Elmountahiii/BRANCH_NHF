# VeriClaim pipeline evaluation

Accuracy includes failures. Clause recall uses all required clauses. Fraud positives are expected fraud-review routes. Failures on those cases count as false negatives.

Draft citation rejection counts rejected explanations per draft checked, including mocked attempts. The invalid final citation rate counts decisions with invalid IDs per decision checked against its evidence store and policy. The check covers the structured citations, final explanation and letter.

## Development

Returned decisions 20/20. Recorded failures 0.

| Run configuration | Value |
| --- | --- |
| seed | 1729 |
| llm model | disabled |
| vlm model | disabled |
| python | 3.13.16 |
| system | Darwin |
| architecture | arm64 |
| processor | arm |
| logical cpus | 8 |
| verified local only | True |

| Metric | Result |
| --- | --- |
| coverage accuracy | 85.0% (17/20) |
| route accuracy | 85.0% (17/20) |
| human review rate | 80.0% (16/20) |
| rejected draft citation rate | 100.0% (4/4) |
| invalid final citation rate | 0.0% (0/20) |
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
| runner_wall | 69.38 | 42.49 | 20 |
| load | 0.36 | 0.60 | 20 |
| validate | 62.50 | 6.60 | 20 |
| form | 0.25 | 0.30 | 20 |
| document:repair-estimate.txt | 1.16 | 12.30 | 14 |
| agents | 3.17 | 14.30 | 20 |
| store | 2.48 | 2.70 | 20 |
| clauses | 0.10 | 0.20 | 20 |
| decide | 0.15 | 0.60 | 20 |
| image:damage-left-side.svg | 0.43 | 1.50 | 14 |
| image:blank.png | 38.30 | 38.30 | 1 |
| document:repair-estimate.pdf | 1.40 | 1.40 | 1 |
| image:damage-front-bumper.svg | 0.10 | 0.10 | 1 |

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
| vlm model | disabled |
| python | 3.13.16 |
| system | Darwin |
| architecture | arm64 |
| processor | arm |
| logical cpus | 8 |
| verified local only | True |

| Metric | Result |
| --- | --- |
| coverage accuracy | 90.0% (36/40) |
| route accuracy | 90.0% (36/40) |
| human review rate | 82.5% (33/40) |
| rejected draft citation rate | 100.0% (6/6) |
| invalid final citation rate | 0.0% (0/40) |
| required clause recall | 83.3% (40/48) |
| expected error state recall | 100.0% (15/15) |
| Fraud precision | 100.0% (10/10) |
| Fraud recall | 100.0% (10/10) |
| Fraud f1 | 100.0% (20/20) |
| Agent failure rate | Unmeasured |

### Coverage confusion

| Expected / predicted | failed | not_covered | undetermined |
| --- | --- | --- | --- |
| covered | 0 | 0 | 4 |
| not_covered | 0 | 7 | 0 |
| undetermined | 0 | 0 | 29 |

### Route confusion

| Expected / predicted | automatic | failed | fraud_review | human_review |
| --- | --- | --- | --- | --- |
| automatic | 7 | 0 | 0 | 4 |
| fraud_review | 0 | 0 | 10 | 0 |
| human_review | 0 | 0 | 0 | 19 |

### Latency and model usage

| Step | Mean (ms) | p95 (ms) | Samples |
| --- | ---: | ---: | ---: |
| runner_wall | 5.79 | 13.40 | 40 |
| load | 0.23 | 0.30 | 40 |
| validate | 1.55 | 1.30 | 40 |
| form | 0.14 | 0.10 | 40 |
| image:damage-left-side.svg | 0.37 | 1.40 | 26 |
| document:repair-estimate.txt | 0.62 | 0.30 | 27 |
| agents | 1.04 | 1.60 | 40 |
| store | 2.40 | 2.60 | 40 |
| clauses | 0.06 | 0.10 | 40 |
| decide | 0.10 | 0.20 | 40 |
| image:damage-front-bumper.svg | 0.10 | 0.10 | 1 |
| image:blank.png | 3.57 | 9.80 | 3 |
| document:repair-estimate.pdf | 1.33 | 1.40 | 3 |

| Provider metric | Mean per claim | Total | Samples |
| --- | ---: | ---: | ---: |
| calls | 0 | 0 | 40 |
| tokens | 0 | 0 | 40 |
| cost eur | 0.0 | 0.0 | 40 |

Mock explanation calls recorded separately (6).

API cost €0 for local execution. The pipeline uses local hardware.
