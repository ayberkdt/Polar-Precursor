# EXPLORATORY: the pilot's clusters under the current rules, CHAMP only

Configuration `main` (digest `7c93a9330f8b`), 24 storm clusters, 17081 samples, separate model per satellite.

## Decision (pre-registration, section C)

H1 supported, H1b not: polar passes improve the linear model, as they can without any information from the polar cap (more density measurements, a repaired baseline); the part specific to the polar cap is smaller than 3%.

| hypothesis | comparison | n_storms | relative_rmse_reduction | ci_low | ci_high | p_permutation | failed | outcome |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| H1 | M vs B3 | 24 | 0.1066 | 0.0748 | 0.1439 | 0.0010 | none | supported |
| H1b | Mc vs B3c | 24 | 0.0191 | 0.0084 | 0.0281 | 0.0010 | point estimate | no effect of that size |

M vs B3: relative RMSE reduction +10.66% [+7.48%, +14.39%] (95% cluster bootstrap, 10000 resamples, seed 20270207, G = 24); storms improved 92%, bootstrap p 0.0001; permutation (one-sided, 1000 resamples, seed 20270207, whole storms exchanged): observed +10.66%, null mean -0.20% (SD 0.30%), p = 0.0010

Mc vs B3c: permutation (one-sided, 1000 resamples, seed 20270207, whole storms exchanged): observed +1.91%, null mean -0.29% (SD 0.18%), p = 0.0010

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
| primary pool | M vs B3 | 24 | 0.1066 | 0.0748 | 0.1439 |
| primary pool | Mc vs B3c | 24 | 0.0191 | 0.0084 | 0.0281 |
| samples without L1 drivers only | M vs B3 | 9 | -0.0168 | -0.0870 | 0.2852 |
| samples without L1 drivers only | Mc vs B3c | 9 | -0.0829 | -0.1214 | 0.1112 |

## Each satellite alone (secondary)

| reference | candidate | satellite | n_storms | relative_rmse_reduction | ci_low | ci_high | mean_loss_difference | fraction_storms_improved | p_one_sided |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B3 | M | CHAMP | 24 | 0.1066 | 0.0748 | 0.1439 | 0.0018 | 0.9167 | 0.0001 |

## Lead time (secondary, Holm)

| reference | candidate | lead_bin | n_storms | relative_rmse_reduction | ci_low | ci_high | mean_loss_difference | fraction_storms_improved | p_raw | p_holm | significant_holm |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B3 | M | 60-105 | 24 | 0.0710 | 0.0157 | 0.1313 | 0.0008 | 0.6667 | 0.0028 | 0.0028 | True |
| B3 | M | 105-150 | 24 | 0.1308 | 0.0971 | 0.1661 | 0.0020 | 1.0000 | 0.0001 | 0.0005 | True |
| B3 | M | 150-195 | 24 | 0.1369 | 0.0988 | 0.1798 | 0.0020 | 0.9583 | 0.0001 | 0.0005 | True |
| B3 | M | 195-240 | 24 | 0.1167 | 0.0902 | 0.1456 | 0.0023 | 0.9167 | 0.0001 | 0.0005 | True |
| B3 | M | 240-270 | 24 | 0.0804 | 0.0484 | 0.1180 | 0.0018 | 0.9167 | 0.0001 | 0.0005 | True |

H2 (gain highest in the 105-195 min bins): yes (descriptive).

The same over the control of H1b:

| reference | candidate | lead_bin | n_storms | relative_rmse_reduction | ci_low | ci_high | mean_loss_difference | fraction_storms_improved | p_raw | p_holm | significant_holm |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B3c | Mc | 60-105 | 24 | -0.0137 | -0.0357 | 0.0038 | -0.0001 | 0.2917 | 0.9316 | 0.9316 | False |
| B3c | Mc | 105-150 | 24 | 0.0201 | 0.0063 | 0.0314 | 0.0002 | 0.6667 | 0.0022 | 0.0044 | True |
| B3c | Mc | 150-195 | 24 | 0.0278 | 0.0147 | 0.0392 | 0.0003 | 0.7917 | 0.0001 | 0.0005 | True |
| B3c | Mc | 195-240 | 24 | 0.0295 | 0.0197 | 0.0383 | 0.0004 | 0.8750 | 0.0001 | 0.0005 | True |
| B3c | Mc | 240-270 | 24 | 0.0196 | 0.0100 | 0.0289 | 0.0004 | 0.7500 | 0.0001 | 0.0005 | True |

## Ladder and controls (secondary)

| reference | candidate | label | subset | n_storms | relative_rmse_reduction | ci_low | ci_high | mean_loss_difference | fraction_storms_improved | p_one_sided |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B3 | M | H1 primary: polar passes added | all | 24 | 0.1066 | 0.0748 | 0.1439 | 0.0018 | 0.9167 | 0.0001 |
| D | B3 | H4: own history added to drivers | all | 24 | 0.4884 | 0.4018 | 0.5574 | 0.0248 | 1.0000 | 0.0001 |
| B3t | M | control: polar vs mid-latitude freshness (before the pass) | all | 24 | 0.0557 | 0.0369 | 0.0745 | 0.0009 | 0.8750 | 0.0001 |
| B3t2 | M | control: polar vs mid-latitude freshness (after the pass) | all | 24 | 0.0878 | 0.0530 | 0.1227 | 0.0014 | 0.8333 | 0.0001 |
| B3k | M | control: polar vs oracle drivers | all | 24 | 0.0372 | 0.0039 | 0.0686 | 0.0006 | 0.6667 | 0.0132 |
| B3m | M | control: polar block vs as many mid-latitude values | all | 24 | 0.0204 | 0.0041 | 0.0354 | 0.0003 | 0.7083 | 0.0089 |
| B3m | Mm | control: polar block on top of the mid-latitude values | all | 24 | 0.0359 | 0.0237 | 0.0466 | 0.0005 | 0.8333 | 0.0001 |
| B3c | Mc | control: polar block on top of six hours of low and middle latitudes (H1b) | all | 24 | 0.0191 | 0.0084 | 0.0281 | 0.0002 | 0.7500 | 0.0003 |
| Db | B3 | H4 with a fair opponent: drivers that know the pre-storm level | all | 24 | 0.5133 | 0.4382 | 0.5689 | 0.0284 | 1.0000 | 0.0001 |
| B1 | B2 | ladder: autoregression over persistence | all | 24 | 0.0504 | 0.0313 | 0.0642 | 0.0015 | 0.8333 | 0.0001 |
| B2 | B3 | ladder: drivers over own history | all | 24 | 0.2022 | 0.1491 | 0.2425 | 0.0050 | 0.9583 | 0.0001 |

| model | n | mean_residual | sd_residual | rmse | correlation | skill_vs_persistence | skill_vs_reference |
| --- | --- | --- | --- | --- | --- | --- | --- |
| B0 | 17081 | 0.0938 | 0.2788 | 0.2941 |  | -4.7519 | -8.5094 |
| B1 | 17081 | 0.0042 | 0.1226 | 0.1226 | 0.9026 | 0.0000 | -0.6533 |
| B2 | 17081 | -0.0015 | 0.1174 | 0.1174 | 0.9071 | 0.0836 | -0.5150 |
| D | 17081 | -0.0116 | 0.2006 | 0.2009 | 0.7095 | -1.6844 | -3.4381 |
| Db | 17081 | -0.0047 | 0.2117 | 0.2118 | 0.6751 | -1.9824 | -3.9307 |
| B3 | 17081 | -0.0011 | 0.0954 | 0.0954 | 0.9397 | 0.3951 | 0.0000 |
| B3k | 17081 | -0.0003 | 0.0875 | 0.0875 | 0.9495 | 0.4912 | 0.1587 |
| B3t | 17081 | -0.0012 | 0.0890 | 0.0890 | 0.9477 | 0.4730 | 0.1288 |
| B3t2 | 17081 | -0.0005 | 0.0935 | 0.0935 | 0.9421 | 0.4189 | 0.0393 |
| B3m | 17081 | -0.0018 | 0.0852 | 0.0853 | 0.9521 | 0.5167 | 0.2009 |
| B3c | 17081 | 0.0000 | 0.0784 | 0.0784 | 0.9596 | 0.5910 | 0.3239 |
| M | 17081 | -0.0002 | 0.0840 | 0.0840 | 0.9536 | 0.5313 | 0.2252 |
| Mm | 17081 | -0.0008 | 0.0822 | 0.0822 | 0.9555 | 0.5506 | 0.2570 |
| Mc | 17081 | 0.0004 | 0.0771 | 0.0771 | 0.9610 | 0.6049 | 0.3468 |

## Gain against storm strength (H3, two-sided, secondary)

| quantity | n_storms | spearman_with_strength | p_two_sided |
| --- | --- | --- | --- |
| relative gain of the storm | 24 | 0.0848 | 0.6880 |
| difference of squared errors | 24 | 0.3901 | 0.0616 |

B3 and M were fitted twice, by two separate implementations: same penalties, forecasts equal to 2e-12.
Leaving out any one storm moves the gain between +8.75% (without cluster 45, extreme) and +11.00% (without cluster 17, extreme).
