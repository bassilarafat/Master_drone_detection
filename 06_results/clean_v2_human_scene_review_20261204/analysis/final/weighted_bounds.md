# Boundary-wide same-scene rate with upper bounds

Upper confidence bounds for the boundary-wide same-scene rate of the blinded human audit.

The audit's point estimate weights each boundary stratum by its population units (B1 census, B3-B6
sampled; B2 has no separate units and is not weighted), exactly as final_analysis.py does. This adds
a conservative simultaneous one-sided 95% upper bound: each sampled stratum gets an exact
Clopper-Pearson one-sided bound at level 0.05 / k (Bonferroni over the k sampled strata), the census
stratum uses its observed rate, and the bounds are combined with the same unit weights. If every
stratum bound holds (probability >= 95%), the weighted rate is below the combined bound.
Writes analysis/final/weighted_bounds.{json,md} in the audit folder.

| Definition | Point estimate | Simultaneous 95% upper bound | Sum of unadjusted 95% bounds |
| --- | --- | --- | --- |
| primary | 0.018% | 11.3% | 7.9% |
| conservative | 5.595% | 20.2% | 16.1% |

| Stratum | Units | Weight | n | Primary k | Conservative k |
| --- | --- | --- | --- | --- | --- |
| CENSUS_B1 | 13 | 0.0% | 21 | 1 | 5 |
| B3_low_texture | 16,904 | 27.0% | 59 | 0 | 5 |
| B4_cos_ge_0.80 | 312 | 0.5% | 59 | 2 | 13 |
| B5_cos_0.70_0.80 | 5,711 | 9.1% | 59 | 0 | 7 |
| B6_cos_lt_0.70 | 39,715 | 63.4% | 30 | 0 | 1 |
