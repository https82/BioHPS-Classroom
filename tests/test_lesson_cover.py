from base64 import b64decode
from dataclasses import replace
from html import escape
from xml.etree import ElementTree as ET

from inquiry.catalog import lessons
from inquiry.lesson_cover import cover, _drawing, _PLATES, _PHOTO, _SCENE, _TOPICS


def test_all_topics_have_a_single_illustration():
    assert set(_SCENE) == set(lessons())
    assert len(_SCENE) == sum(len(codes.split()) for codes in _TOPICS.values())
    assert set(_SCENE.values()) == _PLATES.keys() | _PHOTO.keys()
    for lab in lessons().values():
        html = cover(lab, '探究', 1)
        assert escape(lab.title) in html and escape(lab.question) in html
        assert '独立初判' in html
        assert lab.id in html and 'aria-hidden="true"' in html


def test_platemarks_resolve_within_each_decorative_illustration():
    for name in _PLATES:
        drawing = ET.fromstring(b64decode(_drawing(name).split(',', 1)[1]))
        ids = {node.get('id') for node in drawing.iter() if node.get('id')}
        for node in drawing.iter():
            if 'href' in node.attrib:
                assert node.get('href')[1:] in ids
            for attr in ('fill', 'stroke'):
                value = node.get(attr, '')
                if value.startswith('url(#'):
                    assert value[5:-1] in ids


def test_phase_and_text_are_independent_of_the_image():
    lab = replace(lessons()['H24'], title='<x>', question='A & B')
    for phase, label in [(2, '观察与解释'), (3, '已交报告')]:
        html = cover(lab, '<i>', phase)
        assert label in html and 'A &amp; B' in html and '&lt;x&gt;' in html and '&lt;i&gt;' in html
        assert '<x>' not in html and _drawing('leaves') in html
