"""Schematic observations, classification and sampling checks."""
import itertools
import xml.etree.ElementTree as ET

import pytest
from inquiry import nature_models as nature
from inquiry.catalog import lessons
from inquiry.models import SPECS, compute

IDS = 'J08 J09 J12 J13 J14 J15 J18 J22 J23 J45 J52 J58 J61'.split()


def test_registered_scope():
    assert {k for k,(_,_,f) in SPECS.items() if f.__module__ == nature.__name__} == set(IDS)


@pytest.mark.parametrize('key', IDS)
def test_every_control_and_record(key):
    lab=lessons()[key]
    assert lab.stage == '初中' and not lab.archive
    name,dials,fn=SPECS[key]
    choices=[d.options for d in dials]
    states=set()
    for controls in itertools.product(*choices):
        frame,record=compute(key,controls)
        assert (frame,record)==compute(key,controls)
        assert name in record and record.endswith(frame.observation)
        assert len(record)<=650 and frame.observation and frame.principle
        assert '<script' not in frame.diagram.lower()
        assert ET.fromstring(frame.diagram).get('viewBox') == '0 0 560 245'
        assert all(str(v) in record for v in controls)
        states.add(frame)
    assert len(states)>=max(map(len,choices))


def test_trait_count_is_not_taxonomic_identity():
    assert '树蕨、开花桃树' in nature.plants('树蕨','高度').observation
    assert '裸露种子' in nature.plants('幼松','繁殖结构').observation
    assert '家鸽、蝗虫、蝙蝠' in nature.birds('能飞行','蝗虫').observation
    assert '家鸽、鸵鸟' in nature.birds('有羽毛','鸵鸟').observation


def test_side_swap_denominator_and_matched_comparisons():
    assert '45%' in nature.distribution('两侧同亮','左侧').observation
    assert '80%' in nature.distribution('左侧较暗','左侧').observation
    assert '80%' in nature.distribution('右侧较暗','右侧').observation
    assert '4 个百分点' in nature.humidity('林下与阴棚').observation
    assert '气温同时改变' in nature.humidity('草坪与林下').observation
    assert '驱赶' in nature.together('果实成熟期','展开行为记录').observation
    assert '驱赶' not in nature.together('果实成熟期','只看共现次数').observation
    assert '多 18 种' in nature.wetland('初报 · 多路线').observation
    assert '多 3 种' in nature.wetland('复核 · 原路线').observation


def test_development_and_comparison_records():
    assert '增加 2.1 毫米' in nature.root_change('伸长区附近').observation
    assert '59 厘米' in nature.lifecycle('结果').observation
    assert '0.2 片' in nature.leaves('无土栽培').observation
    assert '丝层' in nature.silkworm('蛹').observation
    assert '导管' in nature.stem('维管束放大','显示水分标记').observation
    assert '隐藏' in nature.stem('维管束放大','只看组织').observation
    assert '硬核壁' in nature.peach('成熟桃','甲 · 子房壁').observation
    assert '种子' in nature.peach('成熟桃','乙 · 胚珠').observation


def test_selecting_largest_changes_mean_in_every_archive():
    for name,center in zip(nature._FRUITS,lessons()['J45'].values):
        for seed in range(1,21):
            all_data=nature.fruit_size(name,'全体 30 枚',seed)
            large=nature.fruit_size(name,'只挑最长 10 枚',seed)
            assert f'均值为 {center:.1f} 毫米' in all_data.observation
            # Ten largest deviations are 8,7,6,5,5,4,4,3,3,2 mm.
            assert f'均值为 {center+4.7:.1f} 毫米' in large.observation
