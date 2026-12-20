"""Demonstrations must stay faithful to the lesson and distinct from classroom data."""
from pathlib import Path
import xml.etree.ElementTree as ET

import pytest
from streamlit.testing.v1 import AppTest
from inquiry.catalog import lessons
from inquiry.plates import plot_svg
from inquiry import audit_demo, records, showcase


def test_plant_symbols_preserve_the_material():
    counts=lessons()['H24'].values
    assert counts == (3,8,10)
    for index,n in enumerate(counts):
        figure=ET.fromstring(plot_svg(index,n))
        assert sum(1 for tag in figure if tag.get('href')=='#plant')==n


@pytest.mark.parametrize('code',showcase.EXAMPLES)
def test_change_one_word_does_not_change_the_submission(code):
    with records.rehearsal({}):
        showcase.seed(code)
        before=records.reports()
        for row in before:
            sample=audit_demo.simulated_suggestion(row,0)
            assert audit_demo.check(row,sample)==''
            original=sample['原句']
            assert audit_demo.check(row,dict(sample,原句=original+'这是新编的一句。'))
            for case in range(5):
                obj=audit_demo.simulated_suggestion(row,case)
                assert bool(audit_demo.check(row,obj))==(case in (1,2,3))
        assert records.reports()==before


def test_trial_url_and_reset_do_not_carry_drafts(monkeypatch,tmp_path):
    monkeypatch.setenv('BIOHPS_DEMO_DB',str(tmp_path/'school.sqlite'))
    monkeypatch.delenv('BIOHPS_LOCAL_CLASS',raising=False)
    app=AppTest.from_file(str(Path(__file__).resolve().parents[1]/'app.py'),default_timeout=25)
    app.query_params.update(view='trial',other='keep')
    app.run()
    assert not app.exception
    token=app.session_state['sc_data_H24']['session']
    key='sc_'+token+'_s1'
    app.text_area(key=key+'custom_quote').input('新添的一句虚构作答。')
    next(b for b in app.button if b.label=='核对这句话').click().run()
    assert any('未通过' in w.value for w in app.warning)
    assert not app.exception
    app.button(key='sc_reset').click().run()
    assert token!=app.session_state['sc_data_H24']['session']
    assert key+'custom_quote' not in app.session_state
    assert key+'tamper' not in app.session_state
    app.button(key='sc_exit').click().run()
    assert not app.exception
    assert 'view' not in app.query_params
    assert 'keep' in str(app.query_params['other'])
    assert app.button(key='open_trial')
