"""Tests and structural invariants for Valkyria 7"."""

import pytest

from valkyria import analysis as AN
from valkyria import params as P


def test_arm_taper_is_strong_and_lighter_than_uniform():
    rows = {r.name: r for r in AN.arm_study()}
    full = rows[f"uniform {P.W_CLAMP:g} mm, {P.T_ARM:g} mm"]
    chosen = AN.chosen()
    assert chosen.f_vertical == pytest.approx(full.f_vertical, rel=0.02)
    assert chosen.mass < full.mass
    assert chosen.f_vertical >= 780.0
    assert chosen.freq >= 130.0


def test_every_skeleton_check_passes():
    from valkyria.checks import frame_checks

    bad = [r for r in frame_checks() if not r[1]]
    assert not bad, bad


def test_every_printed_part_passes_and_nothing_clashes():
    from valkyria import accessories as ACC
    from valkyria.checks import skin_checks

    bad = [(a.name, r[0], r[2]) for a in ACC.build_all() for r in ACC.check(a) if not r[1]]
    assert not bad, bad
    assert not ACC.clashes()
    skin_bad = [r for r in skin_checks() if not r[1]]
    assert not skin_bad, skin_bad
