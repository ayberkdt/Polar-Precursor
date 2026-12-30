# EXPLORATORY. Secondary analyses of kesif_20261230_1738

Everything here is secondary. Gains are relative reductions of the RMSE of ln density; 0.05 means 5 percent. Intervals resample storm clusters.

## The research questions

Each has one measure and one rule, written down before the confirmatory run (plans/19). An answer from an exploratory run is a reason to test, not a finding.

| question | measure | value | ci_low | ci_high | n_storms | rule | answer |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 Value: how much better are forecasts with polar passes? | M over B3 | 0.107 | 0.075 | 0.144 | 24 | at least 3%, interval above zero, p < 0.05 | better |
| 2 Specificity: how much of it is specific to the polar cap? | Mc over B3c | 0.019 | 0.008 | 0.028 | 24 | at least 3%, interval above zero, p < 0.05; a small share if the interval starts above 1% | less than 3% |
| 3 Lead: does the polar cap run ahead, or do all latitudes share a state? | Mc over B3c, (150-195 min minus 60-105 min), pole to equator minus equator to pole | 0.040 | 0.023 | 0.055 | 24 | interval above zero | the polar cap leads |
| 4 Instrument: does it survive polar passes of another satellite? | Mo over B3c |  |  |  | 0 | interval above zero | not run |
| 5 Missed energy: how much is left once ground measures of the energy are known? | (Mg over B3g) as a share of (Mc over B3c) | 0.676 | 0.354 | 0.990 | 24 | interval above two thirds | not decided |

## Against other models

Does the polar block still help a stronger or a different baseline, and how do the published models do?

Clark-West asks whether the larger model knows anything more at all. In synthetic worlds without any transfer from the polar cap it says yes too (the polar cap shows how the thermosphere answers its drivers), so it is listed and decides nothing.

`added.csv`

| baseline | with_polar | n_storms | rmse_baseline | relative_rmse_reduction | ci_low | ci_high | p_raw | p_holm | p_diebold_mariano | p_clark_west |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B3 | M | 24 | 0.094 | 0.107 | 0.075 | 0.144 | < 0.001 | 0.001 | < 0.001 | < 0.001 |
| B3m | Mm | 24 | 0.086 | 0.036 | 0.024 | 0.047 | < 0.001 | 0.001 | < 0.001 | < 0.001 |
| B3n | Mn | 24 | 0.090 | 0.113 | 0.082 | 0.141 | < 0.001 | 0.001 | < 0.001 | < 0.001 |
| B3c | Mc | 24 | 0.078 | 0.019 | 0.008 | 0.028 | < 0.001 | 0.001 | 0.003 | < 0.001 |
| B3a | Ma | 24 | 0.090 | 0.079 | 0.058 | 0.100 | < 0.001 | 0.001 | < 0.001 | < 0.001 |
| B3h | Mh | 24 | 0.092 | 0.092 | 0.067 | 0.116 | < 0.001 | 0.001 | < 0.001 | < 0.001 |
| B3e | Me | 24 | 0.085 | 0.085 | 0.063 | 0.111 | < 0.001 | 0.001 | < 0.001 | < 0.001 |
| B3g | Mg | 24 | 0.077 | 0.013 | 0.004 | 0.021 | 0.002 | 0.005 | 0.007 | < 0.001 |
| B3x | Mx | 24 | 0.073 | 0.009 | 0.001 | 0.018 | 0.011 | 0.023 | 0.027 | < 0.001 |
| B2 | B2p | 24 | 0.118 | 0.200 | 0.178 | 0.218 | < 0.001 | 0.001 | < 0.001 | < 0.001 |
| B3 trees | M trees | 24 | 0.095 | 0.082 | 0.045 | 0.118 | < 0.001 | 0.001 | 0.001 | < 0.001 |
| B3m trees | Mm trees | 24 | 0.089 | 0.017 | -0.008 | 0.041 | 0.089 | 0.089 | 0.097 | < 0.001 |

`remaining.csv`

| n_storms | gain_over_B3c | gain_over_B3g | share_left | ci_low | ci_high |
| --- | --- | --- | --- | --- | --- |
| 24 | 0.019 | 0.013 | 0.676 | 0.354 | 0.990 |

`models.csv`

| model | kind | share_of_rows | n_storms | rmse | gain_over_B3 | gain_over_B3_low | gain_over_B3_high | M_gain_over_it | M_gain_over_it_low | M_gain_over_it_high | correlation | mu_o_over_m | sigma_percent |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Mx | ladder | 1.000 | 24 | 0.073 | 0.225 | 0.176 | 0.268 | -0.153 | -0.184 | -0.115 | 0.964 | 1.000 | 7.665 |
| B3x | ladder | 1.000 | 24 | 0.073 | 0.218 | 0.170 | 0.261 | -0.142 | -0.174 | -0.105 | 0.964 | 0.999 | 7.726 |
| Mg | ladder | 1.000 | 24 | 0.076 | 0.185 | 0.146 | 0.226 | -0.096 | -0.116 | -0.076 | 0.961 | 1.001 | 7.970 |
| Mc | ladder | 1.000 | 24 | 0.077 | 0.181 | 0.145 | 0.219 | -0.090 | -0.107 | -0.072 | 0.961 | 1.000 | 8.013 |
| Me | ladder | 1.000 | 24 | 0.077 | 0.175 | 0.128 | 0.220 | -0.084 | -0.107 | -0.055 | 0.960 | 0.999 | 8.136 |
| B3g | ladder | 1.000 | 24 | 0.077 | 0.175 | 0.136 | 0.216 | -0.082 | -0.104 | -0.060 | 0.960 | 1.000 | 8.069 |
| B3c | ladder | 1.000 | 24 | 0.078 | 0.165 | 0.131 | 0.205 | -0.070 | -0.091 | -0.049 | 0.960 | 1.000 | 8.158 |
| Mn | ladder | 1.000 | 24 | 0.079 | 0.154 | 0.116 | 0.191 | -0.056 | -0.074 | -0.036 | 0.958 | 1.000 | 8.355 |
| Mm | ladder | 1.000 | 24 | 0.083 | 0.121 | 0.086 | 0.162 | -0.016 | -0.026 | -0.007 | 0.956 | 0.999 | 8.568 |
| Ma | ladder | 1.000 | 24 | 0.083 | 0.113 | 0.076 | 0.152 | -0.007 | -0.015 | 0.001 | 0.954 | 1.001 | 8.672 |
| Mh | ladder | 1.000 | 24 | 0.084 | 0.107 | 0.075 | 0.146 | -0.001 | -0.006 | 0.005 | 0.954 | 1.000 | 8.747 |
| M | ladder | 1.000 | 24 | 0.084 | 0.107 | 0.075 | 0.144 | 0.000 |  |  | 0.954 | 1.000 | 8.758 |
| B3e | ladder | 1.000 | 24 | 0.085 | 0.099 | 0.063 | 0.129 | 0.009 | -0.017 | 0.036 | 0.952 | 0.997 | 8.933 |
| B3m | ladder | 1.000 | 24 | 0.086 | 0.088 | 0.055 | 0.129 | 0.020 | 0.004 | 0.035 | 0.952 | 0.998 | 8.898 |
| B3k | measured indices | 1.000 | 24 | 0.087 | 0.072 | 0.050 | 0.094 | 0.037 | 0.004 | 0.069 | 0.949 | 1.000 | 9.142 |
| Mm trees | trees | 1.000 | 24 | 0.088 | 0.067 | 0.012 | 0.115 | 0.043 | -0.022 | 0.107 | 0.945 | 0.994 | 9.704 |
| M trees | trees | 1.000 | 24 | 0.088 | 0.066 | 0.018 | 0.110 | 0.043 | -0.017 | 0.103 | 0.945 | 0.995 | 9.675 |
| B3m trees | trees | 1.000 | 24 | 0.089 | 0.051 | 0.006 | 0.091 | 0.059 | 0.003 | 0.115 | 0.944 | 0.993 | 9.770 |
| B3n | ladder | 1.000 | 24 | 0.090 | 0.046 | 0.022 | 0.072 | 0.064 | 0.033 | 0.091 | 0.945 | 1.000 | 9.554 |
| B3a | ladder | 1.000 | 24 | 0.090 | 0.037 | 0.012 | 0.063 | 0.073 | 0.053 | 0.093 | 0.945 | 1.000 | 9.542 |
| B3h | ladder | 1.000 | 24 | 0.092 | 0.017 | -0.004 | 0.041 | 0.092 | 0.066 | 0.115 | 0.943 | 0.998 | 9.730 |
| B3 | ladder | 1.000 | 24 | 0.094 | 0.000 |  |  | 0.107 | 0.075 | 0.144 | 0.940 | 0.999 | 10.006 |
| B2p | ladder | 1.000 | 24 | 0.094 | -0.003 | -0.054 | 0.059 | 0.109 | 0.080 | 0.133 | 0.941 | 1.000 | 9.900 |
| B3 trees | trees | 1.000 | 24 | 0.095 | -0.017 | -0.070 | 0.031 | 0.122 | 0.060 | 0.186 | 0.935 | 0.996 | 10.490 |
| Liu et al. 2010, recalibrated | published | 0.998 | 24 | 0.101 | -0.097 | -0.174 | -0.027 | 0.177 | 0.121 | 0.226 | 0.936 | 1.001 | 10.461 |
| B2 | ladder | 1.000 | 24 | 0.118 | -0.253 | -0.320 | -0.175 | 0.287 | 0.257 | 0.314 | 0.907 | 0.999 | 12.455 |
| NRLMSIS 2.1, recalibrated | published | 1.000 | 24 | 0.119 | -0.264 | -0.336 | -0.173 | 0.293 | 0.257 | 0.323 | 0.913 | 1.003 | 12.431 |
| JB2008, recalibrated | published | 1.000 | 24 | 0.123 | -0.315 | -0.391 | -0.216 | 0.321 | 0.284 | 0.349 | 0.904 | 1.004 | 12.935 |
| B1 | ladder | 1.000 | 24 | 0.124 | -0.320 | -0.400 | -0.220 | 0.323 | 0.285 | 0.354 | 0.903 | 1.004 | 13.039 |
| D | ladder | 1.000 | 24 | 0.183 | -0.955 | -1.259 | -0.672 | 0.543 | 0.455 | 0.615 | 0.710 | 0.988 | 22.212 |
| Db | ladder | 1.000 | 24 | 0.193 | -1.055 | -1.320 | -0.780 | 0.565 | 0.486 | 0.628 | 0.675 | 0.995 | 23.581 |
| NRLMSIS 2.1, measured indices | measured indices | 1.000 | 24 | 0.209 | -1.232 | -1.590 | -0.880 | 0.600 | 0.515 | 0.663 | 0.680 | 0.903 | 23.029 |
| NRLMSIS 2.1 | published | 1.000 | 24 | 0.210 | -1.241 | -1.606 | -0.883 | 0.601 | 0.516 | 0.665 | 0.662 | 0.904 | 23.321 |
| JB2008, measured indices | measured indices | 1.000 | 24 | 0.232 | -1.472 | -1.809 | -1.147 | 0.639 | 0.586 | 0.679 | 0.792 | 0.855 | 20.652 |
| JB2008 | published | 1.000 | 24 | 0.246 | -1.620 | -1.950 | -1.305 | 0.659 | 0.616 | 0.694 | 0.741 | 0.861 | 23.248 |
| B0 | ladder | 1.000 | 24 | 0.297 | -2.167 | -2.514 | -1.825 | 0.718 | 0.687 | 0.743 |  | 1.098 | 32.148 |
| Liu et al. 2010 | published | 1.000 | 24 | 0.302 | -2.226 | -2.810 | -1.620 | 0.723 | 0.656 | 0.765 | 0.726 | 0.809 | 24.924 |
| Liu et al. 2010, measured indices | measured indices | 1.000 | 24 | 0.303 | -2.229 | -2.816 | -1.621 | 0.724 | 0.656 | 0.765 | 0.726 | 0.809 | 24.915 |

`model_set.csv`

| model | rmse | p_mcs | in_set |
| --- | --- | --- | --- |
| Mx | 0.073 | 1.000 | True |
| B3x | 0.073 | 0.033 | False |
| Mc | 0.077 | 0.015 | False |
| Mg | 0.076 | 0.015 | False |
| Me | 0.077 | 0.015 | False |
| B3g | 0.077 | 0.015 | False |
| B3c | 0.078 | 0.015 | False |
| Mn | 0.079 | 0.005 | False |
| Mm trees | 0.087 | 0.005 | False |
| M trees | 0.087 | 0.005 | False |
| Mm | 0.082 | 0.005 | False |
| B3e | 0.084 | 0.005 | False |
| Mh | 0.083 | 0.005 | False |
| Ma | 0.083 | 0.005 | False |
| B3m trees | 0.089 | 0.005 | False |
| M | 0.084 | 0.005 | False |
| B3m | 0.085 | 0.002 | False |
| B3 trees | 0.095 | 0.002 | False |
| B3n | 0.089 | 0.002 | False |
| Liu et al. 2010, recalibrated | 0.101 | 0.002 | False |
| B3h | 0.091 | 0.002 | False |
| B2p | 0.094 | 0.002 | False |
| B3a | 0.090 | 0.002 | False |
| B3 | 0.092 | 0.002 | False |
| B1 | 0.124 | 0.002 | False |
| NRLMSIS 2.1, recalibrated | 0.118 | 0.002 | False |
| JB2008, recalibrated | 0.123 | 0.002 | False |
| B2 | 0.117 | 0.002 | False |
| Liu et al. 2010 | 0.302 | 0.002 | False |
| D | 0.182 | 0.002 | False |
| NRLMSIS 2.1 | 0.210 | 0.002 | False |
| Db | 0.191 | 0.001 | False |
| JB2008 | 0.246 | < 0.001 | False |

`phases_sigma.csv`

| model | pre-storm | onset | main and recovery | post-storm | all |
| --- | --- | --- | --- | --- | --- |
| B1 | 8.123 | 13.281 | 15.722 | 8.000 | 14.990 |
| B3 | 6.412 | 9.274 | 11.526 | 7.601 | 10.971 |
| JB2008 | 10.775 | 19.979 | 25.763 | 19.316 | 24.829 |
| JB2008, measured indices | 9.110 | 17.501 | 22.121 | 17.247 | 21.261 |
| JB2008, recalibrated | 7.992 | 13.227 | 15.505 | 8.362 | 14.811 |
| Liu et al. 2010 | 5.696 | 17.290 | 19.304 | 15.719 | 18.672 |
| Liu et al. 2010, measured indices | 5.701 | 17.760 | 19.253 | 15.580 | 18.675 |
| Liu et al. 2010, recalibrated | 7.281 | 10.098 | 11.842 | 7.614 | 11.317 |
| M | 6.137 | 8.943 | 10.210 | 6.556 | 9.790 |
| NRLMSIS 2.1 | 7.132 | 13.557 | 24.544 | 17.150 | 23.189 |
| NRLMSIS 2.1, measured indices | 7.499 | 13.038 | 24.182 | 16.549 | 22.750 |
| NRLMSIS 2.1, recalibrated | 7.757 | 12.250 | 14.871 | 8.332 | 14.168 |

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
| Liu et al. 2010 | low | pre-storm | 120 | 1.024 | 7.746 |
| Liu et al. 2010 | low | onset | 351 | 0.986 | 14.699 |
| Liu et al. 2010 | low | main and recovery | 1935 | 0.998 | 20.044 |
| Liu et al. 2010 | low | post-storm | 142 | 0.944 | 15.636 |
| Liu et al. 2010 | low | all | 2548 | 0.994 | 18.761 |

## When and where

Storm phase, local time, hemisphere, season.

`conditions_h1.csv`

| question | level | baseline | with_polar | rows | n_storms | rmse_baseline | relative_rmse_reduction | ci_low | ci_high | p_raw | p_holm |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| storm clock | first 12 h after the minimum | B3 | M | 3576 | 24 | 0.110 | 0.124 | 0.079 | 0.175 | < 0.001 | 0.001 |
| storm clock | last 6 h before the minimum | B3 | M | 1511 | 24 | 0.124 | 0.152 | 0.043 | 0.274 | 0.002 | 0.003 |
| storm clock | later recovery | B3 | M | 8881 | 24 | 0.076 | 0.084 | 0.060 | 0.104 | < 0.001 | 0.001 |
| storm clock | more than 6 h before minimum SYM-H | B3 | M | 3113 | 23 | 0.113 | 0.045 | -0.010 | 0.099 | 0.056 | 0.056 |
| phase of Wang et al. 2026 | main and recovery | B3 | M | 8452 | 16 | 0.109 | 0.118 | 0.076 | 0.167 | < 0.001 | 0.001 |
| phase of Wang et al. 2026 | onset | B3 | M | 951 | 13 | 0.088 | 0.025 | -0.036 | 0.107 | 0.293 | 0.293 |
| phase of Wang et al. 2026 | post-storm | B3 | M | 702 | 10 | 0.075 | 0.137 | 0.097 | 0.162 | < 0.001 | 0.001 |
| storm class | moderate | B3 | M | 5382 | 10 | 0.073 | 0.078 | 0.067 | 0.093 | < 0.001 | < 0.001 |
| storm class | strong | B3 | M | 5283 | 8 | 0.101 | 0.090 | 0.057 | 0.112 | < 0.001 | < 0.001 |
| local time of the target | dawn 03-09 | B3 | M | 4899 | 14 | 0.101 | 0.062 | 0.022 | 0.096 | 0.002 | 0.002 |
| local time of the target | dusk 15-21 | B3 | M | 4926 | 14 | 0.106 | 0.140 | 0.057 | 0.181 | 0.001 | 0.002 |
| local time of the target | night 21-03 | B3 | M | 3660 | 13 | 0.100 | 0.132 | 0.075 | 0.185 | < 0.001 | 0.001 |
| local time of the target | noon 09-15 | B3 | M | 3596 | 13 | 0.084 | 0.122 | 0.038 | 0.210 | 0.001 | 0.002 |
| hemisphere of the pass | north | B3 | M | 8612 | 24 | 0.092 | 0.099 | 0.074 | 0.123 | < 0.001 | < 0.001 |
| hemisphere of the pass | south | B3 | M | 8469 | 24 | 0.095 | 0.115 | 0.073 | 0.164 | < 0.001 | < 0.001 |
| season at the pass | equinox | B3 | M | 11056 | 15 | 0.084 | 0.112 | 0.054 | 0.177 | < 0.001 | 0.001 |
| season at the pass | summer | B3 | M | 2998 | 10 | 0.105 | 0.098 | 0.066 | 0.119 | < 0.001 | 0.001 |
| season at the pass | winter | B3 | M | 3027 | 10 | 0.105 | 0.090 | 0.064 | 0.107 | < 0.001 | 0.001 |
| magnetic local time of the pass | dawn 03-09 | B3 | M | 3771 | 20 | 0.096 | 0.055 | -0.009 | 0.111 | 0.044 | 0.044 |
| magnetic local time of the pass | dusk 15-21 | B3 | M | 3631 | 21 | 0.095 | 0.130 | 0.076 | 0.189 | < 0.001 | 0.001 |
| magnetic local time of the pass | night 21-03 | B3 | M | 4891 | 20 | 0.087 | 0.081 | 0.039 | 0.113 | 0.002 | 0.003 |
| magnetic local time of the pass | noon 09-15 | B3 | M | 4788 | 20 | 0.095 | 0.116 | 0.067 | 0.175 | < 0.001 | 0.001 |
| pass through the cusp (10-14 MLT) | no | B3 | M | 7546 | 24 | 0.098 | 0.116 | 0.066 | 0.183 | < 0.001 | < 0.001 |
| pass through the cusp (10-14 MLT) | yes | B3 | M | 9535 | 24 | 0.092 | 0.100 | 0.078 | 0.121 | < 0.001 | < 0.001 |
| satellite | CHAMP | B3 | M | 17081 | 24 | 0.094 | 0.107 | 0.075 | 0.144 | < 0.001 | < 0.001 |
| orbit direction of the target | ascending | B3 | M | 8610 | 24 | 0.092 | 0.117 | 0.073 | 0.156 | < 0.001 | < 0.001 |
| orbit direction of the target | descending | B3 | M | 8471 | 24 | 0.096 | 0.097 | 0.057 | 0.141 | < 0.001 | < 0.001 |
| L1 coverage of the last 6 h | complete | B3 | M | 5947 | 24 | 0.092 | 0.092 | 0.057 | 0.123 | < 0.001 | < 0.001 |
| L1 coverage of the last 6 h | with gaps | B3 | M | 11134 | 24 | 0.095 | 0.117 | 0.068 | 0.174 | < 0.001 | < 0.001 |
| solar flux F10.7 | 100-150 | B3 | M | 5614 | 12 | 0.106 | 0.058 | -0.022 | 0.112 | 0.067 | 0.067 |
| solar flux F10.7 | above 150 | B3 | M | 9290 | 13 | 0.082 | 0.121 | 0.045 | 0.205 | < 0.001 | < 0.001 |

## How late may the data be

Gain against the delay between measurement and use.

`latency_h1.csv`

| situation | latency_min | median_age_of_polar_pass_h | baseline | candidate | rows | n_storms | rmse_baseline | rmse_candidate | relative_rmse_reduction | ci_low | ci_high |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| all density data | 0 | 0.000 | B3 | M | 17081 | 24 | 0.094 | 0.084 | 0.107 | 0.075 | 0.144 |
| all density data | 45 | 0.803 | B3 | M | 17081 | 24 | 0.101 | 0.091 | 0.095 | 0.072 | 0.120 |
| all density data | 90 | 1.544 | B3 | M | 17081 | 24 | 0.103 | 0.094 | 0.091 | 0.072 | 0.109 |
| all density data | 180 | 3.086 | B3 | M | 17081 | 24 | 0.112 | 0.104 | 0.070 | 0.054 | 0.084 |
| all density data | 360 | 6.169 | B3 | M | 17081 | 24 | 0.135 | 0.124 | 0.076 | 0.032 | 0.115 |
| all density data | 720 | 12.339 | B3 | M | 17081 | 24 | 0.168 | 0.166 | 0.010 | -0.009 | 0.027 |
| all density data | 1440 | 24.578 | B3 | M | 17081 | 24 | 0.184 | 0.186 | -0.012 | -0.021 | -0.003 |
| polar passes only | 0 | 0.000 | B3 | M | 17081 | 24 | 0.094 | 0.084 | 0.107 | 0.075 | 0.144 |
| polar passes only | 45 | 0.803 | B3 | M | 17081 | 24 | 0.094 | 0.086 | 0.082 | 0.058 | 0.115 |
| polar passes only | 90 | 1.544 | B3 | M | 17081 | 24 | 0.094 | 0.087 | 0.070 | 0.046 | 0.103 |
| polar passes only | 180 | 3.086 | B3 | M | 17081 | 24 | 0.094 | 0.094 | 0.003 | -0.010 | 0.014 |
| polar passes only | 360 | 6.169 | B3 | M | 17081 | 24 | 0.094 | 0.093 | 0.011 | -0.004 | 0.028 |
| polar passes only | 720 | 12.339 | B3 | M | 17081 | 24 | 0.094 | 0.093 | 0.010 | -0.003 | 0.025 |
| polar passes only | 1440 | 24.578 | B3 | M | 17081 | 24 | 0.094 | 0.094 | -0.003 | -0.005 | -0.002 |

## Polar passes of the other satellite

Thermosphere or instrument?

Needs two satellites in the pool with enough common storms; not run.

## Travel time

How long after a surprise in the polar cap does it appear near the equator?

The two surprises agree best 3.0 h [2.2, 3.0] after the polar pass, r = 0.35; at the opposite lag r = 0.20.
Not a measured speed. Synthetic years in which nothing travels can peak at the same lag, because the polar cap answers the drivers sooner and the regression leaves part of that answer behind (plans/19).

`travel_time.csv`

| lag_h | lag_ci_low | lag_ci_high | speed_m_s | slowest_m_s | fastest_m_s | correlation | correlation_at_minus_lag |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 3.000 | 2.250 | 3.000 | 490.741 | 490.741 | 654.321 | 0.352 | 0.202 |

## Ahead, or together?

Does the polar cap run ahead of the low latitudes, or do all latitudes share a state?

A state that all latitudes share helps both ways, most at the shortest lead time. A polar cap that runs ahead helps the low latitudes only, and only once its lead has passed. The last row of each pair in `timing.csv` is zero in the first case and positive in the second.

`timing.csv`

| baseline | with_polar | direction | n_storms | 150-195_min_gain | 150-195_min_ci_low | 150-195_min_ci_high | 60-105_min_gain | 60-105_min_ci_low | 60-105_min_ci_high | difference | ci_low | ci_high | p_one_sided |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B3 | M | pole to equator | 24 | 0.141 | 0.098 | 0.186 | 0.114 | 0.073 | 0.155 | 0.027 | 0.008 | 0.044 | 0.002 |
| B3 | M | equator to pole | 24 | 0.042 | 0.022 | 0.063 | 0.060 | 0.040 | 0.081 | -0.018 | -0.031 | -0.005 | 0.997 |
| B3 | M | pole to equator minus equator to pole | 24 |  |  |  |  |  |  | 0.045 | 0.021 | 0.066 | < 0.001 |
| B3c | Mc | pole to equator | 24 | 0.032 | 0.013 | 0.047 | 0.003 | -0.004 | 0.010 | 0.029 | 0.015 | 0.040 | < 0.001 |
| B3c | Mc | equator to pole | 24 | 0.011 | 0.004 | 0.018 | 0.023 | 0.015 | 0.029 | -0.012 | -0.020 | -0.004 | 0.998 |
| B3c | Mc | pole to equator minus equator to pole | 24 |  |  |  |  |  |  | 0.040 | 0.023 | 0.055 | < 0.001 |

`direction.csv`

| baseline | with_polar | n_storms | pole_to_equator_gain | pole_to_equator_ci_low | pole_to_equator_ci_high | equator_to_pole_gain | equator_to_pole_ci_low | equator_to_pole_ci_high | difference | ci_low | ci_high | p_one_sided |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B3 | M | 24 | 0.107 | 0.075 | 0.144 | 0.030 | 0.011 | 0.051 | 0.077 | 0.037 | 0.112 | < 0.001 |
| B3c | Mc | 24 | 0.019 | 0.008 | 0.028 | 0.004 | -0.003 | 0.011 | 0.015 | 0.004 | 0.026 | 0.004 |

## Which latitude tells the future?

Eight more measurements from one latitude: from which one, for which lead time?

Eight added segments per candidate, the same passes, one model per lead time. Order in time, not travel: a high latitude that answers hidden energy at once and a low one that answers it hours later look the same (plans/19).

`latitudes.csv`

| direction | source_deg | lead_bin | n_storms | rmse_base | relative_rmse_reduction | ci_low | ci_high |
| --- | --- | --- | --- | --- | --- | --- | --- |
| pole to equator | 30-40 | 60-105 | 24 | 0.056 | 0.062 | 0.033 | 0.088 |
| pole to equator | 40-55 | 60-105 | 24 | 0.056 | 0.101 | 0.063 | 0.134 |
| pole to equator | 55-63 | 60-105 | 24 | 0.056 | 0.094 | 0.051 | 0.131 |
| pole to equator | > 63 | 60-105 | 24 | 0.056 | 0.081 | 0.048 | 0.109 |
| pole to equator | 30-40 | 105-150 | 24 | 0.081 | 0.071 | 0.035 | 0.103 |
| pole to equator | 40-55 | 105-150 | 24 | 0.081 | 0.117 | 0.073 | 0.159 |
| pole to equator | 55-63 | 105-150 | 24 | 0.081 | 0.125 | 0.075 | 0.172 |
| pole to equator | > 63 | 105-150 | 24 | 0.081 | 0.120 | 0.081 | 0.154 |
| pole to equator | 30-40 | 150-195 | 24 | 0.082 | 0.058 | 0.028 | 0.087 |
| pole to equator | 40-55 | 150-195 | 24 | 0.082 | 0.119 | 0.075 | 0.158 |
| pole to equator | 55-63 | 150-195 | 24 | 0.082 | 0.132 | 0.083 | 0.177 |
| pole to equator | > 63 | 150-195 | 24 | 0.082 | 0.135 | 0.090 | 0.174 |
| pole to equator | 30-40 | 195-240 | 24 | 0.094 | 0.042 | 0.017 | 0.067 |
| pole to equator | 40-55 | 195-240 | 24 | 0.094 | 0.094 | 0.055 | 0.131 |
| pole to equator | 55-63 | 195-240 | 24 | 0.094 | 0.113 | 0.071 | 0.151 |
| pole to equator | > 63 | 195-240 | 24 | 0.094 | 0.126 | 0.090 | 0.154 |
| pole to equator | 30-40 | 240-270 | 24 | 0.101 | 0.027 | 0.007 | 0.044 |
| pole to equator | 40-55 | 240-270 | 24 | 0.101 | 0.068 | 0.030 | 0.106 |
| pole to equator | 55-63 | 240-270 | 24 | 0.101 | 0.090 | 0.050 | 0.130 |
| pole to equator | > 63 | 240-270 | 24 | 0.101 | 0.100 | 0.061 | 0.133 |
| equator to pole | 55-63 | 60-105 | 24 | 0.114 | -0.002 | -0.014 | 0.010 |
| equator to pole | 40-55 | 60-105 | 24 | 0.114 | 0.004 | -0.009 | 0.017 |
| equator to pole | 30-40 | 60-105 | 24 | 0.114 | 0.025 | 0.013 | 0.037 |
| equator to pole | < 30 | 60-105 | 24 | 0.114 | 0.046 | 0.033 | 0.059 |
| equator to pole | 55-63 | 105-150 | 24 | 0.147 | 0.000 | -0.014 | 0.015 |
| equator to pole | 40-55 | 105-150 | 24 | 0.147 | 0.007 | -0.007 | 0.023 |
| equator to pole | 30-40 | 105-150 | 24 | 0.147 | 0.019 | 0.002 | 0.033 |
| equator to pole | < 30 | 105-150 | 24 | 0.147 | 0.028 | 0.012 | 0.044 |
| equator to pole | 55-63 | 150-195 | 24 | 0.150 | -0.002 | -0.011 | 0.009 |
| equator to pole | 40-55 | 150-195 | 24 | 0.150 | 0.004 | -0.008 | 0.017 |
| equator to pole | 30-40 | 150-195 | 24 | 0.150 | 0.008 | -0.004 | 0.020 |
| equator to pole | < 30 | 150-195 | 24 | 0.150 | 0.021 | 0.010 | 0.032 |
| equator to pole | 55-63 | 195-240 | 24 | 0.162 | -0.007 | -0.021 | 0.011 |
| equator to pole | 40-55 | 195-240 | 24 | 0.162 | -0.001 | -0.015 | 0.017 |
| equator to pole | 30-40 | 195-240 | 24 | 0.162 | 0.010 | -0.003 | 0.023 |
| equator to pole | < 30 | 195-240 | 24 | 0.162 | 0.018 | 0.003 | 0.034 |
| equator to pole | 55-63 | 240-270 | 24 | 0.165 | -0.009 | -0.028 | 0.014 |
| equator to pole | 40-55 | 240-270 | 24 | 0.165 | 0.001 | -0.017 | 0.022 |
| equator to pole | 30-40 | 240-270 | 24 | 0.165 | 0.003 | -0.013 | 0.021 |
| equator to pole | < 30 | 240-270 | 24 | 0.165 | 0.013 | -0.000 | 0.027 |

`latitudes_shift.csv`

| direction | measure | lead_bin | difference | ci_low | ci_high |
| --- | --- | --- | --- | --- | --- |
| pole to equator | > 63 minus 40-55 | 60-105 | -0.020 | -0.041 | -0.002 |
| pole to equator | > 63 minus 40-55 | 105-150 | 0.002 | -0.019 | 0.023 |
| pole to equator | > 63 minus 40-55 | 150-195 | 0.016 | -0.006 | 0.038 |
| pole to equator | > 63 minus 40-55 | 195-240 | 0.031 | 0.011 | 0.053 |
| pole to equator | > 63 minus 40-55 | 240-270 | 0.032 | 0.012 | 0.052 |
| pole to equator | > 63 minus 40-55 | 150-195 minus 60-105 | 0.037 | 0.021 | 0.051 |
| equator to pole | < 30 minus 40-55 | 60-105 | 0.042 | 0.024 | 0.060 |
| equator to pole | < 30 minus 40-55 | 105-150 | 0.021 | -0.001 | 0.041 |
| equator to pole | < 30 minus 40-55 | 150-195 | 0.018 | 0.003 | 0.031 |
| equator to pole | < 30 minus 40-55 | 195-240 | 0.019 | -0.002 | 0.039 |
| equator to pole | < 30 minus 40-55 | 240-270 | 0.012 | -0.009 | 0.033 |
| equator to pole | < 30 minus 40-55 | 150-195 minus 60-105 | -0.024 | -0.044 | -0.004 |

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
| CHAMP | B0 | 4.500 | 3502 | 24 | 28.582 | -1.142 | -3.066 | -0.427 | 12.913 | 44.668 | 354.638 |
| CHAMP | B1 | 4.500 | 3502 | 24 | 10.035 | 0.220 | -0.461 | 0.496 | 4.701 | 16.262 | 129.109 |
| CHAMP | B3 | 4.500 | 3502 | 24 | 7.452 | 0.000 | 0.000 | 0.000 | 6.029 | 20.856 | 165.581 |
| CHAMP | M | 4.500 | 3502 | 24 | 6.263 | 0.495 | 0.132 | 0.631 | 3.042 | 10.524 | 83.552 |
| both | B0 | 4.500 | 3502 | 24 | 28.582 | -1.142 | -3.049 | -0.420 | 12.913 | 44.668 | 354.638 |
| both | B1 | 4.500 | 3502 | 24 | 10.035 | 0.220 | -0.461 | 0.497 | 4.701 | 16.262 | 129.109 |
| both | B3 | 4.500 | 3502 | 24 | 7.452 | 0.000 | 0.000 | 0.000 | 6.029 | 20.856 | 165.581 |
| both | M | 4.500 | 3502 | 24 | 6.263 | 0.495 | 0.131 | 0.630 | 3.042 | 10.524 | 83.552 |

## Forecast intervals

Coverage for a new storm, and the width it takes.

`intervals.csv`

| model | nominal | coverage | mean_width | interval_score | worst_decile | naive_coverage | n_storms | width_vs_B3 | density_factor |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B1 | 0.500 | 0.524 | 0.129 | 0.286 | 0.338 | 0.485 | 24 | 0.206 | 1.066 |
| B1 | 0.800 | 0.834 | 0.298 | 0.442 | 0.676 | 0.786 | 24 | 0.301 | 1.161 |
| B1 | 0.900 | 0.938 | 0.458 | 0.580 | 0.861 | 0.895 | 24 | 0.327 | 1.257 |
| B3 | 0.500 | 0.522 | 0.107 | 0.222 | 0.356 | 0.495 | 24 | 0.000 | 1.055 |
| B3 | 0.800 | 0.833 | 0.229 | 0.335 | 0.689 | 0.796 | 24 | 0.000 | 1.121 |
| B3 | 0.900 | 0.938 | 0.345 | 0.435 | 0.862 | 0.898 | 24 | 0.000 | 1.188 |
| M | 0.500 | 0.522 | 0.099 | 0.201 | 0.376 | 0.499 | 24 | -0.071 | 1.051 |
| M | 0.800 | 0.834 | 0.208 | 0.299 | 0.717 | 0.795 | 24 | -0.094 | 1.109 |
| M | 0.900 | 0.938 | 0.308 | 0.386 | 0.864 | 0.897 | 24 | -0.108 | 1.167 |
| Mc | 0.500 | 0.522 | 0.092 | 0.185 | 0.380 | 0.501 | 24 | -0.137 | 1.047 |
| Mc | 0.800 | 0.833 | 0.193 | 0.274 | 0.695 | 0.796 | 24 | -0.159 | 1.101 |
| Mc | 0.900 | 0.938 | 0.284 | 0.351 | 0.858 | 0.897 | 24 | -0.178 | 1.152 |

## Other choices

The comparison under other defensible analyses.

`choices_summary.csv`

| baseline | with_polar | analyses | median | lowest | highest | share_positive | share_interval_above_zero | share_above_3_percent | set |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B3 | M | 17 | 0.107 | 0.044 | 0.137 | 1.000 | 1.000 | 1.000 | one change |
| B3m | Mm | 17 | 0.036 | 0.017 | 0.045 | 1.000 | 1.000 | 0.882 | one change |
| B3c | Mc | 17 | 0.019 | 0.008 | 0.031 | 1.000 | 0.941 | 0.059 | one change |
| B3 | M | 144 | 0.100 | 0.068 | 0.138 | 1.000 | 1.000 | 1.000 | all combinations |
| B3c | Mc | 144 | 0.019 | -0.012 | 0.043 | 0.938 | 0.646 | 0.181 | all combinations |

## Null tests

Five ways to make a world without a gain.

The registered test is the first of each block; the others ask whether it depends on how the null world is made. In the second, every storm keeps the polar passes that its own drivers and history lead one to expect; only the unexpected part changes places.

`nulls.csv`

| baseline | with_polar | observed | test | null_mean | null_sd | resamples | p_one_sided |
| --- | --- | --- | --- | --- | --- | --- | --- |
| B3 | M | 0.107 | whole storms exchanged, penalties kept | -0.002 | 0.003 | 999 | 0.001 |
| B3 | M | 0.107 | only the unexpected part exchanged (conditional) | -0.001 | 0.004 | 999 | 0.001 |
| B3 | M | 0.107 | whole storms exchanged, penalties tuned again | -0.002 | 0.003 | 99 | 0.010 |
| B3 | M | 0.107 | random sign per storm (wild cluster) | -0.001 | 0.018 | 99 | 0.010 |
| B3 | M | 0.107 | t-test of the loss difference (Diebold-Mariano) |  |  | 0 | < 0.001 |
| B3 | M | 0.107 | t-test for nested models (Clark-West) |  |  | 0 | < 0.001 |
| B3c | Mc | 0.019 | whole storms exchanged, penalties kept | -0.003 | 0.002 | 999 | 0.001 |
| B3c | Mc | 0.019 | only the unexpected part exchanged (conditional) | -0.002 | 0.002 | 999 | 0.001 |
| B3c | Mc | 0.019 | whole storms exchanged, penalties tuned again | -0.003 | 0.002 | 99 | 0.010 |
| B3c | Mc | 0.019 | random sign per storm (wild cluster) | -0.002 | 0.004 | 99 | 0.010 |
| B3c | Mc | 0.019 | t-test of the loss difference (Diebold-Mariano) |  |  | 0 | 0.003 |
| B3c | Mc | 0.019 | t-test for nested models (Clark-West) |  |  | 0 | < 0.001 |

## Signals of known size

What gain does a polar signal of a given size produce?

`injection.csv`

| share_added | sd_added | baseline | with_polar | relative_rmse_reduction | ci_low | ci_high |
| --- | --- | --- | --- | --- | --- | --- |
| 0.000 | 0.000 | B3 | M | 0.107 | 0.075 | 0.143 |
| 0.000 | 0.000 | B3c | Mc | 0.019 | 0.009 | 0.028 |
| 0.100 | 0.013 | B3 | M | 0.128 | 0.095 | 0.165 |
| 0.100 | 0.013 | B3c | Mc | 0.032 | 0.019 | 0.044 |
| 0.200 | 0.025 | B3 | M | 0.150 | 0.115 | 0.188 |
| 0.200 | 0.025 | B3c | Mc | 0.047 | 0.031 | 0.061 |
| 0.400 | 0.050 | B3 | M | 0.184 | 0.153 | 0.219 |
| 0.400 | 0.050 | B3c | Mc | 0.076 | 0.057 | 0.092 |
| 0.800 | 0.100 | B3 | M | 0.221 | 0.193 | 0.254 |
| 0.800 | 0.100 | B3c | Mc | 0.116 | 0.095 | 0.133 |

## Power

Chance that the rule says supported.

`power.csv`

| true_gain | n_storms | share_interval_above_zero | share_supported |
| --- | --- | --- | --- |
| 0.000 | 24 | 0.006 | 0.006 |
| 0.000 | 60 | 0.013 | 0.012 |
| 0.000 | 103 | 0.012 | 0.005 |
| 0.010 | 24 | 0.027 | 0.024 |
| 0.010 | 60 | 0.069 | 0.054 |
| 0.010 | 103 | 0.144 | 0.026 |
| 0.020 | 24 | 0.126 | 0.105 |
| 0.020 | 60 | 0.340 | 0.211 |
| 0.020 | 103 | 0.576 | 0.139 |
| 0.030 | 24 | 0.351 | 0.293 |
| 0.030 | 60 | 0.792 | 0.461 |
| 0.030 | 103 | 0.953 | 0.495 |
| 0.040 | 24 | 0.721 | 0.542 |
| 0.040 | 60 | 0.989 | 0.775 |
| 0.040 | 103 | 0.999 | 0.844 |
| 0.050 | 24 | 0.930 | 0.797 |
| 0.050 | 60 | 1.000 | 0.945 |
| 0.050 | 103 | 1.000 | 0.993 |
| 0.060 | 24 | 0.995 | 0.945 |
| 0.060 | 60 | 1.000 | 0.999 |
| 0.060 | 103 | 1.000 | 1.000 |
| 0.080 | 24 | 1.000 | 1.000 |
| 0.080 | 60 | 1.000 | 1.000 |
| 0.080 | 103 | 1.000 | 1.000 |
| 0.100 | 24 | 1.000 | 1.000 |
| 0.100 | 60 | 1.000 | 1.000 |
| 0.100 | 103 | 1.000 | 1.000 |

## One storm

Forecasts beside measurements.

Cluster 30 (severe): the severe or extreme storm whose gain is closest to the median of such storms.
