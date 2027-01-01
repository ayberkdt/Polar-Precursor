# EXPLORATORY. CHAMP over NRLMSIS 2.1, storm mode, 30 storms of 2001-2005, places fixed to the ground, exploratory

Surprise: ln(measured / modelled), arcs of thirty degrees, the two halves of the orbit in the place of two satellites. Variances in ln density; intervals from the storms.

Mean surprise taken out: -0.056. Of what is shared, 71% is the same everywhere. Log likelihood of the fit to all storms: 12098.5.

## Reach

| kind | name | value | ci_low | ci_high |
| --- | --- | --- | --- | --- |
| all | everywhere | 0.03061 | 0.01933 | 0.04849 |
| all | hours_everywhere | 88.23 | 43.86 | 177.5 |
| all | weather | 0.0106 | 0.008274 | 0.01358 |
| all | hours | 3.076 | 2.226 | 4.251 |
| all | degrees | 42.66 | 30.11 | 60.45 |
| all | pattern | 0.002112 | 0.001513 | 0.002948 |
| all | own | 0.000739 | 0.0004002 | 0.001365 |
| all | noise | 0.001 | 0.0001141 | 0.008775 |
| strong | everywhere | 0.0327 | 0.01484 | 0.07205 |
| strong | hours_everywhere | 61.88 | 22.08 | 173.4 |
| strong | weather | 0.01131 | 0.008233 | 0.01555 |
| strong | hours | 3.462 | 2.342 | 5.118 |
| strong | degrees | 46.11 | 26.77 | 79.44 |
| strong | pattern | 0.002128 | 0.001277 | 0.003545 |
| strong | own | 0.0006077 | 0.0001925 | 0.001919 |
| strong | noise | 0.002351 | 0.0006533 | 0.008461 |
| weaker | everywhere | 0.0287 | 0.01772 | 0.0465 |
| weaker | hours_everywhere | 182.8 | 74.16 | 450.8 |
| weaker | weather | 0.009747 | 0.007066 | 0.01345 |
| weaker | hours | 2.965 | 1.818 | 4.834 |
| weaker | degrees | 41.1 | 33.16 | 50.94 |
| weaker | pattern | 0.002064 | 0.001266 | 0.003364 |
| weaker | own | 0.0008308 | 0.0004068 | 0.001697 |

## Strong storms over the others

| name | over | ratio | ci_low | ci_high | answer |
| --- | --- | --- | --- | --- | --- |
| hours_everywhere | strong / weaker | 0.34 | 0.09 | 1.33 | not decided |
| hours | strong / weaker | 1.17 | 0.62 | 2.18 | not decided |
| degrees | strong / weaker | 1.12 | 0.63 | 2.01 | not decided |

## One half of the orbit forecast from the other, in storms that the fit did not see

| lead_h | met_over_promised | ci_low | ci_high | answer | gain | gain_low | gain_high | events | rows |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | 1.071 | 0.973 | 1.167 | not decided | 0.379 | 0.278 | 0.464 | 30 | 12087 |
| 3 | 1.077 | 0.973 | 1.182 | not decided | 0.320 | 0.212 | 0.414 | 30 | 11414 |
| 6 | 1.086 | 0.972 | 1.202 | not decided | 0.281 | 0.162 | 0.383 | 30 | 10740 |
| 12 | 1.104 | 0.977 | 1.235 | not decided | 0.215 | 0.078 | 0.329 | 30 | 9400 |

## Density error anywhere (ln), by planes and by the age of the newest data in hours

Holds as far as the covariance holds. 0 planes: no measurement. inf: everything known.

| planes | 0.0 | 1.5 | 3.0 | 6.0 | 12.0 | 24.0 |
| --- | --- | --- | --- | --- | --- | --- |
| 0.000 | 0.208 | 0.208 | 0.208 | 0.208 | 0.208 | 0.208 |
| 1.000 | 0.105 | 0.118 | 0.125 | 0.135 | 0.147 | 0.163 |
| 2.000 | 0.092 | 0.111 | 0.120 | 0.131 | 0.144 | 0.161 |
| 3.000 | 0.085 | 0.107 | 0.118 | 0.130 | 0.143 | 0.161 |
| 4.000 | 0.081 | 0.106 | 0.117 | 0.129 | 0.143 | 0.160 |
| 6.000 | 0.076 | 0.103 | 0.116 | 0.129 | 0.142 | 0.160 |
| inf | 0.000 | 0.087 | 0.105 | 0.119 | 0.134 | 0.153 |

| planes | as_good_as_one_after_h |
| --- | --- |
| 2.00 | 1.04 |
| 3.00 | 1.32 |
| 4.00 | 1.45 |
| 6.00 | 1.66 |
