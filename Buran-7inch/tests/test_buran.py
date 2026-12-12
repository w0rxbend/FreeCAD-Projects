"""Tests and structural invariants for Buran 7-inch."""

import pytest

from buran import analysis as AN
from buran import params as P


def test_arm_taper_matches_full_width_vertical_strength_with_less_mass():
    rows = {r.name: r for r in AN.arm_study()}
    full = rows[f"uniform {P.W_CLAMP:g} mm, 6 mm"]
    chosen = AN.chosen()
    assert chosen.f_vertical == pytest.approx(full.f_vertical, rel=0.02)
    assert chosen.mass < full.mass
    assert chosen.f_vertical >= 850.0
    assert chosen.freq >= 140.0


def test_every_skeleton_check_passes():
    from buran.checks import frame_checks

    bad = [r for r in frame_checks() if not r[1]]
    assert not bad, bad


def test_every_printed_part_passes_and_nothing_clashes():
    from buran import accessories as ACC
    from buran.checks import skin_checks

    bad = [(a.name, r[0], r[2]) for a in ACC.build_all() for r in ACC.check(a) if not r[1]]
    assert not bad, bad
    assert not ACC.clashes()
    skin_bad = [r for r in skin_checks() if not r[1]]
    assert not skin_bad, skin_bad
