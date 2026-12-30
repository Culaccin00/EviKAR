# Recompute the ranking metrics

**English** · [简体中文](README.zh-CN.md) · [Project](../README.md)

From the repository root, run the following command with Python 3.10+.

```sh
python evaluation/verify_results.py
```

The [verifier](verify_results.py) reads the counts and checks the [split totals](../splits/README.md). It prints the five metrics for each system and dataset, then compares the dataset scores with [the reported values](overall_metrics.tsv) at three decimal places. It exits with a nonzero status on failure.

## Read the counts

Each row of [rank_counts.tsv](rank_counts.tsv) covers one system and dataset. `incidents` is the number of test incidents across all five folds. `rank_1` through `rank_12` count how often the labeled root cause occupied each position. The largest observed root rank was 12. This is not a limit on the number of candidates. All labeled roots in these results received scores and none tied.

For RE2-TT, 84 of 90 roots ranked first and another three ranked third. This gives AC@1 = 84/90 and AC@3 = 87/90. One root ranked seventh and one ranked twelfth. Both contribute to MRR even though they miss the top five.

## Compute the metrics

1. Within each system, divide the cumulative count through rank `k` by `incidents` to obtain AC@k.
2. Average AC@1 through AC@5 for Avg@5, including cutoffs 2 and 4.
3. Divide each count by its rank, sum the quotients and divide by `incidents` for MRR.
4. Give OB, SS and TT equal weight within each dataset. Round only the final displayed values.

The tables contain no incident identities, predictions by fold or individual service scores. The checks establish arithmetic consistency. They cannot verify the underlying predictions or reconstruct the experiment. Use [evaluate.py](../evaluate.py) for new service scores, including ties and unscored roots.
