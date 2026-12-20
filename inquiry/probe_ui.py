"""Teacher-led independent probes in a local classroom. The public example lives
only in the current session and cannot create a real classroom measurement."""
import csv
from datetime import datetime
from io import StringIO

import streamlit as st

from . import probe as p
from . import probe_paper as paper
from . import probe_stats as stats
from .practice import FOCUS, recommendation
from .probe_kit import kit, EXAMPLES, DISCUSSION, TARGETS
from .present import e
from .interior import cover
from .workbook import LESSONS, workbook

S = st.session_state
STAGES = {'pre': '第一次作答', 'lesson': '课内探究', 'wait': '等待第二场',
          'post': '第二次作答', 'review': '混合评阅', 'closed': '已结束'}
FORMATS = {'paper': '全班纸笔', 'screen': '本机轮流作答'}
COURSES = tuple(sorted(p.PROBES, key=lambda code: (code[0]!='J',code)))
OPTIONS = ('已达到', '待完善')


def _title(code):
    return code + '　' + LESSONS[code]


def _note(text):
    st.markdown('<div class="ix-record">' + e(text) + '</div>', unsafe_allow_html=True)


def _apply(fn, *args):
    try:
        result = fn(*args)
    except ValueError as err:
        st.warning(str(err))
        return
    if fn is p.create:
        S['probe_select_next'] = result
    st.rerun()


def _marks(marks):
    if marks is None:
        return '尚未评价'
    return '　·　'.join(k + ('已达到' if x else '待完善') for k, x in zip(p.DIMENSIONS, marks))


def _practice(code, focus, key):
    st.download_button('下载从「' + FOCUS[focus] + '」开始的巩固本', workbook(code, focus),
                       'BioHPS-' + code + '-practice.html', 'text/html', key=key)
    st.caption('下载后用浏览器打开。只设置第一题，不含个人作答、座号或测查答案。')


def student_panel(sid):
    items = p.tasks(sid)
    if not items:
        return False
    active = [t for t in items if 'context' in t]
    finished = [t for t in items if t['phase'] == 'closed']
    key = 'probe_work_' + sid
    current = next((t for t in active if (t['ref'], t['phase']) == S.get(key)), None)
    if current:
        ref, part = current['ref'], current['phase']
        st.caption('独立作答　 /　' + _title(current['code']) + '　 /　' + STAGES[part])
        st.subheader('读完材料，用自己的话解释')
        _note(current['context'])
        st.write(current['question'])
        with st.form(f'pb_answer_{sid}_{ref}_{part}'):
            text = st.text_area('我的解释', height=180, max_chars=800)
            st.caption('材料中的数据为教学示例。请独立完成，不写姓名。交卷后不能更改。')
            if st.form_submit_button('提交独立作答', type='primary'):
                _apply(p.submit, sid, ref, part, text)
        if st.button('放弃未提交的内容，返回实验中心'):
            S.pop(key, None)
            st.rerun()
        return True
    S.pop(key, None)
    for t in active:
        with st.container(border=True):
            st.caption('独立作答　·　先独立完成，再查看其他学习材料')
            if st.button('开始' + STAGES[t['phase']] + '　·　' + _title(t['code']),
                         type='primary', key=f'pb_go_{sid}_{t["ref"]}'):
                S[key] = (t['ref'], t['phase'])
                st.rerun()
    for t in items:
        phase = t['phase']
        if 'context' in t or phase == 'closed':
            continue
        info = {'pre':'第一次已交，等待老师收卷。', 'post':'第二次已交，等待老师收卷。',
                'lesson':'第一场已收卷，可以继续课内探究。', 'review':'已收卷，等待教师评阅。'}
        msg = '第二场将于 ' + p.local(t['due']) + ' 开放，请届时刷新。' if phase == 'wait' else info[phase]
        st.caption(_title(t['code']) + '　·　' + msg)
    if finished:
        with st.expander('独立作答回看　·　' + str(len(finished)) + ' 轮'):
            by_id = {t['ref']: t for t in finished}
            i = st.selectbox('选择作答轮次', list(by_id), format_func=lambda n: f'#{n}　' + _title(by_id[n]['code']))
            t = by_id[i]
            for item in t['results']:
                st.write('**' + STAGES[item['part']] + '**')
                st.caption(item['context'])
                st.write(item['question'])
                _note(item['text'])
                st.write(_marks(item['marks']))
            end = next((r['marks'] for r in t['results'] if r['part'] == 'post'), None)
            if end is not None:
                focus, _ = recommendation(end, [])
                st.caption('按第二次的教师评价选题。多项待完善时按证据、推理、边界依次选取，三项均达到时练习综合迁移。')
                _practice(t['code'], focus, f'pb_pr_{sid}_{i}')
    return False


def _materials(code, key, cases=None):
    with st.expander('打印空白学生卷和教师核对页'):
        st.caption('学生每人每次一页。教师核对页含两套题的判断依据，请单独保管。')
        a, b, c = st.columns(3)
        for col, form in ((a, 'A'), (b, 'B')):
            col.download_button('学生 ' + form + ' 卷', paper.paper_html(code, form, cases=cases),
                                f'{code}-{form}.html', 'text/html', key=key + form)
        c.download_button('教师核对页', paper.guide_html(code, cases=cases),
                          f'{code}-teacher.html', 'text/html', key=key + 'g')
        if cases is None:
            st.download_button('八课离线选题与试评工具　·　教师专用',kit(),'BioHPS_Teacher.html',
                               'text/html',key=key+'kit')


def _criteria(case, item):
    reading, rubric = st.columns([1.05, 1], gap='medium')
    with reading:
        with st.container(key='ix_probe_reading'):
            st.html('<div class="ix-rubric-title">试题材料</div>')
            st.write(case['context'])
            st.write('**'+case['question']+'**')
            st.html('<div class="ix-rubric-title">学生原答</div>')
            if item['text'] is None:
                st.caption('请对照同卷号的纸面原答，无需转录学生文字。')
            else:
                _note(item['text'])
    marks = []
    with rubric:
        with st.container(key='ix_probe_marks'):
            st.html('<div class="ix-rubric-title">逐项判断</div>')
            for i, (label, check) in enumerate(zip(p.DIMENSIONS, case['checks'])):
                prior = item['marks']
                selected = st.radio(label + '判断', OPTIONS, horizontal=True,
                                    index=None if prior is None else int(not prior[i]))
                st.caption(check)
                marks.append(None if selected is None else selected == OPTIONS[0])
    return marks


def _demo():
    """Only marks entered by the person trying the example are counted."""
    with st.container(key='ix_probe_index'):
        choose, printouts = st.columns([1.16,1])
        with choose:
            code = st.selectbox('选择试评和下载的课题', list(TARGETS), format_func=_title, key='pb_demo_course',
                                label_visibility='collapsed')
        with printouts:
            _materials(code, 'pb_sample_' + code)
    texts = EXAMPLES[code]
    track = 'pb_demo_marks_' + code
    saved = S.setdefault(track, {})
    st.markdown('<div class="ix-probe-title" role="heading" aria-level="2"><span>'+e(code)+'</span>'+
                e(TARGETS[code])+'</div>', unsafe_allow_html=True)
    if len(saved) < 2:
        form = next(f for f in texts if f not in saved)
        st.caption(f'虚构答卷 {len(saved)+1} / 2　·　{form} 卷　·　接受其他合理表达。切换课题保留已保存的判断，仅限当前会话。')
        with st.form('pb_demo_' + code + form):
            marks = _criteria(p.PROBES[code][form], dict(text=texts[form], marks=None))
            if st.form_submit_button('保留本份判断', type='primary'):
                if None in marks:
                    st.warning('请独立判断三项表现。')
                else:
                    saved[form] = marks
                    st.rerun()
    else:
        st.caption('同一位虚构学生先答 A 卷，模拟课堂结束 25 小时后再答 B 卷。下表只依据你刚才的判断。')
        for f in 'AB':
            _note(f + ' 卷　' + texts[f] + '\n' + _marks(saved[f]))
        rows = [dict(student='s1', first='A', pre=dict(at='2026-01-01T08:00:00+08:00', marks=saved['A']),
                     post=dict(at='2026-01-02T10:00:00+08:00', marks=saved['B']))]
        st.info('下一问　' + DISCUSSION[code])
        stats.render(rows, code, demo=True)
        _practice(code, recommendation(saved['B'], [])[0], 'pb_sample_pr_' + code)
    if saved and st.button('重做虚构练习'):
        S.pop(track, None)
        st.rerun()
    st.caption('实际试用请单独启动本机单班课堂。真实课堂与演示数据隔离，独立作答不调用在线模型。')


def _new(roster, runs):
    code = st.selectbox('独立作答课题', COURSES, format_func=_title, key='pb_course')
    _materials(code, 'pb_new_' + code)
    if any(r['phase'] != 'closed' and r['code'] == code for r in runs):
        st.info('本课有进行中的轮次。请从上方选择该轮。')
        return
    mode = st.radio('作答方式', list(FORMATS), format_func=FORMATS.get, horizontal=True)
    if mode == 'paper':
        st.caption('整班打印带卷号的试卷。按两次实际到场情况和时间登记，评阅时无需抄写原答。')
    else:
        st.caption('学生用本机邀请码登录，各自提交一次。第二场由课堂电脑计时。请确认本机时间准确。')
    selected = list(roster) if st.checkbox('邀请全班', value=True, key='pb_everyone') else st.multiselect(
        '邀请座号', list(roster), format_func=roster.get, key='pb_selected')
    old = {row['student'] for run in runs if run['code'] == code for row in run['rows']}
    repeated = len(old.intersection(selected))
    if repeated:
        st.warning(f'{repeated} 人曾受邀完成本课，可能见过原题。汇总将注明重复邀请人数。')
    st.caption('随机分配先 A 后 B 或先 B 后 A，两种顺序相差至多一人。创建后名单固定。')
    if st.button(f'为 {len(selected)} 人开始第一场', type='primary', disabled=not selected):
        _apply(p.create, code, roster, selected, mode)


def _when(title, key):
    if not st.checkbox('补登' + title + '时间', key=key+'manual'):
        st.caption(title + '以本次确认时的本机时间为准。')
        return p.now()
    a, b = st.columns(2)
    stamp = p.now().astimezone(p.LOCAL)
    day = a.date_input(title + '日期', value=stamp.date(), max_value=stamp.date(), key=key+'date')
    time = b.time_input(title + '时间（北京时间）', value=None,
                        step=60, key=key+'time')
    if time is None or day is None:
        st.caption('请填写实际发生的时间。')
        return None
    return datetime.combine(day, time, tzinfo=p.LOCAL)


def _distribution(run, roster, part, key):
    code = run['code']
    pairs = [(r['tickets'][part], p.form(r, part)) for r in run['rows']]
    buf = StringIO(newline='')
    writer = csv.writer(buf)
    writer.writerow(['课题','轮次','场次','座号','卷号','试卷'])
    for row, (ticket, form) in zip(run['rows'], pairs):
        writer.writerow([code, run['ref'], STAGES[part], roster[row['student']], ticket, form])
    st.caption('试卷按发卷表顺序排列。请用表核对卷号，学生无需写姓名。整班文件含两套题，请只分发个人纸页。')
    a, b = st.columns(2)
    name = f'{code}-{run["ref"]}-{part}'
    a.download_button('整班带卷号试卷　·　' + str(len(pairs)) + ' 页',
                      paper.class_set_html(code, pairs, cases=run['cases']),
                      name+'-class.html', 'text/html', key=key+'class')
    b.download_button('教师私存发卷表', buf.getvalue().encode('utf-8-sig'),
                      name+'-distribution.csv', 'text/csv', key=key+'map')


def _sitting(run, roster, part, args, key):
    rows = run['rows']
    is_paper = run['mode'] == 'paper'
    seats = [r['student'] for r in rows]
    at = present = None
    assign = False
    if is_paper:
        _distribution(run, roster, part, key)
        if part == 'post':
            if 'opened' not in run:
                at = _when('第二场开考',key)
                if st.button('登记第二场开考', type='primary', disabled=at is None):
                    _apply(p.open_paper, *args, at)
                return
            st.caption('第二场开考时间　' + p.local(run['opened']))
            at = datetime.fromisoformat(run['opened'])
        else:
            at = _when('第一场收卷', key)
        if st.checkbox('本场全员已交卷', key=key+'all'):
            present = seats
        else:
            absent = st.radio('如何登记', ['只勾未交', '只勾已交'], horizontal=True, key=key+'kind') == '只勾未交'
            marked = st.multiselect('未交卷座号' if absent else '已交卷座号', seats, format_func=roster.get,
                                    key=key+'present'+str(absent))
            if not marked and absent:
                st.caption('请选择未交卷座号，或直接勾选全员已交卷。')
                return
            present = [s for s in seats if s not in marked] if absent else marked
        missing = [roster[s] for s in seats if s not in present]
        if missing:
            st.write('未交卷　' + '、'.join(missing))
        count = len(present)
    else:
        st.caption('学生登录本机课堂，从实验中心顶部进入。页面不提供解题提示。请按课堂要求组织独立作答。')
        missing = [roster[r['student']] for r in rows if not r[part]]
        count = len(rows) - len(missing)
        if missing:
            st.write('尚未交卷　' + '、'.join(missing))
        st.button('刷新交卷状态', key=key+'refresh')
    if part == 'pre':
        assign = st.checkbox('收卷时向本轮全部座号布置同课实验，保留已有未交任务', key=key+'assign')
    st.caption('未交卷的人仍可参加下一阶段。两次都有作答和完整评价才能配对。')
    status = key + 'seal' + str((present, assign))
    ok = st.checkbox(f'确认本场已收卷 {count} 份，未交 {len(rows)-count} 人。收卷后本场不可补交。', key=status)
    if st.button('收卷，进入课内探究' if part=='pre' else '收卷，开始混合评阅',
                 type='primary', key=key+'next', disabled=not ok or (is_paper and at is None)):
        _apply(p.collect, *args, part, present, at, assign)


def _lesson(run, reports, args, key):
    st.caption('完成探究、追问和反馈后再开始计时。请让学生在下一场独立解释新的情境。')
    ids = {r['report'] for r in run['rows'] if 'report' in r}
    if ids:
        linked = [r for r in reports if r['id'] in ids]
        old = sum(bool(r.get('existing')) for r in run['rows'])
        handed = sum('submitted' in r['data'] for r in linked)
        st.info(f'已关联 {len(ids)} 份实验任务，其中沿用未交任务 {old} 份。目前 {handed} 份已交。'
                '请在报告复核中核对，本轮邀请人数不代表实际参与教学人数。')
    else:
        st.info('可在「布置实验」中发起本课探究，也可在线下授课。')
    at = _when('课堂结束', key) if run['mode'] == 'paper' else None
    if run['mode'] == 'screen':
        st.caption('按点击时的本机时间开始计时。')
    ok = st.checkbox('已完成本次教学，确认开始计时', key=key + 'finish')
    if st.button('登记课堂结束', type='primary', disabled=not ok or (run['mode']=='paper' and at is None)):
        _apply(p.finish_lesson, *args, at)


def _review(run, args, key):
    remaining, marked = p.stack(run), p.stack(run, marked=True)
    n = len(remaining)
    st.caption(f'待评 {n} 份　·　已评 {len(marked)} 份。两场按随机卷号混排，页面隐藏座号和场次。请接受其他合理解释。')
    edit = bool(marked) and st.checkbox('复核已评卷', key=key+'again')
    target = marked if edit else remaining
    if target:
        ticket = st.selectbox('选择卷号', list(target),
                              format_func=lambda v: v + '　·　' + target[v]['form'] + ' 卷', key=key+'ticket'+str(edit))
        item = target[ticket]
        case = run['cases'][item['form']]
        with st.form(key+'grade'+ticket):
            marks = _criteria(case, item)
            st.caption('难以判断时可以切换卷号，暂时保留未评。更正后保留原判断。')
            if st.form_submit_button('保存更正' if edit else '保存并评下一份', type='primary'):
                _apply(p.grade, *args, ticket, marks)
    elif not n:
        st.success('所有已交卷都已评阅。结束本轮后可看配对结果。')
    ok = st.checkbox(f'确认结束评阅，余下 {n} 份记为未评。结束后不可修改。', key=key+'final')
    if st.button('结束本轮，查看配对结果', type='primary' if not n else 'secondary', disabled=not ok):
        _apply(p.close, *args)


def _results(run, roster, reports):
    rows, code = run['rows'], run['code']
    stats.render(rows, code, demo=False, run=run)
    from .probe_path import render as render_path
    render_path(run,reports)
    with st.expander('教师私看　·　逐人回看和下次练习'):
        st.caption('请勿投屏。按第二次已评的表现建议练习，证据、推理、边界依次优先，三项均达到时练综合迁移。')
        seats = {r['student']: r for r in rows}
        def focus(r):
            marks = (r['post'] or {}).get('marks')
            return recommendation(marks, [])[0] if marks is not None else None
        index = [{'座号':roster[s], '第一次':_marks(r['pre']['marks']) if r['pre'] else '未交',
                  '第二次':_marks(r['post']['marks']) if r['post'] else '未交',
                  '建议练习':FOCUS.get(focus(r), '暂不推荐')} for s, r in seats.items()]
        st.dataframe(index, hide_index=True, width='stretch')
        sid = st.selectbox('回看座号', list(seats), format_func=roster.get, key=f'prb_who_{run["ref"]}')
        r = seats[sid]
        if 'report' in r:
            st.caption('课内关联任务 #' + str(r['report']) + '　·　详细进度请到报告复核查看')
        for part in p.SESSIONS:
            item = r[part]
            if item:
                form = p.form(r, part)
                st.write(f'**{STAGES[part]}　·　{form} 卷　·　卷号 {r["tickets"][part]}**')
                case = run['cases'][form]
                st.caption(case['context'] + case['question'])
                if 'text' in item:
                    _note(item['text'])
                st.write(_marks(item['marks']))
                for old in item.get('history', []):
                    st.caption('更正前　' + p.local(old['at']) + '　' + _marks(old['marks']))
        if focus(r):
            _practice(code, focus(r), f'pb_check_{run["ref"]}_{sid}')


def teacher_panel(roster, reports, *, demo):
    cover('review', '换道题，还会解释吗？' if demo else '隔日独立作答',
          '课后至少 24 小时再换题。先评两份虚构答卷，再看作答顺序。' if demo else '先独立解释，再完成课堂探究。教学结束至少 24 小时后换一道题。',
          '隔日独立作答 · 教师试评' if demo else '实验教学 · 独立作答')
    if demo:
        _demo()
        return
    runs = {run['ref']:run for run in p.teacher_runs(roster)}
    phases = {n:p.stage(r) for n,r in runs.items()}
    def name(n):
        if n == 0:
            return '＋　新建一轮'
        r = runs[n]
        return f'#{n}　{_title(r["code"])}　·　{FORMATS[r["mode"]]}　·　{STAGES[phases[n]]}'
    if 'probe_select_next' in S:
        S['pb_run'] = S.pop('probe_select_next')
    ref = st.selectbox('选择轮次', [*runs, 0], format_func=name, key='pb_run') if runs else 0
    if not ref:
        _new(roster, list(runs.values()))
        return
    run = runs[ref]
    args = (ref, run['revision'], roster)
    key = f'pb_{ref}_{run["revision"]}_'
    phase = phases[ref]
    if phase == 'closed':
        _results(run, roster, reports)
        return
    if phase != 'review':
        steps = ('第一次作答', '课内探究', '第二次作答', '混合评阅')
        i = ('pre', 'lesson', 'post', 'review').index('post' if phase=='wait' else phase)
        st.caption('　 →　'.join(('● ' if j==i else '')+s for j,s in enumerate(steps)))
        _materials(run['code'], key, run['cases'])
        if run.get('repeated'):
            st.caption(f'既往受邀 {len(run["repeated"])} 人，可能已见过本课题。')
        if run.get('due'):
            st.info('课堂结束　' + p.local(run['finished']) + '　｜　第二场最早开始　' + p.local(run['due']) + '（北京时间）')
    if phase in p.SESSIONS:
        _sitting(run, roster, phase, args, key)
    elif phase == 'lesson':
        _lesson(run, reports, args, key)
    elif phase == 'wait':
        st.button('刷新开放状态', key=key+'clock')
    elif phase == 'review':
        _review(run, args, key)
        return
    with st.expander('提前停止这一轮'):
        ok = st.checkbox('保留已有记录，停止发题和收卷，未评内容不参与配对。此操作不可撤销。', key=key+'stop')
        if st.button('确认提前停止', key=key+'abort', disabled=not ok):
            _apply(p.close, *args, True)
