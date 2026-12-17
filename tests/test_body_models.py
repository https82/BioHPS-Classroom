"""Finite control sweeps and lesson-specific checks for the body diagrams."""
from itertools import product
from math import isfinite
from xml.etree import ElementTree as ET

import pytest

from inquiry import body_models as b
from inquiry.catalog import lessons
from inquiry.models import SPECS, compute

KEYS = 'J26 J27 J28 J31 J33 J35 J36 J37 J38 J42 J62'.split()


def test_registration_exactly_matches_catalog():
    assert set(KEYS) == {k for k,(_,_,f) in SPECS.items() if f.__module__==b.__name__}
    assert all(lessons()[k].stage=='初中' for k in KEYS)


@pytest.mark.parametrize('key', KEYS)
def test_controls_recompute_and_emit_valid_records(key):
    _,dials,_=SPECS[key]
    defaults=[p.default for p in dials]
    for values in product(*(p.options for p in dials)):
        frame,record=compute(key,values)
        assert frame==compute(key,values)[0]
        assert frame.observation in record and frame.principle and len(record)<=650
        assert all(str(v) in record for v in values)
        assert not any(v in frame.diagram for v in ('<script','href=','undefined'))
        root=ET.fromstring(frame.diagram)
        assert root.get('viewBox')=='0 0 560 245'
        for node in root.iter():
            for k,v in node.attrib.items():
                if k in ('x','y','x1','x2','y1','y2','cx','cy','rx','ry','r'):
                    assert isfinite(float(v)) and 0<=float(v)<=(560 if k[0]=='x' or k=='cx' else 245)
    for i,p in enumerate(dials):
        samples={compute(key,defaults[:i]+[opt]+defaults[i+1:])[0].diagram for opt in p.options}
        assert len(samples)>1 or key=='J37' and i==0
    with pytest.raises(ValueError):
        compute(key,[None]*len(dials))


def test_physical_and_chemical_distinction():
    for title,value in zip(b._STARCH,lessons()['J26'].values):
        assert f'到 {value}，' in b.starch(title,'颗粒外形').observation
    assert '仍以长链' in b.starch(b._STARCH[1],'分子示意').observation
    assert '较小糖类' in b.starch(b._STARCH[2],'分子示意').observation


def test_energy_portion_and_standard_mass():
    for (label,grams,energy),density in zip(b._LABELS,lessons()['J27'].values):
        assert energy*100/grams==density
        assert f'{label} {energy}' in b.label_energy('各自一份',label).observation
        assert f'{label} {density:g}' in b.label_energy('同为 100 克',label).observation
        assert f'{label} {density/2:g}' in b.label_energy('同为 50 克',label).observation


def test_menu_category_counts_do_not_count_synonyms():
    assert '3 种食物，按本图分为 1 类' in b.menu('套餐甲','未知').observation
    assert '4 种食物，按本图分为 1 类' in b.menu('套餐甲','面包、面条').observation
    assert '6 类' in b.menu('套餐乙','牛奶、苹果').observation


def test_chamber_links_and_gas_volume():
    for label,v in zip(b._HEART,lessons()['J31'].values):
        assert f'为 {v}' in b.heart(label,'同一标尺').observation
    assert '左心室 → 主动脉' in b.heart('左心室壁','叠加来去方向').diagram
    assert '右心室 → 肺动脉' in b.heart('右心室壁','叠加来去方向').diagram
    for (source,_),v in zip(lessons()['J33'].exhibits,lessons()['J33'].values):
        two=b.gas(source,200).observation
        assert f'{v:g}%' in two and f'{2*v:g} 份' in two


def test_renal_structures_observe_before_identification():
    assert '过滤' in b.kidney('外层皮质').observation
    assert '输尿管' in b.kidney('中央肾盂').observation
    for field,v in zip(b._FIELDS,lessons()['J36'].values):
        assert f'{v} 个肾小体' in b.renal_field(field,'标注肾小体').observation
        assert '12 个近圆形' in b.renal_field(field,'仅看轮廓').observation


def test_movements_depend_on_context():
    assert len({b.blink(clip,'只看眨眼') for clip in b._BLINKS})==1
    assert len({b.blink(clip,'查看前文') for clip in b._BLINKS})==3
    assert '未知' in b.blink('日常交流','查看前文').observation
    for phase,angle in zip(b._JOINT,lessons()['J38'].values):
        assert f'{angle}°' in b.joint(phase).observation


def test_development_and_record_bias():
    for stage,caption in zip(b._EGG_STAGES,('胚盘','胚盘区','鸡胚')):
        assert f'标记 {caption}。' in b.egg(stage,'胚盘与胚胎').observation
    for d in (0,20,60):
        result=b.response_time('三次全部',d).observation
        assert f'均值 {230+d} 毫秒' in result and '极差 90 毫秒' in result
        assert '无法比较波动' in b.response_time('只保留最快一次',d).observation
        assert f'均值 {255+d} 毫秒' in b.response_time('去掉最快一次',d).observation
