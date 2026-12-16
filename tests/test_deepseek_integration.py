import json
import pytest
import demo_store as ds
import service
from question_bank import BANK
from teaching_exchange import build_evidence,plan_template,json_text,task_card
from collaboration_store import publish_task,student_tasks,submit_task_answer,reserve_request,task_progress


@pytest.fixture(autouse=True)
def isolated(monkeypatch,tmp_path):
    monkeypatch.setenv('BIOHPS_DEMO_DB',str(tmp_path/'isolated.sqlite'))
    ds.initialize()


def use_settings(monkeypatch, **options):
    values = {'BIOHPS_API_KEY': 'test-only-key', **options}
    monkeypatch.setattr(service, 'read_config', values.get)


class MockCompletion:
    ok = True
    status_code = 200

    def __init__(self, content, reason='stop'):
        self.content = content
        self.reason = reason

    def json(self):
        return {'id': 'reply-test', 'model': 'deepseek-flash',
                'choices': [{'finish_reason': self.reason,
                             'message': {'content': self.content, 'reasoning_content': 'PRIVATE'}}],
                'usage': {'prompt_tokens': 10, 'completion_tokens': 2}}


def test_deepseek_default_chat_ignores_reasoning_and_keeps_provenance(monkeypatch):
    use_settings(monkeypatch)
    messages = [{'role':'system','content':'教学规则'}, {'role':'user','content':'问题'}]
    def request(url, **kwargs):
        assert url == 'https://api.deepseek.com/chat/completions'
        assert kwargs['headers']['Authorization'] == 'Bearer test-only-key'
        assert kwargs['allow_redirects'] is False
        assert kwargs['json'] == dict(model='deepseek-flash', messages=messages, stream=False,
                                      thinking={'type':'disabled'}, max_tokens=2200)
        return MockCompletion('结论')
    result = service.call_ai(messages, requester=request)
    assert result['text'] == '结论' and result['response_id'] == 'reply-test'
    assert result['provider'] == 'DeepSeek' and 'PRIVATE' not in str(result)
    assert result['tokens']['prompt_tokens'] == 10


@pytest.mark.parametrize('settings', [
    {'BIOHPS_API_BASE': 'https://legacy.invalid/v1'},
    {'BIOHPS_API_BASE': 'https://api.deepseek.com.invalid'},
    {'BIOHPS_API_BASE': 'https://api.deepseek.com/responses'},
    {'BIOHPS_API_BASE': 'http://api.deepseek.com'},
    {'BIOHPS_MODEL': 'other-model'},
    {'BIOHPS_API_KEY': '请填写自己的DeepSeek API密钥'},
    {'BIOHPS_API_KEY': ''},
])
def test_incompatible_settings_do_not_send_any_request(monkeypatch, settings):
    use_settings(monkeypatch, **settings)
    assert not service.config_status()['ready']
    result = service.call_ai([], requester=lambda *a, **kw: pytest.fail('unexpected POST'))
    assert not result['ok'] and 'test-only-key' not in str(result)


def test_mentor_uses_deepseek_json_mode_then_checks_evidence(monkeypatch):
    from mentor_agent import generate_plan
    use_settings(monkeypatch)
    ds.add_attempt('s1', BANK['V10-M05'], 0)
    packet = build_evidence('B2-S01')
    plan = plan_template(packet)
    def request(url, **kwargs):
        assert url == 'https://api.deepseek.com/chat/completions'
        body = kwargs['json']
        assert body['response_format'] == {'type': 'json_object'}
        assert 'JSON' in body['messages'][0]['content']
        assert 'recommended_question_ids' in body['messages'][1]['content']
        assert body['max_tokens'] == 4200
        return MockCompletion(json_text({k:plan[k] for k in ('sections','evidence_ids','recommended_question_ids')}))
    monkeypatch.setattr(service.requests, 'post', request)
    result = generate_plan(packet)
    assert result['ok'] and result['provider'] == 'DeepSeek' and len(result['plan']['sections']) == 7
    plan['evidence_ids'] = ['A-unknown']
    assert not generate_plan(packet)['ok']


@pytest.mark.parametrize('content,reason', [(' ', 'stop'), ('{"a":', 'length')])
def test_empty_and_truncated_results_are_not_used(monkeypatch, content, reason):
    use_settings(monkeypatch)
    result = service.call_ai([], requester=lambda *a, **kw: MockCompletion(content, reason))
    assert not result['ok'] and not result['text']


def test_redirect_is_not_a_success(monkeypatch):
    use_settings(monkeypatch)
    response = MockCompletion('ignored')
    response.status_code = 307
    assert not service.call_ai([], requester=lambda *a, **kw: response)['ok']


def test_legacy_helper_question_ids_are_in_topic_evidence():
    ds.add_question('s1','为什么测交不是3:1？','高中','测交','BIO-HLP-MENDEL','本地课程')
    ds.add_question('s2','姐妹染色单体如何分离？','高中','减数分裂','BIO-HLP-MEIOSIS','本地课程')
    assert build_evidence('B2-S01')['summary']['questions']==1
    assert build_evidence('B2-S03')['summary']['questions']==1
    assert build_evidence('B2-S01','s2')['summary']['questions']==0


def test_task_publish_is_idempotent_and_other_student_cannot_answer():
    packet=build_evidence('B2-S01');plan=plan_template(packet)
    card=task_card(plan,'先解释配子，再完成迁移练习。')
    assert publish_task(card,['s1'])==1
    assert publish_task(card,['s1'])==0
    assert student_tasks('s2')==[]
    task=student_tasks('s1')[0];qid=card['question_ids'][0]
    with pytest.raises(ValueError,match='不属于'):submit_task_answer('s2',task['id'],qid,0)
    submit_task_answer('s1',task['id'],qid,BANK[qid]['answer'])
    submit_task_answer('s1',task['id'],qid,BANK[qid]['answer'])
    assert build_evidence('B2-S01')['summary']['attempts']==1
    assert task_progress()[0]['answered']==1
    assert len(student_tasks('s1')[0]['answers'])==1
    ds.reset_demo(confirmed=True)
    assert student_tasks('s1')==[]


def test_request_budget_is_persistent_and_separate_per_identity():
    assert all(reserve_request('s1','student_question') for _ in range(30))
    assert not reserve_request('s1','student_question')
    assert reserve_request('s2','student_question')
    assert all(reserve_request('teacher','mentor_plan') for _ in range(12))
    assert not reserve_request('teacher','mentor_plan')


def test_mentor_agent_uses_scoped_evidence_and_validates_output():
    from mentor_agent import generate_plan
    ds.add_attempt('s1',BANK['V10-M05'],0)
    packet=build_evidence('B2-S01')
    def client(messages,**kwargs):
        assert kwargs['json_output']
        assert packet['packet_id'] in messages[1]['content']
        assert '有限后代全显性不能证明' in messages[0]['content']
        value=plan_template(packet)
        value['sections']=list(reversed(value['sections']))
        return {'ok':True,'text':json_text(value),'model':'test-model'}
    result=generate_plan(packet,client=client)
    assert result['ok'] and len(result['plan']['sections'])==7


def test_demo_workspaces_open_and_switch_without_access_codes(monkeypatch):
    from pathlib import Path
    from streamlit.testing.v1 import AppTest
    monkeypatch.setenv('BIOHPS_DEMO_PIN','old-demo-pin')
    monkeypatch.setenv('BIOHPS_ACCESS_S1','old-student-access')
    at=AppTest.from_file(str(Path(__file__).resolve().parents[1]/'app.py')).run(timeout=30)
    assert not at.exception
    assert not any('访问码' in field.label for field in at.text_input)
    at.selectbox(key='db_toolbar_actor').select('学生B').run(timeout=30)
    assert at.session_state['demo_actor']=='学生B'
    at.button(key='db_role_switch').click().run(timeout=30)
    assert at.session_state['demo_actor']=='教师'
    assert at.session_state['teacher_page']=='班级学情'
    at.button(key='db_role_switch').click().run(timeout=30)
    assert at.session_state['demo_actor']=='学生B'
    assert not at.exception
