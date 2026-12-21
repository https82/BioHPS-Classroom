"""Independent student and mentor work areas, joined only by explicit demo evidence/tasks."""
import random
from base64 import b64encode
from html import escape

import streamlit as st
from question_bank import BANK
import demo_store as store
from lesson_planner import plan_markdown,pptx_bytes
from teaching_exchange import (COURSES,build_evidence,json_text,evidence_markdown,
    validate_plan,plan_template,as_lesson,task_card,validate_task)
from collaboration_store import (student_tasks, submit_task_answer, publish_task, task_progress,
    reserve_request, import_task, recheck_choices, publish_recheck, REASON_MAX)
from service import config_status,provider_name


def _totals(rows):
    return '<div class="fc-totals">' + ''.join(
        f'<div><span>{escape(label)}</span><b>{int(value)}</b></div>'
        for label,value in rows) + '</div>'


def record_chart(days,info):
    """Chart only recorded activities. A day without a record has an empty baseline."""
    peak=max((d['count'] for d in days),default=0) or 1
    count=sum(d['count'] for d in days)
    columns=''.join(f'<div><b>{d["count"]}</b><i><span style="height:{100*d["count"]/peak:.2f}%"></span></i>'
                    f'<small>{escape(d["label"])}</small></div>' for d in days)
    cards=_totals([('提问',len(info['questions'])),('答题',info['answered']),
                   ('答对',info['correct']),('待订正',sum(info['needs_review'].values()))])
    st.html(f'<div class="fc-ledger"><div><div class="fc-kicker">近期记录</div>{cards}'
            '<div class="fc-foot">最多计 40 次提问和 120 次作答，待订正题已去重。</div></div>'
            f'<div><div class="fc-kicker">七日活动<span>共 {count} 次</span></div>'
            f'<div class="fc-week">{columns}</div>'
            '<div class="fc-foot">含已记录的提问、练习、探究和报告进度。</div></div></div>')


def activity_list(rows):
    items=''.join(f'<div><span>{escape(title)} <small>{escape(ref)}</small></span>'
                  f'<b class="{"done" if ok else "again"}">{escape(status)}</b></div>'
                  for title,ref,status,ok in rows)
    st.html('<div class="fc-list">'+items+'</div>')


def question_map(topics):
    if not topics:
        # Pencil and folded paper form a small margin illustration for the empty inbox.
        stationery=('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 86">'
                '<g stroke="#9baf9c" stroke-width="1.5" stroke-linejoin="round" fill="#dee7db">'
                '<path d="M24 21 85 10 95 63 34 74Z"/>'
                '<path fill="#fffdf5" d="M35 10h57v59H35z"/>'
                '<path d="M46 25h33m-33 9h26m-26 9h32M46 52h12" stroke-linecap="round"/>'
                '<path d="m70 61 3-11 32-33 8 8-32 33Z" fill="#eccf91" stroke="#8b6b39"/>'
                '<path d="m73 50 8 8m18-35 8 8" stroke="#8b6b39"/></g></svg>')
        source=b64encode(stationery.encode()).decode()
        st.html(f'<div class="fc-empty"><img alt="" src="data:image/svg+xml;base64,{source}">'
                '<strong>还没有学生提问</strong><span>学生向 AI 提问后，这里会按知识点整理。<br>也可以先布置练习。</span></div>')
        return
    ordered=sorted(topics.items(),key=lambda row:-row[1])
    peak=max(1,ordered[0][1])
    def rows(items):
        return ''.join(f'<div><span>{escape(topic)}</span><b>{n} 条</b>'
                       f'<i><span style="width:{100*n/peak:.2f}%"></span></i></div>' for topic,n in items)
    st.html(f'<div class="fc-rank"><div class="fc-kicker">按知识点归类<span>共 {len(ordered)} 个知识点</span></div>'+
            rows(ordered[:4])+'</div>')
    if len(ordered)>4:
        with st.expander(f'其余 {len(ordered)-4} 个知识点'):
            st.html('<div class="fc-rank">'+rows(ordered[4:])+'</div>')


def preview_page(plan,index):
    page=plan['sections'][index]
    points=''.join(f'<div>{escape(text)}</div>' for text in page['bullets'])
    st.html(f'<div class="fc-slide"><div class="fc-kicker">{escape(plan["topic"])}'
            f'<span>{index+1:02d} / {len(plan["sections"]):02d}</span></div>'
            f'<strong>{escape(page["title"])}</strong>'
            f'<div class="fc-points">{points or "本页尚未填写要点。"}</div></div>')


def _selection(prefix):
    return st.selectbox('选择专题',list(COURSES),format_func=lambda x:COURSES[x]['topic'],key=prefix+'_course')


def _task_kind(task):
    if task['source_attempt_id'] is not None:
        return '复测'
    return '自行导入' if task['origin'] == 'import' else '导师发布'


def _question_label(qid):
    return qid + ' · ' + BANK[qid]['question']


def _student_label(sid):
    return store.DEMO_STUDENTS[sid]['label']


def _publish_notice(added):
    if added:
        st.session_state['mentor_task_notice'] = f'已向 {added} 位学生发布任务。学生可在学习档案中作答。'
        st.rerun()
    else:
        st.info('该任务已在学生工作区，无需重复发布。')


def render_student_exchange(student):
    from inquiry.interior import section, note
    tasks=student_tasks(student)
    pending=sum(len(t['answers'])<len(t['card']['question_ids']) for t in tasks)
    section('01','导师给我的学习任务',f'{pending} 项待完成' if tasks else '')
    if not tasks:note('还没有专题任务','请等待导师发布，或在下方导入任务卡。')
    first_open=next((t['id'] for t in tasks if len(t['answers'])<len(t['card']['question_ids'])),None)
    for task in tasks:
        card=task['card']
        ids=card['question_ids']
        done=len(task['answers']);total=len(ids)
        stem=f'published_task_{student}_{task["id"]}_'
        remaining=[qid for qid in ids if qid not in task['answers']]
        with st.expander(f'{_task_kind(task)} · {card["topic"]} · 已完成 {done}/{total}',expanded=task['id']==first_open or st.session_state.get('exchange_just_saved')==stem):
            if card['instructions']:
                st.text(card['instructions'])
            if remaining:
                qid=remaining[0]
                if len(remaining)>1:
                    qid=st.selectbox('未答题',remaining,key=stem+'jump_'+str(done),
                                     format_func=lambda v,ids=ids:f'第 {ids.index(v)+1} 题',label_visibility='collapsed')
                q=BANK[qid];key=stem+qid
                st.write(q['question'])
                # Keep the saved option index independent of its display order.
                indices=list(range(len(q['options'])))
                random.Random(key).shuffle(indices)
                with st.form(key):
                    answer=st.radio('选择答案',indices,format_func=lambda i,q=q:q['options'][i],
                                    index=None,key=key+'_choice',label_visibility='collapsed')
                    with st.expander('补充理由（选填）'):
                        reason=st.text_area('你为什么这样选？',max_chars=REASON_MAX,
                            key=key+'_reason',placeholder='不填写个人信息')
                    submitted=st.form_submit_button('提交本题',type='primary')
                if submitted:
                    if answer is None:
                        st.info('请先选择答案')
                    else:
                        try:
                            submit_task_answer(student,task['id'],qid,answer,reason)
                        except ValueError as exc:
                            st.warning(str(exc))
                        else:
                            st.session_state[stem+'last']=qid
                            st.session_state['exchange_just_saved']=stem
                            st.rerun()
            if done:
                last=st.session_state.get(stem+'last')
                for qid in sorted(task['answers'],key=lambda v:(v!=last,ids.index(v))):
                    result=task['answers'][qid]
                    q=result['question']
                    status='回答正确' if result['correct'] else '请对照解析订正'
                    with st.expander(f'第 {ids.index(qid)+1} 题 · {status}',expanded=not remaining and qid==last):
                        st.write(q['question'])
                        st.caption('我的选择　'+q['options'][result['answer_idx']])
                        if result['reason']:
                            st.text('我的理由　'+result['reason'])
                        st.write(q['explanation'])
                st.caption('作答已保存，导师可查看。')
    with st.expander('导师任务与我的学情交接',expanded=False):
        st.caption('这里仅显示当前演示身份的学习记录。问AI、章节练习与科学探究仍可独立使用。')
        course=_selection('student_exchange_'+student)
        packet=build_evidence(course,student_id=student)
        st.write(f'本专题：{packet["summary"]["attempts"]}次作答，{packet["summary"]["questions"]}次提问。')
        st.download_button('导出我的专题学情',json_text(packet),file_name='BioHPS_我的学情.json',
            mime='application/json',key='own_evidence_'+student)
        upload=st.file_uploader('导入导师学习任务卡',type=['json'],key='student_task_'+student)
        if upload is None:return
        try:
            card=validate_task(upload.getvalue())
        except (ValueError,UnicodeError) as exc:
            st.warning(str(exc));return
        st.markdown('**'+card['topic']+' · 导入预览**')
        st.text(card['instructions'])
        if any(t['task_id']==card['task_id'] for t in tasks):
            st.info('该任务已在上方列表，请直接查看或作答。')
        elif st.button('加入我的任务列表', key=f'import_task_{student}_{card["task_id"]}'):
            import_task(student, card)
            st.rerun()


def _review_answer(answer):
    q = answer['question']
    st.caption(f'A-{answer["attempt_id"]} · {q["id"]} · {answer["created_at"][:19].replace("T", " ")} UTC')
    st.write(q['question'])
    st.write('学生选择　' + q['options'][answer['answer_idx']])
    if answer['reason']:
        st.text('学生原话　' + answer['reason'])
    else:
        st.caption('未填理由。可先追问学生依据了哪些信息。')
    verdict = '选择正确' if answer['correct'] else '选择有误'
    st.caption(verdict + '　·　参考答案　' + q['options'][q['answer']])


def _recheck_form(student, answer, choices):
    attempt_id = answer['attempt_id']
    key = f'recheck_{student}_{attempt_id}'
    if not choices:
        st.caption('本专题暂无尚未分配且未作答的新题。')
        return
    with st.form(key):
        qid = st.selectbox('选择一道本专题新题', choices, index=None,
                           format_func=_question_label, key=key+'_question')
        note = st.text_area('写给学生的追问', max_chars=500, key=key+'_note',
                            placeholder='请结合学生的原话，明确希望对方再解释哪一步。')
        submitted = st.form_submit_button(f'确认并仅发给{_student_label(student)}')
    if submitted:
        if not qid or not note.strip():
            st.warning('请先选择新题并填写追问。')
            return
        try:
            _publish_notice(publish_recheck(student, attempt_id, qid, note))
        except ValueError as exc:
            st.warning(str(exc))


def render_task_reviews():
    """Task history is independent from the current AI draft or evidence date window."""
    notice = st.session_state.pop('mentor_task_notice', None)
    if notice:
        st.success(notice)
    progress = task_progress()
    with st.expander('已发布任务进度与复测', expanded=bool(progress)):
        st.button('刷新任务记录', key='refresh_mentor_tasks')
        if not progress:
            st.caption('暂无任务。可直接选题发布，或在备课审核后发送练习。')
            return
        st.caption('本区展示全部日期的任务，包含单独标记的学生自行导入记录。下方备课筛选不影响本区。')
        st.dataframe([{'学生':_student_label(t['student_id']), '专题':t['topic'],
                       '来源':_task_kind(t), '已作答':t['answered'], '任务题数':t['total'],
                       '任务编号':t['id']} for t in progress], hide_index=True)
        students = list(dict.fromkeys(t['student_id'] for t in progress))
        student = st.selectbox('按学生复核', students, format_func=_student_label, key='review_student')
        tasks = student_tasks(student)
        if not tasks:
            st.caption('记录已更新，请刷新任务列表。')
            return
        by_id = {t['id']: t for t in tasks}
        def label(row_id):
            task = by_id[row_id]
            card = task['card']
            return f'#{row_id}　{card["topic"]} · {_task_kind(task)} · {len(task["answers"])}/{len(card["question_ids"])}'
        selected = st.selectbox('查看任务', list(by_id), format_func=label, key='review_task_'+student)
        task = by_id[selected]
        card = task['card']
        st.text('任务说明　' + card['instructions'])
        answers = {a['attempt_id']:a for t in tasks for a in t['answers'].values()}
        followups = {t['source_attempt_id']:t for t in tasks if t['source_attempt_id'] is not None}
        choices = recheck_choices(student, card['course_id'])
        st.caption('选项对错只说明本次选择。请对照原话复核推理，换题后的表现还需结合题目难度判断。')
        for qid in card['question_ids']:
            current = task['answers'].get(qid)
            previous = answers.get(task['source_attempt_id'])
            with st.container(border=True):
                if previous:
                    st.markdown('**原答**')
                    _review_answer(previous)
                    st.markdown('**复测**')
                if not current:
                    st.write(BANK[qid]['question'])
                    st.caption('等待学生作答')
                    continue
                _review_answer(current)
                followup = followups.get(current['attempt_id'])
                if followup:
                    st.markdown(f'**复测 · 任务 #{followup["id"]}**')
                    st.text(followup['card']['instructions'])
                    target = followup['card']['question_ids'][0]
                    if target in followup['answers']:
                        _review_answer(followup['answers'][target])
                    else:
                        st.write(BANK[target]['question'])
                        st.caption('复测已发出，等待学生作答。')
                else:
                    with st.expander('编辑追问并发一道新题'):
                        _recheck_form(student, current, choices)


def _manual_task():
    with st.expander('直接选题发布任务'):
        course = _selection('manual_task')
        qids = [qid for qid,q in BANK.items() if q['card_id']==COURSES[course]['card_id']]
        with st.form('manual_task_form_'+course):
            selected = st.multiselect('选择 1 至 8 题', qids, max_selections=8,
                                      format_func=_question_label, key='manual_questions_'+course)
            prompt = st.text_area('本次任务说明', max_chars=500, key='manual_prompt_'+course,
                                  placeholder='请写出支持你选择的证据或推理过程。')
            recipients = st.multiselect('指定接收学生', list(store.DEMO_STUDENTS),
                                        format_func=_student_label, key='manual_recipients_'+course)
            submit = st.form_submit_button('确认题目和接收人并发布')
        if submit:
            if not selected or not recipients or not prompt.strip():
                st.warning('请先选择题目、填写任务说明并指定接收学生。')
                return
            plan = dict(course_id=course, topic=COURSES[course]['topic'],
                        recommended_question_ids=selected)
            try:
                _publish_notice(publish_task(task_card(plan, prompt), recipients))
            except ValueError as exc:
                st.warning(str(exc))


def render_mentor_tasks():
    from inquiry.interior import section
    section('01','任务与复测','按学生查阅作答')
    render_task_reviews()
    _manual_task()


def render_mentor_exchange(*,with_tasks=True):
    from inquiry.interior import section, note
    if with_tasks:render_mentor_tasks()
    source,editor=st.columns([1,1],gap='medium')
    with source:
        section('01','专题记录','仅使用演示资料')
        course=_selection('mentor_exchange')
        limits=st.checkbox('限定记录日期（UTC）',key='mentor_exchange_dates')
        since=until=''
        if limits:
            cols=st.columns(2)
            since=cols[0].date_input('开始日期',key='mentor_exchange_since').isoformat()
            until=cols[1].date_input('结束日期',key='mentor_exchange_until').isoformat()
        try:packet=build_evidence(course,since=since,until=until)
        except ValueError as exc:st.warning(str(exc));return
        counts=packet['summary']
        totals=_totals([('提问',counts['questions']),('作答',counts['attempts']),
                        ('答错',counts['incorrect_attempts']),('探究',counts['hps_events'])])
        interval=since+' 至 '+until if limits else '全部日期'
        st.html(f'<div class="fc-packet"><div class="fc-kicker">{interval}<span>'
                f'{counts["participants"]} 个演示身份</span></div>{totals}</div>')
        with st.expander('查看本次分析依据'):
            st.json(packet)
        with st.expander('导出学情与备课格式'):
            st.download_button('下载专题学情JSON',json_text(packet),file_name='BioHPS_专题学情.json',mime='application/json',width='stretch')
            st.download_button('下载学情说明',evidence_markdown(packet),file_name='BioHPS_专题学情.md',width='stretch')
            st.download_button('下载备课JSON格式',json_text(plan_template(packet)),
                file_name='BioHPS_导师备课格式.json',mime='application/json',width='stretch')
    with editor:
        section('02','准备初稿','教师审核后发布')
        st.html('<div class="fc-help">可用 '+escape(provider_name())+' 分析所选时段的专题记录，也可导入已有备课文件。</div>')
        mode=st.radio('备课方式',['网页内生成','选择JSON文件','粘贴JSON内容'],horizontal=True,key='mentor_exchange_mode')
        raw=None
        if mode=='网页内生成':
            state=config_status()
            if not state['ready']:
                note('尚未连接 DeepSeek','请先配置模型，或导入已审核的备课文件。')
            if st.button('依据当前学情生成备课',key='mentor_generate_plan',type='primary',disabled=not state['ready'],width='stretch'):
                if not reserve_request('teacher','mentor_plan'):st.warning('本小时备课额度已用完，请稍后再试。')
                else:
                    from mentor_agent import generate_plan
                    with st.spinner('正在核对证据并生成教学建议…'):
                        result=generate_plan(packet)
                    if result.get('ok'):
                        st.session_state['mentor_generated_'+course]={'packet_id':packet['packet_id'],
                            'raw':json_text(result['plan']),'model':result.get('model',''),
                            'provider':result.get('provider',''),'response_id':result.get('response_id','')}
                    else:st.warning('本次备课未完成：'+result.get('error','请稍后重试'))
            generated=st.session_state.get('mentor_generated_'+course)
            if generated:
                if generated['packet_id']==packet['packet_id']:
                    raw=generated['raw']
                    st.caption('实际来源：'+generated['provider']+' · '+generated['model'])
                    with st.expander('本次AI调用记录'):st.write(generated['response_id'])
                else:st.info('专题记录已变化，请依据最新学情重新生成备课。')
        elif mode=='选择JSON文件':
            f=st.file_uploader('选择导师端返回的备课JSON',type=['json'],key='mentor_plan_upload')
            if f is not None:raw=f.getvalue()
        elif mode=='粘贴JSON内容':
            text=st.text_area('粘贴完整备课JSON',key='mentor_plan_paste',height=140)
            if text.strip():raw=text
    if raw is None:return
    with st.container(key='fc_mentor_draft'):
        try:plan=validate_plan(raw,packet)
        except (ValueError,UnicodeError) as exc:st.warning('导入未通过：'+str(exc));return
        st.success('课程、证据编号、数据版本与题号已核对。请审核并编辑教学内容。')
        # Key includes both evidence and imported content: no accidental stale mentor/student edits.
        import hashlib
        revision=hashlib.sha256(json_text(plan).encode()).hexdigest()[:12]
        sections=[]
        for i,sec in enumerate(plan['sections']):
            text=st.text_area(sec['title'],'\n'.join(sec['bullets']),height=110,
                key=f'mentor_edit_{packet["packet_id"]}_{revision}_{i}')
            bullets=[line.strip().lstrip('-• ') for line in text.splitlines() if line.strip()]
            if not bullets or len(bullets)>6 or any(len(b)>80 for b in bullets):
                st.warning('每页请填写1至6条要点，每条不超过80字。');return
            sections.append(dict(title=sec['title'],bullets=bullets))
        allowed_questions=[qid for qid,q in BANK.items() if q['card_id']==COURSES[course]['card_id']]
        recommended=st.multiselect('审核并选择给学生的练习',allowed_questions,
            default=plan['recommended_question_ids'],
            format_func=lambda qid:qid+' · '+BANK[qid]['question'],key='mentor_question_review_'+revision)
        if not 1<=len(recommended)<=8:
            st.info('请保留1至8道本专题练习，再导出课件或发布任务。');return
        with st.expander('预览推荐练习与参考解析'):
            for qid in recommended:
                q=BANK[qid]
                st.write(q['question'])
                st.caption('参考答案：'+q['options'][q['answer']])
                st.write(q['explanation'])
        edited={**plan,'sections':sections,'recommended_question_ids':recommended}
        lesson=as_lesson(edited,packet)
        cols=st.columns(2)
        cols[0].download_button('下载审核后的备课大纲',plan_markdown(lesson),file_name='BioHPS_导师备课大纲.md')
        try:
            cols[1].download_button('下载同内容可编辑课件',pptx_bytes(lesson),
                file_name='BioHPS_导师备课课件.pptx',mime='application/vnd.openxmlformats-officedocument.presentationml.presentation')
        except ImportError:cols[1].info('安装项目依赖后可导出课件')
        instructions=st.text_area('给学生的学习任务',
            '回顾本专题，说明预测与证据的关系，再完成导师推荐的练习。',key='task_note_'+revision)
        reviewed=st.checkbox('我已审核教学内容与推荐题目',key='task_review_'+revision)
        if reviewed:
            try:card=task_card(edited,instructions)
            except ValueError as exc:st.warning(str(exc));return
            st.download_button('导出给学生的学习任务卡',json_text(card),
                file_name='BioHPS_导师学习任务卡.json',mime='application/json')
            recipients=st.multiselect('发布给哪些学生',list(store.DEMO_STUDENTS),
                default=list(store.DEMO_STUDENTS),format_func=lambda s:store.DEMO_STUDENTS[s]['label'],key='task_recipients_'+revision)
            if st.button('发布到学生工作区',type='primary',key='publish_task_'+revision):
                try:
                    _publish_notice(publish_task(card,recipients))
                except ValueError as exc:st.warning(str(exc))
            st.caption('学生任务不带班级原始记录或参考答案。新作答会自动进入导师学情。')
