# EXPLORATORY. CHAMP over NRLMSIS 2.1, storm mode, 30 storms of 2001-2005, exploratory

Surprise: ln(measured / modelled), arcs of thirty degrees, the two halves of the orbit in the place of two satellites. Variances in ln density; intervals from the storms.

Mean surprise taken out: -0.056. Of what is shared, 70% is the same everywhere.

## Reach

| kind | name | value | ci_low | ci_high |
| --- | --- | --- | --- | --- |
| all | everywhere | 0.03063 | 0.01948 | 0.04817 |
| all | hours_everywhere | 98.21 | 50.26 | 191.9 |
| all | weather | 0.009263 | 0.007504 | 0.01143 |
| all | hours | 2.338 | 1.762 | 3.104 |
| all | degrees | 35.52 | 27.87 | 45.26 |
| all | pattern | 0.003713 | 0.00281 | 0.004907 |
| all | noise | 0.001662 | 0.0006949 | 0.003973 |
| strong | everywhere | 0.03215 | 0.01467 | 0.07044 |
| strong | hours_everywhere | 70.62 | 26.99 | 184.8 |
| strong | weather | 0.01014 | 0.007711 | 0.01334 |
| strong | hours | 2.618 | 1.806 | 3.795 |
| strong | degrees | 39.35 | 26.73 | 57.91 |
| strong | pattern | 0.003695 | 0.002424 | 0.005632 |
| strong | noise | 0.002921 | 0.001394 | 0.006125 |
| weaker | everywhere | 0.02948 | 0.01825 | 0.04762 |
| weaker | hours_everywhere | 181.8 | 79.75 | 414.3 |
| weaker | weather | 0.008733 | 0.00641 | 0.0119 |
| weaker | hours | 1.99 | 1.399 | 2.831 |
| weaker | degrees | 30.55 | 24.87 | 37.53 |
| weaker | pattern | 0.00359 | 0.002395 | 0.005381 |
| weaker | noise | 0.0001699 | 2.462e-06 | 0.01173 |

## Strong storms over the others

| name | over | ratio | ci_low | ci_high | answer |
| --- | --- | --- | --- | --- | --- |
| hours_everywhere | strong / weaker | 0.39 | 0.11 | 1.38 | not decided |
| hours | strong / weaker | 1.32 | 0.79 | 2.20 | not decided |
| degrees | strong / weaker | 1.29 | 0.83 | 2.00 | not decided |

## One half of the orbit forecast from the other, in storms that the fit did not see

| lead_h | met_over_promised | ci_low | ci_high | answer | gain | gain_low | gain_high | events | rows |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | 1.034 | 0.946 | 1.122 | not decided | 0.385 | 0.287 | 0.467 | 30 | 12087 |
| 3 | 1.051 | 0.955 | 1.147 | not decided | 0.328 | 0.221 | 0.420 | 30 | 11414 |
| 6 | 1.068 | 0.960 | 1.177 | not decided | 0.287 | 0.170 | 0.387 | 30 | 10740 |
| 12 | 1.110 | 0.982 | 1.238 | not decided | 0.212 | 0.073 | 0.327 | 30 | 9400 |

## Density error anywhere on the globe (ln), by planes and by the age of the data in hours

Holds as far as the covariance holds. 0 planes: no measurement. inf: everything known.

| planes | 0.0 | 1.5 | 3.0 | 6.0 | 12.0 | 24.0 |
| --- | --- | --- | --- | --- | --- | --- |
| 0.000 | 0.209 | 0.209 | 0.209 | 0.209 | 0.209 | 0.209 |
| 1.000 | 0.106 | 0.117 | 0.123 | 0.130 | 0.142 | 0.158 |
| 2.000 | 0.095 | 0.110 | 0.118 | 0.127 | 0.139 | 0.156 |
| 3.000 | 0.089 | 0.108 | 0.116 | 0.125 | 0.137 | 0.155 |
| 4.000 | 0.085 | 0.106 | 0.115 | 0.124 | 0.137 | 0.154 |
| 6.000 | 0.080 | 0.104 | 0.113 | 0.123 | 0.136 | 0.153 |
| inf | 0.000 | 0.087 | 0.102 | 0.113 | 0.126 | 0.145 |

| planes | as_good_as_one_after_h |
| --- | --- |
| 2.00 | 1.05 |
| 3.00 | 1.36 |
| 4.00 | 1.52 |
| 6.00 | 1.85 |
