"""J34. On an open airway, flow follows changing volume, not a static image."""
import re
from xml.etree import ElementTree as ET

import pytest

from inquiry.models import SPECS, compute


def frame(t):
    return compute('J34', [t])[0]


def volume(t):
    return float(re.search(r'肺容积 ([0-9.]+)（相对值）', frame(t).observation).group(1))


def test_time_axis_is_one_continuous_cycle():
    dial, = SPECS['J34'][1]
    assert '时间' in dial.label and dial.default == 0
    assert dial.options == tuple(range(-6, 7))
    assert volume(-6) == volume(6) == 14
    assert volume(0) == 10
    assert volume(-3) == volume(3) == 12
    assert all(volume(i) > volume(i+1) for i in range(-6, 0))
    assert all(volume(i) < volume(i+1) for i in range(6))


@pytest.mark.parametrize('t', range(1, 6))
def test_equal_volume_and_diaphragm_shape_can_have_opposite_airflow(t):
    before, after = frame(-t), frame(t)
    assert volume(-t) == volume(t)
    svg_a, svg_b = (ET.fromstring(f.diagram) for f in (before, after))
    # The two filled lung shapes and the curved diaphragm should all coincide.
    def chest(doc):
        return [path.get('d') for path in doc.findall('.//{*}path') if 'Q' in path.get('d')]
    assert len(chest(svg_a)) == 3 and chest(svg_a) == chest(svg_b)
    assert '膈上升' in before.observation and '肺内气压高于外界，空气排出' in before.observation
    assert '膈下降' in after.observation and '肺内气压低于外界，空气进入' in after.observation
    for svg in (svg_a, svg_b):
        pair = svg.findall('{*}circle')
        assert len(pair)==2 and pair[0].get('cy')==pair[1].get('cy')
        assert pair[0].get('cx') != pair[1].get('cx')


@pytest.mark.parametrize('t', [-6, 0, 6])
def test_turning_points_equalize_pressure_and_stop_airflow(t):
    f = frame(t)
    assert ('吸气末' if t else '呼气末') in f.observation
    assert '肺内气压与外界相等，气流为零' in f.observation
    assert '空气进入' not in f.diagram and '空气排出' not in f.diagram
    assert len(ET.fromstring(f.diagram).findall('{*}circle'))==1
