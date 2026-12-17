"""Independent student and mentor work areas, joined only by explicit demo evidence/tasks."""
import random

import streamlit as st
from question_bank import BANK
import demo_store as store
from lesson_planner import plan_markdown,pptx_bytes
from teaching_exchange import (COURSES,build_evidence,json_text,evidence_markdown,
    validate_plan,plan_template,as_lesson,task_card,validate_task)
from collaboration_store import (student_tasks, submit_task_answer, publish_task, task_progress,
    reserve_request, import_task, recheck_choices, publish_recheck, REASON_MAX)
from service import config_status,provider_name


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
    tasks=student_tasks(student)
    st.markdown('### 导师给我的学习任务')
    if not tasks:st.caption('暂时没有导师发布的专题任务，你可以独立问AI、练习或科学探究。')
    for task in tasks:
        card=task['card']
        done=len(task['answers']);total=len(card['question_ids'])
        with st.expander(f'{_task_kind(task)} · {card["topic"]} · 已完成 {done}/{total}',expanded=done<total):
            st.text(card['instructions'])
            for qid in card['question_ids']:
                q=BANK[qid];key=f'published_task_{student}_{task["id"]}_{qid}'
                result=task['answers'].get(qid)
                if result:
                    q = result['question']
                st.write(q['question'])
                if result is None:
                    # Shuffle display positions only. Answers are always saved under the canonical index.
                    indices = list(range(len(q['options'])))
                    random.Random(key).shuffle(indices)
                    with st.form(key):
                        answer=st.radio('选择答案',indices,format_func=lambda i,q=q:q['options'][i],
                                        index=None,key=key+'_choice')
                        reason = st.text_area('你为什么这样选？（选填）', max_chars=REASON_MAX,
                            key=key+'_reason', placeholder='写下支持你判断的观察或推理，请勿填写个人信息。')
                        submitted=st.form_submit_button('提交本题')
                    if submitted:
                        if answer is None:st.info('请先选择答案')
                        else:
                            try:
                                submit_task_answer(student,task['id'],qid,answer,reason)
                            except ValueError as exc:
                                st.warning(str(exc))
                            else:
                                st.rerun()
                else:
                    st.caption('我的选择：'+q['options'][result['answer_idx']])
                    if result['reason']:
                        st.text('我的理由　'+result['reason'])
                    (st.success if result['correct'] else st.info)('回答正确' if result['correct'] else '请对照解析订正')
                    st.write(q['explanation'])
            st.caption('任务作答自动保存在自己的学习记录中，导师刷新后可查看。')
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


def render_mentor_exchange():
    render_task_reviews()
    _manual_task()
    with st.expander('师生协同：学情分析、导师备课与课件',expanded=True):
        st.caption('在当前工作区直接使用'+provider_name()+'分析专题记录。生成后由导师审核、编辑和发布任务。')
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
        st.write(f'演示身份 {counts["participants"]} 个 · 作答 {counts["attempts"]} 次 · 错误 {counts["incorrect_attempts"]} 次 · 探究 {counts["hps_events"]} 次')
        st.caption('仅统计当前专题和所选日期，提问、作答和探究记录自动进入分析范围。请只使用演示资料。')
        with st.expander('查看本次分析依据'):
            st.json(packet)
        with st.expander('导出学情与备课格式'):
            cols=st.columns(3)
            cols[0].download_button('下载专题学情JSON',json_text(packet),file_name='BioHPS_专题学情.json',mime='application/json')
            cols[1].download_button('下载学情说明',evidence_markdown(packet),file_name='BioHPS_专题学情.md')
            cols[2].download_button('下载备课JSON格式',json_text(plan_template(packet)),
                file_name='BioHPS_导师备课格式.json',mime='application/json')
        mode=st.radio('备课方式',['网页内生成','选择JSON文件','粘贴JSON内容'],horizontal=True,key='mentor_exchange_mode')
        raw=None
        if mode=='网页内生成':
            state=config_status()
            if not state['ready']:st.info('请先配置 DeepSeek，或导入已审核的备课文件。')
            if st.button('依据当前学情生成备课',key='mentor_generate_plan',type='primary',disabled=not state['ready']):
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
