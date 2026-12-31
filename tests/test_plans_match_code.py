"""The registered text and the code say the same thing, item by item.

Each line quotes a phrase of a plan and the value of the code that carries it out. A plan that is
reworded, or a constant that is changed, fails here: after the approval neither may move alone.
"""

from __future__ import annotations

from datetime import timedelta
from pathlib import Path

import pytest

from polar_precursor.config import load_config
from polar_precursor.design.expansion import FIELDS, INDICES
from polar_precursor.design.ladder import EXTENDED, LADDER, Family
from polar_precursor.experiment.decision import ALPHA
from polar_precursor.experiment.external import load_outside
from polar_precursor.experiment.mechanism import EARLY, LATE
from polar_precursor.experiment.questions import SHARE_LEFT, SMALL_SHARE
from space_environment.analysis.features import DriverFeatureConfig
from space_environment.analysis.passes import DEFAULT_BANDS, SegmentationConfig

ROOT = Path(__file__).resolve().parents[1]
MAIN = load_config(ROOT / "configs/main.toml")
OUTSIDE = load_outside(ROOT / "configs/dis_sinama.toml", MAIN).config
FIRST, SECOND, ADDED = "15_on_kayit_taslagi", "17_on_kayit_surum2_onerisi", "23_onay_maddeleri"
BAND = {band.name: (band.lower_deg, band.upper_deg) for band in DEFAULT_BANDS}
WIND = DriverFeatureConfig()

ITEMS: list[tuple[str, str, object, object]] = [
    # the pool
    (FIRST, "2001-05-01 … 2015-12-31", (MAIN.storms.period_start, MAIN.storms.period_end),
     ("2001-05-01", "2015-12-31")),
    (FIRST, "küme sınıfı ≥ orta (min SYM-H < −50 nT)",
     (MAIN.pool.min_class, MAIN.storms.primary_max_symh_nt), ("moderate", -50.0)),
    (FIRST, "GRACE-A 2007-2009 birincil testin dışında", dict(MAIN.pool.excluded_years),
     {"GRACE-A": (2007, 2009)}),
    (FIRST, "**Uydu × küme kapsam eşiği: %70**", MAIN.pool.min_day_fraction, 0.7),
    (SECOND, "`drv_em_valid_6h ≥ 0,5`", MAIN.pool.min_driver_fraction, 0.5),
    (SECOND, "uydu × küme başına 100", MAIN.pool.min_rows, 100),
    # samples and bands
    (FIRST, "60-270 dk; kutular 60-105, 105-150, 150-195, 195-240, 240-270",
     MAIN.samples.lead_bin_edges_min, (60.0, 105.0, 150.0, 195.0, 240.0, 270.0)),
    (SECOND, "son dört kuzey ve son dört güney kutup geçişi",
     (MAIN.samples.inputs_polar, MAIN.samples.inputs_low), (4, 4)),
    (FIRST, "|QD enlem| > 63°", BAND["polar"][0], 63.0),
    (SECOND, "alçak (< 30°) ve orta (40-55°) enlemin", (BAND["low"], BAND["mid"]),
     ((0.0, 30.0), (40.0, 55.0))),
    # drivers
    (FIRST, "**SYM-H yok**", {"sym_h_nt", "symh_lag_*"} <= set(MAIN.drivers.exclude), True),
    (SECOND, "anlık değer son 30 dakikanın ortalaması", WIND.latest_min, 30),
    (SECOND, "48 saatte durur", WIND.shock_clock_h, 48.0),
    (SECOND, "dört sürücünün eğrilebilen terimleri", len((*FIELDS, *INDICES)), 4),
    (ADDED, "öngörü anından önce *bitmiş* son dakikaya kadar", MAIN.drivers.whole_minutes, True),
    # models and folds
    (FIRST, "Dış 10 kat", MAIN.cv.outer_folds, 10),
    (FIRST, "iç 5 kat; tampon 57 sa", (MAIN.cv.inner_folds, MAIN.cv.buffer_h), (5, 57.0)),
    (FIRST, "ızgaradan {0,01 … 1000}", (MAIN.ridge.alphas[0], MAIN.ridge.alphas[-1]),
     (0.01, 1000.0)),
    (FIRST, "**Uyduya ayrı model**", MAIN.cv.satellite_models, "separate"),
    (SECOND, "Mc, B3c'yi ≥ %3 geçer", MAIN.test.specificity_pairs, (("B3c", "Mc"),)),
    # tests and rules
    (FIRST, "**Göreli RMSE azalması ≥ %3**", MAIN.test.minimum_effect, 0.03),
    (FIRST, "küme bootstrap %95, 10 000, tohum 20270207",
     (MAIN.test.confidence_level, MAIN.test.bootstrap_resamples, MAIN.test.bootstrap_seed),
     (0.95, 10_000, 20270207)),
    (FIRST, "1000 permütasyon, tohum 20270207",
     (MAIN.test.permutation_resamples, MAIN.test.permutation_seed), (1000, 20270207)),
    (SECOND, "bir kümenin kutup dizisi bütün olarak", MAIN.test.permutation_unit, "storm"),
    (FIRST, "permütasyon p < 0,05", ALPHA, 0.05),
    (FIRST, "fırtına başına tek d_s, **eşit ağırlık**", MAIN.test.storm_weight, "equal"),
    (SECOND, "150-195 dk eksi 60-105 dk", (LATE, EARLY), (("150-195",), ("60-105",))),
    (SECOND, "%95 aralık üçte ikinin üstünde", SHARE_LEFT, 2.0 / 3.0),
    (SECOND, "alt sınır %1'in üstünde", SMALL_SHARE, 0.01),
    (SECOND, "Sonra `git tag on-kayit-v2`", MAIN.required_tag, "on-kayit-v2"),
    # the outside test
    ("22_dis_sinama_onerisi", "1 Ocak 2021 - 30 Nisan 2026",
     (OUTSIDE.storms.period_start, OUTSIDE.storms.period_end), ("2021-01-01", "2026-04-30")),
    ("22_dis_sinama_onerisi", "git tag dis-sinama-v1", OUTSIDE.required_tag, "dis-sinama-v1"),
]  # fmt: skip


@pytest.mark.parametrize(("plan", "phrase", "found", "said"), ITEMS, ids=[i[1] for i in ITEMS])
def test_the_code_does_what_the_plan_says(plan, phrase, found, said):
    text = " ".join((ROOT / f"plans/{plan}.md").read_text(encoding="utf-8").split())
    assert " ".join(phrase.split()) in text, f"{plan}: the phrase is gone"
    assert found == said


def test_only_the_polar_block_tells_the_compared_models_apart():
    """H1, H1b and question 5: the candidate is the baseline plus the polar passes, no more."""
    steps = LADDER | EXTENDED
    for reference, candidate in (("B3", "M"), ("B3c", "Mc"), ("B3g", "Mg")):
        added = set(steps[candidate].families) - set(steps[reference].families)
        assert added == {Family.POLAR}
        assert set(steps[reference].families) <= set(steps[candidate].families)
    energy = set(steps["B3g"].families) - set(steps["B3c"].families)
    assert energy == {Family.AURORAL, Family.HEATING}
    assert set(steps["Mo"].families) - set(steps["B3c"].families) == {Family.POLAR_OTHER}


def test_the_outside_test_differs_in_storms_and_satellite_only():
    for section in ("samples", "cv", "ridge", "test", "drivers"):
        assert getattr(OUTSIDE, section) == getattr(MAIN, section), section
    assert SegmentationConfig().bands == DEFAULT_BANDS
    assert timedelta(hours=MAIN.cv.buffer_h) == timedelta(hours=57)
