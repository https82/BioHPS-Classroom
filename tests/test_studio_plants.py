"""Numerical audit for the authored virtual plant comparisons."""
from itertools import product
from statistics import mean

import pytest

from inquiry.studio_plants import CASES


ROWS = {
    'J21': [2, 1, 18, 12, 2, 1, 18, 12],
    'J24': [1, 1, 1, 1, 4, 9, 4, 9],
    'J57': [8, 4, 11, 6, 16, 8, 19, 10],
    'J64': [2, 2, 3, 4, 3, 4, 6, 10],
    'H10': [4, 5, 4, 5, 4, 5, 7, 13],
    'H43': [0, 0, 0, 0, 12, 25, 12, 25],
}


def readings(code):
    return dict(zip(product((0, 1), repeat=3), map(mean, CASES[code]['trials']), strict=True))


def test_six_different_lineages():
    assert CASES.keys() == ROWS.keys()
    assert len({c['url'] for c in CASES.values()}) == 6
    assert len({c['transfer'] for c in CASES.values()}) == 6


@pytest.mark.parametrize('code', ROWS)
def test_mean_values_and_information(code):
    c = CASES[code]
    assert len(c['claims']) == 2 and len(set(c['claims'])) == 2
    assert len(c['factors']) == 3
    assert all(len(set(axis)) == 3 for axis in c['factors'])
    assert c['url'].startswith('https://')
    assert all(c[k].strip() for k in ('title','scene','source','history','bridge','metric','unit',
                                      'hint','analysis','transfer','anchor'))
    assert all(len(group) == 3 and min(group) >= 0 for group in c['trials'])
    assert list(readings(code).values()) == ROWS[code]


def test_seed_first_vs_last_signal():
    r = readings('J21')
    assert all(0 <= n <= 20 for row in CASES['J21']['trials'] for n in row)
    for start, batch in product((0, 1), repeat=2):
        assert r[start,1,batch] - r[start,0,batch] == (16,11)[batch]
        assert r[0,start,batch] == r[1,start,batch]


def test_leaf_end_reading_is_not_net_production():
    r = readings('J24')
    for light, carbon in product((0, 1), repeat=2):
        assert r[light,0,carbon] == r[light,1,carbon]
        assert r[light,0,carbon] - 1 == light * (3,8)[carbon]
    assert 9-5 < 7-1 and '净增 4 格' in CASES['J24']['anchor']


def test_wall_loss_depends_on_humidity():
    r = readings('J57')
    for area, humidity in product((0, 1), repeat=2):
        assert r[area,1,humidity] - r[area,0,humidity] == (3,2)[humidity]
        assert r[1,0,humidity] == 2*r[0,0,humidity]
    assert 17-3 > 21-8 and '第一组叶片失水多 1 克' in CASES['J57']['anchor']


def test_aperture_conditional_increment():
    r = readings('J64')
    for t in (0, 1):
        blue_gain = [r[1,red,t]-r[0,red,t] for red in (0, 1)]
        assert blue_gain[1] > blue_gain[0] > 0
    assert blue_gain == [2, 6]


def test_two_bottlenecks_at_the_start():
    r = readings('H10')
    for t in (0, 1):
        assert r[0,0,t] == r[1,0,t] == r[0,1,t]
        assert r[1,1,t] - r[0,0,t] == (3,8)[t]
    assert r[1,1,1] == 13 and '10 格和 13 格' in CASES['H10']['anchor']


def test_shade_location_not_bend_location():
    r = readings('H43')
    for lower, t in product((0, 1), repeat=2):
        assert r[0,lower,t] == 0
        assert r[1,lower,t] == (12,25)[t]
    assert 14-10 > 11-10 and '幼苗偏左' in CASES['H43']['anchor']
