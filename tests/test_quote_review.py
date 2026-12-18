"""Offline contract checks for teacher review. All model replies are synthetic."""
import json
import pytest

from inquiry import records as db
from inquiry import junior_models, senior_models, nature_models, body_models, ecology_models
from inquiry.catalog import lessons
from inquiry.models import SPECS
from inquiry.mentor import packet_for, suggest
from inquiry.review import prompts, validate


@pytest.fixture
def report(monkeypatch):
    monkeypatch.delenv('BIOHPS_LOCAL_CLASS',raising=False)
    with db.rehearsal({}):
        ref=db.predict('s1','H24',2,'先看面积，再比较位置。')
        db.observe('s1',ref,'自填观察（未经核实） · 不在所选材料内的虚构记录。')
        db.conclude('s1',ref,[0,2],0,'三格合计二十一株。我不认为每平方米一定有七株。','不能说每格都一样。')
        yield db.reports('s1')[0]


def answer(row,**changes):
    obj={'原句':'我不认为每平方米一定有七株。','判读':'理由可支持',
         '证据号':1,'证据原文':row['data']['evidence'][0],
         '理由':'样方甲仅有三株，可反驳每格都为七株的说法。','追问':'若另三格的平均数为五，第一格一定有五株吗？'}
    obj.update(changes)
    return obj


def stub(obj):
    def call(*args,**kwargs):
        return {'ok':True,'text':json.dumps(obj,ensure_ascii=False)}
    return call


def test_preview_exactly_matches_request(report):
    preview=packet_for(report)
    assert set(preview)=={'prediction','reason','final','explanation','boundary','evidence','question','principle','limit'}
    assert [x['number'] for x in preview['evidence']]==[1,3]
    assert '不在所选材料内' not in str(preview)
    def fake(messages,**kw):
        assert json.loads(messages[1]['content'])==preview
        assert lessons()['H24'].transfer not in str(messages)
        return stub(answer(report))(messages)
    validate(report,suggest(report,fake))


def test_local_guard_before_payload_or_transport(report,monkeypatch):
    monkeypatch.setenv('BIOHPS_LOCAL_CLASS','1')
    with pytest.raises(ValueError,match='单班'):
        packet_for(report)
    with pytest.raises(ValueError,match='单班'):
        suggest(report,lambda *a,**k:pytest.fail('network boundary crossed'))


@pytest.mark.parametrize('quote',('每平方米一定有七株','我不认为每平方米','三格合计二十一株。我','二十一株。我不认为每平方米一定有七株。'))
def test_negation_or_context_removed(report,quote):
    with pytest.raises(ValueError,match='原句'):
        suggest(report,stub(answer(report,原句=quote)))


@pytest.mark.parametrize('quote',('我不认为每平方米一定有七株','三格合计二十一株。','三格合计二十一株。我不认为每平方米一定有七株。'))
def test_complete_sentences(report,quote):
    body=lessons()['H24'].exhibits[0][1]
    validate(report,suggest(report,stub(answer(report,原句=quote,证据原文=body))))


@pytest.mark.parametrize('bad',('样方甲 ·','样方甲 · 随机选取','各样方内车前草株数（株） 3','记录到 3 株车前草。','    '))
def test_title_unit_or_fragment_not_evidence(report,bad):
    with pytest.raises(ValueError):
        suggest(report,stub(answer(report,证据原文=bad)))


def test_repeated_questions_blocked_on_review_and_publication(report):
    lab=lessons()['H24']
    for question in [lab.question,*prompts(report).values()]:
        edited='请回答：'+question.replace('，',' ').replace('？','?')
        obj=answer(report,追问=edited)
        with pytest.raises(ValueError,match='重复'):
            suggest(report,stub(obj))
        obj.update(model='测试',id=report['id'],version=report['version'])
        with pytest.raises(ValueError,match='重复'):
            db.publish(report['id'],edited,'还需追问',obj,'DeepSeek 建议')
        assert db.reports()[0]['step']==2


def test_long_sentence_and_empty_input_do_not_request_model(report):
    for value in ('。   ・・・', '一'*161):
        report['data']['explanation']=value
        with pytest.raises(ValueError):
            suggest(report,lambda *a,**kw:pytest.fail('cannot quote this input'))


def test_aggregate_source_and_custom_evidence():
    with db.rehearsal({}):
        ref=db.predict('s1','H24',0,'')
        db.consult('s1',ref,0)
        db.observe('s1',ref,'模拟汇总 · 全域估计 3.60 株/㎡，不能假设每格相同。第二句是示例。')
        db.observe('s1',ref,'自填观察（未经核实） · 我没有在所有位置看到四株。')
        db.conclude('s1',ref,[3,4,5],0,'我不认为每平方米一定有七株。','有限样本。')
        row=db.reports()[0]
        for num,entry in enumerate(row['data']['evidence'],4):
            title=entry.partition(' ｜ ')[0] if num==4 else entry.partition(' · ')[0]
            with pytest.raises(ValueError):
                validate(row,dict(answer(row,证据号=num,证据原文=title),model='测试',id=ref,version=row['version']))
            validate(row,suggest(row,stub(answer(row,证据号=num,证据原文=entry))))
        with pytest.raises(ValueError):
            suggest(row,stub(answer(row,证据号=6,证据原文='所有位置看到四株。')))
        validate(row,suggest(row,stub(answer(row,证据号=5,证据原文='全域估计 3.60 株/㎡，不能假设每格相同。'))))


def test_catalogue_and_model_complete_quotes_for_all_supported_lessons():
    # Also covers titles containing an internal middle dot.
    with db.rehearsal({}):
        for code,(_,controls,_) in SPECS.items():
            lab=lessons()[code]
            ref=db.predict('s1',code,2,'')
            db.record_model('s1',ref,[c.default for c in controls])
            db.conclude('s1',ref,[0,3],2,'需要进一步比较。','不能推及所有情况。')
            row=db.reports('s1',code)[0]
            fields=dict(原句='需要进一步比较。',追问='还可以怎样检验早先选择的参照条件？')
            entry=row['data']['evidence'][1]
            for n,text in [(1,lab.exhibits[0][1]),(4,entry.partition(' → ')[2])]:
                validate(row,suggest(row,stub(answer(row,证据号=n,证据原文=text,**fields))))
            with pytest.raises(ValueError):
                suggest(row,stub(answer(row,证据号=4,证据原文=entry.partition(' ｜ ')[0],**fields)))
