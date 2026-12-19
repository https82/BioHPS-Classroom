"""No network, real student records, or persistent model quotas in these tests."""
import json
import sqlite3
import sys
from contextlib import contextmanager, nullcontext
from copy import deepcopy
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from inquiry import archive, bridge, bridge_coach as coach, records as db


@pytest.fixture
def rows(monkeypatch):
    monkeypatch.delenv('BIOHPS_LOCAL_CLASS', raising=False)
    con = sqlite3.connect(':memory:')
    con.row_factory = sqlite3.Row

    @contextmanager
    def database():
        with con:
            yield con

    monkeypatch.setattr(db, 'regular_database', database)
    for code, reason in [('J63', '先查含籽果。未检查的果实也要算在总数里。'), ('J51', '应先确认两班的原始株数。')]:
        case = archive.cases()[code]
        ref = archive.begin('s1', code, 0, '私有初答')
        archive.advance('s1', ref, 1, 'first', formula=case['steps'][0]['formula'])
        archive.advance('s1', ref, 2, 'interim', choice=1, reason='中途假设')
        archive.advance('s1', ref, 3, 'second', formula=case['steps'][1]['formula'])
        archive.advance('s1', ref, 4, 'judge', choice=2, reason=reason, weight=2, boundary='结论仅限本组。')
        archive.advance('s1', ref, 5, 'transfer', response='私有迁移回答')
        if code == 'J63':
            archive.feedback(['s1'], ref, 6, 'submitted', prompt='教师追问')
            archive.advance('s1', ref, 7, 'asked', reply='追问回应')
            archive.feedback(['s1'], ref, 8, 'replied', tag=2, comment='私有教师评价')
    yield bridge.groups(archive.classroom(['s1']))['s1', 5]
    con.close()


@pytest.fixture
def cards():
    return deepcopy(bridge.available([], 's1', 5))


def model(messages, **kwargs):
    assert kwargs == dict(json_output=True, max_tokens=160)
    body = json.loads(messages[1]['content'])
    assert set(body) == {'专题共问', '前课原句', '后课原句', '备选题卡'}
    assert all(set(item) == {'卡号', '方向'} for item in body['备选题卡'])
    assert all(word not in str(body) for word in ('s1', 'J63', '私有', '教师追问', '中途假设', '追问回应'))
    return dict(ok=True, text='{"前句":2,"后句":1,"卡号":0}')


def test_teacher_decides_and_only_teacher_can_see_advice(rows, cards):
    pick = coach.choose(rows, cards, model)
    assert coach.verify(rows, cards, pick) == ('未检查的果实也要算在总数里。', '应先确认两班的原始株数。', 0)
    assert not bridge.classroom(['s1'])
    bridge.issue(['s1'], 's1', 5, [r['id'] for r in rows], bridge.signature(rows), 2, '改核结论。', ai=pick)
    task = bridge.classroom(['s1'])[0]
    assert task['data']['ai']['slot'] == 0 and task['slot'] == 2
    assert 'ai' not in bridge.personal('s1')[0]['data']


def test_binding_and_sparse_slots(rows, cards):
    del cards[1]
    pick = coach.choose(rows, cards, model)
    last = coach.choose(rows, cards, Mock(return_value=dict(ok=True, text='{"前句":1,"后句":1,"卡号":2}')))
    assert coach.verify(rows, cards, last)[2] == 2
    for bad in [{'前句': 0}, {'后句': 99}, {'前句': True}, {'卡号': 1}, {'卡号': 2}, {'卡号': False},
                {'卡号': 0.0}, {'卡号': -1}, {'后句': '1'}, {'多余': '文字'}, {'digest': 'old'}]:
        with pytest.raises(ValueError):
            coach.verify(rows, cards, {**pick, **bad})
    for i in range(2):
        for key in ('revision', 'id', 'boundary'):
            other = deepcopy(rows)
            if key == 'boundary':
                other[i]['data'][key] += '补充。'
            else:
                other[i][key] += 10
            with pytest.raises(ValueError):
                coach.verify(other, cards, pick)
    cards[2]['anchor'] += '更改本地核对要点'
    with pytest.raises(ValueError):
        coach.verify(rows, cards, pick)
    with pytest.raises(ValueError):
        coach.verify(rows, {2: cards[2]}, pick)


@pytest.mark.parametrize('reply', [
    None, {'ok': False}, {'ok': True, 'text': '[]'}, {'ok': True, 'text': '任意文字'},
    {'ok': True, 'text': '{"前句":1,"后句":1,"卡号":1,"卡号":2}'},
    {'ok': True, 'text': '{"前句":1,"后句":1,"卡号":2,"评语":"伪造"}'},
    {'ok': True, 'text': '{"前句":true,"后句":1,"卡号":0}'},
    {'ok': True, 'text': '{"前句":0,"后句":1,"卡号":0}'},
    {'ok': True, 'text': '{"前句":1,"后句":3,"卡号":0}'},
    {'ok': True, 'text': '{"前句":1,"后句":1,"卡号":1}'},
])
def test_invalid_response(rows, cards, reply):
    del cards[1]
    with pytest.raises(ValueError):
        coach.choose(rows, cards, lambda *a, **kw: reply)


def test_exclusions_before_call(rows, cards, monkeypatch):
    call = Mock(side_effect=AssertionError('unexpected network request'))
    for wrong in [dict(phase='judge'), dict(student='s2'), dict(code='H16'), dict(code='J63')]:
        with pytest.raises(ValueError):
            coach.choose([rows[0], {**rows[1], **wrong}], cards, call)
    for invalid in [{}, {False: cards[0]}, {3: cards[0]}]:
        with pytest.raises(ValueError):
            coach.choose(rows, invalid, call)
    with db.rehearsal({}):
        assert coach.assist(rows, cards, 'test') is None
        with pytest.raises(ValueError):
            coach.choose(rows, cards, call)
    monkeypatch.setenv('BIOHPS_LOCAL_CLASS', '1')
    assert coach.assist(rows, cards, 'test') is None
    with pytest.raises(ValueError):
        coach.choose(rows, cards, call)
    monkeypatch.delenv('BIOHPS_LOCAL_CLASS')
    for private in ['姓名为小王。', '标识为 s1。', '号码 13800000000。', '联系 me@example.org。']:
        rows[1]['data']['boundary'] = private
        with pytest.raises(ValueError):
            coach.choose(rows, cards, call)
    call.assert_not_called()


def test_consent_preview_and_quota(rows, cards, monkeypatch):
    st = SimpleNamespace(expander=lambda _: nullcontext(), session_state={}, checkbox=Mock(return_value=False),
                         button=Mock(return_value=True), caption=Mock(), json=Mock(), text=Mock(),
                         warning=Mock(), info=Mock())
    ai = SimpleNamespace(config_status=Mock(return_value={'ready': False}), call_ai=Mock(side_effect=model))
    reserve = Mock(return_value=False)
    monkeypatch.setitem(sys.modules, 'streamlit', st)
    monkeypatch.setitem(sys.modules, 'service', ai)
    monkeypatch.setitem(sys.modules, 'collaboration_store', SimpleNamespace(reserve_request=reserve))
    assert coach.assist(rows, cards, 'demo') is None
    st.button.assert_not_called()
    ai.config_status.return_value = {'ready': True}
    assert coach.assist(rows, cards, 'demo') is None
    assert st.button.call_args.kwargs['disabled']
    reserve.assert_not_called()
    consent = st.checkbox.call_args.kwargs['key']
    st.checkbox.return_value = True
    assert coach.assist(rows, cards, 'demo') is None
    reserve.assert_called_once_with('teacher', 'bridge')
    ai.call_ai.assert_not_called()
    reserve.return_value = True
    pick = coach.assist(rows, cards, 'demo')
    assert json.loads(ai.call_ai.call_args.args[0][1]['content']) == st.json.call_args.args[0]
    st.button.return_value = False
    assert coach.assist(rows, cards, 'demo') == pick
    rows[1]['revision'] += 1
    assert coach.assist(rows, cards, 'demo') is None
    assert st.checkbox.call_args.kwargs['key'] != consent
    ai.call_ai.assert_called_once()
