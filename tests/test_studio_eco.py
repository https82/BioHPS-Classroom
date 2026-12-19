"""Check ecological contrasts, counterexamples and transfer arithmetic."""
from fractions import Fraction
from itertools import combinations, product
from statistics import mean

import pytest

from inquiry.catalog import lessons
from inquiry.studio import compare, validate_case
from inquiry.studio_eco import CASES


def table(code):
    return dict(zip(product(range(2), repeat=3), CASES[code]['trials'], strict=True))


@pytest.mark.parametrize('code,rebuttals', [
    ('J12', {2}), ('J13', {1, 2}), ('J46', {1}),
    ('H18', {1, 2}), ('H24', {2}), ('H42', {1, 2}),
])
def test_only_isolated_changes_can_challenge_an_exclusion(code, rebuttals):
    case = CASES[code]
    validate_case(case)
    assert not lessons()[code].archive
    assert all(len(row) == 3 and min(row) > 0 for row in case['trials'])
    seen = set()
    for a, b in combinations(range(8), 2):
        result = compare(case, a, b)
        assert result['against'] == compare(case, b, a)['against']
        if result['against']:
            assert a ^ b in (2, 4)
            seen.add(result['against'])
    assert seen == rebuttals


def test_woodlice_entering_and_staying_are_distinct():
    for (humid, _, rough), row in table('J12').items():
        assert mean(row) == 10 + 20*humid + 4*rough
    assert 4*15 == 2*30 == 60


def test_canopy_contrast_depends_on_time_and_paving_increases_temperature():
    for (canopy, paved, night), row in table('J13').items():
        assert mean(row) == (25 if night else 32 - 4*canopy) + 2*paved
    assert 34-26 == 8 and 34-31 == 3


def test_moth_contrast_flips_over_background_and_disappears_pooled():
    for (_, dark, tree), row in table('J46').items():
        assert max(row) <= 20
        assert mean(row) == (6 if dark == tree else 16) - tree
    rates = [[Fraction(x, 50) for x in row] for row in [[10, 40], [40, 10]]]
    assert rates[0][0] < rates[0][1] and rates[1][0] > rates[1][1]
    assert all(mean(column) == Fraction(1, 2) for column in zip(*rates))


def test_island_migration_changes_denominator_only():
    d = table('H18')
    for select, start in product(range(2), repeat=2):
        local = d[select, 0, start]
        migrants = d[select, 1, start]
        assert mean(local) == (30, 60)[start] + 15*select
        # 100 diploid residents and then 50 aa migrants.
        assert all(2*x == 3*y for x, y in zip(local, migrants))
    assert mean(d[1, 1, 0]) == mean(d[0, 0, 0]) == 30
    copies = 20*2 + 60
    assert copies / (2*80) == 0.625 and copies / (2*100) == 0.5


def test_quadrat_variation_shrinks_but_sampling_frame_stays_biased():
    d = table('H24')
    for stratified, more, inside in d:
        group = d[stratified, more, inside]
        road = (12, 4)[inside]
        far = (4, 12)[inside]
        assert mean(group) == ((road+3*far)/4 if stratified else road)
        if more:
            small = d[stratified, 0, inside]
            assert max(group)-min(group) < max(small)-min(small)
    assert (10*10 + 2*90)/100 == 2.8


def test_capture_recount_and_detection_bias_can_cancel_but_inversion_is_nonlinear():
    d = table('H42')
    for biased, missed, large in d:
        group = d[biased, missed, large]
        size = (40, 80)[large]
        assert max(group) <= min(40, size)
        assert mean(group) == (size*40/200) * (1+biased)/(1+missed)
        if missed:
            assert [2*x for x in group] == d[biased, 0, large]
        proxy = size*40 / mean(group)
        if biased == missed:
            assert proxy == 200
        assert mean(size*40/x for x in group) > proxy
    assert 40*50/5 == 400 and 40*50/10 == 200
