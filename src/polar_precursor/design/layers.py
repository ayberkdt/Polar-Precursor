"""What layer A may contain: features that are known, in real time, at the forecast time.

Pre-registration item 5 promises drivers that a forecaster could have had at ``t0``. Two kinds of
column in the feature builders break that promise, and both are the same for every ladder step, so
no score shows them:

* **Not known yet.** ``kp_current_3h`` is the Kp of the three-hour interval that ``t0`` lies in and
  ``ap_daily`` the Ap of the whole day; at 06:20 UT on 29 Oct 2003 they already say 9.0 and 204,
  which the following hours produced. ``f107a_centred_sfu`` averages forty days after ``t0``.
* **Not available.** SYM-H has no real-time counterpart (plan 02); item 5 leaves it out by name.

One look-ahead stays: the radio-burst screen of F10.7 recognises a burst day by the three days on
either side of it (12 days in 2001-2015, plan 02). Without the screen those days carry an
observing artefact into the reference density itself.

``layer_a_violations`` is the check that the confirmatory run makes before it fits anything.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence

from polar_precursor.design.ladder import is_excluded_driver

#: Values that later data still change (tests/test_pp_layer_a.py alters everything after t0).
NOT_KNOWN_AT_T0: tuple[str, ...] = ("kp_current_3h", "ap_daily", "f107a_centred_sfu")
#: Left out by name in pre-registration item 5.
NOT_REAL_TIME: tuple[str, ...] = ("sym_h_nt", "symh_lag_*")
LAYER_A_EXCLUDED: tuple[str, ...] = (*NOT_REAL_TIME, *NOT_KNOWN_AT_T0)


def layer_a_violations(columns: Iterable[str], exclude: Sequence[str] = ()) -> list[str]:
    """Columns a fitted step would still use although layer A forbids them."""
    return [
        column
        for column in columns
        if is_excluded_driver(column, LAYER_A_EXCLUDED) and not is_excluded_driver(column, exclude)
    ]


__all__ = ["LAYER_A_EXCLUDED", "NOT_KNOWN_AT_T0", "NOT_REAL_TIME", "layer_a_violations"]
