"""Independent checks on the authored transfer contexts, choices and arithmetic."""
from fractions import Fraction
from itertools import product
import json
import re

import pytest

from inquiry.catalog import lessons
from inquiry.review import SCAFFOLDS
from inquiry.transfer_cases import CASES


CODES = ('J01', 'J24', 'J34', 'J46', 'H07', 'H16', 'H18', 'H24')
FOCI = ('evidence', 'reasoning', 'boundary', 'extend')
FIELDS = {'context', 'question', 'correct', 'foil', 'why', 'hint', 'reflect', 'coach'}


@pytest.mark.parametrize('code', CODES)
@pytest.mark.parametrize('focus', FOCI)
def test_each_case_is_self_contained(code, focus):
    lesson = lessons()[code]
    assert not lesson.archive
    assert set(CASES[code]) == set(FOCI)
    case = CASES[code][focus]
    assert set(case) == FIELDS
    for text in case.values():
        assert isinstance(text, str) and text.strip() == text and text
    assert re.search(r'\d', case['context'])
    assert case['question'].endswith('？')
    assert case['correct'] != case['foil']
    assert case['correct'] not in case['hint'] and case['foil'] not in case['hint']
    assert case['hint'] != case['why']
    assert case['coach'] not in (case['why'], case['hint'], case['reflect'])
    assert len(case['coach']) >= 35
    existing = {lesson.question, lesson.transfer}
    existing.update(prompt for _, prompt in SCAFFOLDS.get(code, ()))
    assert not {case['question'], case['reflect']} & existing
    assert case['reflect'] != case['question']
    # The learner sees reflect before why or any teacher reference.
    assert not any(x in case['reflect'] for x in ('解析中', '第三种', '上面的例子', '参考答案'))


def test_bank_has_distinct_contexts_and_length_does_not_predict_correctness():
    examples = [CASES[c][focus] for c in CODES for focus in FOCI]
    for field in ('context', 'question', 'hint', 'why', 'reflect', 'coach'):
        assert len({case[field] for case in examples}) == len(examples)
    differences = [len(case['correct']) - len(case['foil']) for case in examples]
    assert max(map(abs, differences)) <= 4
    # Neither "choose the longer answer" nor its reverse should dominate.
    assert abs(sum(d > 0 for d in differences) - sum(d < 0 for d in differences)) <= 2
    assert json.loads(json.dumps(CASES, ensure_ascii=False)) == CASES


def test_expected_lengths_and_counts_match_question_data():
    def numbers(code, focus, field='correct'):
        text = CASES[code][focus][field]
        return [Fraction(n) for n in re.findall(r'\d+(?:[./]\d+)?', text)]

    line = numbers('J01', 'reasoning', 'context')
    assert numbers('J01', 'reasoning') == [line[2] * line[1] / line[0]]
    width, scale_um, pixels, pore, new_width = numbers('J01', 'extend', 'context')
    assert numbers('J01', 'extend') == [pore * scale_um / pixels]
    assert numbers('J01', 'extend', 'foil') == [pore * new_width / width * scale_um / pixels]
    n1, n2 = numbers('H16', 'extend', 'context')
    assert numbers('H16', 'extend') == [n1 * Fraction(3, 4) + n2 * Fraction(1, 2)]
    assert numbers('H16', 'reasoning') == [Fraction(2, 3)]
    area, *counts = numbers('H24', 'reasoning', 'context')
    assert numbers('H24', 'reasoning') == [sum(counts) / (len(counts) * area)]
    wet, dry, _, value_w, value_d = numbers('H24', 'extend', 'context')
    assert wet + dry == 1
    assert numbers('H24', 'extend') == [wet * value_w + dry * value_d]
    n1, v1, n2, v2 = numbers('J34', 'extend', 'context')
    assert n1 * v1 == n2 * v2 == numbers('J34', 'extend')[0]
    start, finish = numbers('H07', 'reasoning', 'context')
    assert numbers('H07', 'reasoning') == [start / finish]
    n1, k1, n2, k2 = numbers('H07', 'extend', 'context')
    assert numbers('H07', 'extend') == [k2 * 100 / n2, k1 * 100 / n1]
    made, used = numbers('J24', 'reasoning', 'context')
    assert numbers('J24', 'reasoning') == [made - used]
    a, b, c, d = numbers('J24', 'extend', 'context')
    assert numbers('J24', 'extend') == [d - c, b - a]


def test_coach_examples_check_the_follow_up_rather_than_repeating_the_choice():
    def values(code, focus, field='coach'):
        text = CASES[code][focus][field]
        return [Fraction(n) for n in re.findall(r'\d+(?:[./]\d+)?', text)]

    diameter, width, count = values('J01', 'reasoning')[:3]
    assert diameter == values('J01', 'reasoning', 'reflect')[0]
    assert diameter / width == count == 15
    assert 'rr' in CASES['H16']['reasoning']['coach']
    assert 0 in values('H16', 'reasoning')
    wet, dry, _, value_w, value_d = values('H24', 'extend', 'context')
    assert dry * value_w + wet * value_d in values('H24', 'extend')
    assert sum(values('H24', 'boundary')[:4]) == 4 * 6
    per_breath, rate, repeated, total, previous = values('J34', 'extend')[:5]
    assert per_breath == repeated and rate == values('J34', 'extend', 'reflect')[0]
    assert per_breath * rate == total < previous
    _, initial, final = values('H07', 'boundary', 'context')
    remaining, new, original, recovered, no_new, intersection, all_old, net = values('H07', 'boundary')
    assert (original, remaining) == (initial, final)
    assert recovered - new == net == initial - final
    assert remaining - new == intersection
    assert initial - no_new == all_old == final
    production, use, difference = values('J24', 'reasoning')[:3]
    assert production == use > 0 and difference == production - use


def test_image_scale_and_linear_field_have_distinct_denominators():
    size = CASES['J01']['extend']
    width, unit, scale, pore, end = map(Fraction, re.findall(r'\d+', size['context']))
    ratio = end / width
    reference = pore * unit / scale
    assert (pore * ratio, scale * ratio) == (50, 100)
    assert (pore * ratio) * unit / (scale * ratio) == reference == 30
    assert (pore * ratio) * unit / scale == 20
    linear = CASES['J01']['reasoning']
    start, cells, finish = map(Fraction, re.findall(r'\d+(?:\.\d+)?', linear['context']))
    assert '直径' in linear['question'] and '零头' in linear['question']
    assert cells * (finish / start) == 10
    assert cells * (finish / start)**2 == 5


def test_flower_evidence_and_conditional_probability():
    evidence = CASES['H16']['evidence']
    for genotype in ('PP', 'Pp'):
        crosses = [a+b for a,b in product(genotype, 'pp')]
        assert any('P' in child for child in crosses)
        assert ('pp' in crosses) == (genotype == 'Pp')
    assert '排除 PP' in evidence['correct']
    assert '独立档案' in evidence['reflect'] and '不能排除 PP' in evidence['coach']
    fruit = CASES['H16']['reasoning']
    genotypes = re.findall(r'\b[Rr]{2}\b', fruit['context'])[-4:]
    assert sorted(genotypes) == sorted(a+b for a,b in product('Rr', repeat=2))
    def heterozygosity(group):
        return Fraction(sum(len(set(g)) == 2 for g in group), len(group))
    assert heterozygosity(genotypes) == Fraction(1, 2)
    assert heterozygosity([g for g in genotypes if 'R' in g]) == Fraction(2, 3)
    assert heterozygosity([g for g in genotypes if 'R' not in g]) == 0
    assert '圆果' in fruit['question'] and '长果' in fruit['reflect']


def test_pressure_gradient_differs_from_final_position():
    pressure = CASES['J34']['reasoning']
    outside, first, second = map(int, re.findall(r'\d+', pressure['context']))
    assert first < outside < second
    assert '甲流入肺内，乙流向外界' in pressure['correct']
    assert str(outside) in pressure['reflect']
    assert all(term in pressure['coach'] for term in ('吸气末', '呼气末', '没有净气流'))
    motion = CASES['J34']['boundary']
    end, before_a, before_b = map(int, re.findall(r'\d+', motion['context']))
    assert before_a < end < before_b
    assert '运动过程' in motion['reflect']
    assert '方向却相反' in motion['correct']


def test_cell_identity_and_recovery_denominator():
    task = CASES['H07']['boundary']
    n, initial, final = map(int, re.findall(r'\d+', task['context']))
    # Each admissible overlap agrees with the totals but yields a different number recovered.
    possible = {initial - both for both in range(min(initial, final)+1)
                if final-both <= n-initial}
    assert possible == set(range(12, 19))
    assert '净减少 12' in task['correct'] and '同一批' in task['context']
    recovery = CASES['H07']['extend']
    n1, k1, n2, k2 = map(int, re.findall(r'\d+', recovery['context']))
    assert k1 > k2 and Fraction(k1, n1) < Fraction(k2, n2)
    assert '乙组较高' in recovery['correct']
    assert f'{k1} ÷ {n1}' in recovery['why'] and f'{k2} ÷ {n2}' in recovery['why']
