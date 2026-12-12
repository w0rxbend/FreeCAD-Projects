"""Tests and structural invariants for Borsuk 7"."""

import pytest

from borsuk import analysis as AN
from borsuk import params as P


def test_arm_taper_is_strong_and_lighter_than_uniform():
    rows = {r.name: r for r in AN.arm_study()}
    full = rows[f"uniform {P.W_CLAMP:g} mm, {P.T_ARM:g} mm"]
    chosen = AN.chosen()
    assert chosen.f_vertical == pytest.approx(full.f_vertical, rel=0.02)
    assert chosen.mass < full.mass
    assert chosen.f_vertical >= 1300.0
    assert chosen.freq >= 175.0


def test_every_skeleton_check_passes():
    from borsuk.checks import frame_checks

    bad = [r for r in frame_checks() if not r[1]]
    assert not bad, bad


def test_every_printed_part_passes_and_nothing_clashes():
    from borsuk import accessories as ACC
    from borsuk.checks import skin_checks

    bad = [(a.name, r[0], r[2]) for a in ACC.build_all() for r in ACC.check(a) if not r[1]]
    assert not bad, bad
    assert not ACC.clashes()
    skin_bad = [r for r in skin_checks() if not r[1]]
    assert not skin_bad, skin_bad
