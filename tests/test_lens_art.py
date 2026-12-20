"""The simulated eyepiece, digital readout and reference bar must agree."""
import re
from xml.etree import ElementTree as ET

import pytest

from inquiry.models import compute


def drawing(eye=10, obj=10, specimen='表皮细胞', focus=0):
    return ET.fromstring(compute('J01', [eye, obj, specimen, focus])[0].diagram)


@pytest.mark.parametrize('specimen,pitch', [('表皮细胞', 90), ('上皮细胞', 60), ('番茄果肉细胞', 170)])
@pytest.mark.parametrize('obj,bar', [(4, 1), (10, .5), (40, .1)])
def test_sample_and_scale_use_the_same_aperture(specimen, pitch, obj, bar):
    view = drawing(obj=obj, specimen=specimen)
    diameter = 2 * float(view.find('.//{*}clipPath/{*}circle').get('r'))
    sample = view.find('.//{*}pattern')
    px_per_mm = diameter / (18 / obj)
    assert float(sample.get('width')) == pytest.approx(px_per_mm * pitch / 1000, rel=1e-5)
    assert sample.get('height') == sample.get('width')
    scale = view.findall('.//{*}path')[-1].get('d')
    length = float(re.search(r'h([\d.]+)', scale).group(1))
    assert length == pytest.approx(px_per_mm * bar, rel=1e-5)
    assert f'标尺 {bar:g} mm' in view.get('aria-label')
    assert f'视野直径约 {18 / obj:g} mm' in view.get('aria-label')


def test_eye_changes_readout_but_field_number_stays_fixed():
    left, right = drawing(10), drawing(15)
    assert '100×' in left.itertext() and '150×' in right.itertext()
    assert left.find('.//{*}pattern').get('width') == right.find('.//{*}pattern').get('width')
    # Inline paired comparisons must not share gradients, clips or patterns.
    ids = [{node.get('id') for node in view.iter() if node.get('id')} for view in (left, right)]
    assert ids[0].isdisjoint(ids[1])


@pytest.mark.parametrize('focus', range(-3, 4))
def test_focus_is_signed_but_blur_is_symmetric(focus):
    view = drawing(focus=focus)
    assert float(view.find('.//{*}feGaussianBlur').get('stdDeviation')) == abs(focus) * 1.25
    status = f'焦面 {focus:+d} 格' if focus else '已合焦'
    assert status in view.itertext()
