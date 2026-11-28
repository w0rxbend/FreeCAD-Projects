"""Lebid's invariants. The geometry is slow to build, so it is built once per session."""

from math import hypot

import pytest

from lebid import analysis as AN
from lebid import geometry as GEO
from lebid import params as P
from lebid.checks import PRINT, frame_checks, overlap


def test_wide_x_layout_keeps_nose_channel_and_tip_gap():
    assert P.X_M - P.PROP_KEEPOUT >= P.NOSE_HALF - 1e-9
    assert 2 * P.Y_M - P.PROP_D >= P.TIP_GAP_MIN
    assert P.X_M > P.Y_M  # wide, not stretched


def test_layout_study_picks_the_smallest_diagonal_with_the_channel():
    rows = AN.layout_study()
    ok = [r for r in rows if r.nose_channel >= P.NOSE_HALF - 1e-9 and r.tip_gap_side >= P.TIP_GAP_MIN]
    assert min(ok, key=lambda r: r.diagonal).name.endswith("(Lebid)")


def test_fully_stressed_chords_reach_the_design_load():
    arm = AN.chosen()
    assert arm.f_vertical == pytest.approx(P.F_DESIGN, rel=0.03)


def test_lebid_arm_beats_a_flat_plank_of_its_mass():
    rows = {r.name: r for r in AN.arm_study()}
    lebid = AN.chosen()
    plank = rows["flat plank 8 mm, same outline"]
    assert lebid.mass < plank.mass
    assert lebid.k_vertical / lebid.mass > plank.k_vertical / plank.mass


def test_chords_never_thinner_than_the_minimum():
    q = "front_right"
    u0, u1 = GEO.window_zone(q)
    assert all(GEO.chord_width(q, u0 + (u1 - u0) * k / 20) >= P.CHORD_MIN for k in range(21))


def test_arm_top_falls_from_root_to_collar():
    q = "front_right"
    hs = [GEO.arm_top(q, u) for u in range(0, 70, 2)]
    assert hs[0] == P.Z_ROOT and hs[-1] == P.Z_COLLAR
    assert all(a >= b - 1e-9 for a, b in zip(hs, hs[1:], strict=False))


def test_canopy_ceilings_are_terraces():
    levels = [z for z, _y0, _y1 in GEO.terraces()]
    assert all(a > b for a, b in zip(levels, levels[1:], strict=False))


def test_inner_profile_never_leans_in_faster_than_45_deg():
    for y in (-30.0, 0.0, 25.0):
        prof = GEO.inner_profile(y, GEO.ceiling_at(y))[:-1]
        for (x0, z0), (x1, z1) in zip(prof, prof[1:], strict=False):
            assert x0 - x1 <= (z1 - z0) + 1e-6


def test_motors_are_symmetric():
    xs = sorted(abs(x) for x, _ in P.MOTORS.values())
    ys = sorted(abs(y) for _, y in P.MOTORS.values())
    assert xs[0] == xs[-1] and ys[0] == ys[-1]
    assert P.DIAGONAL == pytest.approx(2 * hypot(P.X_M, P.Y_M))


@pytest.fixture(scope="session")
def rows():
    return frame_checks()


def test_every_frame_check_passes(rows):
    failed = [r for r in rows if not r[1]]
    assert not failed, failed


def test_parts_do_not_overlap():
    parts = GEO.parts()
    assert overlap(parts["unibody"], parts["canopy"]) < 1e-3


def test_print_rules_cover_both_parts():
    assert set(PRINT) == set(GEO.parts())


def test_accessories_pass_their_checks():
    from lebid import accessories as ACC

    bad = [(a.name, r[0], r[2]) for a in ACC.build_all() for r in ACC.check(a) if not r[1]]
    assert not bad, bad
    assert not ACC.clashes()
