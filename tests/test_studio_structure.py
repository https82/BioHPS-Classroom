"""Check the declared assumptions against all 48 sets of teaching readings."""
from fractions import Fraction
from itertools import product
from statistics import mean

import pytest

from inquiry.catalog import lessons
from inquiry.studio_structure import CASES

LEVELS = tuple(product((0, 1), repeat=3))


def readings(code):
    return dict(zip(LEVELS, CASES[code]['trials'], strict=True))


@pytest.mark.parametrize('code', ['J01', 'J34', 'J47', 'H06', 'H07', 'H40'])
def test_case_scope_and_sources(code):
    case = CASES[code]
    assert not lessons()[code].archive
    assert case['url'].startswith('https://')
    assert case['history'] != case['scene']
    assert len(case['claims']) == len(set(case['claims'])) == 2
    assert len(case['factors']) == 3
    for axis in case['factors']:
        assert len(axis) == len(set(axis)) == 3
    assert all(len(row) == 3 and all(type(x) is int and x >= 0 for x in row)
               for row in readings(code).values())
    assert not any(not case[k].strip() for k in
                   'title source transfer anchor hint analysis metric unit bridge'.split())


def test_objective_controls_object_space_diameter_not_uncropped_display():
    for (obj, scale, field), group in readings('J01').items():
        microns = 1000 * [16, 20][field] / [10, 20][obj]
        assert mean(group) == microns
    assert mean(readings('J01')[0,0,1]) == 2000


def test_flow_is_pressure_difference_divided_by_sum_of_model_resistances():
    data = readings('J34')
    for (gradient, pipe, joint), group in data.items():
        assert mean(group) == (6, 12)[gradient] / ((1, 2)[pipe] + joint)
    # Equal initial flow does not guarantee equal flow with the extra joint.
    assert mean(data[0, 0, 0]) == mean(data[1, 1, 0])
    assert mean(data[0, 0, 1]) < mean(data[1, 1, 1])


def test_unsigned_screen_motion_from_thin_lens_equation():
    for (obj, lens, screen), group in readings('J47').items():
        u, f, v0 = (30, 60)[obj], (10, 15)[lens], (15, 20)[screen]
        v = 1 / (Fraction(1, f) - Fraction(1, u))
        assert mean(group) == abs(v - v0)
    assert {20 + 4, 20 - 4} & {22 + 2, 22 - 2} == {24}


def test_zero_net_flow_can_hide_channel_effect():
    for (channel, gradient, period), group in readings('H06').items():
        assert mean(group) == (2, 6)[channel] * gradient * (period + 1)
    data = readings('H06')
    assert mean(data[0, 0, 0]) == mean(data[1, 0, 0])
    assert mean(data[0, 1, 0]) < mean(data[1, 1, 0])


def test_stricter_gap_threshold_can_only_remove_cells_on_same_images():
    data = readings('H07')
    for potential, moment in product((0, 1), repeat=2):
        for low, high in zip(data[potential, 0, moment], data[potential, 1, moment]):
            assert 0 <= high <= low <= 50
    assert [mean(data[k]) for k in [(0,0,0), (0,1,0), (1,1,0)]] == [16,6,18]
    assert '20 到 32 个' in CASES['H07']['anchor']


def test_uniform_model_clock_excludes_paused_cells_in_phase_estimate():
    for (count, fraction, pause), group in readings('H40').items():
        n = (100, 200)[count]
        n_running = n // (1 + pause)
        n_dividing = Fraction(n_running * (2, 4)[fraction], 20)
        assert mean(group) == 100 * (n - n_dividing) / n
        for pct in group:
            dividing = Fraction(n * (100 - pct), 100)
            assert dividing.denominator == 1 and 0 <= dividing <= n_running
    assert mean(readings('H40')[0,1,1]) == mean(readings('H40')[0,0,0]) == 90
