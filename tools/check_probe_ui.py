"""Exercise authentic role changes and both media with fictional data and a test clock."""
import os
import sys
from datetime import datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import classroom
from inquiry import probe, probe_stats


def refresh(a):
    a.run()
    assert not a.exception, [(x.message, x.stack_trace) for x in a.exception]
    assert not a.error
    return a


def messages(a):
    return ' '.join(x.value for k in ('markdown','caption','warning','success','info') for x in getattr(a,k))


def pick(a, kind, text):
    found = [w for w in getattr(a, kind) if w.label.startswith(text)]
    assert len(found)==1, (text, [(w.label,w.key) for w in getattr(a,kind)],messages(a)[-300:])
    return found[0]


def click(a, text):
    b = pick(a, 'button', text)
    assert not b.disabled
    b.click()
    refresh(a)


def enable(a, text):
    pick(a,'checkbox',text).check()
    refresh(a)


def identity(code):
    a = refresh(AppTest.from_file(str(ROOT/'classroom.py'), default_timeout=20))
    pick(a,'text_input','个人邀请码').set_value(code)
    click(a,'进入课堂')
    return a


def rate(a, labels):
    for label, value in zip(probe.DIMENSIONS, labels):
        pick(a,'radio',label+'判断').set_value(value)


def demo():
    from inquiry.probe_kit import EXAMPLES, DISCUSSION, TARGETS
    a = refresh(AppTest.from_string("from inquiry.probe_ui import teacher_panel\nteacher_panel({}, [], demo=True)"))
    yes, no = '已达到', '待完善'
    for code in TARGETS:
        a.selectbox(key='pb_demo_course').select(code)
        refresh(a)
        assert TARGETS[code] in messages(a)
        for form, labels in [('B',(yes,yes,no)),('A',(no,no,yes))]:
            assert EXAMPLES[code][form] in messages(a)
            assert probe.PROBES[code][form]['context'] in messages(a)
            assert DISCUSSION[code] not in messages(a)
            rate(a, labels)
            click(a,'保留本份判断')
        assert DISCUSSION[code] in messages(a) and '配对' in messages(a)
        assert any('结论边界' in b.label for b in a.get('download_button'))
    for code in TARGETS:
        a.selectbox(key='pb_demo_course').select(code)
        refresh(a)
        assert DISCUSSION[code] in messages(a)
        click(a,'重做虚构练习')
        assert '保留本份判断' in [b.label for b in a.button]
    print(f'PASS {len(TARGETS)} separate virtual grading flows, course-specific prompts, resume and reset',flush=True)


def run(clock):
    codes = classroom.create_classroom(2)
    t = identity(codes['teacher'])
    s = identity(codes['s1'])
    other = identity(codes['s2'])
    pick(t,'radio','工作区').set_value('隔日独立作答')
    refresh(t)
    pick(t,'radio','作答方式').set_value('screen')
    refresh(t)
    click(t, '为 2 人开始第一场')
    refresh(s)
    click(s,'开始第一次作答')
    answers = ['第一场自己的文字<video>','第二场解释和边界']
    assert all(check not in messages(s) for f in probe.PROBES['J01'].values() for check in f['checks'])
    pick(s,'text_area','我的解释').input(answers[0])
    click(s,'提交独立作答')
    assert '第一次已交' in messages(s)
    refresh(other)
    assert answers[0] not in messages(other)
    refresh(t)
    assert answers[0] not in messages(t)
    enable(t,'收卷时向本轮')
    enable(t,'确认本场已收卷 1')
    click(t,'收卷，进入课内探究')
    assert '已关联 2 份' in messages(t)
    enable(t,'已完成本次教学')
    click(t,'登记课堂结束')
    clock[0] += timedelta(hours=23,minutes=59,seconds=59)
    refresh(s)
    assert '第二场将于' in messages(s) and answers[0] not in messages(s)
    clock[0] += timedelta(seconds=1)
    refresh(s)
    click(s,'开始第二次作答')
    assert '自己的文字' not in messages(s)
    pick(s,'text_area','我的解释').input(answers[1])
    click(s,'提交独立作答')
    refresh(t)
    enable(t,'确认本场已收卷 1')
    click(t,'收卷，开始混合评阅')
    assert '待评 2 份' in messages(t) and '01号' not in messages(t)
    click(t,'保存并评下一份')
    assert '请逐项判断' in messages(t)
    for i in range(2):
        rate(t,['已达到','待完善','已达到'])
        click(t,'保存并评下一份')
    enable(t,'确认结束评阅')
    click(t,'结束本轮，查看配对结果')
    assert '已配对' in messages(t)
    refresh(s)
    assert '第一场自己的文字&lt;video&gt;' in messages(s) and answers[1] in messages(s)
    refresh(other)
    assert '自己的文字' not in messages(other) and answers[1] not in messages(other)
    print('PASS student isolation, timed open, linked activity, mixed grading and release',flush=True)
    pick(t,'selectbox','选择轮次').select(0)
    refresh(t)
    pick(t,'radio','作答方式').set_value('paper')
    refresh(t)
    click(t,'为 2 人开始第一场')
    assert any('整班带卷号' in b.label for b in t.get('download_button'))
    enable(t,'本场全员已交卷')
    enable(t,'确认本场已收卷 2')
    click(t,'收卷，进入课内探究')
    clock[0] += timedelta(minutes=45)
    enable(t,'已完成本次教学')
    click(t,'登记课堂结束')
    assert probe.local(probe.teacher_runs(codes)[0]['finished']) == clock[0].strftime('%Y-%m-%d %H:%M:%S')
    clock[0] += timedelta(hours=25)
    refresh(t)
    click(t,'登记第二场开考')
    enable(t,'本场全员已交卷')
    enable(t,'确认本场已收卷 2')
    click(t,'收卷，开始混合评阅')
    for i in range(4):
        assert '对照同卷号' in messages(t)
        rate(t,['已达到','已达到','待完善'])
        click(t,'保存并评下一份')
    enable(t,'确认结束评阅')
    click(t,'结束本轮，查看配对结果')
    runs = probe.teacher_runs(codes)
    assert [probe_stats.summarize(r['rows'],run=r).total.paired for r in runs] == [2,1]
    assert len(probe.tasks('s1')) == 1
    print('PASS paper batch print, roll call, review and class separation',flush=True)


if __name__=='__main__':
    with TemporaryDirectory() as folder, patch.dict(os.environ, BIOHPS_CLASS_DIR=str(Path(folder)/'classroom'),
                                                    BIOHPS_DEMO_DB=str(Path(folder)/'demo.db')):
        demo()
        assert not (Path(folder)/'demo.db').exists()
        testclock = [datetime(2026,12,1,10,0,tzinfo=probe.LOCAL)]
        with patch.object(probe,'now',side_effect=lambda:testclock[0]):
            run(testclock)
