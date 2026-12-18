"""Run the same three teaching scenes through the production AppTest entry."""
from pathlib import Path
import os
import sys
from tempfile import TemporaryDirectory
project=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(project))
from streamlit.testing.v1 import AppTest
from inquiry import records as db
from inquiry.showcase import EXAMPLES, ROSTER

def run(a):
    a.run()
    assert not a.exception,[(x.message,x.stack_trace[:4]) for x in a.exception]
    assert not a.error
    return a

def pick(items,label):
    return next(x for x in items if x.label==label)

def click(a,label):
    pick(a.button,label).click()
    run(a)

def view(a):
    return ''.join(str(x.value) for name in ('markdown','caption','success','info','warning') for x in getattr(a,name))

def start():
    a=run(AppTest.from_file(str(project/'app.py'),default_timeout=25))
    a.button(key='open_trial').click()
    return run(a)

def main():
    with TemporaryDirectory() as temp:
        os.environ['BIOHPS_DEMO_DB']=temp+'/rehearsal.sqlite'
        os.environ.pop('BIOHPS_API_KEY',None)
        db.initialize()
        db.predict('s1','H16',0,'已有普通记录必须隔离')
        baseline=db.reports()
        a=start()
        for code in EXAMPLES:
            a.radio(key='sc_choice').set_value(code)
            run(a)
            assert '已有普通记录' not in view(a) and '虚构' in view(a)
            target=pick(a.radio,'本次跟进')
            assert target.value=='s1'
            target.set_value('s2')
            run(a)
            assert any(x.label=='发给 小川 的迁移问题' for x in a.text_area)
            pick(a.radio,'本次跟进').set_value('s1')
            run(a)
            for case in range(5):
                pick(a.selectbox,'挑一个测试条件').set_value(case)
                run(a)
                assert ('已拦下' in view(a)) == (case in (1,2,3))
                assert ('推理仍然错误' in view(a)) == (case==4)
            pick(a.radio,'哪道更适合这份解释？').set_value('两题都需改写')
            pick(a.selectbox,'你最看重的依据').set_value('能定位原解释中的疑点')
            click(a,'锁定选择并显示来源')
            assert '你的选择为' in view(a)
            angles=pick(a.selectbox,'选择追问角度，下一步可改写')
            angles.set_value(angles.options[1])
            run(a)
            pick(a.radio,'你的判断').set_value('理由有冲突')
            question=pick(a.text_area,'发给 小禾 的迁移问题')
            prompt=question.value+'（只作测试）'
            question.input(prompt)
            click(a,'确认并定向发出')
            assert prompt in view(a)
            if code=='H16':
                fresh=start()
                fresh.radio(key='sc_choice').set_value(code)
                run(fresh)
                assert prompt not in view(fresh)
                click(fresh,'退出试讲')
                assert fresh.button(key='open_trial')
            reply='我的理由需要补充新证据。'
            pick(a.text_area,'换一个情境，独立写下你的解释').input(reply)
            click(a,'提交迁移回答')
            assert reply in view(a)
            pick(a.radio,'引用了相关事实或数据').set_value('待完善')
            pick(a.radio,'解释了证据与判断的关系').set_value('已达到')
            pick(a.radio,'说清结论的适用范围').set_value('待完善')
            pick(a.text_area,'老师的一句话反馈').input('再加一条证据。')
            click(a,'保存评价并反馈')
            assert '再加一条证据。' in view(a) and '未评 1' in view(a)
            assert len(a.get('download_button'))==1
            assert db.reports()==baseline
            cache=a.session_state['sc_data_'+code]
            with db.rehearsal(cache):
                r=db.reports('s1')[0]
                assert r['step']==5 and r['data']['prompt_trace']['changed']
                assert r['data']['draft_comparison']['preference']=='两题都需改写'
                assert db.reports('s2')[0]['step']==2
            click(a,'重置本课试讲')
            assert prompt not in view(a)
            print(code, 'two learners / 5 checks / moderation / reply / rubric / reset PASS')
        click(a,'离开试讲，去做这项实验　→')
        assert '保留初判，打开证据' in [b.label for b in a.button]
        assert db.reports()==baseline
        assert all('sc_data_'+code not in a.session_state for code in EXAMPLES)
        print('isolation and exit PASS')

if __name__=='__main__':
    main()
