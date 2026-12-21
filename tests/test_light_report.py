"""Validate short cards, explicit picks, privacy, and the one-question task view."""
import pytest
from streamlit.testing.v1 import AppTest

from inquiry import records as db
from inquiry.brief import SHORT
from inquiry.catalog import lessons,search
from inquiry.present import report_html
from inquiry.short_report import limits, questions


def test_short_choices_available_for_every_lesson():
    assert set(SHORT)==set(lessons())
    for code,lab in lessons().items():
        assert 2<=len(SHORT[code])<=12
        assert lab in search(lab.stage,SHORT[code])
        _,opts=questions(lab,{'data':{}},[0,1])
        assert len(set(opts))==len(opts)>=3
        assert len(set(limits(lab)))==4


def test_picks_are_checked_against_citations_and_not_passed_off_as_writing():
    with db.rehearsal({}):
        ref=db.predict('s1','J01',0,'')
        picks={'observation':'#1 较大','limit':'标本实际大小'}
        db.save_draft('s1',ref,[0,1],0,'','',dict(picks,limit=None))
        assert 'draft' not in db.teacher_copy(db.reports(),['s1'])[0]['data']
        for indices,invalid in [
            ([1,2],picks),([0,1],{}),([0,1],dict(picks,limit=None)),
            ([0,1],dict(picks,limit='其他草地的密度')),([0,1],dict(picks,observation=None))
        ]:
            with pytest.raises(ValueError):
                db.conclude('s1',ref,indices,0,'','',invalid)
        assert db.reports()[0]['data']['draft']['picks']['limit'] is None
        db.conclude('s1',ref,[0,1],0,'','',picks)
        row=db.teacher_copy(db.reports(),['s1'])[0]
        assert row['data']['picks']==picks
        assert 'draft' not in row['data']
        assert row['data']['evidence_numbers']==[1,2]
        for page in [report_html(row).decode(),db.csv_bytes([row]).decode('utf-8-sig')]:
            assert page.count('【点选】')>=2
            assert all(value in page for value in picks.values())


def test_written_submission_replaces_draft_without_changing_provenance():
    with db.rehearsal({}):
        ref=db.predict('s1','J01',0,'')
        db.save_draft('s1',ref,[0,1],1,'','',{'observation':'#1 较大','limit':'标本实际大小'})
        db.conclude('s1',ref,[0,1],1,'我的观察','我的局限')
        d=db.reports()[0]['data']
        assert 'picks' not in d and 'draft' not in d
        assert d['explanation']=='我的观察' and d['boundary']=='我的局限'


def test_mentor_tasks_show_one_question_and_accept_empty_reason(monkeypatch,tmp_path):
    import collaboration_store as tasks
    import demo_store
    from teaching_exchange import build_evidence,plan_template,task_card
    monkeypatch.setenv('BIOHPS_DEMO_DB',str(tmp_path/'sim.sqlite'))
    demo_store.initialize()
    plan=plan_template(build_evidence('B2-S01'))
    plan['recommended_question_ids']=['V10-M05','V10-M06']
    assert tasks.import_task('s1',task_card(plan,'对照两个例子。'))==1
    app=AppTest.from_string("from exchange_ui import render_student_exchange\nrender_student_exchange('s1')").run(timeout=30)
    for i in range(2):
        assert not app.exception
        radios=[x for x in app.radio if x.key and x.key.startswith('published_task_')]
        assert len(radios)==1 and radios[0].value is None
        radios[0].set_value(0)
        next(x for x in app.button if x.label=='提交本题').click().run(timeout=30)
    assert not app.exception
    assert not any(x.label=='提交本题' for x in app.button)
    answers=tasks.student_tasks('s1')[0]['answers']
    assert len(answers)==2 and not any(x['reason'] for x in answers.values())
