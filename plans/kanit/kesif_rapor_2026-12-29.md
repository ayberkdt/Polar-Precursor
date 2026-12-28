# EXPLORATORY: the pilot's clusters under the current rules, CHAMP only

Configuration `main` (digest `7c93a9330f8b`), 24 storm clusters, 17081 samples, separate model per satellite.

## Decision (pre-registration, section C)

H1 supported, H1b not: polar passes improve the linear model, as they can without any information from the polar cap (more density measurements, a repaired baseline); the part specific to the polar cap is smaller than 3% or uncertain.

| hypothesis | comparison | n_storms | relative_rmse_reduction | ci_low | ci_high | p_permutation | failed | outcome |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| H1 | M vs B3 | 24 | 0.0932 | 0.0702 | 0.1163 | 0.0010 | none | supported |
| H1b | Mc vs B3c | 24 | 0.0286 | 0.0123 | 0.0438 | 0.0010 | point estimate | inconclusive |

M vs B3: relative RMSE reduction +9.32% [+7.02%, +11.63%] (95% cluster bootstrap, 10000 resamples, seed 20270207, G = 24); storms improved 92%, bootstrap p 0.0001; permutation (one-sided, 1000 resamples, seed 20270207, whole storms exchanged): observed +9.32%, null mean -0.19% (SD 0.28%), p = 0.0010

Mc vs B3c: permutation (one-sided, 1000 resamples, seed 20270207, whole storms exchanged): observed +2.86%, null mean -0.52% (SD 0.19%), p = 0.0010

## Pool, rule by rule

| rule | clusters | two_satellites | rows | weak | moderate | strong | severe | extreme |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| all clusters with samples | 24 | 0 | 18218 | 0 | 10 | 8 | 4 | 2 |
| cluster class at least moderate | 24 | 0 | 18218 | 0 | 10 | 8 | 4 | 2 |
| from 2001-05-01 to 2005-12-31 | 24 | 0 | 18218 | 0 | 10 | 8 | 4 | 2 |
| without GRACE-A 2007-2009 | 24 | 0 | 18218 | 0 | 10 | 8 | 4 | 2 |
| days found at least 70% | 24 | 0 | 18218 | 0 | 10 | 8 | 4 | 2 |
| L1 drivers in 50% of the last 6 h | 24 | 0 | 17081 | 0 | 10 | 8 | 4 | 2 |
| at least 100 rows per satellite | 24 | 0 | 17081 | 0 | 10 | 8 | 4 | 2 |

Rows and clusters at other driver-coverage thresholds:

| min_driver_fraction | rows | share_of_rows | clusters | pairs_below_100_rows |
| --- | --- | --- | --- | --- |
| 0.25 | 17479 | 0.96 | 24 | 0 |
| 0.50 | 17081 | 0.94 | 24 | 0 |
| 0.75 | 15825 | 0.87 | 24 | 0 |
| 0.90 | 10372 | 0.57 | 24 | 0 |

## Same comparison on other sets of storms (secondary)

| subset | comparison | n_storms | relative_rmse_reduction | ci_low | ci_high |
| --- | --- | --- | --- | --- | --- |
| primary pool | M vs B3 | 24 | 0.0932 | 0.0702 | 0.1163 |
| primary pool | Mc vs B3c | 24 | 0.0286 | 0.0123 | 0.0438 |
| samples without L1 drivers only | M vs B3 | 9 | 0.1518 | 0.0778 | 0.2596 |
| samples without L1 drivers only | Mc vs B3c | 9 | 0.1199 | 0.0355 | 0.2140 |

## Each satellite alone (secondary)

| reference | candidate | satellite | n_storms | relative_rmse_reduction | ci_low | ci_high | mean_loss_difference | fraction_storms_improved | p_one_sided |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B3 | M | CHAMP | 24 | 0.0932 | 0.0702 | 0.1163 | 0.0016 | 0.9167 | 0.0001 |

## Lead time (secondary, Holm)

| reference | candidate | lead_bin | n_storms | relative_rmse_reduction | ci_low | ci_high | mean_loss_difference | fraction_storms_improved | p_raw | p_holm | significant_holm |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B3 | M | 60-105 | 24 | 0.0472 | 0.0017 | 0.0934 | 0.0005 | 0.7083 | 0.0199 | 0.0199 | True |
| B3 | M | 105-150 | 24 | 0.1166 | 0.0922 | 0.1388 | 0.0018 | 0.9583 | 0.0001 | 0.0005 | True |
| B3 | M | 150-195 | 24 | 0.1218 | 0.0954 | 0.1462 | 0.0018 | 0.9583 | 0.0001 | 0.0005 | True |
| B3 | M | 195-240 | 24 | 0.1065 | 0.0843 | 0.1273 | 0.0021 | 0.9167 | 0.0001 | 0.0005 | True |
| B3 | M | 240-270 | 24 | 0.0708 | 0.0472 | 0.0944 | 0.0017 | 0.9167 | 0.0001 | 0.0005 | True |

H2 (gain highest in the 105-195 min bins): yes (descriptive).

The same over the control of H1b:

| reference | candidate | lead_bin | n_storms | relative_rmse_reduction | ci_low | ci_high | mean_loss_difference | fraction_storms_improved | p_raw | p_holm | significant_holm |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B3c | Mc | 60-105 | 24 | -0.0231 | -0.0516 | 0.0041 | -0.0002 | 0.3333 | 0.9511 | 0.9511 | False |
| B3c | Mc | 105-150 | 24 | 0.0303 | 0.0097 | 0.0492 | 0.0003 | 0.7500 | 0.0023 | 0.0046 | True |
| B3c | Mc | 150-195 | 24 | 0.0461 | 0.0263 | 0.0650 | 0.0005 | 0.7500 | 0.0001 | 0.0005 | True |
| B3c | Mc | 195-240 | 24 | 0.0409 | 0.0242 | 0.0573 | 0.0007 | 0.8750 | 0.0001 | 0.0005 | True |
| B3c | Mc | 240-270 | 24 | 0.0301 | 0.0157 | 0.0454 | 0.0006 | 0.8333 | 0.0001 | 0.0005 | True |

## Ladder and controls (secondary)

| reference | candidate | label | subset | n_storms | relative_rmse_reduction | ci_low | ci_high | mean_loss_difference | fraction_storms_improved | p_one_sided |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B3 | M | H1 primary: polar passes added | all | 24 | 0.0932 | 0.0702 | 0.1163 | 0.0016 | 0.9167 | 0.0001 |
| D | B3 | H4: own history added to drivers | all | 24 | 0.4902 | 0.4112 | 0.5541 | 0.0255 | 1.0000 | 0.0001 |
| B3t | M | control: polar vs mid-latitude freshness (before the pass) | all | 24 | 0.0455 | 0.0279 | 0.0624 | 0.0007 | 0.8333 | 0.0001 |
| B3t2 | M | control: polar vs mid-latitude freshness (after the pass) | all | 24 | 0.0680 | 0.0459 | 0.0853 | 0.0011 | 0.8750 | 0.0001 |
| B3k | M | control: polar vs oracle drivers | all | 24 | 0.0348 | -0.0030 | 0.0693 | 0.0005 | 0.6250 | 0.0358 |
| B3m | M | control: polar block vs as many mid-latitude values | all | 24 | 0.0170 | -0.0021 | 0.0351 | 0.0003 | 0.7083 | 0.0422 |
| B3m | Mm | control: polar block on top of the mid-latitude values | all | 24 | 0.0340 | 0.0198 | 0.0463 | 0.0005 | 0.7917 | 0.0001 |
| B3c | Mc | control: polar block on top of mid-latitude values and nonlinear drivers (H1b) | all | 24 | 0.0286 | 0.0123 | 0.0438 | 0.0004 | 0.7500 | 0.0004 |
| Db | B3 | H4 with a fair opponent: drivers that know the pre-storm level | all | 24 | 0.5014 | 0.4237 | 0.5599 | 0.0271 | 1.0000 | 0.0001 |
| B1 | B2 | ladder: autoregression over persistence | all | 24 | 0.0504 | 0.0313 | 0.0642 | 0.0015 | 0.8333 | 0.0001 |
| B2 | B3 | ladder: drivers over own history | all | 24 | 0.1953 | 0.1401 | 0.2388 | 0.0049 | 0.9583 | 0.0001 |

| model | n | mean_residual | sd_residual | rmse | correlation | skill_vs_persistence | skill_vs_reference |
| --- | --- | --- | --- | --- | --- | --- | --- |
| B0 | 17081 | 0.0938 | 0.2788 | 0.2941 |  | -4.7519 | -8.3502 |
| B1 | 17081 | 0.0042 | 0.1226 | 0.1226 | 0.9026 | 0.0000 | -0.6256 |
| B2 | 17081 | -0.0015 | 0.1174 | 0.1174 | 0.9071 | 0.0836 | -0.4896 |
| D | 17081 | -0.0090 | 0.2003 | 0.2005 | 0.7072 | -1.6740 | -3.3468 |
| Db | 17081 | -0.0068 | 0.2052 | 0.2053 | 0.6924 | -1.8031 | -3.5567 |
| B3 | 17081 | -0.0009 | 0.0962 | 0.0962 | 0.9386 | 0.3848 | 0.0000 |
| B3k | 17081 | 0.0002 | 0.0902 | 0.0902 | 0.9462 | 0.4589 | 0.1203 |
| B3t | 17081 | -0.0012 | 0.0908 | 0.0908 | 0.9455 | 0.4520 | 0.1091 |
| B3t2 | 17081 | -0.0002 | 0.0933 | 0.0933 | 0.9424 | 0.4215 | 0.0596 |
| B3m | 17081 | -0.0019 | 0.0878 | 0.0878 | 0.9491 | 0.4869 | 0.1659 |
| B3c | 17081 | -0.0021 | 0.0847 | 0.0847 | 0.9527 | 0.5229 | 0.2245 |
| M | 17081 | -0.0003 | 0.0871 | 0.0871 | 0.9499 | 0.4951 | 0.1793 |
| Mm | 17081 | -0.0008 | 0.0851 | 0.0851 | 0.9522 | 0.5179 | 0.2163 |
| Mc | 17081 | -0.0016 | 0.0827 | 0.0827 | 0.9550 | 0.5452 | 0.2607 |

## Gain against storm strength (H3, two-sided, secondary)

| quantity | n_storms | spearman_with_strength | p_two_sided |
| --- | --- | --- | --- |
| relative gain of the storm | 24 | 0.0544 | 0.7930 |
| difference of squared errors | 24 | 0.4123 | 0.0470 |

B3 and M were fitted twice, by two separate implementations: same penalties, forecasts equal to 1e-12.
Leaving out any one storm moves the gain between +8.32% (without cluster 45, extreme) and +9.71% (without cluster 17, extreme).
