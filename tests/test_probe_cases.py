"""Recompute teacher anchors from the data in each student-facing question."""
import json
import re
from fractions import Fraction
from itertools import product

import pytest

from inquiry.catalog import lessons
from inquiry.probe_cases import PROBES
from inquiry.transfer_cases import CASES


def test_eight_pairs_are_new_and_self_contained():
    assert set(PROBES) == {'J01', 'J24', 'J34', 'J46', 'H07', 'H16', 'H18', 'H24'}
    assert PROBES.keys() <= CASES.keys() and PROBES.keys() <= lessons().keys()
    assert json.loads(json.dumps(PROBES, ensure_ascii=False)) == PROBES
    seen = {case['context'] for group in CASES.values() for case in group.values()}
    for pair in PROBES.values():
        assert set(pair) == {'A', 'B'}
        for case in pair.values():
            assert set(case) == {'context', 'question', 'checks'}
            public = case['context'] + case['question']
            assert case['context'] not in seen
            seen.add(case['context'])
            assert '？' in case['question']
            assert len(case['checks']) == len(set(case['checks'])) == 3
            assert all(item not in public for item in case['checks'])
            for line in (case['context'], case['question'], *case['checks']):
                assert line.strip() and line == line.strip() and '\n' not in line


def readings(case):
    return [int(x) for x in re.findall(r'\d+', case['context'])]


@pytest.mark.parametrize('form,labels', [('A', '甲乙'), ('B', '丙丁')])
def test_visible_point_uses_radius(form, labels):
    case = PROBES['J01'][form]
    first, second, old, new = readings(case)
    assert max(first, second) < old / 2
    inside, outside = sorted(zip((first, second), labels))
    radius = new // 2
    assert inside[0] < radius < outside[0] < new
    reasoning = case['checks'][1]
    assert f'{inside[0]} < {radius} < {outside[0]}' in reasoning
    assert f'{inside[1]}在视野内，{outside[1]}在视野外' in reasoning
    assert '只看见' + inside[1] in case['question']


@pytest.mark.parametrize('form,labels', [('A', ('弱光', '强光')), ('B', ('高档时', '低档时'))])
def test_effect_compares_two_differences(form, labels):
    case = PROBES['J24'][form]
    a, b, c, d = readings(case)
    assert b - a != d - c
    for label, delta in zip(labels, (b - a, d - c)):
        assert f'{label}多 {delta} 格' in case['checks'][1]


@pytest.mark.parametrize('form,opened,shut', [('A', '甲', '乙'), ('B', '丁', '丙')])
def test_open_path_required_for_flow(form, opened, shut):
    case = PROBES['J34'][form]
    outer, inner = readings(case)
    assert outer != inner
    assert opened + '帧' in case['context'] and shut + '帧' in case['context']
    evidence, reasoning, limits = case['checks']
    assert opened + '开' in evidence and shut + '关' in evidence
    assert ('空气流入肺内' if outer > inner else '空气流向外界') in reasoning
    assert '无净气流' in reasoning
    assert '等压' in limits and f'{outer} 格' in limits


@pytest.mark.parametrize('form', ('A', 'B'))
def test_recovery_relative_to_original_loss(form):
    case = PROBES['H07'][form]
    start, minimum, end = readings(case)
    assert minimum < end < start
    gain, loss = end - minimum, start - minimum
    evidence, reasoning, limits = case['checks']
    assert f'先减少 {loss} 格、再增加 {gain} 格' in evidence
    assert f'{gain} ÷ {loss}' in reasoning and f'{100 * Fraction(gain, loss)}%' in reasoning
    assert f'小 {start - end} 格' in limits


@pytest.mark.parametrize('form,labels', [('A', '甲乙'), ('B', '丙丁')])
def test_likelihood_from_gamete_pairs(form, labels):
    case = PROBES['H16'][form]
    n, = readings(case)
    crosses = re.findall(r'（([A-Za-z]{2}) × ([A-Za-z]{2})）', case['context'])
    assert len(crosses) == 2
    target_dominant = '全开红花' in case['context']
    assert target_dominant or '全是窄叶' in case['context']
    probabilities = {}
    for label, parents in zip(labels, crosses):
        pairs = list(product(*parents))
        match = sum(any(c.isupper() for c in p) == target_dominant for p in pairs)
        p = Fraction(match, len(pairs))
        probabilities[label] = p ** n
        assert 0 < p < 1 and n == 3
        assert f'{label}为 ({p})³ = {p ** n}' in case['checks'][1]
    assert max(probabilities, key=probabilities.get) + '更容易' in case['checks'][1]


@pytest.mark.parametrize('form', ('A', 'B'))
def test_repeated_count_is_not_additional_area(form):
    case = PROBES['H24'][form]
    area, a, b, c, repeated = readings(case)
    assert repeated == dict(甲=a, 乙=b, 丙=c)[re.search('复核了(.)', case['context'])[1]]
    true_sum = a + b + c
    padded_sum = true_sum + 2 * repeated
    correct = true_sum / (3 * area)
    padded = padded_sum / (5 * area)
    reasoning = case['checks'][1]
    assert f'{true_sum} ÷ {3 * area} = {correct:g}' in reasoning
    assert f'{padded_sum} ÷ {5 * area} = {padded:g}' in reasoning
    assert padded != correct
    assert ('偏高' if padded > correct else '偏低') in reasoning
