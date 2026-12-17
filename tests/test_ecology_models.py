"""Check every supported setting and its relationship to the teaching exhibits."""
from itertools import product
import math
from xml.etree import ElementTree as ET

import pytest

from inquiry import ecology_models
from inquiry.catalog import lessons
from inquiry.models import SPECS, compute


IDS = ('J49', 'J50', 'J51', 'J53', 'J59', 'J63', 'H01', 'H02',
       'H22', 'H23', 'H29', 'H30', 'H31')


def test_coverage_matches_module_and_directory():
    assert {key for key, (_, _, fn) in SPECS.items()
            if fn.__module__ == ecology_models.__name__} == set(IDS)
    assert all(not lessons()[key].archive for key in IDS)
    assert sum(math.prod(len(d.options) for d in SPECS[k][1]) for k in IDS) == 40


@pytest.mark.parametrize('key', IDS)
def test_distinct_ui_for_all_valid_settings(key):
    title, controls, _ = SPECS[key]
    assert all(d.default in d.options for d in controls)
    records, sketches, observations = set(), set(), set()
    for args in product(*(p.options for p in controls)):
        frame, record = compute(key, args)
        assert compute(key, list(args)) == (frame, record)
        assert frame.observation and frame.principle
        assert title in record and all(str(v) in record for v in args)
        assert len(record) <= 650 and frame.observation in record
        assert record not in records and frame.observation not in observations
        assert frame.diagram not in sketches
        records.add(record)
        observations.add(frame.observation)
        sketches.add(frame.diagram)
        assert all(name and math.isfinite(v) and v >= 0 for name,v in frame.metrics)
        doc = ET.fromstring(frame.diagram)
        assert doc.get('viewBox') == '0 0 560 245'
        for node in doc.iter():
            assert node.tag.split('}')[-1] in {'svg','rect','circle','ellipse','text','path'}
            assert not any(a.lower().startswith('on') for a in node.attrib)
            for axis, bound, dimension in [('x',560,'width'), ('y',245,'height')]:
                if axis in node.attrib:
                    coord = float(node.get(axis))
                    length = float(node.get(dimension, 0))
                    assert 0 <= coord <= coord+length <= bound
                elif 'c'+axis in node.attrib:
                    center = float(node.get('c'+axis))
                    r = float(node.get('r') or node.get('r'+axis))
                    assert 0 <= center-r <= center+r <= bound
    with pytest.raises(ValueError):
        compute(key,['非法设置']*len(controls))


def obs(key, *args):
    return compute(key,args)[0].observation


def texts(key, *args):
    return [el.text for el in ET.fromstring(compute(key,args)[0].diagram).findall('.//{*}text')]


def test_clear_water_is_not_an_oxygen_measurement():
    expected = lessons()['J49'].values
    for n,stage in enumerate(('早期', '中期', '后期'),1):
        assert not any('氧指数' in t for t in texts('J49',stage,'只看外观'))
        readings = [int(t.split()[-1]) for t in texts('J49',stage,'同时看氧含量') if t.startswith('氧指数')]
        assert readings == list(expected[:n])


def test_missing_factor_combination_is_not_zero():
    values = lessons()['J50'].values
    for pair, (a,b) in zip(SPECS['J50'][1][0].options, ((0,1),(0,2),(1,2))):
        assert '缺记录' in texts('J50',pair)
        assert f'{abs(values[a]-values[b]):.1f} 克' in obs('J50',pair)
        assert ('同时变化' in obs('J50',pair)) == (a == 1)


def test_cohort_and_aquarium_change_two_factors_only_for_ac():
    labels='甲乙丙'
    for key in ('J51','J53'):
        values=lessons()[key].values
        for pair in SPECS[key][1][0].options:
            a,b=values[labels.index(pair[0])],values[labels.index(pair[-1])]
            if key=='J51':
                assert [v for _,v in compute(key,[pair])[0].metrics]==[a,b]
                assert f'{abs(a-b)} 个百分点' in obs(key,pair)
                assert ('枝条状态和环境' in obs(key,pair)) == (pair=='甲和丙')
            else:
                assert f'{a}、{b}' in obs(key,pair)
                assert ('体型与交换条件都不同' in obs(key,pair)) == (pair=='甲和丙')


def test_three_thermal_scales_agree():
    rises=lessons()['J59'].values
    for mode,offset in (('温升',0),('末温',20),('与环境温升之差',-rises[0])):
        values=[float(t.split()[0]) for t in texts('J59',mode) if t[0].isdigit() and t.endswith(' ℃')]
        assert values==pytest.approx([v+offset for v in rises])


def test_pollen_presence_does_not_imply_fruit():
    for (name,_),n in zip(lessons()['J63'].exhibits,lessons()['J63'].values):
        assert f'{n} / 20' in texts('J63',name)
    assert '有' in texts('J63','花粉不亲和')
    assert '未见' in texts('J63','未见花粉')


def test_detection_matrix_does_not_turn_missing_data_into_negative_results():
    assert '甲未检出' in obs('H01','还原糖')
    assert '甲有信号' in obs('H01','淀粉')
    assert '甲未记录' in obs('H01','脂肪')
    assert '乙未检出' in obs('H01','脂肪')


def test_membrane_orientation_agrees_with_cards():
    for mode,value in zip(SPECS['H02'][1][0].options,lessons()['H02'].values):
        assert f'{value}%' in texts('H02',mode)


def test_different_measurements_do_not_determine_one_another():
    percentages = lessons()['H22'].values
    assert {f'{p}%' for p in percentages}.issubset(texts('H22','生根枝条比例'))
    assert '依次为资料甲 80%' in obs('H22','生根枝条比例')
    assert '依次为资料乙 3.5 cm' in obs('H22','平均最长根长')
    assert '相差 0 个百分点' in obs('H23','甲与乙')
    assert '相差 4。' in obs('H23','甲与乙')
    assert '相差 55 个百分点' in obs('H23','参照与甲')
    assert '相差 0。' in obs('H23','参照与甲')


def test_stability_cannot_be_read_from_endpoints_alone():
    assert f'相差 {lessons()["H29"].values[1]}' in obs('H29','全部三次')
    for mode in ('只看末日','起点与末日'):
        assert '92' not in texts('H29',mode) and '60' not in texts('H29',mode)
    assert '缺少起点' in obs('H29','只看末日')
    assert '无法确定中间' in obs('H29','起点与末日')


def test_shoreline_change_reverses_with_denominator():
    frame,_=compute('H30',['每百米件数'])
    assert tuple(v for _,v in frame.metrics)==lessons()['H30'].values
    assert '上升' in frame.observation
    assert '下降' in obs('H30','发现总件数')


def test_ecosystem_explicitly_separates_material_and_energy():
    material = obs('H31','物质去向')
    energy = obs('H31','能量去向')
    assert '再次利用' in material and '随产品输出' in material
    assert '热散失' in energy and '再次利用' not in energy
