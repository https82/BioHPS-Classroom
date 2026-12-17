"""Geometry, semantics and persisted observations for the seven senior models."""
from itertools import product
import math
from xml.etree import ElementTree as ET

import pytest

from inquiry import senior_models  # noqa: F401  # register models on import
from inquiry.catalog import lessons
from inquiry.models import SPECS, compute


CODES = ('H03', 'H06', 'H08', 'H09', 'H13', 'H21', 'H43')


@pytest.mark.parametrize('code', CODES)
def test_every_control_combination_renders_a_bounded_record(code):
    title, dials, _ = SPECS[code]
    assert all(d.default in d.options for d in dials)
    assert not lessons()[code].archive
    for options in product(*(d.options for d in dials)):
        frame, memo = compute(code, options)
        assert title in memo and memo.endswith(frame.observation)
        assert len(memo) <= 650 and frame.principle and frame.observation
        assert all(str(v) in memo for v in options)
        assert all(label and math.isfinite(x) and x >= 0 for label, x in frame.metrics)
        doc = ET.fromstring(frame.diagram)
        assert doc.get('viewBox') == '0 0 560 245'
        assert len(doc) > 3
        assert compute(code, options) == (frame, memo)
        for node in doc.iter():
            tag = node.tag.split('}')[-1]
            assert tag in ('svg', 'text', 'line', 'rect', 'path', 'g', 'circle', 'polyline')
            for key in ('x', 'cx', 'y', 'cy'):
                if key in node.attrib:
                    assert 0 <= float(node.get(key)) <= (560 if 'x' in key else 245)
    with pytest.raises(ValueError):
        compute(code, ('未知选项',) * len(dials))


def numbers(code, *values):
    frame, _ = compute(code, values)
    return [v for key, v in frame.metrics]


def test_reference_point_cancels_stage_drift():
    assert numbers('H03', '仅画面平移', 3) == [4, 0, 6]
    assert numbers('H03', '流动与平移', 3) == [14, 10, 16]
    observed = [numbers('H03', '沿壁流动', i)[0] for i in (1, 2, 3)]
    assert observed == list(lessons()['H03'].values)


def test_selective_barrier_conserves_and_approaches_half():
    in_right = []
    for step in range(21):
        left, right = numbers('H06', '小粒子', '仅小粒子可通过', step)
        in_right.append(right)
        assert left+right == pytest.approx(100)
        assert 0 <= right < 50
        assert numbers('H06', '大粒子', '仅小粒子可通过', step) == [100, 0]
        assert numbers('H06', '大粒子', '无隔层', step) == [left, right]
        assert numbers('H06', '小粒子', '均不可通过', step) == [100, 0]
    assert sorted(in_right) == in_right
    assert in_right[0] == 0 and in_right[1] == 10
    assert round(in_right[8]) == lessons()['H06'].values[0]


def test_comparison_flags_two_changed_factors():
    a, b, c = lessons()['H08'].values
    assert numbers('H08', '甲和乙') == [a, b]
    assert numbers('H08', '甲和丙') == [a, c]
    assert numbers('H08', '乙和丙') == [b, c]
    assert '无法归给单一因素' in compute('H08', ('乙和丙',))[0].observation


def test_pigment_reference_differs_from_evidence():
    assert '无对应色带' in compute('H09', ('空白图谱', '最上方'))[0].observation
    assert '叶绿素 a' in compute('H09', ('绿色叶片', '从上数第三'))[0].observation
    assert '可见淡色带' in compute('H09', ('转黄叶片', '从上数第三'))[0].observation


def test_rotation_preserves_pair_counts_and_orientation_is_checked_separately():
    drafts = SPECS['H13'][1][0].options
    for angle in (0, 45, 90):
        for draft, count in zip(drafts, lessons()['H13'].values):
            assert numbers('H13', draft, '相反', angle) == [count, 10-count]
            assert numbers('H13', draft, '相同', angle) == [count, 10-count]
            assert '未同时满足' in compute('H13', (draft, '相同', angle))[0].observation


def test_buffer_values_are_changes_not_absolute_ph():
    for mode in ('差值大小', '变化方向'):
        assert numbers('H21', '无扰动', mode) == [0, 0, 0]
        for stimulus in ('使 pH 降低', '使 pH 升高'):
            assert numbers('H21', stimulus, mode) == list(lessons()['H21'].values)
    assert '-1.60' in compute('H21', ('使 pH 降低', '变化方向'))[0].observation


@pytest.mark.parametrize('side, lengths, outcome', [
    ('左侧', [2, 5], '向左弯曲'), ('右侧', [5, 2], '向右弯曲'), ('两侧对称', [3, 3], '保持直立')])
def test_shoot_curves_towards_shorter_side(side, lengths, outcome):
    assert numbers('H43', side, 0) == [0, 0]
    assert numbers('H43', side, 100) == lengths
    frame = compute('H43', (side, 100))[0]
    assert outcome in frame.observation
    curve = ET.fromstring(frame.diagram).find('.//{*}polyline')
    x0, *_, x1 = [float(p.split(',')[0]) for p in curve.get('points').split()]
    assert (x1 > x0) - (x1 < x0) == (lengths[0] > lengths[1]) - (lengths[0] < lengths[1])
