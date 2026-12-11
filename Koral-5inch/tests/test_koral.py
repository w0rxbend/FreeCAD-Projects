"""Koral's invariants. The geometry is slow to build, so it is built once per session."""

from math import hypot, radians, sin

import pytest

from koral import analysis as AN
from koral import geometry as GEO
from koral import params as P
from koral.checks import PRINT, frame_checks, overlap


def test_true_x_tip_gap_in_the_preferred_range():
    assert P.X_M == P.Y_M
    assert 25.0 <= 2 * P.X_M - P.PROP_D <= 30.0
    assert P.DIAGONAL == pytest.approx(2 * hypot(P.X_M, P.Y_M))


def test_layout_study_has_koral_with_equal_arms_and_a_clear_battery():
    rows = {r.name: r for r in AN.layout_study()}
    koral = next(r for n, r in rows.items() if "(Koral)" in n)
    assert koral.same_arms and koral.battery_clear >= P.PROP_MARGIN
    tight = rows["true X, tip gap 20"]
    assert tight.battery_clear < koral.battery_clear


def test_koral_arm_is_stiffer_and_lighter_than_a_flat_plank():
    rows = AN.arm_study()
    plank, koral = rows[0], rows[-1]
    assert koral.mass < plank.mass
    assert koral.k_vertical > 10 * plank.k_vertical
    assert koral.f_vertical > 2 * plank.f_vertical


def test_equal_strength_rivals_are_heavier():
    rows = AN.arm_study()
    koral = rows[-1]
    for rival in rows[1:3]:  # the thick plank and the Lebid-style truss, sized to Koral's vertical strength
        assert rival.f_vertical == pytest.approx(koral.f_vertical, rel=0.03)
        assert rival.mass > koral.mass


def test_flange_edge_strips_carry_the_side_load():
    for r in (45.0, 60.0, 80.0):
        sec = AN.koral_section(r)
        sigma = P.F_SIDE * (P.R_M - r) * sec.c_lat / sec.i_lat
        assert sigma <= P.STRENGTH * 1.02


def test_web_windows_are_droplets_that_print_upside_down():
    phi = radians(P.TIP_DROP)
    for w in GEO.web_windows():
        tip = min(w, key=lambda p: p[1])
        # the two sides that meet at the tip rise at 90 - TIP_DROP degrees: no bridge when printed inverted
        for p in (w[0], w[-2]):
            run, rise = abs(p[0] - tip[0]), p[1] - tip[1]
            assert rise / hypot(run, rise) >= sin(radians(90) - phi) - 1e-6


def test_chord_arches_up_between_keel_and_leg():
    zs = [GEO.chord_z(r) for r in range(40, 120, 5)]
    crest = max(zs)
    assert zs[0] < crest - 8 and zs[-1] < crest - 8


def test_shin_leans_out_and_tapers():
    assert GEO.shin_r(P.Z_FOOT) > GEO.shin_r(0.0)
    assert GEO.shin_half(P.Z_FOOT)[0] < GEO.shin_half(0.0)[0]


def test_layers_hold_more_than_the_flat_plank_breaks_at():
    lay = AN.layer_checks()
    plank = AN.arm_study()[0]
    assert lay.f_web_shear > plank.f_vertical
    assert lay.f_chord_cross > plank.f_vertical


@pytest.fixture(scope="session")
def rows():
    return frame_checks()


def test_every_frame_check_passes(rows):
    failed = [r for r in rows if not r[1]]
    assert not failed, failed


def test_parts_do_not_overlap():
    parts = GEO.parts()
    assert overlap(parts["unibody"], parts["belly"]) < 1e-3


def test_print_rules_cover_both_parts():
    assert set(PRINT) == set(GEO.parts())


def test_accessories_pass_their_checks():
    from koral import accessories as ACC

    bad = [(a.name, r[0], r[2]) for a in ACC.build_all() for r in ACC.check(a) if not r[1]]
    assert not bad, bad
    assert not ACC.clashes()
