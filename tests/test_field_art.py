"""The drawings must depict the actual sample, including zero counts and extreme ratios."""
from itertools import accumulate
from xml.etree import ElementTree as ET

import pytest

from inquiry.field_art import cross_plate, quadrat_plate


def plate(raw):
    root = ET.fromstring(raw)
    assert root.tag == '{http://www.w3.org/2000/svg}svg'
    assert root.get('viewBox') == '0 0 560 245'
    assert root.findtext('{*}title') and root.findtext('{*}desc')
    ids = {node.get('id') for node in root.iter() if node.get('id')}
    for node in root.iter():
        if 'href' in node.attrib:
            assert node.get('href') in {'#' + name for name in ids}
    return root


def labels(root):
    return [node.text for node in root.findall('{*}text')]


@pytest.mark.parametrize('size', [1, 2, 7, 25])
def test_field_dispersion_draws_selected_counts_in_order_and_preserves_scale(size):
    counts = [(i * 3) % 10 for i in range(25)]
    selected = [(13 * i) % 25 for i in range(size)]
    sample = [counts[i] for i in selected]
    root = plate(quadrat_plate(counts, selected))
    assert labels(root)[:25] == list(map(str, counts))
    assert len(root.findall('.//{*}use')) == sum(counts)
    tiles = root.findall('{*}rect')
    assert {i for i, tile in enumerate(tiles) if tile.get('fill') == '#9edccc'} == set(selected)
    assert f'共 {sum(sample)} 株' in labels(root)
    assert f'{sum(sample)/size:.2f}' in labels(root)
    means = [total/i for i, total in enumerate(accumulate(sample), 1)]
    points = root.findall('{*}circle')
    assert len(points) == size
    for i, (point, value) in enumerate(zip(points, means)):
        assert float(point.get('cx')) == pytest.approx(299 + i*228/24)
        assert float(point.get('cy')) == pytest.approx(198 - 63*value/9, abs=.00051)


def test_same_sample_in_different_order_gives_different_trace_but_same_estimate():
    counts = [0, 9, 5] + [1]*22
    a = plate(quadrat_plate(counts, [0, 1, 2]))
    b = plate(quadrat_plate(counts, [1, 0, 2]))
    assert labels(a) == labels(b)
    assert a.find('{*}polyline').get('points') != b.find('{*}polyline').get('points')
    assert a.findall('{*}circle')[-1].attrib == b.findall('{*}circle')[-1].attrib


@pytest.mark.parametrize('parents,n,tall,ratio,children', [
    (('Aa', 'aa'), 16, 7, .5, ['Aa', 'Aa', 'aa', 'aa']),
    (('Aa', 'Aa'), 64, 49, .75, ['AA', 'Aa', 'Aa', 'aa']),
    (('AA', 'aa'), 1024, 1024, 1, ['Aa']*4),
    (('Aa', 'aa'), 16, 0, .5, ['Aa', 'Aa', 'aa', 'aa']),
])
def test_cross_plate_pairs_all_gametes_and_uses_a_common_full_scale(parents, n, tall, ratio, children):
    root = plate(cross_plate(*parents, n, tall, ratio))
    values = labels(root)
    assert values[1:5] == [parents[1][0], parents[0][0], parents[1][1], parents[0][1]]
    assert values[5:9] == children
    assert f'高茎 {tall}' in values and f'矮茎 {n-tall}' in values
    assert f'{tall/n:.2%}' in values and f'{ratio:.0%}' in values
    tracks = [g.findall('{*}path') for g in root.findall('{*}g') if len(g.findall('{*}path')) == 2]
    assert len(tracks) == 2
    for (base, segment), share in zip(tracks, (tall/n, ratio)):
        assert base.get('d').endswith('H531')
        assert float(segment.get('d').split('H')[1]) == pytest.approx(266 + 265*share, abs=.000051)
