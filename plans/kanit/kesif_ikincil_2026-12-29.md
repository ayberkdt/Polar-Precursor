# EXPLORATORY. Secondary analyses of kesif_20261229_1003

Everything here is secondary. Gains are relative reductions of the RMSE of ln density; 0.05 means 5 percent. Intervals resample storm clusters.

## The research questions

Each has one measure and one rule, written down before the confirmatory run (plans/19). An answer from an exploratory run is a reason to test, not a finding.

| question | measure | value | ci_low | ci_high | n_storms | rule | answer |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 Value: how much better are forecasts with polar passes? | M over B3 | 0.093 | 0.070 | 0.116 | 24 | at least 3%, interval above zero, p < 0.05 | better |
| 2 Specificity: how much of it is specific to the polar cap? | Mc over B3c | 0.029 | 0.012 | 0.044 | 24 | at least 3%, interval above zero, p < 0.05; a small share if the interval starts above 1% | a small share is specific |
| 3 Lead: does the polar cap run ahead, or do all latitudes share a state? | Mc over B3c, (150-195 min minus 60-105 min), pole to equator minus equator to pole | 0.027 | 0.008 | 0.046 | 24 | interval above zero | the polar cap leads |
| 4 Instrument: does it survive polar passes of another satellite? | Mo over B3c |  |  |  | 0 | interval above zero | not run |
| 5 Missed energy: how much is left once ground measures of the energy are known? | (Mg over B3g) as a share of (Mc over B3c) | 0.960 | 0.744 | 1.379 | 24 | interval above 0.5 | most of it is left |

## Against other models

Does the polar block still help a stronger or a different baseline, and how do the published models do?

Clark-West asks whether the larger model knows anything more at all. In synthetic worlds without any transfer from the polar cap it says yes too (the polar cap shows how the thermosphere answers its drivers), so it is listed and decides nothing.

`added.csv`

| baseline | with_polar | n_storms | rmse_baseline | relative_rmse_reduction | ci_low | ci_high | p_raw | p_holm | p_diebold_mariano | p_clark_west |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B3 | M | 24 | 0.095 | 0.093 | 0.070 | 0.116 | < 0.001 | 0.001 | < 0.001 | < 0.001 |
| B3m | Mm | 24 | 0.087 | 0.034 | 0.020 | 0.046 | < 0.001 | 0.001 | < 0.001 | < 0.001 |
| B3n | Mn | 24 | 0.090 | 0.091 | 0.068 | 0.112 | < 0.001 | 0.001 | < 0.001 | < 0.001 |
| B3c | Mc | 24 | 0.083 | 0.029 | 0.012 | 0.044 | < 0.001 | 0.001 | 0.002 | < 0.001 |
| B3a | Ma | 24 | 0.091 | 0.067 | 0.050 | 0.083 | < 0.001 | 0.001 | < 0.001 | < 0.001 |
| B3h | Mh | 24 | 0.092 | 0.080 | 0.060 | 0.099 | < 0.001 | 0.001 | < 0.001 | < 0.001 |
| B3e | Me | 24 | 0.086 | 0.081 | 0.064 | 0.099 | < 0.001 | 0.001 | < 0.001 | < 0.001 |
| B3g | Mg | 24 | 0.081 | 0.027 | 0.013 | 0.041 | < 0.001 | 0.001 | 0.001 | < 0.001 |
| B3x | Mx | 24 | 0.077 | 0.018 | 0.002 | 0.032 | 0.014 | 0.029 | 0.020 | < 0.001 |
| B2 | B2p | 24 | 0.118 | 0.200 | 0.178 | 0.218 | < 0.001 | 0.001 | < 0.001 | < 0.001 |
| B3 trees | M trees | 24 | 0.094 | 0.068 | 0.032 | 0.105 | < 0.001 | 0.001 | 0.001 | < 0.001 |
| B3m trees | Mm trees | 24 | 0.089 | 0.024 | 0.001 | 0.045 | 0.021 | 0.029 | 0.027 | < 0.001 |

`remaining.csv`

| n_storms | gain_over_B3c | gain_over_B3g | share_left | ci_low | ci_high |
| --- | --- | --- | --- | --- | --- |
| 24 | 0.029 | 0.027 | 0.960 | 0.744 | 1.379 |

`models.csv`

| model | kind | share_of_rows | n_storms | rmse | gain_over_B3 | gain_over_B3_low | gain_over_B3_high | M_gain_over_it | M_gain_over_it_low | M_gain_over_it_high | correlation | mu_o_over_m | sigma_percent |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Mx | ladder | 1.000 | 24 | 0.075 | 0.206 | 0.157 | 0.247 | -0.142 | -0.184 | -0.094 | 0.961 | 0.999 | 8.016 |
| B3x | ladder | 1.000 | 24 | 0.077 | 0.192 | 0.141 | 0.238 | -0.122 | -0.169 | -0.073 | 0.960 | 0.998 | 8.105 |
| Me | ladder | 1.000 | 24 | 0.079 | 0.165 | 0.122 | 0.204 | -0.086 | -0.116 | -0.054 | 0.957 | 0.999 | 8.379 |
| Mg | ladder | 1.000 | 24 | 0.079 | 0.165 | 0.122 | 0.205 | -0.086 | -0.121 | -0.049 | 0.958 | 0.999 | 8.335 |
| Mc | ladder | 1.000 | 24 | 0.081 | 0.145 | 0.109 | 0.176 | -0.060 | -0.083 | -0.034 | 0.955 | 0.998 | 8.620 |
| B3g | ladder | 1.000 | 24 | 0.081 | 0.142 | 0.097 | 0.186 | -0.057 | -0.098 | -0.017 | 0.956 | 0.998 | 8.519 |
| Mn | ladder | 1.000 | 24 | 0.082 | 0.133 | 0.099 | 0.161 | -0.046 | -0.064 | -0.024 | 0.953 | 0.999 | 8.785 |
| B3c | ladder | 1.000 | 24 | 0.083 | 0.119 | 0.086 | 0.152 | -0.030 | -0.057 | -0.002 | 0.953 | 0.998 | 8.836 |
| Mm | ladder | 1.000 | 24 | 0.084 | 0.109 | 0.083 | 0.137 | -0.018 | -0.027 | -0.008 | 0.952 | 0.999 | 8.888 |
| Mh | ladder | 1.000 | 24 | 0.085 | 0.107 | 0.080 | 0.136 | -0.015 | -0.026 | -0.006 | 0.952 | 0.999 | 8.921 |
| Ma | ladder | 1.000 | 24 | 0.085 | 0.101 | 0.075 | 0.126 | -0.008 | -0.015 | -0.000 | 0.951 | 1.000 | 8.992 |
| M | ladder | 1.000 | 24 | 0.086 | 0.093 | 0.070 | 0.116 | 0.000 |  |  | 0.950 | 1.000 | 9.105 |
| B3e | ladder | 1.000 | 24 | 0.086 | 0.092 | 0.053 | 0.125 | 0.001 | -0.024 | 0.028 | 0.950 | 0.998 | 9.094 |
| Mm trees | trees | 1.000 | 24 | 0.087 | 0.078 | 0.025 | 0.127 | 0.016 | -0.042 | 0.067 | 0.946 | 0.994 | 9.629 |
| B3m | ladder | 1.000 | 24 | 0.087 | 0.078 | 0.052 | 0.108 | 0.017 | -0.002 | 0.035 | 0.949 | 0.998 | 9.179 |
| M trees | trees | 1.000 | 24 | 0.088 | 0.071 | 0.017 | 0.120 | 0.024 | -0.034 | 0.077 | 0.944 | 0.995 | 9.802 |
| B3k | measured indices | 1.000 | 24 | 0.089 | 0.060 | 0.041 | 0.081 | 0.035 | -0.003 | 0.069 | 0.946 | 1.000 | 9.441 |
| B3m trees | trees | 1.000 | 24 | 0.089 | 0.056 | 0.010 | 0.101 | 0.039 | -0.014 | 0.085 | 0.944 | 0.993 | 9.834 |
| B3n | ladder | 1.000 | 24 | 0.090 | 0.046 | 0.028 | 0.062 | 0.050 | 0.026 | 0.072 | 0.943 | 0.999 | 9.695 |
| B3a | ladder | 1.000 | 24 | 0.091 | 0.036 | 0.020 | 0.053 | 0.059 | 0.041 | 0.075 | 0.944 | 0.999 | 9.667 |
| B3h | ladder | 1.000 | 24 | 0.092 | 0.029 | 0.013 | 0.047 | 0.066 | 0.048 | 0.084 | 0.943 | 0.999 | 9.708 |
| B2p | ladder | 1.000 | 24 | 0.094 | 0.006 | -0.046 | 0.067 | 0.088 | 0.046 | 0.122 | 0.941 | 1.000 | 9.900 |
| B3 trees | trees | 1.000 | 24 | 0.094 | 0.004 | -0.050 | 0.051 | 0.090 | 0.034 | 0.145 | 0.936 | 0.995 | 10.416 |
| B3 | ladder | 1.000 | 24 | 0.095 | 0.000 |  |  | 0.093 | 0.070 | 0.116 | 0.939 | 0.999 | 10.096 |
| Liu et al. 2010, recalibrated | published | 0.973 | 24 | 0.101 | -0.087 | -0.162 | -0.016 | 0.163 | 0.102 | 0.219 | 0.937 | 1.001 | 10.378 |
| B2 | ladder | 1.000 | 24 | 0.118 | -0.243 | -0.314 | -0.163 | 0.270 | 0.230 | 0.304 | 0.907 | 0.999 | 12.455 |
| NRLMSIS 2.1, recalibrated | published | 1.000 | 24 | 0.119 | -0.253 | -0.330 | -0.160 | 0.276 | 0.228 | 0.313 | 0.913 | 1.003 | 12.431 |
| JB2008, recalibrated | published | 1.000 | 24 | 0.123 | -0.304 | -0.385 | -0.203 | 0.305 | 0.257 | 0.341 | 0.904 | 1.004 | 12.935 |
| B1 | ladder | 1.000 | 24 | 0.124 | -0.309 | -0.393 | -0.206 | 0.307 | 0.259 | 0.344 | 0.903 | 1.004 | 13.039 |
| D | ladder | 1.000 | 24 | 0.186 | -0.962 | -1.243 | -0.698 | 0.538 | 0.459 | 0.600 | 0.707 | 0.991 | 22.180 |
| Db | ladder | 1.000 | 24 | 0.190 | -1.006 | -1.272 | -0.735 | 0.548 | 0.469 | 0.607 | 0.692 | 0.993 | 22.778 |
| NRLMSIS 2.1, measured indices | measured indices | 1.000 | 24 | 0.209 | -1.213 | -1.565 | -0.865 | 0.590 | 0.509 | 0.650 | 0.680 | 0.903 | 23.029 |
| NRLMSIS 2.1 | published | 1.000 | 24 | 0.210 | -1.222 | -1.580 | -0.869 | 0.592 | 0.511 | 0.653 | 0.662 | 0.904 | 23.321 |
| JB2008, measured indices | measured indices | 1.000 | 24 | 0.232 | -1.451 | -1.794 | -1.125 | 0.630 | 0.575 | 0.673 | 0.792 | 0.855 | 20.652 |
| JB2008 | published | 1.000 | 24 | 0.246 | -1.597 | -1.927 | -1.285 | 0.651 | 0.605 | 0.688 | 0.741 | 0.861 | 23.248 |
| B0 | ladder | 1.000 | 24 | 0.297 | -2.140 | -2.467 | -1.802 | 0.711 | 0.678 | 0.737 |  | 1.098 | 32.148 |
| Liu et al. 2010 | published | 0.991 | 24 | 0.302 | -2.215 | -2.798 | -1.601 | 0.718 | 0.650 | 0.761 | 0.727 | 0.809 | 24.881 |
| Liu et al. 2010, measured indices | measured indices | 0.989 | 24 | 0.303 | -2.222 | -2.801 | -1.605 | 0.718 | 0.651 | 0.761 | 0.727 | 0.809 | 24.825 |

`model_set.csv`

| model | rmse | p_mcs | in_set |
| --- | --- | --- | --- |
| Mx | 0.074 | 1.000 | True |
| B3x | 0.076 | 0.084 | False |
| Me | 0.078 | 0.084 | False |
| Mg | 0.078 | 0.084 | False |
| Mc | 0.080 | 0.084 | False |
| B3g | 0.081 | 0.084 | False |
| Mn | 0.081 | 0.084 | False |
| M trees | 0.087 | 0.084 | False |
| Mh | 0.084 | 0.084 | False |
| B3c | 0.083 | 0.084 | False |
| Mm | 0.083 | 0.084 | False |
| Mm trees | 0.087 | 0.084 | False |
| B3e | 0.084 | 0.084 | False |
| Ma | 0.084 | 0.065 | False |
| M | 0.085 | 0.037 | False |
| B3m trees | 0.089 | 0.033 | False |
| B3m | 0.086 | 0.003 | False |
| B3 trees | 0.094 | 0.003 | False |
| Liu et al. 2010, recalibrated | 0.101 | 0.002 | False |
| B3n | 0.089 | 0.002 | False |
| B2p | 0.094 | 0.002 | False |
| B3h | 0.091 | 0.002 | False |
| B3a | 0.090 | 0.002 | False |
| B3 | 0.093 | 0.002 | False |
| NRLMSIS 2.1, recalibrated | 0.118 | 0.002 | False |
| B1 | 0.124 | 0.002 | False |
| JB2008, recalibrated | 0.123 | 0.002 | False |
| B2 | 0.118 | 0.002 | False |
| Liu et al. 2010 | 0.302 | 0.002 | False |
| NRLMSIS 2.1 | 0.209 | 0.001 | False |
| Db | 0.186 | 0.001 | False |
| D | 0.182 | < 0.001 | False |
| JB2008 | 0.245 | < 0.001 | False |

`phases_sigma.csv`

| model | pre-storm | onset | main and recovery | post-storm | all |
| --- | --- | --- | --- | --- | --- |
| B1 | 8.123 | 13.644 | 15.839 | 8.432 | 15.153 |
| B3 | 6.489 | 9.756 | 11.609 | 8.032 | 11.101 |
| JB2008 | 10.775 | 20.412 | 26.018 | 20.290 | 25.157 |
| JB2008, measured indices | 9.110 | 18.028 | 22.295 | 18.064 | 21.508 |
| JB2008, recalibrated | 7.992 | 13.569 | 15.595 | 8.818 | 14.949 |
| Liu et al. 2010 | 5.696 | 17.943 | 19.710 | 16.550 | 19.114 |
| Liu et al. 2010, measured indices | 5.701 | 18.365 | 19.666 | 16.414 | 19.125 |
| Liu et al. 2010, recalibrated | 7.281 | 10.439 | 11.789 | 8.022 | 11.324 |
| M | 6.143 | 9.265 | 10.498 | 7.094 | 10.077 |
| NRLMSIS 2.1 | 7.132 | 13.770 | 24.454 | 18.046 | 23.217 |
| NRLMSIS 2.1, measured indices | 7.499 | 13.402 | 24.205 | 17.421 | 22.877 |
| NRLMSIS 2.1, recalibrated | 7.757 | 12.568 | 14.963 | 8.789 | 14.305 |

`nowcast.csv`

| model | band | phase | n | mu_o_over_m | sigma_percent |
| --- | --- | --- | --- | --- | --- |
| NRLMSIS 2.1 | low | pre-storm | 120 | 1.028 | 7.715 |
| NRLMSIS 2.1 | low | onset | 351 | 1.030 | 11.305 |
| NRLMSIS 2.1 | low | main and recovery | 2035 | 1.041 | 24.379 |
| NRLMSIS 2.1 | low | post-storm | 142 | 0.926 | 16.657 |
| NRLMSIS 2.1 | low | all | 2648 | 1.032 | 22.229 |
| NRLMSIS 2.1 | mid | pre-storm | 236 | 1.046 | 10.881 |
| NRLMSIS 2.1 | mid | onset | 693 | 1.062 | 16.243 |
| NRLMSIS 2.1 | mid | main and recovery | 4057 | 1.041 | 25.543 |
| NRLMSIS 2.1 | mid | post-storm | 284 | 0.936 | 18.682 |
| NRLMSIS 2.1 | mid | all | 5270 | 1.038 | 23.782 |
| NRLMSIS 2.1 | polar | pre-storm | 119 | 1.073 | 11.207 |
| NRLMSIS 2.1 | polar | onset | 349 | 1.087 | 18.417 |
| NRLMSIS 2.1 | polar | main and recovery | 2034 | 1.016 | 24.815 |
| NRLMSIS 2.1 | polar | post-storm | 145 | 0.937 | 20.387 |
| NRLMSIS 2.1 | polar | all | 2647 | 1.023 | 23.610 |
| JB2008 | low | pre-storm | 120 | 1.026 | 10.147 |
| JB2008 | low | onset | 351 | 1.007 | 14.216 |
| JB2008 | low | main and recovery | 2035 | 0.954 | 22.066 |
| JB2008 | low | post-storm | 142 | 0.911 | 17.348 |
| JB2008 | low | all | 2648 | 0.962 | 20.683 |
| JB2008 | mid | pre-storm | 236 | 1.013 | 11.770 |
| JB2008 | mid | onset | 693 | 1.027 | 18.164 |
| JB2008 | mid | main and recovery | 4057 | 0.939 | 24.746 |
| JB2008 | mid | post-storm | 284 | 0.912 | 21.169 |
| JB2008 | mid | all | 5270 | 0.952 | 23.629 |
| JB2008 | polar | pre-storm | 119 | 1.018 | 11.056 |
| JB2008 | polar | onset | 349 | 1.063 | 20.668 |
| JB2008 | polar | main and recovery | 2034 | 0.926 | 27.419 |
| JB2008 | polar | post-storm | 145 | 0.912 | 22.621 |
| JB2008 | polar | all | 2647 | 0.947 | 26.418 |
| Liu et al. 2010 | low | pre-storm | 103 | 1.031 | 7.016 |
| Liu et al. 2010 | low | onset | 327 | 0.980 | 15.184 |
| Liu et al. 2010 | low | main and recovery | 1745 | 0.991 | 19.399 |
| Liu et al. 2010 | low | post-storm | 126 | 0.938 | 16.502 |
| Liu et al. 2010 | low | all | 2301 | 0.988 | 18.352 |

## When and where

Storm phase, local time, hemisphere, season.

`conditions_h1.csv`

| question | level | baseline | with_polar | rows | n_storms | rmse_baseline | relative_rmse_reduction | ci_low | ci_high | p_raw | p_holm |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| storm clock | first 12 h after the minimum | B3 | M | 3576 | 24 | 0.111 | 0.117 | 0.077 | 0.156 | < 0.001 | 0.001 |
| storm clock | last 6 h before the minimum | B3 | M | 1511 | 24 | 0.127 | 0.097 | 0.039 | 0.148 | 0.001 | 0.003 |
| storm clock | later recovery | B3 | M | 8881 | 24 | 0.077 | 0.075 | 0.052 | 0.097 | < 0.001 | 0.001 |
| storm clock | more than 6 h before minimum SYM-H | B3 | M | 3113 | 23 | 0.111 | 0.038 | -0.009 | 0.090 | 0.061 | 0.061 |
| phase of Wang et al. 2026 | main and recovery | B3 | M | 8452 | 16 | 0.110 | 0.101 | 0.069 | 0.132 | < 0.001 | 0.001 |
| phase of Wang et al. 2026 | onset | B3 | M | 951 | 13 | 0.089 | 0.040 | -0.030 | 0.125 | 0.160 | 0.160 |
| phase of Wang et al. 2026 | post-storm | B3 | M | 702 | 10 | 0.077 | 0.109 | 0.066 | 0.144 | < 0.001 | 0.001 |
| storm class | moderate | B3 | M | 5382 | 10 | 0.074 | 0.084 | 0.071 | 0.098 | < 0.001 | < 0.001 |
| storm class | strong | B3 | M | 5283 | 8 | 0.101 | 0.091 | 0.055 | 0.118 | < 0.001 | < 0.001 |
| local time of the target | dawn 03-09 | B3 | M | 4899 | 14 | 0.102 | 0.061 | 0.017 | 0.100 | 0.004 | 0.004 |
| local time of the target | dusk 15-21 | B3 | M | 4926 | 14 | 0.105 | 0.120 | 0.043 | 0.155 | 0.002 | 0.004 |
| local time of the target | night 21-03 | B3 | M | 3660 | 13 | 0.103 | 0.124 | 0.080 | 0.169 | < 0.001 | 0.001 |
| local time of the target | noon 09-15 | B3 | M | 3596 | 13 | 0.083 | 0.085 | 0.034 | 0.146 | < 0.001 | 0.001 |
| hemisphere of the pass | north | B3 | M | 8612 | 24 | 0.094 | 0.098 | 0.071 | 0.126 | < 0.001 | < 0.001 |
| hemisphere of the pass | south | B3 | M | 8469 | 24 | 0.095 | 0.089 | 0.068 | 0.108 | < 0.001 | < 0.001 |
| season at the pass | equinox | B3 | M | 11056 | 15 | 0.086 | 0.103 | 0.061 | 0.137 | < 0.001 | 0.001 |
| season at the pass | summer | B3 | M | 2998 | 10 | 0.106 | 0.079 | 0.044 | 0.104 | < 0.001 | 0.001 |
| season at the pass | winter | B3 | M | 3027 | 10 | 0.105 | 0.071 | 0.041 | 0.091 | < 0.001 | 0.001 |
| magnetic local time of the pass | dawn 03-09 | B3 | M | 3771 | 20 | 0.097 | 0.060 | 0.001 | 0.111 | 0.024 | 0.024 |
| magnetic local time of the pass | dusk 15-21 | B3 | M | 3631 | 21 | 0.096 | 0.104 | 0.070 | 0.133 | < 0.001 | 0.001 |
| magnetic local time of the pass | night 21-03 | B3 | M | 4891 | 20 | 0.087 | 0.076 | 0.042 | 0.104 | < 0.001 | 0.001 |
| magnetic local time of the pass | noon 09-15 | B3 | M | 4788 | 20 | 0.098 | 0.117 | 0.069 | 0.171 | < 0.001 | 0.001 |
| pass through the cusp (10-14 MLT) | no | B3 | M | 7546 | 24 | 0.098 | 0.085 | 0.060 | 0.107 | < 0.001 | < 0.001 |
| pass through the cusp (10-14 MLT) | yes | B3 | M | 9535 | 24 | 0.093 | 0.099 | 0.077 | 0.122 | < 0.001 | < 0.001 |
| satellite | CHAMP | B3 | M | 17081 | 24 | 0.095 | 0.093 | 0.070 | 0.116 | < 0.001 | < 0.001 |
| orbit direction of the target | ascending | B3 | M | 8610 | 24 | 0.093 | 0.107 | 0.068 | 0.142 | < 0.001 | < 0.001 |
| orbit direction of the target | descending | B3 | M | 8471 | 24 | 0.096 | 0.081 | 0.053 | 0.108 | < 0.001 | < 0.001 |
| L1 coverage of the last 6 h | complete | B3 | M | 5947 | 24 | 0.093 | 0.092 | 0.056 | 0.127 | < 0.001 | < 0.001 |
| L1 coverage of the last 6 h | with gaps | B3 | M | 11134 | 24 | 0.096 | 0.096 | 0.065 | 0.127 | < 0.001 | < 0.001 |
| solar flux F10.7 | 100-150 | B3 | M | 5614 | 12 | 0.108 | 0.048 | -0.016 | 0.091 | 0.062 | 0.062 |
| solar flux F10.7 | above 150 | B3 | M | 9290 | 13 | 0.083 | 0.091 | 0.034 | 0.144 | < 0.001 | < 0.001 |

## How late may the data be

Gain against the delay between measurement and use.

`latency_h1.csv`

| situation | latency_min | median_age_of_polar_pass_h | baseline | candidate | rows | n_storms | rmse_baseline | rmse_candidate | relative_rmse_reduction | ci_low | ci_high |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| all density data | 0 | 0.000 | B3 | M | 17081 | 24 | 0.095 | 0.086 | 0.093 | 0.070 | 0.116 |
| all density data | 45 | 0.803 | B3 | M | 17081 | 24 | 0.102 | 0.093 | 0.084 | 0.066 | 0.101 |
| all density data | 90 | 1.544 | B3 | M | 17081 | 24 | 0.105 | 0.096 | 0.083 | 0.065 | 0.100 |
| all density data | 180 | 3.086 | B3 | M | 17081 | 24 | 0.113 | 0.106 | 0.065 | 0.045 | 0.086 |
| all density data | 360 | 6.169 | B3 | M | 17081 | 24 | 0.136 | 0.126 | 0.072 | 0.037 | 0.104 |
| all density data | 720 | 12.339 | B3 | M | 17081 | 24 | 0.168 | 0.165 | 0.016 | -0.007 | 0.036 |
| all density data | 1440 | 24.578 | B3 | M | 17081 | 24 | 0.188 | 0.190 | -0.011 | -0.019 | -0.002 |
| polar passes only | 0 | 0.000 | B3 | M | 17081 | 24 | 0.095 | 0.086 | 0.093 | 0.070 | 0.116 |
| polar passes only | 45 | 0.803 | B3 | M | 17081 | 24 | 0.095 | 0.088 | 0.069 | 0.050 | 0.088 |
| polar passes only | 90 | 1.544 | B3 | M | 17081 | 24 | 0.095 | 0.089 | 0.057 | 0.037 | 0.078 |
| polar passes only | 180 | 3.086 | B3 | M | 17081 | 24 | 0.095 | 0.095 | -0.000 | -0.012 | 0.011 |
| polar passes only | 360 | 6.169 | B3 | M | 17081 | 24 | 0.095 | 0.095 | 0.002 | -0.006 | 0.009 |
| polar passes only | 720 | 12.339 | B3 | M | 17081 | 24 | 0.095 | 0.094 | 0.002 | -0.007 | 0.009 |
| polar passes only | 1440 | 24.578 | B3 | M | 17081 | 24 | 0.095 | 0.095 | -0.003 | -0.005 | -0.002 |

## Polar passes of the other satellite

Thermosphere or instrument?

Needs two satellites in the pool with enough common storms; not run.

## Travel time

How long after a surprise in the polar cap does it appear near the equator?

The two surprises agree best 2.2 h [0.8, 3.0] after the polar pass, r = 0.28; at the opposite lag r = 0.13.
Not a measured speed. Synthetic years in which nothing travels can peak at the same lag, because the polar cap answers the drivers sooner and the regression leaves part of that answer behind (plans/19).

`travel_time.csv`

| lag_h | lag_ci_low | lag_ci_high | speed_m_s | slowest_m_s | fastest_m_s | correlation | correlation_at_minus_lag |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2.250 | 0.750 | 3.000 | 654.321 | 490.741 | 1962.963 | 0.279 | 0.125 |

## Ahead, or together?

Does the polar cap run ahead of the low latitudes, or do all latitudes share a state?

A state that all latitudes share helps both ways, most at the shortest lead time. A polar cap that runs ahead helps the low latitudes only, and only once its lead has passed. The last row of each pair in `timing.csv` is zero in the first case and positive in the second.

`timing.csv`

| baseline | with_polar | direction | n_storms | 150-195_min_gain | 150-195_min_ci_low | 150-195_min_ci_high | 60-105_min_gain | 60-105_min_ci_low | 60-105_min_ci_high | difference | ci_low | ci_high | p_one_sided |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B3 | M | pole to equator | 24 | 0.128 | 0.093 | 0.161 | 0.101 | 0.067 | 0.134 | 0.026 | 0.001 | 0.052 | 0.021 |
| B3 | M | equator to pole | 24 | 0.080 | 0.044 | 0.123 | 0.068 | 0.034 | 0.108 | 0.012 | -0.007 | 0.030 | 0.104 |
| B3 | M | pole to equator minus equator to pole | 24 |  |  |  |  |  |  | 0.014 | -0.014 | 0.043 | 0.154 |
| B3c | Mc | pole to equator | 24 | 0.055 | 0.030 | 0.077 | 0.025 | 0.006 | 0.041 | 0.031 | 0.017 | 0.043 | < 0.001 |
| B3c | Mc | equator to pole | 24 | 0.056 | 0.029 | 0.084 | 0.053 | 0.029 | 0.079 | 0.003 | -0.013 | 0.018 | 0.344 |
| B3c | Mc | pole to equator minus equator to pole | 24 |  |  |  |  |  |  | 0.027 | 0.008 | 0.046 | 0.003 |

`direction.csv`

| baseline | with_polar | n_storms | pole_to_equator_gain | pole_to_equator_ci_low | pole_to_equator_ci_high | equator_to_pole_gain | equator_to_pole_ci_low | equator_to_pole_ci_high | difference | ci_low | ci_high | p_one_sided |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B3 | M | 24 | 0.093 | 0.070 | 0.116 | 0.047 | 0.023 | 0.079 | 0.046 | 0.019 | 0.069 | 0.001 |
| B3c | Mc | 24 | 0.029 | 0.012 | 0.044 | 0.036 | 0.016 | 0.058 | -0.007 | -0.037 | 0.020 | 0.673 |

## Mean storm

Response of the three bands after the epoch.

The polar cap answering first is expected and is no evidence for a gain in forecasts.

`epoch_arrival.csv`

| band | arrival_h | peak_h | peak | epoch |
| --- | --- | --- | --- | --- |
| polar | 0.750 | 9.750 | 0.326 | main phase onset |
| mid | 0.750 | 11.250 | 0.299 | main phase onset |
| low | 0.750 | 12.750 | 0.283 | main phase onset |
| polar | 0.750 | 0.750 | 0.344 | minimum SYM-H |
| mid | 0.750 | 0.750 | 0.361 | minimum SYM-H |
| low | 0.750 | 2.250 | 0.362 | minimum SYM-H |
| polar | 0.750 | 8.250 | 0.247 | arrival of the disturbance |
| mid | 2.250 | 8.250 | 0.220 | arrival of the disturbance |
| low | 3.750 | 12.750 | 0.202 | arrival of the disturbance |

## Along the track

Metres after 4.5 hours.

Only errors on low-latitude passes 1 to 4.5 h ahead count; the whole error is larger.

`orbit.csv`

| satellite | model | horizon_h | issue_times | n_storms | p95_m_champ | reduction_vs_reference | ci_low | ci_high | rms_m CHAMP | rms_m 3U cubesat | rms_m large flat satellite |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| CHAMP | B0 | 4.500 | 3502 | 24 | 28.582 | -1.378 | -3.012 | -0.643 | 12.913 | 44.668 | 354.638 |
| CHAMP | B1 | 4.500 | 3502 | 24 | 10.035 | 0.134 | -0.453 | 0.418 | 4.701 | 16.262 | 129.109 |
| CHAMP | B3 | 4.500 | 3502 | 24 | 7.420 | 0.000 | 0.000 | 0.000 | 5.431 | 18.787 | 149.160 |
| CHAMP | M | 4.500 | 3502 | 24 | 6.273 | 0.174 | 0.122 | 0.202 | 4.484 | 15.509 | 123.135 |
| both | B0 | 4.500 | 3502 | 24 | 28.582 | -1.378 | -3.006 | -0.632 | 12.913 | 44.668 | 354.638 |
| both | B1 | 4.500 | 3502 | 24 | 10.035 | 0.134 | -0.460 | 0.418 | 4.701 | 16.262 | 129.109 |
| both | B3 | 4.500 | 3502 | 24 | 7.420 | 0.000 | 0.000 | 0.000 | 5.431 | 18.787 | 149.160 |
| both | M | 4.500 | 3502 | 24 | 6.273 | 0.174 | 0.120 | 0.204 | 4.484 | 15.509 | 123.135 |

## Forecast intervals

Coverage for a new storm, and the width it takes.

`intervals.csv`

| model | nominal | coverage | mean_width | interval_score | worst_decile | naive_coverage | n_storms | width_vs_B3 | density_factor |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B1 | 0.500 | 0.524 | 0.129 | 0.286 | 0.338 | 0.485 | 24 | 0.200 | 1.066 |
| B1 | 0.800 | 0.834 | 0.298 | 0.442 | 0.676 | 0.786 | 24 | 0.280 | 1.161 |
| B1 | 0.900 | 0.938 | 0.458 | 0.580 | 0.861 | 0.895 | 24 | 0.315 | 1.257 |
| B3 | 0.500 | 0.522 | 0.107 | 0.224 | 0.364 | 0.495 | 24 | 0.000 | 1.055 |
| B3 | 0.800 | 0.834 | 0.233 | 0.338 | 0.694 | 0.795 | 24 | 0.000 | 1.124 |
| B3 | 0.900 | 0.938 | 0.348 | 0.438 | 0.866 | 0.898 | 24 | 0.000 | 1.190 |
| M | 0.500 | 0.521 | 0.100 | 0.204 | 0.376 | 0.500 | 24 | -0.069 | 1.051 |
| M | 0.800 | 0.834 | 0.212 | 0.305 | 0.702 | 0.797 | 24 | -0.090 | 1.112 |
| M | 0.900 | 0.938 | 0.314 | 0.395 | 0.861 | 0.898 | 24 | -0.098 | 1.170 |
| Mc | 0.500 | 0.522 | 0.094 | 0.194 | 0.387 | 0.509 | 24 | -0.119 | 1.048 |
| Mc | 0.800 | 0.834 | 0.203 | 0.288 | 0.703 | 0.801 | 24 | -0.129 | 1.107 |
| Mc | 0.900 | 0.938 | 0.299 | 0.370 | 0.872 | 0.900 | 24 | -0.142 | 1.161 |

## Other choices

The comparison under other defensible analyses.

`choices_summary.csv`

| baseline | with_polar | analyses | median | lowest | highest | share_positive | share_interval_above_zero | share_above_3_percent | set |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B3 | M | 17 | 0.094 | 0.042 | 0.112 | 1.000 | 1.000 | 1.000 | one change |
| B3m | Mm | 17 | 0.034 | 0.016 | 0.043 | 1.000 | 0.941 | 0.882 | one change |
| B3c | Mc | 17 | 0.031 | 0.015 | 0.042 | 1.000 | 0.941 | 0.647 | one change |
| B3 | M | 144 | 0.101 | 0.076 | 0.138 | 1.000 | 1.000 | 1.000 | all combinations |
| B3c | Mc | 144 | 0.036 | -0.012 | 0.071 | 0.979 | 0.729 | 0.653 | all combinations |

## Null tests

Five ways to make a world without a gain.

The registered test is the first of each block; the others ask whether it depends on how the null world is made. In the second, every storm keeps the polar passes that its own drivers and history lead one to expect; only the unexpected part changes places.

`nulls.csv`

| baseline | with_polar | observed | test | null_mean | null_sd | resamples | p_one_sided |
| --- | --- | --- | --- | --- | --- | --- | --- |
| B3 | M | 0.093 | whole storms exchanged, penalties kept | -0.002 | 0.003 | 999 | 0.001 |
| B3 | M | 0.093 | only the unexpected part exchanged (conditional) | -0.002 | 0.004 | 999 | 0.001 |
| B3 | M | 0.093 | whole storms exchanged, penalties tuned again | -0.002 | 0.003 | 99 | 0.010 |
| B3 | M | 0.093 | random sign per storm (wild cluster) | -0.003 | 0.011 | 99 | 0.010 |
| B3 | M | 0.093 | t-test of the loss difference (Diebold-Mariano) |  |  | 0 | < 0.001 |
| B3 | M | 0.093 | t-test for nested models (Clark-West) |  |  | 0 | < 0.001 |
| B3c | Mc | 0.029 | whole storms exchanged, penalties kept | -0.005 | 0.002 | 999 | 0.001 |
| B3c | Mc | 0.029 | only the unexpected part exchanged (conditional) | -0.005 | 0.002 | 999 | 0.001 |
| B3c | Mc | 0.029 | whole storms exchanged, penalties tuned again | -0.002 | 0.002 | 99 | 0.010 |
| B3c | Mc | 0.029 | random sign per storm (wild cluster) | -0.004 | 0.005 | 99 | 0.010 |
| B3c | Mc | 0.029 | t-test of the loss difference (Diebold-Mariano) |  |  | 0 | 0.002 |
| B3c | Mc | 0.029 | t-test for nested models (Clark-West) |  |  | 0 | < 0.001 |

## Signals of known size

What gain does a polar signal of a given size produce?

`injection.csv`

| share_added | sd_added | baseline | with_polar | relative_rmse_reduction | ci_low | ci_high |
| --- | --- | --- | --- | --- | --- | --- |
| 0.000 | 0.000 | B3 | M | 0.093 | 0.070 | 0.116 |
| 0.000 | 0.000 | B3c | Mc | 0.029 | 0.013 | 0.044 |
| 0.100 | 0.013 | B3 | M | 0.119 | 0.094 | 0.145 |
| 0.100 | 0.013 | B3c | Mc | 0.047 | 0.029 | 0.065 |
| 0.200 | 0.026 | B3 | M | 0.145 | 0.120 | 0.173 |
| 0.200 | 0.026 | B3c | Mc | 0.067 | 0.047 | 0.085 |
| 0.400 | 0.051 | B3 | M | 0.187 | 0.161 | 0.215 |
| 0.400 | 0.051 | B3c | Mc | 0.099 | 0.076 | 0.119 |
| 0.800 | 0.103 | B3 | M | 0.228 | 0.198 | 0.263 |
| 0.800 | 0.103 | B3c | Mc | 0.132 | 0.106 | 0.152 |

## Power

Chance that the rule says supported.

`power.csv`

| true_gain | n_storms | share_interval_above_zero | share_supported |
| --- | --- | --- | --- |
| 0.000 | 24 | 0.012 | 0.007 |
| 0.000 | 60 | 0.020 | 0.000 |
| 0.000 | 103 | 0.020 | 0.000 |
| 0.010 | 24 | 0.099 | 0.039 |
| 0.010 | 60 | 0.186 | 0.007 |
| 0.010 | 103 | 0.375 | 0.001 |
| 0.020 | 24 | 0.357 | 0.182 |
| 0.020 | 60 | 0.714 | 0.126 |
| 0.020 | 103 | 0.919 | 0.050 |
| 0.030 | 24 | 0.693 | 0.451 |
| 0.030 | 60 | 0.976 | 0.465 |
| 0.030 | 103 | 0.999 | 0.470 |
| 0.040 | 24 | 0.919 | 0.777 |
| 0.040 | 60 | 1.000 | 0.900 |
| 0.040 | 103 | 1.000 | 0.939 |
| 0.050 | 24 | 0.988 | 0.935 |
| 0.050 | 60 | 1.000 | 0.996 |
| 0.050 | 103 | 1.000 | 1.000 |
| 0.060 | 24 | 1.000 | 0.996 |
| 0.060 | 60 | 1.000 | 1.000 |
| 0.060 | 103 | 1.000 | 1.000 |
| 0.080 | 24 | 1.000 | 1.000 |
| 0.080 | 60 | 1.000 | 1.000 |
| 0.080 | 103 | 1.000 | 1.000 |
| 0.100 | 24 | 1.000 | 1.000 |
| 0.100 | 60 | 1.000 | 1.000 |
| 0.100 | 103 | 1.000 | 1.000 |

## One storm

Forecasts beside measurements.

Cluster 32 (severe): the severe or extreme storm whose gain is closest to the median of such storms.
