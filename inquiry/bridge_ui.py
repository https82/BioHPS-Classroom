"""Shared cross-lesson workspace for authenticated classrooms and fictional records."""
from itertools import combinations
import os
import streamlit as st
from . import archive as a, bridge as b, records as db
from .archive_tracks import TRACKS
from .archive_ui import html, CSS, _math
from .present import e, strip

S = st.session_state
STYLE = CSS + """<style>
.br-grid{margin:8px 0 12px}
.br-item{border-radius:14px;border:1px solid #d6e4df;background:white;color:#184239;padding:18px;overflow-wrap:anywhere;line-height:1.6}
.br-item .br-title{font:700 18px/1.5 system-ui;color:#154037;margin:4px 0 10px;padding:0}
.br-data{font-size:14px;color:#364d48;line-height:1.7;margin:4px 0 8px}
.br-data span{display:inline-block;margin-right:14px}
.br-item small{color:#256555;font-size:13px;font-weight:650}
.br-item blockquote{margin:10px 0 0;padding:9px 14px;background:#eff6f3;border:0;border-left:3px solid #429982;border-radius:3px 9px 9px 3px;font-size:15px;color:#28483e}
.br-step{margin:5px 0;padding:8px 11px;background:#f0f6f4;border-radius:8px;font-size:14px}
.br-step b{display:block;font-size:16px;font-variant-numeric:tabular-nums}
.br-check{background:#fff3dd;color:#744310}
.br-walk{display:flex;gap:6px;margin:6px 0 12px;font-weight:600;font-size:14px;text-align:center}
.br-walk span{flex:1;padding:9px 3px;border-radius:8px;color:#526962;background:#e9f0ec}
.br-walk .now{color:white;background:#166853}
@media(max-width:650px){.br-grid{grid-template-columns:1fr}.br-item{padding:12px}.br-walk{font-size:12px}}
</style>"""


def _commit(fn,*args,after=None):
    try:
        ref = fn(*args)
    except ValueError as exc:
        st.warning(str(exc))
        return
    if after:
        after(ref)
    st.rerun()


def _compare(pair):
    panels=[]
    for i,r in enumerate(pair):
        d=r['data']
        c=d['case']
        body='<small>'+('前课','后课')[i]+'　/　'+e(r['code'])+'　·　第 '+str(r['id'])+' 份记录</small>'
        body+='<div class="br-title">'+e(c['title'])+'</div>'
        for j,batch in enumerate(d['work']):
            m=c['steps'][j]
            if len(batch)==1 and batch[0]['issue']=='已复核':
                body+='<div class="br-step">记录 '+str(j+1)+'　·　首次算式通过核对</div>'
                continue
            body+='<small>'+e(m['ask'])+'</small>'
            body+='<div class="br-data">'+''.join('<span><b>'+letter+'</b> '+e(label)+' '+e(v)+'</span>'
                    for letter,(label,v) in zip(a.LETTERS,m['data']))+'</div>'
            for n,w in enumerate(batch):
                cls='br-check' if w['issue']!='已复核' else ''
                body+='<div class="br-step '+cls+'">'+('首次','复查')[n]+'　·　'+e(w['issue'])
                body+='<b>'+e(w['formula']+' = '+w['value']+' '+m['unit'])+'</b></div>'
        body+='<small>终判　·　'+e(a.pos(c,d['judge']['choice']))+'</small>'
        body+='<blockquote>'+e(d['judge']['reason'])+'<br>'+e(d['boundary'])+'</blockquote>'
        if d.get('tag'):
            body+='<small>教师记录　·　'+e(d['tag'])+'</small>'
        panels.append('<div class="br-item">'+body+'</div>')
    html('<div class="br-grid" style="display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,360px),1fr));gap:14px">'+''.join(panels)+'</div>')
    with st.expander('回看两课原始数据、算式与提交时间'):
        for col,r in zip(st.columns(2),pair):
            with col:
                st.caption(r['code']+'　·　提交于 '+r['data']['submitted'].replace('T',' ')+'　·　版本 '+str(r['revision']))
                for i in range(2):
                    _math(r['data'],i)
                if r['data'].get('comment'):
                    st.text(r['data']['comment'])


def _card(m):
    rows=''.join('<tr><td>'+k+'</td><td>'+e(title)+'</td><td>'+e(value)+'</td></tr>'
                 for k,(title,value) in zip(a.LETTERS,m['data']))
    html('<div class="arc-sheet"><small>独立作答　/　课堂编拟 · 虚构数据</small><b>'+e(m['title'])+
         '</b>'+e(m['context'])+'<table>'+rows+'</table><strong>'+e(m['ask'])+'</strong><br>'+
         e(m['explain'])+'</div>')


def _solution(m,w=None):
    ref=a.calculation(m,m['formula'])
    st.markdown('**教师核对依据**')
    st.text(ref['reference']+' = '+ref['answer']+' '+m['unit'])
    st.write(m['anchor'])
    if w:
        st.caption('算式核对　·　'+w['issue']+'。系统比较所引记录、结果和变动单个数后的表现。等价写法或其他合理假设仍需人工判断。')


def _work(d,visible):
    w=d['work']
    st.markdown('**独立作答原文**')
    st.text(w['formula']+(' = '+w['value']+' '+d['card']['unit'] if visible else ''))
    st.text('解释　'+d['reason']+'\n适用范围　'+d['limit'])
    if visible:
        _solution(d['card'],w)
    if 'tag' in d:
        st.success('教师反馈　·　'+d['tag'])
        st.text(d['comment'])


def _download(row):
    from .bridge_print import sheet
    st.download_button('下载两课记录、独立作答与反馈（可打印）',sheet(row,db.in_rehearsal()),
                       '跨课复核-'+str(row['id'])+'.html','text/html',key='bx_sheet_'+str(row['id']),on_click='ignore')
    st.caption('含学生原话与教师反馈，仅供本次教学使用。分享前请检查文字中的个人信息。')


def _student_task(sid,row,key,after=None,compact=False):
    d=row['data']
    if not compact:_card(d['card'])
    if row['phase']!='pending':
        _work(d,row['phase']=='reviewed')
        if row['phase']=='answered':
            st.info('已保留首次作答。教师核对后，你可以查看参考依据和反馈。')
        elif row['phase']=='reviewed':
            from .change_one import lesson
            lesson(row,key)
        return
    if not compact:st.caption('算式用表格字母和 + − × ÷ ( ) 表示，单位不用填。提交后保留这一版，教师反馈前不显示参考答案。')
    with st.form(key+'answer'):
        expr=st.text_input('我的算式',max_chars=90,key=key+'expr')
        reason=st.text_area('用表中的数或条件解释你的判断',max_chars=600,key=key+'reason')
        scope=st.text_input('你的结论适用于什么范围？还缺哪条信息？',max_chars=300,key=key+'scope')
        if st.form_submit_button('提交独立作答',type='primary'):
            _commit(b.respond,sid,row['id'],expr,reason,scope,after=after)


def student(sid):
    html(STYLE)
    records=b.personal(sid)
    st.subheader('跨课复核')
    if not records:
        st.info('先完成同一专题的两节不同研读课。老师看过你的两份记录后，可以发来一份新材料。')
        return
    rows={r['id']:r for phase in b.PHASES for r in records if r['phase']==phase}
    ref=st.selectbox('我的复核任务',list(rows),key='bx_student_'+sid,
        format_func=lambda k:b.PHASES[rows[k]['phase']]+'　·　'+rows[k]['data']['card']['title'])
    _student_task(sid,rows[ref],'bx_'+sid+'_'+str(ref))


def inbox(sid,route,home=False):
    rows=b.personal(sid)
    if not rows:return
    total=sum(r['phase']=='pending' for r in rows)
    label='待作答 '+str(total)+' 份' if total else '查看作答与反馈'
    st.button('跨课复核　·　'+label,key=route+'bx_inbox'+str(home),width='stretch',
              on_click=S.update,args=({route:'',route+'view':'跨课复核',**({'student_page':'实验中心'} if home else {})},))


def _teacher_task(roster,row,key,after=None,compact=False):
    d=row['data']
    if not compact:
        st.caption('布置依据　·　'+b.AXES[row['slot']])
        st.text(d['decision'])
        if 'ai' in d:
            ai=d['ai']
            st.caption('DeepSeek 曾建议复核「'+b.AXES[ai['slot']]+'」。教师实际选题见上方。')
            st.text(ai['before']+'\n'+ai['after'])
        with st.expander('查看布置当时的两课记录'):
            _compare(d['evidence'])
        _card(d['card'])
        if row['phase']=='pending':
            st.info('等待学生独立提交。')
            return
        _work(d,True)
        if row['phase']=='reviewed':
            return _download(row)
    with st.form(key+'feedback'):
        tag=st.radio('结合计算、解释和适用范围，作出本题判断',list(range(len(b.TAGS))),
                     format_func=lambda i:b.TAGS[i],index=None,key=key+'tag')
        text=st.text_area('指出一处具体证据，给出下一步建议',max_chars=400,key=key+'comment')
        if st.form_submit_button('发回反馈和核对依据',type='primary'):
            _commit(b.review,roster,row['id'],tag,text,after=after)


def _summary(group):
    p=b.profile(group)
    labels='、'.join(b.AXES[i] for i in p['recurring']) or '未见重复线索'
    last=sum(bool(b.signals(r)[1]) for r in group)
    return labels+'　·　末次算式待核 '+str(last)+' 课'


def _assign(roster,group,prior,key,after=None):
    from .archive_tracks import INDEX
    from .bridge_coach import assist
    idx,title,focus,_=INDEX[group[0]['code']]
    sid=group[0]['student']
    profile=b.profile(group)
    pair=profile['pair']
    key+=b.signature(group)[:12]
    if len(group)>2:
        choices=list(combinations(range(len(group)),2))
        default=tuple(group.index(r) for r in pair)
        selection=st.selectbox('要并排查看的两课',choices,index=choices.index(default),key=key+'pair',
            format_func=lambda x:'　→　'.join(group[i]['code']+' '+group[i]['data']['case']['title'] for i in x))
        pair=[group[i] for i in selection]
    demo=db.in_rehearsal()
    if not demo:
        st.caption(title+'　/　'+focus)
        _compare(pair)
    cards=b.available(prior,sid,idx,b.seen([sid]))
    if not cards:
        if any(r['student']==sid and r['track']==idx and r['phase']!='reviewed' for r in prior):
            st.info('这个专题仍有任务在进行，请从「作答与反馈」继续。')
        else:
            st.info('本专题题目均已布置或登记为见过。可以回看每次解释与反馈。')
        return
    key+=b.signature(pair)[:12]+''.join(map(str,cards))
    p=b.profile(pair)
    pref=next((i for i in p['recurring'] if i in cards),None)
    hints=[]
    for i in p['recurring']:
        if i==2:
            hints.append('两课终判与参考判断不同或教师提示过结论范围，请先看原话。')
        else:
            hints.append('两课首次列式均有「'+b.AXES[i]+'」线索，其中 '+str(p['revised'][i])+' 课的相关算式复查后通过。')
    reason=''.join(hints) or '两课没有重复出现的线索，换一个情境检查能否独立解释。'
    if demo:
        from .flora_art import art
        st.html('<div class="fs-next"><div><span class="nt-overline">教师选题</span><div class="fs-choose">给'+e(roster[sid])+'的下一题</div></div>'+art('orchard')+'</div>')
        tip={'s1':'两次复查后都改对了。换一道新题，看没有提示时能否自己选对起点。',
             's2':'两次复查后仍有疑点。一次把已查果实当成含籽果，一次把失访的插条排除在外。',
             's3':'两次首次列式都通过了。换到新情境，看看能否把结论还有哪些限制说清楚。'}[sid]
        reason=tip
        st.html('<div class="fs-why">'+tip+'</div>')
        if sid=='s3':pref=2
    else:st.info(reason)
    pick=assist(pair,cards,key)
    order=list(cards)
    slot=st.radio('给'+roster[sid]+'选择一份新材料',order,index=order.index(pref) if pref is not None else 0,
                  format_func=lambda i:b.AXES[i]+' · '+cards[i]['title'],horizontal=not demo,key=key+'slot',
                  label_visibility='collapsed' if demo else 'visible',width='stretch')
    with st.expander('教师预览题目与核对依据'):
        _card(cards[slot])
        _solution(cards[slot])
    if not demo:st.caption('已排除本账号布置过的题和教师登记见过的题。布置理由仅教师可见。')
    initial=reason+' 本次复核'+b.AXES[slot]+'。'
    with st.form(key+'issue'+str(slot)):
        if demo:
            with st.expander('编辑选题理由'):
                decision=st.text_area('布置理由，可按两课原话改写',value=initial,max_chars=300,height=114,key=key+'why'+str(slot))
        else:
            decision=st.text_area('布置理由，可按两课原话改写',value=initial,max_chars=300,height=82,key=key+'why'+str(slot))
        if st.form_submit_button('确认布置给'+roster[sid],type='primary',width='stretch'):
            _commit(b.issue,roster,sid,idx,[r['id'] for r in pair],b.signature(group),slot,decision,pick,after=after)


def _library(roster):
    from .bridge_print import papers
    st.caption('12 个专题　·　36 道课堂编拟题。可单独打印，也可先布置同专题的两节研读课。')
    track=st.selectbox('选择备课专题',list(range(1,13)),format_func=lambda t:f'{t:02d}　'+TRACKS[t-1][0],key='bx_plan')
    _,focus,codes=TRACKS[track-1]
    cards=b.materials(track)
    st.write(focus)
    with st.expander('配套的 5 节研读课'):
        for code in codes.split():
            st.write(code+'　'+a.cases()[code]['title'])
        st.button('去布置研读课',key='bx_archive',on_click=S.update,args=({'ix_teacher':'证据研读','arc_assign':codes.split()[0]},))
    slot=st.radio('选题',list(range(3)),horizontal=True,key='bx_preview_'+str(track),
                  format_func=lambda i:b.AXES[i]+' · '+cards[i]['title'])
    _card(cards[slot])
    _solution(cards[slot])
    items=[(track,slot)]
    if st.checkbox('打印本专题全部三题，每题单独一页',key='bx_full'):
        items=[(track,i) for i in range(3)]
    for col,teacher_copy in zip(st.columns(2),(False,True)):
        name='教师核对页' if teacher_copy else '学生用卷'
        col.download_button('打印　·　'+name,papers(items,teacher_copy),'跨课-'+str(track)+'-'+name+'.html',
                            'text/html',key='bx_pdf'+str(teacher_copy),on_click='ignore')
    with st.expander('登记学生已见过的题，或更正登记'):
        st.write('当前题目　·　'+cards[slot]['title'])
        st.caption('仅在学生实际看过题目后登记。下载或教师预览不会自动登记。更正登记不影响已布置的任务。')
        marked=[s for s,t,i in b.seen(roster) if (t,i)==(track,slot)]
        st.write('已登记　'+('、'.join(roster[s] for s in sorted(marked)) or '暂无'))
        key=f'bx_seen_{track}_{slot}'
        all_students=st.checkbox('本题全班均已见过',key=key+'all')
        people=list(roster) if all_students else st.multiselect('指定学生',list(roster),format_func=roster.get,key=key+'who')
        mark,unmark=st.columns(2)
        if mark.button('登记已见过',disabled=not people,key=key+'yes'):
            _commit(b.mark,roster,people,track,slot,True)
        if unmark.button('撤回所选学生的误登记',disabled=not people or all_students,key=key+'no'):
            _commit(b.mark,roster,people,track,slot,False)


def teacher(roster):
    html(STYLE)
    all_groups=b.groups(a.classroom(roster))
    pairs={k:v for k,v in all_groups.items() if len(v)>=2}
    prior=b.classroom(roster)
    from .atlas import cover, figures
    st.html(cover('跨课复核　 /　 12 个专题','学生换一道题，还能独立解释吗？',
                  '每个专题关联 5 节研读课和 3 道独立题。教师可先看原话，也可直接进入题库备课。','orchard'))
    st.html(figures([('可比较的学生',len({k[0] for k in pairs})),('出现重复线索的学生',len({k[0] for k,v in pairs.items() if b.profile(v)['recurring']})),
                ('待教师核对',sum(r['phase']=='answered' for r in prior)),('已反馈',sum(r['phase']=='reviewed' for r in prior))]))
    if os.getenv('BIOHPS_LOCAL_CLASS')!='1':
        st.button('互动试讲　·　同样选对了，两节课后能独立解释吗？',key='bx_try',
                  on_click=S.update,args=({'bio_bridge_demo':True},),width='stretch')
    mode=st.radio('复核工作',('比较与布置','作答与反馈','备课题库与打印'),horizontal=True,key='bx_mode',
                  index=0 if pairs else 1 if prior else 2,label_visibility='collapsed')
    if mode=='备课题库与打印':
        return _library(roster)
    if mode=='作答与反馈':
        if not prior:
            st.info('布置第一题后，可以在这里查看状态并发回反馈。')
            return
        records={r['id']:r for phase in ('answered','pending','reviewed') for r in prior if r['phase']==phase}
        ref=st.selectbox('复核记录',list(records),key='bx_record',format_func=lambda k:
            b.PHASES[records[k]['phase']]+'　·　'+roster[records[k]['student']]+'　·　'+records[k]['data']['card']['title'])
        _teacher_task(roster,records[ref],'bx_review'+str(ref))
        st.download_button('下载本班复核记录表（不含自由作答）',b.summary_csv(prior),'跨课复核.csv','text/csv',on_click='ignore')
        return
    with st.expander('哪些记录参与比较？'):
        st.write('按提交时间取每课最新一份，时间相同用记录编号排序。只看当前版本且已提交的记录。重做、草稿、教师点评时间不会增加课数。')
        st.write('首式引用记录不同，提示核查取数。算法不同或数值碰巧相同，提示核查运算。终判与参考不同或教师提示过范围，提示重读结论。暂不判断本身不计。')
        st.write('一课每类最多计一次，至少两课才算重复。复查通过只表示算式通过核对。系统不据此打分或判定进步。')
    if not pairs:
        st.info('同一学生在同一专题提交两节不同的研读课后，即可并排查看。现有 '+str(len(all_groups))+' 组记录只有一课。')
        st.button('去布置证据研读',on_click=S.update,args=({'ix_teacher':'证据研读'},),key='bx_start')
        return
    left,right=st.columns(2)
    track=left.selectbox('专题',[0]+sorted({k[1] for k in pairs}),format_func=lambda i:TRACKS[i-1][0] if i else '全部专题',key='bx_track')
    cue=right.selectbox('重复线索',[-1,0,1,2,3],format_func=lambda i:('选取记录','运算关系','结论范围','未见重复线索','全部记录')[i],key='bx_filter')
    options=[]
    for k,v in pairs.items():
        recurring=b.profile(v)['recurring']
        if track and k[1]!=track:continue
        if cue==-1 or cue in recurring or (cue==3 and not recurring):options.append(k)
    if not options:
        st.info('当前条件没有匹配的两课记录，请切换筛选条件。')
        return
    selected=st.selectbox('学生与专题',options,key='bx_group',format_func=lambda k:
        roster[k[0]]+'　·　'+TRACKS[k[1]-1][0]+'　·　'+str(len(pairs[k]))+' 课　·　'+_summary(pairs[k]))
    _assign(roster,pairs[selected],prior,'bx_live'+selected[0])
