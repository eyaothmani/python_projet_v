# Retrieval benchmark (56 answerable questions)

Intent accuracy of the keyword rules (fallback router): 0.857

## vector

| type | n | recall@1 | recall@3 | recall@5 | mrr | wrong_version_chunks |
|---|---|---|---|---|---|---|
| lookup | 22 | 0.682 | 0.864 | 0.955 | 0.799 | 0 |
| version_specific | 14 | 0.786 | 1.0 | 1.0 | 0.881 | 0 |
| comparison | 10 | 0.7 | 0.8 | 0.8 | 0.759 | 0 |
| troubleshooting | 10 | 0.4 | 0.8 | 0.8 | 0.583 | 0 |
| ALL | 56 | 0.661 | 0.875 | 0.911 | 0.774 | 0 |

## hybrid

| type | n | recall@1 | recall@3 | recall@5 | mrr | wrong_version_chunks |
|---|---|---|---|---|---|---|
| lookup | 22 | 0.636 | 0.909 | 1.0 | 0.791 | 0 |
| version_specific | 14 | 0.643 | 0.929 | 1.0 | 0.8 | 0 |
| comparison | 10 | 0.6 | 0.8 | 1.0 | 0.745 | 0 |
| troubleshooting | 10 | 0.4 | 0.9 | 0.9 | 0.6 | 0 |
| ALL | 56 | 0.589 | 0.893 | 0.982 | 0.751 | 0 |
