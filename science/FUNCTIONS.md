# İşlevler ve dayanakları

Bu dosya `python scripts/islevler.py tablo` ile yazılır; elle değiştirilmez. Kaynakların künyesi `references.json`, her kaynağın nereye kadar okunduğu `sources/` ya da işlevin yanındaki `@source` içindedir.

507 açık işlev: 68 yayımlanmış bir kaynağı izliyor, 22 bir veri ürününün tanımını uyguluyor, 170 projenin kendi tanımı, 36 kaynak gerektirmeyen matematik, 211 formülsüz iş (aşağıda listelenmez).

## mars_thermosphere

| İşlev | Ne yapar | Sınıf | Dayanak |
| --- | --- | --- | --- |
| [`air.at_altitude`](../src/mars_thermosphere/air.py) | Parabola in ln density over ``reference_km`` +- ``half_width_km``, read off in its middle. | projenin tanımı | research/02_mars_next_pass/PROTOCOL.md |
| [`air.gravity`](../src/mars_thermosphere/air.py) | m/s2: g = GM / (R + z)^2. | yayımlanmış | REF-KONOPLIV-2016 REF-ARCHINAL-2018 |
| [`air.mass_density`](../src/mars_thermosphere/air.py) | kg/m3 from particles per cm3; where one gas is missing, the sum is missing too. | yayımlanmış | REF-CODATA-2018 |
| [`air.scale_height_km`](../src/mars_thermosphere/air.py) | H = k T / (m g), in km. | yayımlanmış | REF-CHAMBERLAIN-HUNTEN-1987 |
| [`clock.days_since_j2000`](../src/mars_thermosphere/clock.py) | Terrestrial Time in days since 2000-01-01 12:00 TT, for UTC time stamps from 1990 on. | yayımlanmış | REF-IERS-BULLETIN-C |
| [`clock.mars_year`](../src/mars_thermosphere/clock.py) | Mars year in the usual count: year 1 begins at Ls = 0 on 11 April 1955. | yayımlanmış | REF-CLANCY-2000 |
| [`clock.solar_zenith_angle`](../src/mars_thermosphere/clock.py) | Solar zenith angle in degrees, for a planetocentric latitude. | yayımlanmış | REF-ALLISON-MCEWEN-2000 |
| [`clock.sun_from_mars`](../src/mars_thermosphere/clock.py) | Season, clock and distance for UTC time stamps. | yayımlanmış | REF-ALLISON-MCEWEN-2000 |
| [`clock.true_solar_time`](../src/mars_thermosphere/clock.py) | Hours after local midnight by the true Sun. | yayımlanmış | REF-ALLISON-MCEWEN-2000 |
| [`design.build_design`](../src/mars_thermosphere/design.py) | Forecast rows of all lead times from a table of passes (``passes.pass_table``). | projenin tanımı | research/02_mars_next_pass/PROTOCOL.md |
| [`design.place_terms`](../src/mars_thermosphere/design.py) | Smooth functions of where and when a pass is flown; a climatology is a sum of them. | projenin tanımı | research/02_mars_next_pass/PROTOCOL.md |
| [`kp.read_kp`](../src/mars_thermosphere/kp.py) | Records under our column names, without values that are no measurements. | veri tanımı | REF-MAVEN-KP-ARCHIVE |
| [`line.questions`](../src/mars_thermosphere/line.py) | Four questions about single sources, and one about everything against common practice. | projenin tanımı | research/02_mars_next_pass/PROTOCOL.md |
| [`line.run_line`](../src/mars_thermosphere/line.py) | (answers and tables, braking passes saved at the next pass for each accepted risk). | projenin tanımı | research/02_mars_next_pass/PROTOCOL.md |
| [`orbit.period_s`](../src/mars_thermosphere/orbit.py) | T = 2 pi sqrt(a^3 / GM). | yayımlanmış | REF-VALLADO-2022 |
| [`orbit.secular_rates`](../src/mars_thermosphere/orbit.py) | (node, argument): -3/2 n J2 (R/p)^2 cos i and 3/2 n J2 (R/p)^2 (2 - 5/2 sin^2 i). | yayımlanmış | REF-VALLADO-2022 |
| [`passes.low_runs`](../src/mars_thermosphere/passes.py) | (first, lowest, last) line of every pass whose lowest point lies inside the run. | projenin tanımı | research/02_mars_next_pass/PROTOCOL.md |
| [`passes.pass_table`](../src/mars_thermosphere/passes.py) | One row per pass, indexed by the time of its lowest point. | projenin tanımı | research/02_mars_next_pass/PROTOCOL.md |
| [`tides.wave_forecast`](../src/mars_thermosphere/tides.py) | Wave part of the anomaly at the target longitudes; the mean of the passes is left out. | projenin tanımı | research/02_mars_next_pass/PROTOCOL.md |
| [`worlds.made_dust`](../src/mars_thermosphere/worlds.py) | Optical depth per day. Storms come in the dusty half of the year, rise fast, fade slowly. | projenin tanımı | research/02_mars_next_pass/PROTOCOL.md |
| [`worlds.made_passes`](../src/mars_thermosphere/worlds.py) | (passes, daily dust). ``geometry`` gives the law to passes that were really flown. | projenin tanımı | research/02_mars_next_pass/PROTOCOL.md |

## measurement_reach

| İşlev | Ne yapar | Sınıf | Dayanak |
| --- | --- | --- | --- |
| [`covariance.measured_covariance`](../src/measurement_reach/covariance.py) | Covariance of the measurements themselves. | projenin tanımı | research/03_measurement_reach/PROTOCOL.md |
| [`covariance.score`](../src/measurement_reach/covariance.py) | (log likelihood, gradient, information) for the logarithms of the numbers in ``free``. | yayımlanmış | REF-RASMUSSEN-WILLIAMS-2006 |
| [`covariance.shared_covariance`](../src/measurement_reach/covariance.py) | ``everywhere e^(-\|dt\|/Te) + (weather e^(-\|dt\|/T) + pattern) e^(-angle/L)``. | yayımlanmış | REF-GNEITING-2013 |
| [`figure.likeness`](../src/measurement_reach/figure.py) | Mean product of two surprises by hours and degrees apart; events count equally. | projenin tanımı | research/03_measurement_reach/PROTOCOL.md |
| [`fit.fit_reach`](../src/measurement_reach/fit.py) | Fit the numbers in ``free`` to the events together; the others keep the values of ``start``. | yayımlanmış | REF-MARDIA-MARSHALL-1984 REF-WHITE-1982 |
| [`line.against`](../src/measurement_reach/line.py) | ``words`` for: wholly below the band, wholly inside, wholly above; else "not decided". | projenin tanımı | research/03_measurement_reach/PROTOCOL.md |
| [`line.check`](../src/measurement_reach/line.py) | Error met over error promised, and how much smaller the error is than without a forecast. | projenin tanımı | research/03_measurement_reach/PROTOCOL.md |
| [`line.held_out`](../src/measurement_reach/line.py) | One row per event, satellite and lead time: squared errors met, promised, without forecast. | projenin tanımı | research/03_measurement_reach/PROTOCOL.md |
| [`line.run_line`](../src/measurement_reach/line.py) | Fit all events together and each kind alone; compare the first two kinds; test the fit. | projenin tanımı | research/03_measurement_reach/PROTOCOL.md |
| [`places.arcs`](../src/measurement_reach/places.py) | Means of ``value`` over thirty degrees of latitude, northward and southward apart. | projenin tanımı | research/03_measurement_reach/PROTOCOL.md |
| [`places.event`](../src/measurement_reach/places.py) | Arcs of each satellite (from ``arcs``) in the order of time; numbers follow the list. | projenin tanımı | research/03_measurement_reach/PROTOCOL.md |
| [`prepare.centred`](../src/measurement_reach/prepare.py) | (events, mean that was taken out). Events count equally, whatever their length. | projenin tanımı | research/03_measurement_reach/PROTOCOL.md |
| [`prepare.event_of`](../src/measurement_reach/prepare.py) | Arcs of every track in the order of time, those poleward of ``below_deg`` left out. | projenin tanımı | research/03_measurement_reach/PROTOCOL.md |
| [`prepare.halves`](../src/measurement_reach/prepare.py) | Twelve hours of local time apart, away from the poles. | projenin tanımı | research/03_measurement_reach/PROTOCOL.md |
| [`prepare.surprise`](../src/measurement_reach/prepare.py) | Columns ``latitude_deg``, ``local_time_h``, ``value`` for ``places.arcs``. | projenin tanımı | research/03_measurement_reach/PROTOCOL.md |
| [`value.best_possible`](../src/measurement_reach/value.py) | What no number of satellites can take away, in ln density. | projenin tanımı | research/03_measurement_reach/PROTOCOL.md |
| [`value.delay_worth`](../src/measurement_reach/value.py) | Hours of age after which several planes are no better than one plane with fresh data. | projenin tanımı | research/03_measurement_reach/PROTOCOL.md |
| [`value.forecast_ahead`](../src/measurement_reach/value.py) | Each target is forecast from what was measured at least ``lead_h`` hours before it. | yayımlanmış | REF-RASMUSSEN-WILLIAMS-2006 |
| [`value.one_measurement`](../src/measurement_reach/value.py) | ``sqrt(1 - c^2 / (s (s + own + noise)))``, as a share of the spread without a measurement. | projenin tanımı | research/03_measurement_reach/PROTOCOL.md |
| [`value.plane_chart`](../src/measurement_reach/value.py) | Errors in ln density, averaged over the globe, and as a share of the error without data. | projenin tanımı | research/03_measurement_reach/PROTOCOL.md |
| [`value.polar_track`](../src/measurement_reach/value.py) | Centres of the arcs of thirty degrees that a satellite over the poles flies in ``hours``. | projenin tanımı | research/03_measurement_reach/PROTOCOL.md |
| [`worlds.made_events`](../src/measurement_reach/worlds.py) | Events of satellites over the poles in planes that differ from event to event. | projenin tanımı | research/03_measurement_reach/PROTOCOL.md |

## measurement_value

| İşlev | Ne yapar | Sınıf | Dayanak |
| --- | --- | --- | --- |
| [`bench.block_folds`](../src/measurement_value/bench.py) | Fold of every block: blocks in the order of time, dealt in turn. | projenin tanımı | research/README.md |
| [`bench.evaluate`](../src/measurement_value/bench.py) | Fit what the questions need, forecast every block from the others, answer by the rule. | projenin tanımı | research/README.md |
| [`bench.forecast_blocks`](../src/measurement_value/bench.py) | One column per model: the forecast of each row by models that never saw its block. | yayımlanmış | REF-HOERL-KENNARD-1970 |
| [`bench.gain`](../src/measurement_value/bench.py) | How much smaller the error becomes, with an interval that resamples blocks. | projenin tanımı | research/README.md |
| [`bench.score_table`](../src/measurement_value/bench.py) | RMSE (blocks equal), mean error and spread of every model, per lead time and together. | projenin tanımı | research/README.md |
| [`margins.margin`](../src/measurement_value/margins.py) | Margin and flown density, from errors ``ln(met / forecast)`` and the accepted ``risk``. | projenin tanımı | research/02_mars_next_pass/PROTOCOL.md |
| [`margins.passes_saved`](../src/measurement_value/margins.py) | ``1 - flown(reference) / flown(candidate)``, blocks weighted equally. | projenin tanımı | research/02_mars_next_pass/PROTOCOL.md |
| [`rates.answer_rates`](../src/measurement_value/rates.py) | One row per question: how often each answer came out of ``n_worlds`` worlds. | projenin tanımı | research/README.md |
| [`steps.added`](../src/measurement_value/steps.py) | What the candidate knows and the reference does not; the candidate must know the rest too. | projenin tanımı | research/README.md |

## polar_precursor

| İşlev | Ne yapar | Sınıf | Dayanak |
| --- | --- | --- | --- |
| [`design.drivers.delay_from_l1`](../src/polar_precursor/design/drivers.py) | Seconds between the measurement of a minute's wind at L1 and its stamp, the arrival at the | projenin tanımı | plans/23_onay_maddeleri.md |
| [`design.drivers.measured_until`](../src/polar_precursor/design/drivers.py) | For every minute, the latest arrival minute up to which L1 had measured all the wind there | projenin tanımı | plans/23_onay_maddeleri.md |
| [`design.drivers.one_minute_earlier`](../src/polar_precursor/design/drivers.py) | The same features from records whose minute is over at the time asked for. | projenin tanımı | plans/23_onay_maddeleri.md |
| [`design.expansion.add_driver_terms`](../src/polar_precursor/design/expansion.py) | The design with its ``nl_*`` columns (unchanged when it has them already). | projenin tanımı | plans/18_genisletilmis_analizler.md |
| [`design.expansion.knowing_ahead`](../src/polar_precursor/design/expansion.py) | The design, or its table of passes, for a forecaster at L1: every ``l1_*`` in the place of | projenin tanımı | plans/18_genisletilmis_analizler.md |
| [`design.history.lagged_blocks`](../src/polar_precursor/design/history.py) | ``low_*``, ``persistence``, ``older_*``, ``polar_*``, ``mid_*``, ``mid_out_*``, ``mid_same``. | projenin tanımı | plans/18_genisletilmis_analizler.md |
| [`design.history.with_blocks`](../src/polar_precursor/design/history.py) | The design with its lagged blocks replaced. | projenin tanımı | plans/18_genisletilmis_analizler.md |
| [`design.layers.layer_a_violations`](../src/polar_precursor/design/layers.py) | Columns a fitted step would still use although layer A forbids them. | projenin tanımı | plans/15_on_kayit_taslagi.md |
| [`design.matrix.assign_storms`](../src/polar_precursor/design/matrix.py) | Storm row index, cluster and intensity for each t0 inside a catalogue window. | projenin tanımı | plans/07_istatistik_pilot_ve_kapi.md |
| [`design.matrix.build_design`](../src/polar_precursor/design/matrix.py) | One design row per sample. Rows outside every storm window are dropped unless asked. | projenin tanımı | plans/07_istatistik_pilot_ve_kapi.md |
| [`design.matrix.cluster_classes`](../src/polar_precursor/design/matrix.py) | Class of each cluster = its most intense member (the unit of analysis is the cluster). | projenin tanımı | plans/07_istatistik_pilot_ve_kapi.md |
| [`design.matrix.lead_bin_labels`](../src/polar_precursor/design/matrix.py) | Bin label ``"<lo>-<hi>"`` per sample; samples outside the edges get ``"out"``. | projenin tanımı | plans/07_istatistik_pilot_ve_kapi.md |
| [`design.matrix.prestorm_level`](../src/polar_precursor/design/matrix.py) | Mean low-latitude value per orbit direction over the segments that end before the storm. | projenin tanımı | plans/07_istatistik_pilot_ve_kapi.md |
| [`experiment.application.engineering_table`](../src/polar_precursor/experiment/application.py) | One line per forecast and lead time, all on the passes that every forecast covers. | projenin tanımı | plans/08_yorunge_etkisi_sidera.md |
| [`experiment.application.forecast_shifts`](../src/polar_precursor/experiment/application.py) | Along-track shift per issue time and model (m). | yayımlanmış | REF-EMMERT-2014-AMOS |
| [`experiment.application.orbit_effect`](../src/polar_precursor/experiment/application.py) | RMS and 95th percentile of the shift per model and object, and the shifts themselves. | projenin tanımı | plans/08_yorunge_etkisi_sidera.md |
| [`experiment.benchmark.added_value`](../src/polar_precursor/experiment/benchmark.py) | What the polar block adds to each baseline: interval, and two storm-level t-tests. | projenin tanımı | plans/18_genisletilmis_analizler.md |
| [`experiment.benchmark.confidence_set`](../src/polar_precursor/experiment/benchmark.py) | MCS of everything that is a forecast and covers most rows, on their common rows. | yayımlanmış | REF-HANSEN-2011 |
| [`experiment.benchmark.energy_share`](../src/polar_precursor/experiment/benchmark.py) | ``what_remains`` for a design whose further baselines are not wanted. | projenin tanımı | plans/18_genisletilmis_analizler.md |
| [`experiment.benchmark.nowcast_table`](../src/polar_precursor/experiment/benchmark.py) | The published models with measured indices on *every* pass, by band and phase. | projenin tanımı | plans/18_genisletilmis_analizler.md |
| [`experiment.benchmark.phase_table`](../src/polar_precursor/experiment/benchmark.py) | ``mu(o/m)``, sigma and R by storm phase, published models debiased as the assessments do. | yayımlanmış | REF-WANG-2026 REF-BRUINSMA-2024 |
| [`experiment.benchmark.prestorm_offset`](../src/polar_precursor/experiment/benchmark.py) | Mean ``ln(observed / model)`` of the low-latitude passes before each cluster's first | yayımlanmış | REF-BRUINSMA-2024 |
| [`experiment.benchmark.published_forecasts`](../src/polar_precursor/experiment/benchmark.py) | The published models as predictions of the target, in the forms of the module text. | projenin tanımı | plans/18_genisletilmis_analizler.md |
| [`experiment.benchmark.storm_phases`](../src/polar_precursor/experiment/benchmark.py) | Phase of Wang et al. (2026) at the target time, from the cluster's ap >= 80 window. | yayımlanmış | REF-WANG-2026 |
| [`experiment.benchmark.what_remains`](../src/polar_precursor/experiment/benchmark.py) | The share of one gain that is left over a stronger baseline (research question 5). | projenin tanımı | plans/18_genisletilmis_analizler.md |
| [`experiment.blind.InventedDensity.log_ratio`](../src/polar_precursor/experiment/blind.py) | ``ln(rho / rho_ref)`` at ``positions``, instrument errors included. | projenin tanımı | plans/20_kosu_oncesi_sinavlar.md |
| [`experiment.blind.invent`](../src/polar_precursor/experiment/blind.py) | The invented density for the whole period of ``config``. ``merging`` is the measured field | projenin tanımı | plans/20_kosu_oncesi_sinavlar.md |
| [`experiment.blind.merging_field`](../src/polar_precursor/experiment/blind.py) | The measured merging field on a grid; holes are bridged, because the density of the | projenin tanımı | plans/20_kosu_oncesi_sinavlar.md |
| [`experiment.conditions.altitude_or_sun`](../src/polar_precursor/experiment/conditions.py) | Does the gain go with the height of the orbit or with the activity of the sun? | projenin tanımı | plans/18_genisletilmis_analizler.md |
| [`experiment.conditions.breakdown`](../src/polar_precursor/experiment/conditions.py) | Gain per subset with interval; Holm correction within each question and pair. | projenin tanımı | plans/18_genisletilmis_analizler.md |
| [`experiment.conditions.condition_labels`](../src/polar_precursor/experiment/conditions.py) | Row labels per question; ``""`` marks a row to which the question does not apply. | projenin tanımı | plans/18_genisletilmis_analizler.md |
| [`experiment.conditions.cross_satellite`](../src/polar_precursor/experiment/conditions.py) | Own, foreign and both polar blocks on the rows where both satellites delivered. | projenin tanımı | plans/18_genisletilmis_analizler.md |
| [`experiment.conditions.innovation_lags`](../src/polar_precursor/experiment/conditions.py) | Correlation of polar and low-latitude surprises against their time difference. | projenin tanımı | plans/18_genisletilmis_analizler.md |
| [`experiment.conditions.latency_curve`](../src/polar_precursor/experiment/conditions.py) | Gain against the age of the data at t0, for two situations. | projenin tanımı | plans/18_genisletilmis_analizler.md |
| [`experiment.conditions.travel_time`](../src/polar_precursor/experiment/conditions.py) | Lag at which the two surprises agree best, with its interval, and the speeds it allows. | projenin tanımı | plans/18_genisletilmis_analizler.md |
| [`experiment.dataset.cluster_prestorm_level`](../src/polar_precursor/experiment/dataset.py) | Give every row of a cluster the level measured before its *first* storm. | projenin tanımı | plans/15_on_kayit_taslagi.md |
| [`experiment.dataset.known_at_low_ends`](../src/polar_precursor/experiment/dataset.py) | ``drv_*`` at the end of every complete low-latitude pass inside a storm window, else NaN. | projenin tanımı | plans/15_on_kayit_taslagi.md |
| [`experiment.dataset.reach_beyond`](../src/polar_precursor/experiment/dataset.py) | How far past its window a storm is read: far enough for the targets of the last forecasts | projenin tanımı | plans/15_on_kayit_taslagi.md |
| [`experiment.dataset.storm_window`](../src/polar_precursor/experiment/dataset.py) | First and last moment whose density is read for a storm. | projenin tanımı | plans/15_on_kayit_taslagi.md |
| [`experiment.decision.Decision.reading`](../src/polar_precursor/experiment/decision.py) | The sentence that section C prescribes for this outcome. | projenin tanımı | plans/17_on_kayit_surum2_onerisi.md |
| [`experiment.decision.compare`](../src/polar_precursor/experiment/decision.py) |  | projenin tanımı | plans/17_on_kayit_surum2_onerisi.md |
| [`experiment.decision.decide`](../src/polar_precursor/experiment/decision.py) | Section C on the per-cluster losses of a run. | projenin tanımı | plans/17_on_kayit_surum2_onerisi.md |
| [`experiment.epochs.arrival_hours`](../src/polar_precursor/experiment/epochs.py) | Per band: the first bin whose interval lies above zero for two bins, and the peak. | projenin tanımı | plans/18_genisletilmis_analizler.md |
| [`experiment.epochs.epoch_curves`](../src/polar_precursor/experiment/epochs.py) | Mean ``ln(rho / rho_ref)`` above the pre-storm level per band and time bin. | projenin tanımı | plans/18_genisletilmis_analizler.md |
| [`experiment.epochs.example_storm`](../src/polar_precursor/experiment/epochs.py) | One line per target pass: measured value and the forecast issued 1.75 to 3.25 h before. | projenin tanımı | plans/18_genisletilmis_analizler.md |
| [`experiment.epochs.pick_example`](../src/polar_precursor/experiment/epochs.py) | The cluster and satellite to show: a severe or extreme storm with the most rows whose gain | projenin tanımı | plans/18_genisletilmis_analizler.md |
| [`experiment.external.answers_outside`](../src/polar_precursor/experiment/external.py) | One row per question; per side the number and its interval, and the answer of ``decides``. | projenin tanımı | plans/22_dis_sinama_onerisi.md |
| [`experiment.external.baseline_holds`](../src/polar_precursor/experiment/external.py) | Is the fixed baseline better than the last pass by itself? If not, nothing can be read. | projenin tanımı | plans/22_dis_sinama_onerisi.md |
| [`experiment.external.level_check`](../src/polar_precursor/experiment/external.py) | Questions 1 to 3 on the storms of a run, cross-validated with level-free models. | projenin tanımı | plans/22_dis_sinama_onerisi.md |
| [`experiment.external.level_free`](../src/polar_precursor/experiment/external.py) | Every density as its distance from the last pass, and neither altitude nor solar flux. | projenin tanımı | plans/22_dis_sinama_onerisi.md |
| [`experiment.external.verdicts`](../src/polar_precursor/experiment/external.py) | The rules of the main analysis, applied to the four numbers. | projenin tanımı | plans/22_dis_sinama_onerisi.md |
| [`experiment.felt.collocate`](../src/polar_precursor/experiment/felt.py) | Errors and scales from the covariances of ``three_measures``; the first sets the scale. | yayımlanmış | REF-STOFFELEN-1998 |
| [`experiment.felt.felt_field`](../src/polar_precursor/experiment/felt.py) | The most likely true field in mV/m on the grid of ``table``, each measure weighted by its | projenin tanımı | plans/20_kosu_oncesi_sinavlar.md |
| [`experiment.felt.three_measures`](../src/polar_precursor/experiment/felt.py) | ln of the field at L1, of PC and of AE on a five-minute grid, the indices moved back by | projenin tanımı | plans/20_kosu_oncesi_sinavlar.md |
| [`experiment.latitudes.added_block`](../src/polar_precursor/experiment/latitudes.py) | The segments of ``belt`` that lead into the passes of the polar block, under its names. | projenin tanımı | plans/21_sorularin_sinavlari.md |
| [`experiment.latitudes.scan`](../src/polar_precursor/experiment/latitudes.py) | ``latitudes``: gain over the base per direction, candidate and lead-time bin. | projenin tanımı | plans/21_sorularin_sinavlari.md |
| [`experiment.latitudes.wider_control`](../src/polar_precursor/experiment/latitudes.py) | Question 2 with a control that knows more of the way to the pole. | projenin tanımı | plans/21_sorularin_sinavlari.md |
| [`experiment.mechanism.contrast`](../src/polar_precursor/experiment/mechanism.py) | Two gains on the same storms and ``first - second``, with 95 percent storm intervals. | projenin tanımı | plans/19_arastirma_sorulari.md |
| [`experiment.mechanism.exchanged_roles`](../src/polar_precursor/experiment/mechanism.py) | The passes with polar and low latitudes trading places. | projenin tanımı | plans/19_arastirma_sorulari.md |
| [`experiment.mechanism.reversed_design`](../src/polar_precursor/experiment/mechanism.py) | Design rows that forecast the polar cap, for the storms and satellites of ``design``. | projenin tanımı | plans/19_arastirma_sorulari.md |
| [`experiment.mechanism.two_ways`](../src/polar_precursor/experiment/mechanism.py) | Both predictions on the same storms; empty when the storms are too few to turn round. | projenin tanımı | plans/19_arastirma_sorulari.md |
| [`experiment.pool.driver_coverage_table`](../src/polar_precursor/experiment/pool.py) | What item 14 would cost at other thresholds: rows and clusters that stay. | projenin tanımı | plans/17_on_kayit_surum2_onerisi.md |
| [`experiment.pool.pair_coverage`](../src/polar_precursor/experiment/pool.py) | Days found and needed per satellite x cluster, summed over the storms of the cluster. | projenin tanımı | plans/17_on_kayit_surum2_onerisi.md |
| [`experiment.pool.select_pool`](../src/polar_precursor/experiment/pool.py) | Apply the pool rules in the order of the pre-registration. | projenin tanımı | plans/17_on_kayit_surum2_onerisi.md |
| [`experiment.questions.answers`](../src/polar_precursor/experiment/questions.py) | One row per question, from the tables of a finished run and its secondary analyses. | projenin tanımı | plans/19_arastirma_sorulari.md |
| [`experiment.questions.hypotheses`](../src/polar_precursor/experiment/questions.py) | Every hypothesis of plans 15, 17 and 23 with its outcome, the failed ones among them. | projenin tanımı | plans/19_arastirma_sorulari.md |
| [`experiment.questions.sign_answer`](../src/polar_precursor/experiment/questions.py) | The rule of the others: the whole interval on one side of ``limit``. | projenin tanımı | plans/19_arastirma_sorulari.md |
| [`experiment.questions.size_answer`](../src/polar_precursor/experiment/questions.py) | The rule of questions 1 and 2: large enough, above zero, and p below 0.05. | projenin tanımı | plans/19_arastirma_sorulari.md |
| [`experiment.questions.what_may_be_said`](../src/polar_precursor/experiment/questions.py) | The sentence that ``plans/19`` allows for these five answers; empty while 1 or 2 is not run. | projenin tanımı | plans/19_arastirma_sorulari.md |
| [`experiment.random_worlds.distance`](../src/polar_precursor/experiment/random_worlds.py) | Typical ratio between two descriptions, as ``\|ln\|``: 0.1 is ten percent. | projenin tanımı | plans/21_sorularin_sinavlari.md |
| [`experiment.random_worlds.random_world`](../src/polar_precursor/experiment/random_worlds.py) | A world, and whether its density answers the field that L1, PC and AE show together (else | projenin tanımı | plans/21_sorularin_sinavlari.md |
| [`experiment.random_worlds.true_lead`](../src/polar_precursor/experiment/random_worlds.py) | By how many minutes the pole shows what the monitor at L1 misses before low latitudes do. | projenin tanımı | plans/21_sorularin_sinavlari.md |
| [`experiment.robustness.injection_recovery`](../src/polar_precursor/experiment/robustness.py) | Add ``share`` x (polar surprise ``delay_h`` earlier) to every low-latitude pass, refit. | projenin tanımı | plans/18_genisletilmis_analizler.md |
| [`experiment.robustness.null_tests`](../src/polar_precursor/experiment/robustness.py) | One row per pair and test. The registered test stays the one that decides. | projenin tanımı | plans/18_genisletilmis_analizler.md |
| [`experiment.robustness.power_curve`](../src/polar_precursor/experiment/robustness.py) | Chance of the interval and size criteria at a true gain, from storms already seen. | projenin tanımı | plans/18_genisletilmis_analizler.md |
| [`experiment.robustness.retuned_storm_null`](../src/polar_precursor/experiment/robustness.py) | The registered exchange of whole polar series with the penalty tuned anew each time. | projenin tanımı | plans/18_genisletilmis_analizler.md |
| [`experiment.robustness.specification_curve`](../src/polar_precursor/experiment/robustness.py) | One block of rows per analysis; the columns of the decisions say what was chosen. | yayımlanmış | REF-SIMONSOHN-2020 |
| [`experiment.robustness.wild_cluster_null`](../src/polar_precursor/experiment/robustness.py) | Gains when the errors of the reference model get a random sign per storm cluster. | yayımlanmış | REF-CAMERON-MILLER-2015 |
| [`experiment.same_storms.SameStorms.pass_means`](../src/polar_precursor/experiment/same_storms.py) | What the satellites would have measured, one mean per row of ``passes``. | projenin tanımı | plans/21_sorularin_sinavlari.md |
| [`experiment.skeleton.repeat_skeleton`](../src/polar_precursor/experiment/skeleton.py) | Run the pipeline (without permutation) on ``n_repeats`` synthetic draws. | projenin tanımı | plans/07_istatistik_pilot_ve_kapi.md |
| [`experiment.skeleton.skeleton_passes`](../src/polar_precursor/experiment/skeleton.py) | Verdict and a one-line report; false positives are counted in the H1 direction. | projenin tanımı | plans/07_istatistik_pilot_ve_kapi.md |
| [`metrics.community.assessment_table`](../src/polar_precursor/metrics/community.py) | Scores per cell (storm phase) and model on the rows where *all* models have a value. | yayımlanmış | REF-WANG-2026 |
| [`metrics.community.ratio_scores`](../src/polar_precursor/metrics/community.py) | ``mu(o/m)`` and ``sigma`` in percent from ``ln(o/m)``; NaN rows are left out. | yayımlanmış | REF-BRUINSMA-2021 REF-WANG-2026 |
| [`metrics.scores.peak_errors`](../src/polar_precursor/metrics/scores.py) | Per storm: predicted minus observed peak amplitude and peak time (minutes). | projenin tanımı | plans/07_istatistik_pilot_ve_kapi.md |
| [`metrics.scores.per_storm_losses`](../src/polar_precursor/metrics/scores.py) | MSE per storm group and model, with the sample count and class of each group. | projenin tanımı | plans/07_istatistik_pilot_ve_kapi.md |
| [`models.boosting.fit_boosting`](../src/polar_precursor/models/boosting.py) | Choose the number of trees on the storms marked ``held_out``, then refit on all rows. | yayımlanmış | REF-FRIEDMAN-2001 |
| [`models.ridge.fit_ridge`](../src/polar_precursor/models/ridge.py) | Minimise \|\|y − b0 − Zβ\|\|² + α\|\|β\|\|² with Z the standardised features. | yayımlanmış | REF-HOERL-KENNARD-1970 |
| [`models.ridge.fit_ridge_path`](../src/polar_precursor/models/ridge.py) | One fit per penalty; preprocessing and the products of the features are shared. | yayımlanmış | REF-HOERL-KENNARD-1970 |
| [`statistics.bootstrap.cluster_bootstrap`](../src/polar_precursor/statistics/bootstrap.py) | Resample storms with replacement; percentile interval of the primary metric. | yayımlanmış | REF-EFRON-1979 REF-CAMERON-MILLER-2015 |
| [`statistics.bootstrap.relative_rmse_reduction`](../src/polar_precursor/statistics/bootstrap.py) | 1 − RMSE_cand/RMSE_ref with storm-weighted mean squared errors. | projenin tanımı | plans/15_on_kayit_taslagi.md |
| [`statistics.conditional.expected_polar`](../src/polar_precursor/statistics/conditional.py) | Fit the polar block on the inputs of ``reference``; every storm is predicted by others. | yayımlanmış | REF-CANDES-2018 REF-BERRETT-2020 REF-SHAH-PETERS-2020 |
| [`statistics.conformal.interval_table`](../src/polar_precursor/statistics/conformal.py) | Coverage, width and interval score per model and level, storms weighted equally. | yayımlanmış | REF-GNEITING-RAFTERY-2007 |
| [`statistics.conformal.leave_one_storm_out_width`](../src/polar_precursor/statistics/conformal.py) | Half width per row from the absolute residuals of the *other* storms in the same cell. | yayımlanmış | REF-DUNN-2023 |
| [`statistics.conformal.storm_quantile`](../src/polar_precursor/statistics/conformal.py) | The ``level`` quantile with one vote per storm and one for a storm not seen yet. | yayımlanmış | REF-DUNN-2023 REF-LEE-BARBER-WILLETT-2023 |
| [`statistics.exchange.StormExchange.losses`](../src/polar_precursor/statistics/exchange.py) | MSE per (satellite, cluster) when cluster ``c`` carries the series of ``donors[c]``. | projenin tanımı | plans/17_on_kayit_surum2_onerisi.md |
| [`statistics.model_set.model_confidence_set`](../src/polar_precursor/statistics/model_set.py) | Models from the worst to the best with their MCS p-value; ``in_set`` where p > ``level``. | yayımlanmış | REF-HANSEN-2011 |
| [`statistics.nested.clark_west`](../src/polar_precursor/statistics/nested.py) | ``reference`` must be nested in ``candidate``. | yayımlanmış | REF-CLARK-WEST-2007 |
| [`statistics.nested.diebold_mariano`](../src/polar_precursor/statistics/nested.py) |  | yayımlanmış | REF-DIEBOLD-MARIANO-1995 |
| [`statistics.permutation.PolarSeries.donors`](../src/polar_precursor/statistics/permutation.py) | One rearrangement: cluster position -> position of the cluster it gets its series from. | yayımlanmış | REF-WINKLER-2015 |
| [`statistics.permutation.PolarSeries.of`](../src/polar_precursor/statistics/permutation.py) |  | projenin tanımı | plans/17_on_kayit_surum2_onerisi.md |
| [`statistics.permutation.PolarSeries.rows`](../src/polar_precursor/statistics/permutation.py) | Polar block of the given design rows under a rearrangement. | projenin tanımı | plans/17_on_kayit_surum2_onerisi.md |
| [`statistics.permutation.permutation_test`](../src/polar_precursor/statistics/permutation.py) | Null distribution of the primary metric with the polar block permuted across storms. | yayımlanmış | REF-WINKLER-2015 |
| [`statistics.permutation.permute_polar_block`](../src/polar_precursor/statistics/permutation.py) | Copy of ``design`` with the polar columns shuffled among rows of each stratum. | projenin tanımı | plans/17_on_kayit_surum2_onerisi.md |
| [`statistics.permutation.refit_losses`](../src/polar_precursor/statistics/permutation.py) | MSE per rearrangement, satellite and cluster of the candidate refitted on each. | projenin tanımı | plans/17_on_kayit_surum2_onerisi.md |
| [`statistics.power.detectable_difference_sd`](../src/polar_precursor/statistics/power.py) | Smallest detectable mean difference in units of the per-storm SD. | projenin tanımı | plans/07_istatistik_pilot_ve_kapi.md |
| [`statistics.power.power_table`](../src/polar_precursor/statistics/power.py) | Detectable difference per G, optionally in loss units given the pilot SD. | projenin tanımı | plans/07_istatistik_pilot_ve_kapi.md |
| [`statistics.power.required_storms`](../src/polar_precursor/statistics/power.py) | Storms needed to detect a mean difference of ``effect_sd`` SDs. | projenin tanımı | plans/07_istatistik_pilot_ve_kapi.md |
| [`statistics.secondary.h2_gain_peaks_mid_lead`](../src/polar_precursor/statistics/secondary.py) | H2: the gain is highest in the 105-195 minute bins (descriptive, not a test). | projenin tanımı | plans/15_on_kayit_taslagi.md |
| [`statistics.secondary.holm_adjust`](../src/polar_precursor/statistics/secondary.py) | Holm step-down adjusted p-values (monotone, capped at 1). | yayımlanmış | REF-HOLM-1979 |
| [`statistics.secondary.lead_bin_tests`](../src/polar_precursor/statistics/secondary.py) | Primary comparison per lead-time bin with Holm-adjusted one-sided p-values. | projenin tanımı | plans/15_on_kayit_taslagi.md |
| [`statistics.secondary.leave_one_out`](../src/polar_precursor/statistics/secondary.py) | The headline number without each storm in turn, indexed by the storm left out. | projenin tanımı | plans/15_on_kayit_taslagi.md |
| [`statistics.secondary.loss_difference_by_class`](../src/polar_precursor/statistics/secondary.py) | Distribution of d_s = MSE_ref − MSE_cand per storm class (gate report item). | projenin tanımı | plans/15_on_kayit_taslagi.md |
| [`statistics.secondary.satellite_tests`](../src/polar_precursor/statistics/secondary.py) | The primary comparison on each satellite alone (``metrics.satellite_losses``). | projenin tanımı | plans/15_on_kayit_taslagi.md |
| [`statistics.secondary.severity_trend`](../src/polar_precursor/statistics/secondary.py) | H3: does the gain change with storm strength? Rank correlation, two-sided permutation p. | projenin tanımı | plans/15_on_kayit_taslagi.md |
| [`statistics.secondary.single_instants`](../src/polar_precursor/statistics/secondary.py) | The headline number without each forecast instant in turn, the largest change first. | projenin tanımı | plans/15_on_kayit_taslagi.md |
| [`statistics.slopes.gain_slopes`](../src/polar_precursor/statistics/slopes.py) | The gain at mean conditions, then its change for one unit more of each, the others held. | yayımlanmış | REF-GOURIEROUX-1984 |
| [`synthetic.dense_coverage`](../src/polar_precursor/synthetic.py) | A coverage table for a dense design, one row per satellite and storm; a few miss days. | projenin tanımı | plans/07_istatistik_pilot_ve_kapi.md |
| [`synthetic.dense_design`](../src/polar_precursor/synthetic.py) | Synthetic storms with the sampling of the real design; ``seed`` fixes every draw. | projenin tanımı | plans/07_istatistik_pilot_ve_kapi.md |
| [`synthetic.synthetic_design`](../src/polar_precursor/synthetic.py) | Design frame with known structure; ``seed`` fixes every random draw. | projenin tanımı | plans/07_istatistik_pilot_ve_kapi.md |
| [`twin.density_field`](../src/polar_precursor/twin.py) | ``ln(rho / rho_ref)`` of the thermosphere along a track, without instrument errors. | projenin tanımı | plans/20_kosu_oncesi_sinavlar.md |
| [`twin.instrument_wobble`](../src/polar_precursor/twin.py) | Error of the instrument that changes within hours, in ln density. | projenin tanımı | plans/20_kosu_oncesi_sinavlar.md |
| [`twin.make_states`](../src/polar_precursor/twin.py) | The states for a merging field without gaps. Signals beyond the drivers come from ``rng`` | projenin tanımı | plans/20_kosu_oncesi_sinavlar.md |
| [`twin.make_world`](../src/polar_precursor/twin.py) |  | projenin tanımı | plans/20_kosu_oncesi_sinavlar.md |
| [`twin.orbit`](../src/polar_precursor/twin.py) | Circular orbit whose local time drifts like that of the named satellite. | projenin tanımı | plans/20_kosu_oncesi_sinavlar.md |
| [`twin.true_over_measured`](../src/polar_precursor/twin.py) | What the monitor misses, as a factor of mean one that remembers some hours. | projenin tanımı | plans/20_kosu_oncesi_sinavlar.md |
| [`validation.crossval.cross_validate`](../src/polar_precursor/validation/crossval.py) | Out-of-fold predictions for every ladder step. | projenin tanımı | plans/07_istatistik_pilot_ve_kapi.md |
| [`validation.crossval.cross_validate_by_satellite`](../src/polar_precursor/validation/crossval.py) | Own models per satellite on common cluster folds (pre-registration item 18). | projenin tanımı | plans/07_istatistik_pilot_ve_kapi.md |
| [`validation.crossval.forecast_elsewhere`](../src/polar_precursor/validation/crossval.py) | Predictions for ``new`` by models that only ever saw ``learn``, penalties included. | projenin tanımı | plans/07_istatistik_pilot_ve_kapi.md |
| [`validation.crossval.predict_step`](../src/polar_precursor/validation/crossval.py) | Fit ``spec`` on ``train`` (tuning alpha when None) and predict ``test``. | projenin tanımı | plans/07_istatistik_pilot_ve_kapi.md |
| [`validation.flexible.boosted_cross_validate`](../src/polar_precursor/validation/flexible.py) | Out-of-fold predictions per step and a log of the trees used. | projenin tanımı | plans/18_genisletilmis_analizler.md |
| [`validation.folds.check_group_buffer`](../src/polar_precursor/validation/folds.py) | Pairs of consecutive groups whose sample windows lie closer than ``buffer_h``. | projenin tanımı | plans/07_istatistik_pilot_ve_kapi.md |
| [`validation.folds.grouped_folds`](../src/polar_precursor/validation/folds.py) | Fold id per row. Groups are sorted by their earliest ``order_key`` and dealt round-robin. | projenin tanımı | plans/07_istatistik_pilot_ve_kapi.md |
| [`validation.moments.MomentCv.per_storm`](../src/polar_precursor/validation/moments.py) | The table that ``metrics.per_storm_losses`` builds from predictions. | projenin tanımı | plans/07_istatistik_pilot_ve_kapi.md |
| [`validation.moments.assert_engines_agree`](../src/polar_precursor/validation/moments.py) | Recompute the losses of ``specs`` from moments; raise if they differ from ``per_storm``. | projenin tanımı | plans/07_istatistik_pilot_ve_kapi.md |
| [`validation.moments.fast_cross_validate`](../src/polar_precursor/validation/moments.py) | ``cross_validate`` / ``cross_validate_by_satellite`` through the moment engine. | projenin tanımı | plans/07_istatistik_pilot_ve_kapi.md |
| [`validation.moments.fast_forecast_elsewhere`](../src/polar_precursor/validation/moments.py) | ``crossval.forecast_elsewhere`` through the moment engine. | projenin tanımı | plans/07_istatistik_pilot_ve_kapi.md |
| [`validation.moments.moment_cross_validate`](../src/polar_precursor/validation/moments.py) | Nested storm-grouped cross-validation of fitted ladder steps. | projenin tanımı | plans/07_istatistik_pilot_ve_kapi.md |

## space_environment

| İşlev | Ne yapar | Sınıf | Dayanak |
| --- | --- | --- | --- |
| [`analysis.catalog.build_storm_catalog`](../src/space_environment/analysis/catalog.py) | One row per ICME with storm properties measured on 1-minute OMNI data. | veri tanımı | REF-RICHARDSON-CANE REF-OMNI |
| [`analysis.catalog.read_richardson_cane`](../src/space_environment/analysis/catalog.py) | Read ``icmetable2.xlsx`` (requires ``openpyxl``, optional dependency ``catalog``). | veri tanımı | REF-RICHARDSON-CANE |
| [`analysis.empirical_models.Dtm2020Model.density`](../src/space_environment/analysis/empirical_models.py) |  | yayımlanmış | REF-BRUINSMA-BONIFACE-2021 |
| [`analysis.empirical_models.Jb2008Model.density`](../src/space_environment/analysis/empirical_models.py) |  | yayımlanmış | REF-BOWMAN-2008 REF-SET-JB2008 |
| [`analysis.empirical_models.LiuStormResponse.density`](../src/space_environment/analysis/empirical_models.py) |  | yayımlanmış | REF-LIU-2010 |
| [`analysis.empirical_models.StormNrlmsis.ap_array`](../src/space_environment/analysis/empirical_models.py) | The model's seven ap values per sample (``index_conventions.nrlmsis_ap_history``). | yayımlanmış | REF-EMMERT-2021 |
| [`analysis.empirical_models.StormNrlmsis.density`](../src/space_environment/analysis/empirical_models.py) |  | yayımlanmış | REF-EMMERT-2022 |
| [`analysis.empirical_models.ThreeHourly.at`](../src/space_environment/analysis/empirical_models.py) | Values of the slots, each capped at the last interval that had ended (``known``). | projenin tanımı | plans/18_genisletilmis_analizler.md |
| [`analysis.empirical_models.ThreeHourly.last_complete`](../src/space_environment/analysis/empirical_models.py) |  | projenin tanımı | plans/18_genisletilmis_analizler.md |
| [`analysis.empirical_models.forecast_columns`](../src/space_environment/analysis/empirical_models.py) | ``emp_known_*``, ``emp_last_*`` and ``emp_oracle_*`` per forecast sample and model. | projenin tanımı | plans/18_genisletilmis_analizler.md |
| [`analysis.empirical_models.pass_means`](../src/space_environment/analysis/empirical_models.py) | Mean of ``ln(model / reference)`` over the passes named in ``wanted``. | projenin tanımı | plans/18_genisletilmis_analizler.md |
| [`analysis.features.DriverFeatureBuilder.features_at`](../src/space_environment/analysis/features.py) | Feature values for a forecast issued at ``t0`` (must be a frame sample time). | projenin tanımı | plans/06_surucu_oznitelikleri.md |
| [`analysis.features.DriverFeatureBuilder.memory`](../src/space_environment/analysis/features.py) | One causal memory column as a series (``em_mem_3h`` for the model of Liu et al.). | projenin tanımı | plans/06_surucu_oznitelikleri.md |
| [`analysis.features.DriverFeatureBuilder.table`](../src/space_environment/analysis/features.py) | Feature table indexed by forecast time, columns in ``feature_names`` order. | projenin tanımı | plans/06_surucu_oznitelikleri.md |
| [`analysis.index_features.IndexFeatureBuilder.features_at`](../src/space_environment/analysis/index_features.py) |  | projenin tanımı | plans/06_surucu_oznitelikleri.md |
| [`analysis.index_features.IndexFeatureBuilder.table`](../src/space_environment/analysis/index_features.py) |  | projenin tanımı | plans/06_surucu_oznitelikleri.md |
| [`analysis.passes.build_samples`](../src/space_environment/analysis/passes.py) | Forecast samples: (polar pass end = t0, low-latitude target 1-4.5 h ahead). | projenin tanımı | plans/04_koordinat_ve_gecis_bolutleme.md |
| [`analysis.passes.check_no_leakage`](../src/space_environment/analysis/passes.py) | Raise if an input segment ends after its sample t0 or a target starts at or before it. | projenin tanımı | plans/04_koordinat_ve_gecis_bolutleme.md |
| [`analysis.passes.mid_partners`](../src/space_environment/analysis/passes.py) | Polar segment id -> id of the mid-latitude segment just before it, or -1. | projenin tanımı | plans/04_koordinat_ve_gecis_bolutleme.md |
| [`analysis.passes.segment_track`](../src/space_environment/analysis/passes.py) | One row per band segment of ``track`` (see the module docstring for the columns). | projenin tanımı | plans/04_koordinat_ve_gecis_bolutleme.md |
| [`analysis.reference_density.QuietNrlmsisReference.density`](../src/space_environment/analysis/reference_density.py) |  | yayımlanmış | REF-EMMERT-2022 |
| [`analysis.reference_density.QuietNrlmsisReference.solar_inputs`](../src/space_environment/analysis/reference_density.py) | Previous-day F10.7 and centred 81-day mean per sample, from the provider. | yayımlanmış | REF-EMMERT-2021 |
| [`analysis.reference_density.add_reference_density`](../src/space_environment/analysis/reference_density.py) | Copy of ``track`` with the reference density column (see module note on ``stride``). | projenin tanımı | plans/03_atmosfer_modeli.md |
| [`analysis.solar_cycle.cycle_context`](../src/space_environment/analysis/solar_cycle.py) | Cycle number and phase for ``utc``; raises outside the tabulated range. | veri tanımı | REF-SILSO |
| [`analysis.solar_cycle.smoothed_sunspot_number`](../src/space_environment/analysis/solar_cycle.py) | The 13-month smoothed number of the month containing ``utc`` (NaN if absent). | veri tanımı | REF-SILSO |
| [`analysis.superposed_epoch.BandCurve.arrival_h`](../src/space_environment/analysis/superposed_epoch.py) | End of the first cell after the epoch from which ``hold`` cells lie above zero. | projenin tanımı | plans/18_genisletilmis_analizler.md |
| [`analysis.superposed_epoch.BandCurve.peak_h`](../src/space_environment/analysis/superposed_epoch.py) | Middle of the cell after the epoch with the highest mean. | projenin tanımı | plans/18_genisletilmis_analizler.md |
| [`analysis.superposed_epoch.band_curves`](../src/space_environment/analysis/superposed_epoch.py) | Curves for bands of absolute latitude ``name -> (lower, upper)`` in degrees. | yayımlanmış | REF-OLIVEIRA-2017 |
| [`analysis.superposed_epoch.composite`](../src/space_environment/analysis/superposed_epoch.py) | Mean grid over storms; a cell that fewer than ``min_storms`` saw is NaN. | yayımlanmış | REF-OLIVEIRA-2017 |
| [`analysis.superposed_epoch.storm_grid`](../src/space_environment/analysis/superposed_epoch.py) | (latitude, hour) cell means of ``value`` minus their pre-epoch mean; NaN where unknown. | yayımlanmış | REF-OLIVEIRA-2017 |
| [`io.ace.read_ace_mfi_hapi`](../src/space_environment/io/ace.py) | ACE MAG 16-second field in GSM with the spacecraft GSE position, km. | veri tanımı | REF-NCEI-ACE |
| [`io.ace.read_ace_swe_hapi`](../src/space_environment/io/ace.py) | ACE SWEPAM 64-second proton density, bulk speed and GSE velocity. | veri tanımı | REF-NCEI-ACE |
| [`io.gfz.read_gfz_daily`](../src/space_environment/io/gfz.py) | Parse ``Kp_ap_Ap_SN_F107`` (full file, yearly file or an excerpt of either). | veri tanımı | REF-MATZKA-2021 |
| [`io.gfz.read_gfz_hpo`](../src/space_environment/io/gfz.py) | Parse ``Hp30_ap30`` (complete series, nowcast file or an excerpt). | veri tanımı | REF-YAMAZAKI-2022 |
| [`io.hapi.read_hapi_csv`](../src/space_environment/io/hapi.py) | Read a HAPI CSV data file into a UTC-indexed DataFrame. | veri tanımı | REF-HAPI |
| [`io.hapi.read_hapi_info`](../src/space_environment/io/hapi.py) | Parse a saved ``info`` JSON document. | veri tanımı | REF-HAPI |
| [`io.kyoto.latest_complete_hour`](../src/space_environment/io/kyoto.py) | The last hourly value whose averaging interval ended at or before ``at``. | veri tanımı | REF-KYOTO-DST |
| [`io.kyoto.read_kyoto_dst_hapi`](../src/space_environment/io/kyoto.py) | Hourly Dst (nT) with its version code, indexed by the start of each hour. | veri tanımı | REF-KYOTO-DST |
| [`io.omni.hro_column_names`](../src/space_environment/io/omni.py) | Column names of an HRO record, in file order. | veri tanımı | REF-OMNI |
| [`io.omni.read_omni_hro`](../src/space_environment/io/omni.py) | Read an HRO ASCII file (or a contiguous excerpt) into a UTC-indexed frame. | veri tanımı | REF-OMNI |
| [`io.set_jb2008.read_dtcfile`](../src/space_environment/io/set_jb2008.py) | Hourly dTc series indexed by the start of each UT hour (see module note). | veri tanımı | REF-SET-JB2008 |
| [`io.set_jb2008.read_solfsmy`](../src/space_environment/io/set_jb2008.py) | Daily SOLFSMY table indexed by UTC day, values in sfu. | veri tanımı | REF-SET-JB2008 |
| [`io.silso.read_silso_cycle_table`](../src/space_environment/io/silso.py) | Parse ``TableCyclesMiMa.txt`` (two header lines, then one line per cycle). | veri tanımı | REF-SILSO |
| [`io.silso.read_silso_monthly`](../src/space_environment/io/silso.py) | Monthly (or smoothed monthly) SILSO table indexed by the first of each month. | veri tanımı | REF-SILSO |
| [`io.toleos.read_dns_acc_cdf`](../src/space_environment/io/toleos.py) | Density product as a UTC-indexed DataFrame; fill values become NaN/<NA>. | veri tanımı | REF-ESA-TOLEOS REF-SIEMES-2023 |
| [`io.weimer_heating.read_heating_deltat`](../src/space_environment/io/weimer_heating.py) | Columns ``delta_t_k``, ``jh_north_gw``, ``jh_south_gw``, ``imf_ok`` (bool). | veri tanımı | REF-WEIMER-2023 |
| [`physics.along_track.along_track_error`](../src/space_environment/physics/along_track.py) | Shift in metres at ``horizon_s`` from density errors that hold over given intervals. | yayımlanmış | REF-EMMERT-2014-AMOS |
| [`physics.astronomy.geocentric_latitude`](../src/space_environment/physics/astronomy.py) | Geocentric latitude in radians of a geodetic WGS84 position. | yayımlanmış | REF-WGS84 |
| [`physics.astronomy.greenwich_sidereal_angle`](../src/space_environment/physics/astronomy.py) | Mean sidereal angle of Greenwich in radians. | yayımlanmış | REF-ASTRONOMICAL-ALMANAC |
| [`physics.astronomy.sun_position`](../src/space_environment/physics/astronomy.py) | Right ascension and declination of the Sun (rad), Astronomical Almanac, 0.01 degree. | yayımlanmış | REF-ASTRONOMICAL-ALMANAC |
| [`physics.coupling.merging_electric_field_mv_m`](../src/space_environment/physics/coupling.py) | Kan-Lee merging electric field ``Em = v B_T sin^2(theta/2)`` in mV/m. | yayımlanmış | REF-KAN-LEE-1979 REF-LIU-2010 |
| [`physics.coupling.newell_coupling`](../src/space_environment/physics/coupling.py) | Newell coupling function ``v^(4/3) B_T^(2/3) sin^(8/3)(theta/2)``. | yayımlanmış | REF-NEWELL-2007 |
| [`physics.coupling.saturated_merging_field_mv_m`](../src/space_environment/physics/coupling.py) | Liu et al. (2010) Eq. (4): ``Em_sat = s Em / sqrt(s^2 + Em^2)``. | yayımlanmış | REF-LIU-2010 |
| [`physics.index_conventions.centred_mean_f107`](../src/space_environment/physics/index_conventions.py) | Arithmetic mean of daily F10.7 over ``window_days`` centred on ``day``. | yayımlanmış | REF-EMMERT-2021 |
| [`physics.index_conventions.nrlmsis_ap_history`](../src/space_environment/physics/index_conventions.py) | The six storm-mode Ap slots (NRLMSIS array elements 1-6) at ``utc``. | yayımlanmış | REF-EMMERT-2021 |
| [`physics.index_conventions.screen_f107_bursts`](../src/space_environment/physics/index_conventions.py) | Replace burst-contaminated daily F10.7 values by the mean of the nearest clean days. | projenin tanımı | plans/02_gunes_ruzgari_ve_indeksler.md |
| [`physics.jb2008.jb2008_density`](../src/space_environment/physics/jb2008.py) | Total mass density in kg/m3; angles in radians, solar indices with their lags applied. | yayımlanmış | REF-BOWMAN-2008 REF-PYATMOS |
| [`physics.magnetic_coordinates.add_centred_dipole`](../src/space_environment/physics/magnetic_coordinates.py) | ``track`` with the columns of ``add_quasi_dipole``, from the tilted centred dipole. | yayımlanmış | REF-IGRF |
| [`physics.magnetic_coordinates.add_quasi_dipole`](../src/space_environment/physics/magnetic_coordinates.py) | Return ``track`` with ``qd_latitude_deg``, ``qd_longitude_deg`` and ``mlt_h`` added. | yayımlanmış | REF-APEXPY REF-IGRF |
| [`physics.memory.exponential_memory`](../src/space_environment/physics/memory.py) | Exponentially weighted causal mean of a regularly sampled series. | yayımlanmış | REF-LIU-2010 |
| [`physics.shock.detect_shocks`](../src/space_environment/physics/shock.py) | Shock candidates in a 1-minute frame with ``flow_speed_km_s``, | projenin tanımı | plans/06_surucu_oznitelikleri.md |
| [`physics.shock.hours_since_last_shock`](../src/space_environment/physics/shock.py) | Hours from the latest shock that was already confirmed at ``at``; NaN if none. | projenin tanımı | plans/06_surucu_oznitelikleri.md |
| [`physics.space_weather.GfzIndexProvider.get`](../src/space_environment/physics/space_weather.py) |  | yayımlanmış | REF-MATZKA-2021 REF-EMMERT-2021 |
| [`physics.space_weather.dtc_at`](../src/space_environment/physics/space_weather.py) | dTc for ``utc`` from the hourly series of ``io.set_jb2008.read_dtcfile``. | veri tanımı | REF-SET-JB2008 |
| [`physics.space_weather.jb2008_solar_inputs`](../src/space_environment/physics/space_weather.py) | Lagged SOLFSMY values for ``utc`` (F10/S10 -1 d, M10 -2 d, Y10 -5 d). | yayımlanmış | REF-BOWMAN-2008 REF-SET-JB2008 |
| [`physics.storm_intensity.classify_by_min_symh`](../src/space_environment/physics/storm_intensity.py) | Weak: >= -50; moderate: [-100, -50); strong: [-150, -100); severe: [-250, -150); | yayımlanmış | REF-ZESTA-OLIVEIRA-2019 |
| [`physics.storm_onset.find_main_phase_onset`](../src/space_environment/physics/storm_onset.py) | Onset as the sharp southward turning that leads into deep southward Bz. | projenin tanımı | plans/05_firtina_katalogu.md |
| [`physics.storm_onset.find_southward_turning`](../src/space_environment/physics/storm_onset.py) | Find the first sustained southward turning of Bz after ``seed``. | projenin tanımı | plans/05_firtina_katalogu.md |
| [`physics.storm_phase.ring_current_phase`](../src/space_environment/physics/storm_phase.py) | ``"main phase"`` up to the SYM-H minimum of the storm, ``"recovery"`` after it. | projenin tanımı | plans/18_genisletilmis_analizler.md |
| [`physics.storm_phase.threshold_phase`](../src/space_environment/physics/storm_phase.py) | Phase label per time from its storm's threshold window; ``""`` outside the phases. | yayımlanmış | REF-WANG-2026 |
| [`physics.storm_phase.threshold_window`](../src/space_environment/physics/storm_phase.py) | First time in ``[start, end]`` that ap reaches the threshold, and the end of the last | yayımlanmış | REF-WANG-2026 |
