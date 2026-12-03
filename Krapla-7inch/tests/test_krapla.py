"""Krapla's invariants. The skin is slow to build, so the heavy checks share one session."""

import pytest

from krapla import analysis as AN
from krapla import params as P
from krapla import shell as S


def test_wheelbase_is_the_smallest_round_size_the_pebble_clears():
    rows = AN.wheelbase_study()
    ok = [r for r in rows if r.pebble_clearance > 0 and r.tip_gap >= P.TIP_GAP_MIN]
    assert min(ok, key=lambda r: r.wheelbase).wheelbase == P.WHEELBASE


def test_taper_is_as_strong_up_as_a_full_width_arm_and_lighter():
    rows = {r.name: r for r in AN.arm_study()}
    full = rows[f"uniform {P.W_CLAMP:g} mm"]
    krapla = AN.chosen()
    assert krapla.f_vertical == pytest.approx(full.f_vertical, rel=0.02)
    assert krapla.mass < full.mass


def test_arm_width_follows_the_moment():
    assert P.arm_width(P.U_CLAMP) == P.W_CLAMP
    assert P.arm_width(P.U_MOTOR) == P.W_MIN
    ws = [P.arm_width(u) for u in range(0, int(P.U_MOTOR), 4)]
    assert all(a >= b for a, b in zip(ws, ws[1:], strict=False))


def test_shell_inner_profile_never_leans_in_faster_than_45_deg():
    for y in (-40.0, 0.0, 30.0):
        prof = S.TOP.outer(y)
        c = S.raw_ceiling(prof, P.T_SHELL, S.TOP.bridge_half)
        inner = S.inner_profile(prof, P.T_SHELL, c)[:-1]
        for (x0, z0), (x1, z1) in zip(inner, inner[1:], strict=False):
            assert x0 - x1 <= (z1 - z0) + 1e-6


def test_shells_part_on_the_plates_mid_plane():
    top, belly = S.shell_top().bounding_box(), S.shell_belly().bounding_box()
    assert top.min.Z == pytest.approx(P.Z_MID, abs=1e-3)
    assert belly.max.Z == pytest.approx(P.Z_MID, abs=1e-3)


def test_feet_and_belly_pad_share_one_plane():
    from krapla import accessories as ACC

    lows = {a.name: a.part.bounding_box().min.Z for a in ACC.build_all() if a.name in ("pod_foot", "belly_pad")}
    assert lows["pod_foot"] == pytest.approx(P.Z_FOOT, abs=1e-3)
    assert lows["belly_pad"] == pytest.approx(P.Z_FOOT, abs=1e-3)


@pytest.fixture(scope="session")
def frame_rows():
    from krapla.checks import frame_checks

    return frame_checks()


def test_every_skeleton_check_passes(frame_rows):
    assert not [r for r in frame_rows if not r[1]]


def test_every_printed_part_passes_and_nothing_clashes():
    from krapla import accessories as ACC
    from krapla.checks import skin_checks

    bad = [(a.name, r[0], r[2]) for a in ACC.build_all() for r in ACC.check(a) if not r[1]]
    assert not bad, bad
    assert not ACC.clashes()
    assert not [r for r in skin_checks() if not r[1]]


def test_the_one_lollipop_clears_every_prop_disc():
    from krapla import gear as G
    from krapla.checks import overlap

    lolly = G.lollipop()
    assert len(lolly.solids()) == 1
    assert all(overlap(lolly, G.keepout(xy)) < 1e-3 for xy in P.MOTORS.values())
