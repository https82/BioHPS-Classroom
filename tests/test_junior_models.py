"""Verify the complete, finite input space of the junior teaching diagrams."""
from itertools import product
from xml.etree import ElementTree as ET

import pytest

from inquiry import junior_models as junior
from inquiry.catalog import lessons
from inquiry.models import SPECS, compute


@pytest.mark.parametrize('key', ['J16','J17','J19','J20','J47','J57','J60','J64'])
def test_junior_diagrams_recompute_for_all_controls(key):
    _, controls, run = SPECS[key]
    assert run.__module__ == junior.__name__
    assert lessons()[key].stage == '初中'
    diagrams = set()
    for values in product(*(d.options for d in controls)):
        frame, note = compute(key, values)
        assert frame.observation in note and frame.principle and len(note) <= 650
        assert frame == compute(key, values)[0]
        diagram = ET.fromstring(frame.diagram)
        assert diagram.get('viewBox') == '0 0 560 245'
        assert not any(name in frame.diagram for name in ('<script', 'href=', 'NaN', 'undefined'))
        diagrams.add(frame.diagram)
    assert len(diagrams) > 1
    with pytest.raises(ValueError):
        compute(key, ['bad'] * len(controls))


def test_campus_union_preserves_evidence_values_and_walkway_constraint():
    plans = SPECS['J16'][1][0].options
    results = [junior.campus(plan, 3, 0).observation for plan in plans]
    for observation, percent in zip(results, lessons()['J16'].values):
        assert f'约 {percent}%' in observation
    assert '占用通道' in results[0]
    assert all('通道畅通' in result for result in results[1:])
    assert junior.campus(plans[2], 3, 2).observation != results[2]


def test_plant_structure_comparisons():
    seed = junior.seed('主要储藏部位').observation
    assert '菜豆主要由子叶' in seed and '玉米主要由胚乳' in seed
    assert '胚珠通常发育为种子' in junior.blossom('子房与胚珠').observation
    assert '花粉在花药内形成' in junior.blossom('花药与花粉').observation
    assert '木质部' in junior.leaf('经过叶脉', '叶脉').observation
    assert '不代表整片叶没有' in junior.leaf('未经过叶脉', '叶脉').observation


def test_lens_nearer_object_requires_shorter_focal_length():
    for u, f in [(240, 80), (180, 72), (120, 60)]:
        observation = junior.eye(u, f).observation
        assert '像距 120' in observation and '屏上' in observation
    assert '屏后' in junior.eye(120, 80).observation
    assert '屏前' in junior.eye(240, 60).observation


def test_leaf_losses_match_blank_and_adjust_for_intensity():
    for area, total in zip((0, 40, 80), lessons()['J57'].values):
        assert f'减少 {total:.2f} g' in junior.transpiration(area, 100).observation
    assert junior.transpiration(80, 50).observation == junior.transpiration(40, 100).observation


def test_ellipse_area_scales_with_pore_width_and_density():
    assert '1.51%' in junior.pore('水分充足', 120).observation
    assert '0.94%' in junior.pore('轻度缺水', 120).observation
    assert '0.38%' in junior.pore('明显缺水', 120).observation
    assert '0.75%' in junior.pore('明显缺水', 240).observation
    assert '0.75%' in junior.pore('水分充足', 60).observation


def test_food_chain_arrows_point_to_consumer():
    assert '草→兔→狐、草→鼠→狐' in junior.food_web('加入鼠支路').observation
    assert '兔' not in junior.food_web('移去兔支路').observation
    assert '鼠' not in junior.food_web('仅兔支路').observation
