"""Numerical checks, UI controls, and record integrity across model families."""
from itertools import product
from math import isfinite
from xml.etree import ElementTree as ET

import pytest

from hps_models import MEIOSIS_STAGES
from inquiry import junior_models, senior_models  # registration as in inquiry.ui
from inquiry.catalog import lessons
from inquiry.models import SPECS, compute, sample_check


def defaults(key):
    return [dial.default for dial in SPECS[key][1]]


def run(key, *args):
    return compute(key, args)[0]


@pytest.mark.parametrize('code', sorted(SPECS))
def test_ui_defaults_and_each_dial_are_connected_to_the_model(code):
    assert code in lessons() and not lessons()[code].archive
    title, controls, _ = SPECS[code]
    assert len({d.label for d in controls}) == len(controls)
    for index, dial in enumerate(controls):
        assert dial.default in dial.options
        assert len(set(dial.options)) == len(dial.options)
        frames = set()
        for value in (dial.options[0], dial.default, dial.options[-1]):
            values = defaults(code)
            # The three blink clips deliberately look identical until context is revealed.
            if code=='J37' and index==0:
                values[1]='查看前文'
            values[index] = value
            frame, record = compute(code, values)
            assert record.startswith('模拟') and record.endswith(frame.observation)
            assert title in record and len(record) <= 650 and frame.principle and frame.observation
            assert compute(code, tuple(values)) == (frame, record)
            if frame.diagram:
                doc = ET.fromstring(frame.diagram)
                assert doc.get('viewBox') == '0 0 560 245'
                assert not any(x in frame.diagram.lower() for x in ('<script', 'javascript:', 'nan', 'infinity'))
            assert all(name and isfinite(v) and v >= 0 for name, v in frame.metrics)
            frames.add(frame)
        assert len(frames) > 1, (code, dial.label)


@pytest.mark.parametrize('key,args', [('unknown', []), ('H07', None), ('J34', [True]),
                                     ('J34', [1.0]), ('J34', [100]), ('H24', [])])
def test_invalid_controls_cannot_become_observations(key, args):
    with pytest.raises(ValueError):
        compute(key, args)


def test_microscope_all_views_have_bounded_size_and_consistent_field():
    for inputs in product(*(d.options for d in SPECS['J01'][1])):
        eye, obj, sample, focus = inputs
        frame = run('J01', *inputs)
        assert f'{eye*obj} 倍' in frame.observation
        assert f'{18/obj:g} mm' in frame.observation
        assert len(frame.diagram.encode()) < 6000
        assert len(list(ET.fromstring(frame.diagram).iter())) < 50
        assert sample in frame.observation and f'{focus} 格' in frame.observation


def test_cell_and_section_are_distinct_and_handle_missing_features():
    assert '叶绿体在本模型中未画出' in run('J04','动物上皮细胞','突出叶绿体').observation
    assert '叶绿体已突出' in run('J04','成熟叶肉细胞','突出叶绿体').observation
    assert '28.3 平方格' in run('H05',0).observation
    assert '0.0 平方格' in run('H05',3).observation
    for k in range(1,7):
        assert run('H05',k).observation.split('，')[-1] == run('H05',-k).observation.split('，')[-1]


@pytest.mark.parametrize('key', ['H14','H15'])
def test_meiotic_chromosome_graphic_and_counts_are_synchronized(key):
    views = set()
    for stage in MEIOSIS_STAGES:
        frame = run(key, stage['title'])
        views.add(frame.diagram)
        n, dna, chromatids = stage['count']
        assert list(dict(frame.metrics).values()) == [n, dna, chromatids]
        drawing = ET.fromstring(frame.diagram)
        assert len(drawing.findall('.//{*}rect')) == stage['cells']
        assert len(drawing.findall('.//{*}circle')) == n * stage['cells']
        assert len(drawing.findall('.//{*}path')) == dna * stage['cells']
    assert len(views) == len(MEIOSIS_STAGES)-1  # G1 and fertilized zygote have the same schematic


def test_temporal_recovery_and_wall_position():
    f0, f1, f2 = (run('H07','先高后低',time) for time in ('开始','随后','稍后'))
    assert '贴壁' in f0.observation and '质壁分离' in f1.observation and '复原' in f2.observation
    rects = [ET.fromstring(f.diagram).findall('{*}rect') for f in (f0, f1, f2)]
    assert len({r[0].get('width') for r in rects}) == 1
    assert float(rects[0][1].get('width')) > float(rects[1][1].get('width'))
    assert rects[2][1].get('width') == rects[0][1].get('width')


def test_counts_and_repeated_sampling_are_reproducible():
    for n in (1, 4, 20):
        assert sum(dict(run('J05',n,2).metrics).values()) == 100*n
    for n in (16,64,256,1024):
        assert sum(dict(run('J43',n,15).metrics).values()) == n
        assert sum(dict(run('H41','隐性','显性',n,1).metrics).values()) == n
    assert '6.25%' in run('H41','隐性','隐性',16,1).observation
    assert '56.25%' in run('H41','显性','显性',64,1).observation
    assert [run('H16','Aa × aa',n,55).metrics[0][1] for n in (16,64,256,1024)] == [7,23,119,511]
    assert '理论值 75%' in run('H16','Aa × Aa',16,55).observation
    assert run('H16','AA × aa',64,2).metrics[1][1] == 0
    assert sample_check() == ([9.338,4.806,2.503,1.284],257)


def test_respiration_germination_and_photosynthesis_boundaries():
    assert '空气进入' in run('J34',3).observation
    assert '空气排出' in run('J34',-3).observation
    for code in ('J21','H10'):
        for settings in product(*(d.options for d in SPECS[code][1])):
            index = run(code,*settings).metrics[0][1]
            assert 0 <= index <= 100
            if settings[0] in (0,'干燥'):
                assert index == 0
    assert run('J21','适量','充足',25).metrics[0][1] > run('J21','完全浸没','充足',25).metrics[0][1]
    assert '净交换为零' in run('H46',5,5).observation
    assert '净释放' in run('H46',0,12).observation


def test_ecological_counts_and_degenerate_cases():
    assert '不能估计' in run('H42',20,20,0).observation
    assert '200.0' in run('H42',40,50,10).observation
    assert '没有个体' in run('H44',0,0,0).observation
    assert '50.00%' in run('H44',0,1,0).observation
    assert '100.00%' in run('H44',1,0,0).observation
    assert '未观察到' in run('H45',0,0,0).observation
    assert '2 个类群' in run('H26',0,1,9).observation
    assert '0.600' in run('H39',10).observation
    assert [v for _, v in run('H27',*defaults('H27')).metrics] == list(lessons()['H27'].values)
    assert run('H18',50,100,12).metrics[-1][1] == 50
    assert run('H18',50,110,12).metrics[-1][1] > 50
    assert run('H18',50,90,12).metrics[-1][1] < 50


def test_same_seed_adds_quadrats_without_replacing_original_ones():
    prior = set()
    for n in range(1,26):
        frame = run('H24',n,9,'随机不重复')
        boxes = ET.fromstring(frame.diagram).findall('{*}rect')
        cells = {idx for idx,b in enumerate(boxes) if b.get('fill')=='#9edccc'}
        assert len(cells) == n and prior < cells
        prior = cells
    assert run('H24',25,8,'只看最密集区').observation == frame.observation
