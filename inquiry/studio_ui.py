"""Choose, predict, observe, and look for a result that rules out a claim."""
from html import escape
import os
import streamlit as st

from . import studio as lab
from .studio_book import diagram
from .catalog import lessons
from .present import strip, illustration


def _quote(text):
    st.markdown('<div class="ix-record">'+escape(text)+'</div>',unsafe_allow_html=True)


def _open(route, code):
    st.session_state[route]=code
    st.session_state[route+'_from_studio']=code
    st.session_state.pop(route+'_focus',None)
    st.session_state[route+'_research']=code


def directory(stage,route,rows):
    from .studio_book import book
    from .interior import cover
    bank=lab.cases()
    listing={k:v for k,v in sorted(bank.items()) if lessons()[k].stage==stage}
    cover('lab','两种解释，你会怎样检验？','先独立判断，再读科学资料、排两组条件、比较三次读数。',
          f'{stage}生物 · 自主研究 · {len(listing)} 个课题')
    st.caption('所有数值均为虚构教学数据。请先保存主报告草稿，再切换到研究页。')
    st.download_button('下载全部研究课　·　离线独立使用',book(),'BioHPS_Studio.html','text/html',
                       key=route+'book',on_click='ignore')
    if os.environ.get('BIOHPS_LOCAL_CLASS')!='1':
        with st.expander('断网备用　·　整套实验教室'):
            from .field_room import portable
            st.caption('下载后用浏览器打开。含 H24 点图取样、110 项实验手册、18 课自主研究、巩固练习和教师试评材料。请勿将教师核对材料用于学生独立测评。离线记录与师生平台分开保存。')
            st.download_button('下载实验教室　·　含教师材料',portable(),'BioHPS_Offline.html','text/html',
                               key=route+'room',on_click='ignore')
    for i,(code,c) in enumerate(listing.items()):
        if i%2==0:
            cards=st.columns(2)
        active=next((r for r in rows if r['lesson']==code),None)
        with cards[i%2].container(key='ix_study_'+code,height='stretch'):
            lesson=lessons()[code]
            st.html('<div class="ix-study"><div><div class="ix-stamp">'+escape(code+'　/　'+lesson.title)+'</div>'+
                    '<div class="ix-name" role="heading" aria-level="2">'+escape(c['title'])+'</div>'+
                    '<div class="ix-muted">'+escape('比较　'+'　×　'.join(f[0] for f in c['factors'][:2]))+'</div>'+
                    '</div>'+illustration(lesson)+'</div>')
            label='进入课题'
            if active and active['step']>=2:
                label='查看已交报告或再做一轮'
            elif active and active['data'].get('studio_draft'):
                label='继续上次研究'
            st.button(label,key=route+'studio'+code,on_click=_open,args=(route,code),width='stretch')


def _card(case,t,i):
    st.markdown(f'**第 {i+1} 对　·　{case["metric"]}（{case["unit"]}）**')
    st.caption('预测　'+lab.PREDICTIONS[t['prediction']])
    _quote(t['reason'])
    st.table([{'组别':side,'条件':lab.describe(case,n),'读数 1':case['trials'][n][0],
               '读数 2':case['trials'][n][1],'读数 3':case['trials'][n][2],'均值':v}
              for side,n,v in zip('左右',(t['a'],t['b']),t['means'])])
    st.write('右减左　'+t['delta']+' '+case['unit']+'。'+t['note'])


def _design(w,args,k,act):
    c=w['case']
    tests=w['tests']
    n=len(tests)
    pairs=lab.useful_pairs(w)
    if n:
        _card(c,tests[-1],n-1)
        with st.expander('回看全部设计　·　含多项同时改变的尝试'):
            for i,t in enumerate(tests):
                _card(c,t,i)
    names=[f[0] for f in c['factors']]
    st.markdown(strip([(name+' 单独比较',sum(t['axis']==i for t in tests))
                       for i,name in enumerate(names[:2])]+[('累计设计',n)]),unsafe_allow_html=True)
    if pairs:
        st.caption('可直接解释，也可以先换背景继续找反例。相同的均值只表示当前条件下未观察到差异。')
        with st.form(k+'choose'):
            selected=st.selectbox('选两对记录作为论据',pairs,format_func=lambda p:f'第 {p[0]+1} 对　和　第 {p[1]+1} 对')
            for i,t in enumerate(tests):
                if t['axis'] in (0,1):
                    st.caption(f'{i+1}　'+lab.observation(c,t))
            verdict=st.radio('仅用所选的两对记录，哪些说法遇到了反例？',range(4),index=None,format_func=lab.VERDICTS.__getitem__)
            why=st.text_area('写出两对读数怎样支持你的判断',max_chars=600)
            limit=st.text_input('还有哪个条件或解释没有检验？',max_chars=360)
            if st.form_submit_button('保留判断，进入新情境',type='primary'):
                act(lab.argue,*args,*selected,verdict,why,limit)
    else:
        st.caption('需要两对对照。第一种只改变「'+names[0]+'」，另一种只改变「'+names[1]+'」。顺序不限。')
    if n>=lab.MAX_TESTS:
        return
    guide=lab.suggestion(w)
    a,b=(tests[-1]['a'],tests[-1]['b']) if n else (0,7)
    if guide and n:
        help_me=st.checkbox('给我一个还没做过的比较建议',key=k+'hint')
        if help_me:
            a,b,hint=guide
            st.info(hint+' '+c['hint'])
            k+='assist'
    st.markdown(f'**设计第 {n+1} 对比较**')
    st.caption('把左右两组各自设好，写下预测再查看读数。相同条件重读同一组固定数据。')
    with st.container(border=True):
        sides=[]
        for j,(col,seed) in enumerate(zip(st.columns(2),(a,b))):
            preview=col.empty()
            val=0
            for i,f in enumerate(c['factors']):
                pos=col.radio('左右'[j]+'组 · '+f[0],[0,1],index=lab.bits(seed)[i],
                              format_func=lambda z,opts=f:opts[z+1],horizontal=True,key=k+str(j)+str(i))
                val=val*2+pos
            sides.append(val)
            if lab.cases().get(w['code'],{}).get('factors')==c['factors']:
                preview.markdown(diagram(w['code'],val),unsafe_allow_html=True)
        prediction=st.radio('我预计',range(4),format_func=lab.PREDICTIONS.__getitem__,horizontal=True,index=None,key=k+'predict')
        reason=st.text_input('为什么选这两组？',max_chars=240,key=k+'why')
        if st.button('锁定预测并读取数据',key=k+'execute',type='secondary' if pairs else 'primary'):
            act(lab.test_plan,*args,*sides,prediction,reason)


def notebook(row,sid,key,route,act):
    code=row['lesson']
    data=row['data']
    work=data.get('studio') or data.get('studio_draft')
    case=work['case'] if work else lab.cases().get(code)
    if not case:
        return False
    state=route+'_research'
    if st.session_state.get(state)!=code:
        title='回看独立研究' if data.get('studio') else '继续自主研究' if work else '自主研究'
        st.button(title+'　·　'+case['title'],key=key+'deep',on_click=st.session_state.update,args=({state:code},),width='stretch')
        return False
    st.button('返回主报告和常规实验',key=key+'leave',on_click=st.session_state.pop,args=(state,None))
    st.subheader(case['title'])
    st.write(case['scene'])
    st.caption('三次读数均为虚构教学模型，比较固定均值，不进行显著性判断。两种说法都以背景条件相同为前提。')
    for col,prefix,text in zip(st.columns(2),'甲乙',case['claims']):
        with col.container(border=True):
            st.markdown('**解释'+prefix+'**')
            st.write(text)
    with st.expander('资料转述　·　'+case['source'],expanded=not work):
        st.write(case['history'])
        st.link_button('核对出处',case['url'])
        st.write(case['bridge'])
    if not work:
        with st.form(key+'start_studio'):
            initial=st.radio('你更倾向哪种解释？',range(4),format_func=lab.START.__getitem__,index=None)
            why=st.text_area('回应资料中的问题，说明你为什么这样选',max_chars=400)
            if st.form_submit_button('保留想法，开始设计',type='primary'):
                act(lab.begin,sid,row['id'],initial,why)
    else:
        args=(sid,row['id'],work['rev'])
        k=key+'research'+str(work['rev'])+'_'
        stage=work['stage']
        if stage=='design':
            _design(work,args,k,act)
        elif stage=='transfer':
            st.caption('已保留反例判断。请独立解释下面的情境，再查看核对要点。')
            st.markdown('**'+case['transfer']+'**')
            with st.form(k+'transfer'):
                reply=st.text_area('写下你的解释与依据',max_chars=600)
                if st.form_submit_button('完成自主研究',type='primary'):
                    act(lab.finish,*args,reply)
        else:
            st.success('研究已保存。返回主报告，提交后老师才会收到。')
            if work['numbers']:
                st.caption('观察簿新增记录 '+ '、'.join(map(str,work['numbers']))+'，可在主报告中选用。')
            else:
                st.caption('观察簿剩余位置不足两条。研究过程会随主报告完整保留。')
            st.write('当时的判断　'+lab.VERDICTS[work['verdict']])
            _quote(work['explanation'])
            st.info('仅核对你选的两对　'+lab.challenge(work))
            st.write(lab.counterexample(work))
            st.write('再看完整模型　'+case['analysis'])
            with st.expander('检查全部八种组合'):
                seen={n for t in work['tests'] for n in (t['a'],t['b'])}
                st.table([{'观察':'已做' if n in seen else '补看','条件':lab.describe(case,n),
                           '三次读数':' · '.join(map(str,case['trials'][n])),
                           '均值（'+case['unit']+'）':lab.number(lab.mean(case,n))} for n in range(8)])
            st.write(case['transfer'])
            _quote(work['reply'])
            st.write('核对要点　'+case['anchor'])
            with st.expander('查看自己的完整研究记录'):
                for title,value in lab.lines(work):
                    st.caption(title)
                    _quote(value)
            st.button('去写主报告',key=k+'end',type='primary',on_click=st.session_state.pop,args=(state,None))
    return True


def teacher(rows,roster):
    from .interior import cover
    submitted=[r for r in rows if r['student'] in roster and r['data'].get('submitted') and r['data'].get('studio')]
    cover('review','先看设计，再看解释','对照每一组条件，看看学生怎样排除其他可能的解释。','实验教学 · 研究记录')
    st.caption('只统计随主报告提交的研究。人数和报告份数分开计算。反例核对只比较所选对照和选项，文字由老师判断。')
    if not submitted:
        st.info('学生在实验中心选择「自主研究」，完成后提交主报告，这里就会出现他的对照设计。')
        return
    code=st.selectbox('查看研究课题',list(dict.fromkeys(r['lesson'] for r in submitted)),
                      format_func=lambda x:x+'　'+lessons()[x].title)
    active=[r for r in submitted if r['lesson']==code]
    def flags(w):
        return (len(w['tests'][0]['changed'])>1,
                w['verdict']!=w['expected'],
                any(t['axis'] in (0,1) and {u['a'],u['b']}=={t['a']^1,t['b']^1}
                    for t in w['tests'] for u in w['tests']))
    labels=('首次同时改多项','反例判断待核对','换背景重复对照')
    groups=[[r for r in active if flags(r['data']['studio'])[j]] for j in range(3)]
    st.markdown(strip([('提交人数',len({r['student'] for r in active})),('报告',len(active))]+
                      [(name+'（份）',len(group)) for name,group in zip(labels,groups)]),unsafe_allow_html=True)
    choices={'全部':active,**{n:g for n,g in zip(labels,groups) if g}}
    group=st.radio('按设计记录筛选',list(choices),horizontal=True)
    choices={r['id']:r for r in choices[group]}
    ref=st.selectbox('查看哪份研究记录',list(choices),format_func=lambda n:f'#{n}　'+roster[choices[n]['student']])
    r=choices[ref]
    w=r['data']['studio']
    st.info('建议追问　'+lab.followup(w))
    if r['step']==2:
        st.caption('可从「报告复核」选取本报告，在追问角度中选择「根据研究设计追问」，核对后发送。')
    for title,text in lab.lines(w,teacher=True):
        st.caption(title)
        _quote(text)
