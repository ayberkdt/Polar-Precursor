# EXPLORATORY. CHAMP over NRLMSIS 2.1, storm mode, 30 storms of 2001-2005, exploratory

Surprise: ln(measured / modelled), arcs of thirty degrees, the two halves of the orbit in the place of two satellites. Variances in ln density; intervals from the storms.

Mean surprise taken out: -0.062. Of what is shared, 80% is the same everywhere.

## Reach

| kind | name | value | ci_low | ci_high |
| --- | --- | --- | --- | --- |
| all | everywhere | 0.03215 | 0.02044 | 0.05056 |
| all | hours_everywhere | 92.5 | 49.67 | 172.2 |
| all | weather | 0.005467 | 0.004449 | 0.006719 |
| all | hours | 3.033 | 1.888 | 4.873 |
| all | degrees | 34.61 | 23.53 | 50.91 |
| all | pattern | 0.00272 | 0.001981 | 0.003735 |
| all | own | 0.0005656 | 5.873e-05 | 0.005448 |
| all | noise | 0.001739 | 0.0009648 | 0.003133 |
| strong | everywhere | 0.03453 | 0.01572 | 0.07588 |
| strong | hours_everywhere | 72.88 | 28.68 | 185.2 |
| strong | weather | 0.006367 | 0.00432 | 0.009383 |
| strong | hours | 4.385 | 2.694 | 7.137 |
| strong | degrees | 49.88 | 29.45 | 84.49 |
| strong | pattern | 0.003085 | 0.001902 | 0.005005 |
| strong | own | 0.0002446 | 1.538e-08 | 3.892 |
| strong | noise | 0.002773 | 0.001749 | 0.004397 |
| weaker | everywhere | 0.02987 | 0.01898 | 0.04701 |
| weaker | hours_everywhere | 151.7 | 77.45 | 297.1 |
| weaker | weather | 0.005645 | 0.004086 | 0.007798 |
| weaker | hours | 1.889 | 1.364 | 2.617 |
| weaker | degrees | 20.4 | 14.52 | 28.66 |
| weaker | pattern | 0.002316 | 0.001472 | 0.003645 |
| weaker | own | 0.0008819 | 0.0002404 | 0.003235 |

## Strong storms over the others

| name | over | ratio | ci_low | ci_high | answer |
| --- | --- | --- | --- | --- | --- |
| hours_everywhere | strong / weaker | 0.48 | 0.15 | 1.52 | not decided |
| hours | strong / weaker | 2.32 | 1.29 | 4.17 | larger in strong |
| degrees | strong / weaker | 2.44 | 1.31 | 4.58 | larger in strong |

## One half of the orbit forecast from the other, in storms that the fit did not see

| lead_h | met_over_promised | ci_low | ci_high | answer | gain | gain_low | gain_high | events | rows |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | 1.070 | 0.964 | 1.175 | not decided | 0.387 | 0.286 | 0.465 | 30 | 8057 |
| 3 | 1.079 | 0.971 | 1.187 | not decided | 0.340 | 0.230 | 0.427 | 30 | 7612 |
| 6 | 1.107 | 0.984 | 1.231 | not decided | 0.288 | 0.164 | 0.387 | 30 | 7163 |
| 12 | 1.160 | 1.013 | 1.317 | not decided | 0.192 | 0.038 | 0.315 | 30 | 6272 |

## Density error anywhere (ln), by planes and by the age of the newest data in hours

Holds as far as the covariance holds. 0 planes: no measurement. inf: everything known.

| planes | 0.0 | 1.5 | 3.0 | 6.0 | 12.0 | 24.0 |
| --- | --- | --- | --- | --- | --- | --- |
| 0.000 | 0.201 | 0.201 | 0.201 | 0.201 | 0.201 | 0.201 |
| 1.000 | 0.088 | 0.098 | 0.104 | 0.114 | 0.128 | 0.147 |
| 2.000 | 0.078 | 0.091 | 0.099 | 0.110 | 0.125 | 0.145 |
| 3.000 | 0.072 | 0.088 | 0.096 | 0.108 | 0.123 | 0.144 |
| 4.000 | 0.069 | 0.086 | 0.095 | 0.107 | 0.122 | 0.143 |
| 6.000 | 0.064 | 0.083 | 0.093 | 0.106 | 0.122 | 0.143 |
| inf | 0.000 | 0.067 | 0.082 | 0.096 | 0.113 | 0.136 |

| planes | as_good_as_one_after_h |
| --- | --- |
| 2.00 | 1.19 |
| 3.00 | 1.58 |
| 4.00 | 1.89 |
| 6.00 | 2.21 |
