"""Single-class integration exercise using real Streamlit AppTest and isolated SQLite."""
from pathlib import Path
from html.parser import HTMLParser
from tempfile import TemporaryDirectory
import sys, os
import sqlite3
import csv
import io
work=Path(__file__).resolve().parents[1]
project=work
sys.path.insert(0,str(project))
os.chdir(project)
from streamlit.testing.v1 import AppTest
import classroom

class VisibleText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts=[]
        self.skip=False

    def handle_starttag(self,tag,attrs):
        if tag in ('style','script'):
            self.skip=True

    def handle_endtag(self,tag):
        if tag in ('style','script'):
            self.skip=False

    def handle_data(self,data):
        if not self.skip:
            self.parts.append(data)


def view(a):
    # The paired report is rendered as HTML. Inspect its words as well as native fields.
    reader=VisibleText()
    for el in a.get("html"):
        reader.feed(el.value)
    native=[x.value for kind in ('markdown','caption','info','warning','success')
            for x in getattr(a,kind) if isinstance(x.value,str)]
    return ' '.join(native+reader.parts)


def pick(a,kind,label):
    matches=[v for v in getattr(a,kind) if v.label==label]
    if len(matches)!=1:raise AssertionError((kind,label,[(v.label,v.key) for v in getattr(a,kind)]))
    return matches[0]

def check(a):
    assert not a.exception, [(ex.type,ex.message) for ex in a.exception]
    assert not a.error
    return a

def click(a,label):
    b=pick(a,"button",label)
    assert not b.disabled,label
    check(b.click().run())

def radio(a,label,opt):
    check(pick(a,"radio",label).set_value(opt).run())

def signin(a,key):
    pick(a,"text_input","个人邀请码").set_value(key)
    click(a,"进入课堂")
    assert '_class_code' not in a.session_state

def newphone(key):
    a=check(AppTest.from_file(str(project/'classroom.py'), default_timeout=20).run())
    signin(a,key)
    return a

def logout(a):
    click(a,"退出课堂")
    assert classroom.SESSION not in a.session_state and not a.radio

def observe(a):
    for i in range(2):
        if i==1:
            check(pick(a,'selectbox','物镜倍数').select(40).run())
        click(a,'记入本轮观察')

def simulate():
    with TemporaryDirectory(prefix="test_isolated_ui_") as t:
        os.environ["BIOHPS_CLASS_DIR"]=str(Path(t)/'school')
        demo=Path(t)/'demo.sqlite'
        os.environ['BIOHPS_DEMO_DB']=str(demo)
        codes=classroom.create_classroom(2)
        print("01 create class",flush=True)
        teacher=newphone(codes['teacher'])
        assert os.environ['BIOHPS_LOCAL_CLASS']=='1' and os.environ['BIOHPS_DEMO_DB']==str(classroom.database_path())
        radio(teacher,'工作区','布置实验')
        assert teacher.selectbox(key='ix_assign_初中').value=='J01'
        check(pick(teacher,'multiselect','指定学生').set_value(['s1']).run())
        topic='定向作业甲：用物镜解释视野直径变化。'
        pick(teacher,'text_area','本次要学生完成什么？').set_value(topic)
        click(teacher,'发布给 1 人')
        assert '新增 1 份' in view(teacher)
        click(teacher,'发布给 1 人')
        assert '新增 0 份' in view(teacher)
        print("02 teacher assignment, duplicate ignored",flush=True)
        s2=newphone(codes['s2'])
        check(s2.button(key='ob_open').click().run())
        check(s2.radio(key='ob_demo_choice').set_value('H16').run())
        check(s2.button(key='ob_demo_H16_next').click().run())
        check(s2.button(key='ob_demo_H16_lesson').click().run())
        assert s2.session_state['class_stage']=='高中'
        assert s2.session_state['ix_active_s2_高中']=='H16'
        assert 'demo_actor' not in s2.session_state and topic not in view(s2)
        check(s2.button(key='ix_active_s2_高中_back').click().run())
        radio(s2,'学段','初中')
        check(s2.button(key='ob_open').click().run())
        check(s2.button(key='ob_exit').click().run())
        assert s2.button(key='ob_open')
        print("02b private observation bench, class identity and subject preserved",flush=True)
        radio(s2,'查看内容','我的任务与反馈')
        assert topic not in view(s2) and '暂时没有报告' in view(s2)
        student=newphone(codes['s1'])
        radio(student,'查看内容','我的任务与反馈')
        assert topic in view(student)
        click(student,'继续探究')
        print("03 student isolation and task entry",flush=True)
        pre=pick(student,'radio','哪一种说法更有根据？')
        assert pre.value is None
        pre.set_value(1)
        reason='物体更大时，我误以为看到的标尺也变长。'
        pick(student,'text_area','你为什么这样想？').set_value(reason)
        click(student,'保留初判，打开证据')
        assert reason in view(student)
        print('04 initial answer saved',flush=True)
        observe(student)
        radio(student,'挑两份材料并排检查',(0,2))
        assert '13.5' in view(student)
        print("05 model dial and pair change",flush=True)
        pick(student,"multiselect","引用证据").set_value([0,2,3,4])
        post=pick(student,'radio','现在你怎样判断？')
        assert post.value is None
        post.set_value(0)
        explanation='从18格降到4.5格。同一目镜和标尺下，物镜放大使可见范围缩小。'
        boundary='不能据截图大小估计细胞实际大小。'
        pick(student,'text_area','引用上面的现象或数字，解释它们怎样支持你的判断。').set_value(explanation)
        pick(student,'text_input','这些证据还不能说明什么？').set_value(boundary)
        click(student,'提交探究报告')
        assert '报告已交给教师' in view(student)
        print('06 student submitted',flush=True)
        radio(teacher,'工作区','报告复核')
        assert explanation in view(teacher) and reason in view(teacher)
        assert '观察 #4' in view(teacher) and '观察 #5' in view(teacher)
        assert '只改了 1 项' in view(teacher)
        assert not any('DeepSeek' in x.label for x in teacher.button)
        pick(teacher,'radio','你的判断').set_value('理由可支持')
        followup='两张截图一样大，比例尺代表的长度相差一倍，细胞实际大小也相同吗？'
        pick(teacher,'text_area','发给 01号 的迁移问题').set_value(followup)
        click(teacher,'确认并定向发出')
        assert '待学生复测' in view(teacher)
        print('07 teacher manual review and private follow-up',flush=True)
        check(s2.run())
        assert all(t not in view(s2) for t in (topic,explanation,reason,followup))
        check(student.run())
        assert followup in view(student)
        reply='必须分别用图上的比例尺换算，大小不能直接比较。'
        pick(student,'text_area','换一个情境，独立写下你的解释').set_value(reply)
        click(student,'提交迁移回答')
        assert '等待教师评价' in view(student)
        print('08 student transfer answer, second account isolated',flush=True)
        check(teacher.run())
        assert reply in view(teacher)
        click(teacher,'保存评价并反馈')
        assert teacher.warning and '逐项选择' in teacher.warning[0].value
        pick(teacher,'radio','引用了相关事实或数据').set_value('待完善')
        pick(teacher,'radio','解释了证据与判断的关系').set_value('已达到')
        pick(teacher,'radio','说清结论的适用范围').set_value('已达到')
        feedback='理由已经清楚，补充截图中细胞长度与标尺的比值。'
        pick(teacher,'text_area','老师的一句话反馈').set_value(feedback)
        click(teacher,'保存评价并反馈')
        check(student.run())
        assert feedback in view(student) and '教师已反馈' in view(student)
        print('09 feedback received',flush=True)
        radio(teacher,'工作区','数据导出')
        assert '共 1 条' in view(teacher)
        assert len(teacher.get('download_button'))==2
        from inquiry import records
        rows=records.reports()
        assert len(rows)==1 and rows[0]['student']=='s1' and rows[0]['step']==5
        data=rows[0]['data']
        assert data['pre']==1 and data['post']==0 and data['rubric']==[False,True,True] and len(data['trials'])==2
        assert len(data['evidence'])==4
        out=list(csv.reader(io.StringIO(records.csv_bytes(rows).decode('utf-8-sig'))))
        assert len(out)==2 and feedback in out[1] and followup in out[1]
        assert not demo.exists()
        print("10 export CSV and JSON buttons present, CSV parsed; no demo file",flush=True)
        from inquiry.transfer_cases import CASES
        case=CASES['J01']['evidence']
        click(student,'已读反馈，移出待办')
        click(student,'开始巩固练习')
        assert case['context'] in view(student) and case['why'] not in view(student)
        assert case['hint'] not in view(student) and case['coach'] not in view(student)
        pick(student,'radio',case['question']).set_value(1)
        first='因为格数的变化最大。'
        pick(student,'text_area','第一次解释').set_value(first)
        click(student,'保留初答，查看提示')
        assert case['hint'] in view(student) and case['why'] not in view(student)
        radio(teacher,'工作区','练习点评')
        assert first not in view(teacher) and '只列已提交' in view(teacher)
        logout(student)
        signin(student,codes['s1'])
        resume=next(b for b in student.button if '继续巩固练习' in b.label)
        click(student,resume.label)
        assert first in view(student) and case['reflect'] in view(student)
        later='选择乙和丙，因为物镜保持相同，只有目镜不同。'
        pick(student,'text_area','写出新的解释').input(later)
        click(student,'提交巩固练习')
        assert case['why'] in view(student) and case['coach'] not in view(student)
        check(teacher.run())
        assert first in view(teacher) and later in view(teacher) and case['coach'] in view(teacher)
        assert not any('DeepSeek' in b.label for b in teacher.button)
        pick(teacher,'radio','对新解释的判断').set_value('解释有依据')
        comment='已经知道比较时要控制其他条件。'
        pick(teacher,'text_area','给学生的练习点评').input(comment)
        click(teacher,'发送练习点评')
        check(student.run())
        assert comment in view(student)
        click(student,'已读练习点评')
        check(s2.run())
        assert all(text not in view(s2) for text in (first,later,comment))
        p=records.reports('s1')[0]['data']['practice']
        assert p['first']['text']==first and p['response']==later and p['review']['comment']==comment
        print('11 feedback → practice → resume → separate review PASS',flush=True)
        logout(teacher)
        signin(teacher,codes['s2'])
        radio(teacher,'查看内容','我的任务与反馈')
        assert '暂时没有报告' in view(teacher) and not any(t in view(teacher) for t in (reason,topic,feedback,reply,followup))
        assert 'ix_teacher' not in teacher.session_state
        print('12 sign-out and re-login as other student isolated. PASS',flush=True)
simulate()
