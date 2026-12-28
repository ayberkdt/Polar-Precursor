# REHEARSAL on synthetic storms: these numbers are not findings

Configuration `main` (digest `ffa991affad0`), 111 storm clusters, 101160 samples, separate model per satellite.

## Decision (pre-registration, section C)

H1 and H1b supported: polar passes carry information that neither as many mid-latitude passes nor drivers with a nonlinear answer have.

| hypothesis | comparison | n_storms | relative_rmse_reduction | ci_low | ci_high | p_permutation | failed | outcome |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| H1 | M vs B3 | 111 | 0.0540 | 0.0478 | 0.0600 | 0.0010 | none | supported |
| H1b | Mc vs B3c | 111 | 0.0542 | 0.0480 | 0.0602 | 0.0010 | none | supported |

M vs B3: relative RMSE reduction +5.40% [+4.78%, +6.00%] (95% cluster bootstrap, 10000 resamples, seed 20270207, G = 111); storms improved 94%, bootstrap p 0.0001; permutation (one-sided, 1000 resamples, seed 20270207, whole storms exchanged): observed +5.40%, null mean -0.03% (SD 0.05%), p = 0.0010; clusters without an exchange partner: 1

Mc vs B3c: permutation (one-sided, 1000 resamples, seed 20270207, whole storms exchanged): observed +5.42%, null mean -0.03% (SD 0.05%), p = 0.0010; clusters without an exchange partner: 1

## Pool, rule by rule

| rule | clusters | two_satellites | rows | weak | moderate | strong | severe | extreme |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| all clusters with samples | 140 | 140 | 168000 | 25 | 40 | 39 | 19 | 17 |
| cluster class at least moderate | 115 | 115 | 138000 | 0 | 40 | 39 | 19 | 17 |
| from 2001-05-01 to 2015-12-31 | 114 | 114 | 136800 | 0 | 40 | 39 | 19 | 16 |
| without GRACE-A 2007-2009 | 114 | 88 | 121200 | 0 | 40 | 39 | 19 | 16 |
| days found at least 70% | 111 | 68 | 107400 | 0 | 38 | 39 | 18 | 16 |
| L1 drivers in 50% of the last 6 h | 111 | 68 | 101160 | 0 | 38 | 39 | 18 | 16 |
| at least 100 rows per satellite | 111 | 68 | 101160 | 0 | 38 | 39 | 18 | 16 |

Rows and clusters at other driver-coverage thresholds:

| min_driver_fraction | rows | share_of_rows | clusters | pairs_below_100_rows |
| --- | --- | --- | --- | --- |
| 0.25 | 131560 | 0.95 | 115 | 0 |
| 0.50 | 130824 | 0.95 | 115 | 0 |
| 0.75 | 130088 | 0.94 | 115 | 0 |
| 0.90 | 129352 | 0.94 | 115 | 0 |

## Same comparison on other sets of storms (secondary)

| subset | comparison | n_storms | relative_rmse_reduction | ci_low | ci_high |
| --- | --- | --- | --- | --- | --- |
| primary pool | M vs B3 | 111 | 0.0540 | 0.0478 | 0.0600 |
| clusters the pilot never saw | M vs B3 | 97 | 0.0539 | 0.0472 | 0.0607 |
| with the excluded years | M vs B3 | 113 | 0.0541 | 0.0481 | 0.0599 |
| samples without L1 drivers only | M vs B3 | 23 | 0.2066 | 0.1525 | 0.2477 |

## Each satellite alone (secondary)

| reference | candidate | satellite | n_storms | relative_rmse_reduction | ci_low | ci_high | mean_loss_difference | fraction_storms_improved | p_one_sided |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B3 | M | CHAMP | 103 | 0.0591 | 0.0509 | 0.0673 | 0.0024 | 0.9223 | 0.0001 |
| B3 | M | GRACE-A | 76 | 0.0500 | 0.0423 | 0.0577 | 0.0020 | 0.8947 | 0.0001 |

## Lead time (secondary, Holm)

| reference | candidate | lead_bin | n_storms | relative_rmse_reduction | ci_low | ci_high | mean_loss_difference | fraction_storms_improved | p_raw | p_holm | significant_holm |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B3 | M | 105-150 | 111 | 0.0735 | 0.0668 | 0.0800 | 0.0028 | 0.9640 | 0.0001 | 0.0004 | True |
| B3 | M | 150-195 | 111 | 0.0488 | 0.0422 | 0.0552 | 0.0021 | 0.9279 | 0.0001 | 0.0004 | True |
| B3 | M | 195-240 | 111 | 0.0319 | 0.0254 | 0.0383 | 0.0015 | 0.8108 | 0.0001 | 0.0004 | True |
| B3 | M | 60-105 | 111 | 0.0691 | 0.0619 | 0.0761 | 0.0023 | 0.9459 | 0.0001 | 0.0004 | True |

H2 (gain highest in the 105-195 min bins): yes (descriptive).

The same over the control of H1b:

| reference | candidate | lead_bin | n_storms | relative_rmse_reduction | ci_low | ci_high | mean_loss_difference | fraction_storms_improved | p_raw | p_holm | significant_holm |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B3c | Mc | 105-150 | 111 | 0.0733 | 0.0666 | 0.0798 | 0.0028 | 0.9640 | 0.0001 | 0.0004 | True |
| B3c | Mc | 150-195 | 111 | 0.0485 | 0.0420 | 0.0548 | 0.0020 | 0.9009 | 0.0001 | 0.0004 | True |
| B3c | Mc | 195-240 | 111 | 0.0321 | 0.0256 | 0.0384 | 0.0015 | 0.8018 | 0.0001 | 0.0004 | True |
| B3c | Mc | 60-105 | 111 | 0.0701 | 0.0627 | 0.0773 | 0.0023 | 0.9459 | 0.0001 | 0.0004 | True |

## Ladder and controls (secondary)

| reference | candidate | label | subset | n_storms | relative_rmse_reduction | ci_low | ci_high | mean_loss_difference | fraction_storms_improved | p_one_sided |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B3 | M | H1 primary: polar passes added | all | 111 | 0.0540 | 0.0478 | 0.0600 | 0.0022 | 0.9369 | 0.0001 |
| D | B3 | H4: own history added to drivers | all | 111 | 0.4023 | 0.3614 | 0.4380 | 0.0369 | 0.8739 | 0.0001 |
| B3t | M | control: polar vs mid-latitude freshness (before the pass) | all | 111 | 0.0550 | 0.0488 | 0.0609 | 0.0022 | 0.9369 | 0.0001 |
| B3t2 | M | control: polar vs mid-latitude freshness (after the pass) | all | 111 | 0.0550 | 0.0488 | 0.0609 | 0.0022 | 0.9369 | 0.0001 |
| B3k | M | control: polar vs oracle drivers | all | 111 | 0.0491 | 0.0428 | 0.0552 | 0.0019 | 0.9279 | 0.0001 |
| B3m | M | control: polar block vs as many mid-latitude values | all | 111 | 0.0547 | 0.0484 | 0.0606 | 0.0022 | 0.9369 | 0.0001 |
| B3m | Mm | control: polar block on top of the mid-latitude values | all | 111 | 0.0537 | 0.0475 | 0.0596 | 0.0021 | 0.9369 | 0.0001 |
| B3c | Mc | control: polar block on top of mid-latitude values and nonlinear drivers (H1b) | all | 111 | 0.0542 | 0.0480 | 0.0602 | 0.0021 | 0.9369 | 0.0001 |
| Db | B3 | H4 with a fair opponent: drivers that know the pre-storm level | all | 111 | 0.0872 | 0.0603 | 0.1131 | 0.0041 | 0.6306 | 0.0001 |
| B1 | B2 | ladder: autoregression over persistence | all | 111 | 0.0887 | 0.0826 | 0.0946 | 0.0050 | 0.9910 | 0.0001 |
| B2 | B3 | ladder: drivers over own history | all | 111 | 0.0838 | 0.0678 | 0.1005 | 0.0039 | 0.9099 | 0.0001 |

| model | n | mean_residual | sd_residual | rmse | correlation | skill_vs_persistence | skill_vs_reference |
| --- | --- | --- | --- | --- | --- | --- | --- |
| B0 | 101160.0000 | 0.1733 | 0.3009 | 0.3473 |  | -3.0897 | -4.8346 |
| B1 | 101160.0000 | -0.0002 | 0.1717 | 0.1717 | 0.8372 | 0.0000 | -0.4267 |
| B2 | 101160.0000 | 0.0001 | 0.1568 | 0.1568 | 0.8536 | 0.1667 | -0.1888 |
| D | 101160.0000 | 0.0002 | 0.2448 | 0.2448 | 0.5817 | -1.0320 | -1.8990 |
| Db | 101160.0000 | 0.0002 | 0.1576 | 0.1576 | 0.8519 | 0.1578 | -0.2015 |
| B3 | 101160.0000 | 0.0001 | 0.1438 | 0.1438 | 0.8785 | 0.2991 | 0.0000 |
| B3k | 101160.0000 | 0.0001 | 0.1430 | 0.1430 | 0.8798 | 0.3061 | 0.0100 |
| B3t | 101160.0000 | 0.0001 | 0.1440 | 0.1440 | 0.8782 | 0.2972 | -0.0027 |
| B3t2 | 101160.0000 | 0.0000 | 0.1440 | 0.1440 | 0.8782 | 0.2972 | -0.0026 |
| B3m | 101160.0000 | 0.0000 | 0.1439 | 0.1439 | 0.8782 | 0.2974 | -0.0024 |
| B3c | 101160.0000 | 0.0000 | 0.1433 | 0.1433 | 0.8793 | 0.3032 | 0.0059 |
| M | 101160.0000 | 0.0002 | 0.1358 | 0.1358 | 0.8924 | 0.3746 | 0.1078 |
| Mm | 101160.0000 | 0.0002 | 0.1360 | 0.1360 | 0.8920 | 0.3727 | 0.1051 |
| Mc | 101160.0000 | 0.0002 | 0.1354 | 0.1354 | 0.8931 | 0.3787 | 0.1137 |

## Gain against storm strength (H3, two-sided, secondary)

| quantity | n_storms | spearman_with_strength | p_two_sided |
| --- | --- | --- | --- |
| relative gain of the storm | 111 | 0.1056 | 0.2757 |
| difference of squared errors | 111 | 0.1254 | 0.1924 |

B3 and M were fitted twice, by two separate implementations: same penalties, forecasts equal to 2e-13.
Leaving out any one storm moves the gain between +5.33% (without cluster 67, extreme) and +5.47% (without cluster 123, strong).
