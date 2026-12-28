"""The numpy port of JB2008 against stored values of the implementation it was ported from."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from space_environment.physics.astronomy import (
    geocentric_latitude,
    greenwich_sidereal_angle,
    modified_julian_date,
    sun_position,
)
from space_environment.physics.jb2008 import jb2008_density

VALUES = json.loads(
    (Path(__file__).parent / "fixtures/jb2008_pyatmos_values.json").read_text(encoding="utf-8")
)
ARGUMENTS = {name: np.array(values) for name, values in VALUES["arguments"].items()}


def test_every_height_regime_matches_the_original():
    height = ARGUMENTS["height_km"]
    for low, high in ((120, 200), (200, 240), (240, 300), (300, 500), (500, 600), (600, 1500)):
        assert ((height >= low) & (height < high)).any()
    density = jb2008_density(**ARGUMENTS)
    np.testing.assert_allclose(density, VALUES["rho"], rtol=1e-10)


def test_points_are_independent_and_a_missing_input_gives_nan():
    one = {name: values[5:6] for name, values in ARGUMENTS.items()}
    assert jb2008_density(**one)[0] == pytest.approx(VALUES["rho"][5], rel=1e-12)
    gap = {name: values.copy() for name, values in ARGUMENTS.items()}
    gap["s10"][3] = np.nan
    density = jb2008_density(**gap)
    assert np.isnan(density[3])
    np.testing.assert_allclose(np.delete(density, 3), np.delete(VALUES["rho"], 3), rtol=1e-10)


def test_heights_that_were_not_ported_are_refused():
    low = {name: values[:1].copy() for name, values in ARGUMENTS.items()}
    low["height_km"][:] = 100.0
    with pytest.raises(ValueError, match="120 km"):
        jb2008_density(**low)


def test_astronomical_arguments():
    # J2000.0, and the equinox of 20 March 2003 at 01:00 UT (almanac, to the minute).
    times = pd.DatetimeIndex(["2000-01-01T12:00:00Z", "2003-03-21T01:00:00Z"])
    mjd = modified_julian_date(times)
    assert mjd[0] == 51544.5
    assert np.degrees(greenwich_sidereal_angle(mjd))[0] == pytest.approx(280.46, abs=0.01)
    _, declination = sun_position(mjd)
    assert np.degrees(declination)[0] == pytest.approx(-23.03, abs=0.02)
    assert np.degrees(declination)[1] == pytest.approx(0.0, abs=0.02)
    # geodetic 45 degrees at sea level is 0.1924 degrees more than geocentric
    assert 45.0 - np.degrees(geocentric_latitude(np.array([45.0]), np.array([0.0])))[
        0
    ] == pytest.approx(0.1924, abs=1e-3)


def test_everything_else_runs_without_this_file():
    """The licence question may end with its removal; then only this comparison is gone."""
    code = (
        "import sys; sys.modules['space_environment.physics.jb2008'] = None\n"
        "import polar_precursor.experiment.extended, polar_precursor.experiment.inputs\n"
        "import polar_precursor.twin\n"
        "from space_environment.analysis.empirical_models import jb2008_available\n"
        "assert not jb2008_available()"
    )
    subprocess.run([sys.executable, "-c", code], check=True)
