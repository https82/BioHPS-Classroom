"""Check that the individual file, print batch and teacher copy stay distinct."""
from html import escape, unescape
from html.parser import HTMLParser

import pytest

from inquiry.probe_cases import PROBES
from inquiry.probe_paper import class_set_html, guide_html, paper_html


class OfflinePage(HTMLParser):
    def handle_starttag(self, tag, attrs):
        assert tag not in {'script', 'link', 'a', 'iframe', 'form', 'img', 'object', 'embed'}
        for attr, _ in attrs:
            assert attr not in {'src', 'href', 'srcset'}
            assert not attr.startswith('on')


def offline(doc):
    assert "default-src 'none'" in doc and 'url(' not in doc.lower()
    parser = OfflinePage()
    parser.feed(doc)
    parser.close()


@pytest.mark.parametrize('code', PROBES)
def test_only_requested_material_and_question_reach_individual_sheet(code):
    for form in ('A', 'B'):
        doc = paper_html(code, form)
        offline(doc)
        assert doc.count('<article>') == 1
        assert '匿名卷号' in doc and '<i></i>' * 5 in doc
        assert 'class="writing"' in doc and '日期' in doc
        assert '教师专用' not in doc and '待完善' not in doc
        assert 'size:A4 portrait' in doc
        item = PROBES[code][form]
        assert escape(item['context']) in doc and escape(item['question']) in doc
        for key, case in PROBES[code].items():
            if key != form:
                assert case['context'] not in unescape(doc)
            assert all(note not in unescape(doc) for note in case['checks'])


@pytest.mark.parametrize('code', PROBES)
def test_teacher_gets_one_page_per_form_with_its_own_anchors(code):
    doc = guide_html(code)
    offline(doc)
    assert doc.count('class="guide"') == 2
    assert 'break-before:page' in doc
    pages = doc.split('<article class="guide">')[1:]
    for form, page in zip('AB', pages, strict=True):
        item = PROBES[code][form]
        assert escape(item['context']) in page and escape(item['question']) in page
        assert all(escape(note) in page for note in item['checks'])
        assert all(label in page for label in ('证据', '推理', '结论边界', '24 小时', '保留未评',
                                               '教学结束时间', '配对表', '难度未经等值验证'))


def test_print_order_is_not_sorted_by_ticket_or_form():
    pairs = [('87015', 'B'), ('13190', 'A'), ('34079', 'B')]
    doc = class_set_html('J01', pairs)
    offline(doc)
    assert '单面打印' in doc and '勿将整班文件发给学生' in doc
    pages = doc.split('<article>')[1:]
    for (ticket, form), page in zip(pairs, pages, strict=True):
        assert ''.join(f'<i>{digit}</i>' for digit in ticket) in page
        assert escape(PROBES['J01'][form]['context']) in page
        assert '座号' not in page and '教师专用' not in page
        assert all(note not in unescape(page) for item in PROBES['J01'].values() for note in item['checks'])


@pytest.mark.parametrize('pairs', [
    [], [('12345', 'A'), ('12345', 'B')], [('12345', 'X')], [('１２３４５', 'A')],
    [('2345', 'B')], [('<i/>1', 'A')], [(12345, 'B')],
])
def test_invalid_batch_is_never_printed(pairs):
    with pytest.raises(ValueError):
        class_set_html('J01', pairs)


def test_snapshot_is_escaped_and_does_not_leak_into_other_files():
    pair = {
        'A': dict(context='<script>旧课</script>', question='x < y?', checks=['甲一', '甲二', '甲三']),
        'B': dict(context='未公开的乙卷', question='未公开的问题', checks=['乙一', '乙二', '乙三']),
    }
    for doc in (paper_html('H24', 'A', cases=pair),
                class_set_html('H24', [('92187', 'A')], cases=pair)):
        offline(doc)
        assert '&lt;script&gt;旧课&lt;/script&gt;' in doc and 'x &lt; y?' in doc
        assert all(note not in doc for note in ('甲一', '乙二', '未公开'))
    guide = guide_html('H24', cases=pair)
    offline(guide)
    assert '甲一' in guide and '乙三' in guide
    assert '未公开' not in guide_html('H24')


def test_unsupported_code_or_form_does_not_fall_back_to_another_sheet():
    with pytest.raises(ValueError):
        paper_html('J01', 'A+B')
    with pytest.raises(ValueError):
        guide_html('J02')
