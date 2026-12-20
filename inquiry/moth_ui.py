"""A standalone practice view and the report-integrated paper-moth activity."""
import csv
from io import StringIO
from secrets import randbits

import streamlit as st

from . import moth
from .moth_art import scene
from .moth_field import capture
from .moth_prompts import QUESTIONS


def summary(data):
    title, prompt = moth.finding(data)
    cards = []
    for i, r in enumerate(data['rounds'], 1):
        rows = ''
        for name, n in [('浅底', r['light']), ('深底', r['dark'])]:
            dots = ''.join('<i style="width:19px;height:19px;display:inline-block;border-radius:50%;'
                           'border:1px solid #8b806b;background:' +
                           ('#51493e' if j < n else '#efe6c8')+'"></i>' for j in range(5))
            rows += (f'<div style="display:flex;align-items:center;justify-content:space-between;margin-top:13px;gap:5px">'
                     f'<span>{name}</span><div style="display:flex;gap:4px" aria-hidden="true">{dots}</div>'
                     f'<span>{n} 深　{5-n} 浅</span></div>')
        cards.append('<div style="flex:1 1 260px;background:#fffdf7;border-radius:14px;padding:18px;'
                     'border:1px solid #d8e2d3;color:#25473b;font-size:15px">'
                     f'<b>第 {i} 轮</b><b style="float:right;color:#17664a">深蛾数之差　{r["delta"]:+d}</b>{rows}</div>')
    st.html('<div style="display:flex;flex-wrap:wrap;gap:12px">'+''.join(cards)+'</div>')
    st.caption('每行是先点到的 5 只，按颜色归类。深蛾数之差 = 浅底的深蛾数 − 深底的深蛾数。')
    st.markdown('#### '+title)
    st.write(prompt)


def gallery(data):
    images = []
    for i, (b, ids) in enumerate(zip(data['boards'], data['picks'])):
        shade = '浅底' if b['light'] else '深底'
        colors = ' → '.join('浅' if b['spots'][j]['pale'] else '深' for j in ids)
        label = f'图 {i+1}　{shade}　·　{colors}'
        images.append('<figure style="margin:0;flex:1 1 38%;min-width:min(270px,100%);break-inside:avoid">'
                      f'<img alt="{label}" style="display:block;width:100%;border-radius:12px" src="{scene(b,ids)}">'
                      f'<figcaption style="margin:6px 0 12px;color:#305544;font-size:14px">{label}</figcaption></figure>')
    return '<div style="display:flex;gap:12px;flex-wrap:wrap">'+''.join(images)+'</div>'


def table(data):
    buf = StringIO()
    out = csv.writer(buf)
    out.writerow(['屏幕模拟图组','轮次','图序','树皮','纸蛾编号','中心横坐标/900','中心纵坐标/600',
                  '纸蛾颜色','先点次序（空白为未点）','该图先点深蛾数/5'])
    for i, (b, ids) in enumerate(zip(data['boards'], data['picks'])):
        deep = data['rounds'][i//2]['light' if b['light'] else 'dark']
        for j, spot in enumerate(b['spots']):
            out.writerow([data['seed'], i//2+1, i+1, '浅' if b['light'] else '深', j+1, spot['x'], spot['y'],
                          '浅' if spot['pale'] else '深', ids.index(j)+1 if j in ids else '', deep])
    return buf.getvalue().encode('utf-8-sig')


def replay(data):
    st.caption('数字标出当时的点选顺序。第 1 与第 4 张、第 2 与第 3 张位置相同，第二轮互换了每只纸蛾的颜色。')
    st.html(gallery(data))
    hits = [len(set(data['picks'][i]) & set(data['picks'][3-i])) for i in (0, 1)]
    st.write(f'图 1 和图 4 有 {hits[0]} 个位置重复点到。图 2 和图 3 有 {hits[1]} 个。')
    st.caption('同一位置可能本来就醒目。仅凭重合次数，无法确定位置记忆的作用。')


def position_challenge(data, key):
    expected = moth.position_test(data)
    first, second = data['rounds']
    with st.expander('做一次反推　·　如果只记住了位置呢？'):
        st.write(f'第一轮，浅底先选的 5 只里有 {first["light"]} 只深蛾，深底有 {first["dark"]} 只。'
                 '第二轮同一位置的颜色全部互换。假设你在每种底色上都点原来那五个位置。')
        n = st.radio('按这个假设，第二轮浅底会点到几只深蛾？', list(range(6)),
                     horizontal=True, index=None, key=key+'predict')
        if n is None:
            return
        msg = f'浅底会有 5 − {first["light"]} = {expected["light"]} 只深蛾。原先的浅蛾全都变成了深蛾。'
        if n == expected['light']:
            st.success('推算正确。'+msg)
        else:
            st.info(msg)
        st.table([{'记录':label,'浅底深蛾数':r['light'],'深底深蛾数':r['dark'],'差值':r['delta']}
                  for label,r in [('第一轮实点',first),('只点原位置的预测',expected),('第二轮实点',second)]])
        if expected['overlap'] == 10:
            st.write('两轮在每种底色上都点了原来的 5 个位置。这个结果符合假设，但也可能是相同位置本身更显眼。')
        else:
            pre = ('两行数量完全一样。' if expected['same_counts'] else
                   '差值一样，两种底色下的数量却对不上。' if expected['same_delta'] else '预测与实点的差值不同。')
            st.write(pre+f'第二轮的 10 次点选中，有 {10-expected["overlap"]} 次点了不同位置。'
                     '因此“全部照着原位置点”不能解释所有点选，仍不能排除部分记忆的影响。')
        st.caption('下一次，如果想单独检验记忆的作用，你会请谁看原图、谁看重新排布的图？')


def reading(key, senior, sid):
    from .archive import cases
    from .archive_ui import go
    code = 'H18' if senior else 'J46'
    case = cases()[code]
    with st.expander('回到科学史　·　'+case['title']):
        st.write(case['scene'])
        st.write(case['focus'])
        st.caption('屏幕模拟只记录点选顺序。请在研读中核对研究者的观察对象和计数方式。')
        if sid:
            st.button('打开本课史料　→', key=key+'read', on_click=go,
                      args=(sid, '高中' if senior else '初中', code))
        else:
            st.button('打开史料研读　→', key=key+'read'+code, on_click=_leave, args=(code, True))


def genotype(data, key):
    st.markdown('##### 颜色记录不变，D 的频率会怎样？')
    st.write('假设原来有 4 只 DD、4 只 Dd、8 只 dd。DD 和 Dd 都是深色。移走你点到的 5 只，看看剩下的 11 只。')
    names = [f'图 {i+1} · '+('浅底' if b['light'] else '深底') for i, b in enumerate(data['boards'])]
    i = st.radio('取哪张观察图？', range(4), format_func=names.__getitem__, horizontal=True, key=key+'sheet')
    b = data['boards'][i]
    n = data['rounds'][i//2]['light' if b['light'] else 'dark']
    options = moth.genotype_cases(n)
    st.write(f'这张图中你点到 {n} 只深蛾和 {5-n} 只浅蛾。')
    if len(options) > 1:
        pick = st.slider('假设其中有几只 DD？', options[0]['DD_removed'], options[-1]['DD_removed'],
                         key=key+'dd'+str(i))
        current = options[pick-options[0]['DD_removed']]
    else:
        st.caption('这张图没有点到深蛾，只能移走 5 只 dd。可以再试一张图。')
        current = options[0]
    ratio = current['D']/22
    st.write(f'移走 {current["DD_removed"]} 只 DD、{current["Dd_removed"]} 只 Dd 和 {current["dd_removed"]} 只 dd。'
             f'剩下 {current["DD"]} 只 DD、{current["Dd"]} 只 Dd 和 {current["dd"]} 只 dd。')
    st.markdown(f'**D 的频率　12 / 32 = 37.5%　→　{current["D"]} / 22 = {ratio:.1%}**')
    st.caption(f'每只带两份等位基因。剩下的 D 有 2 × {current["DD"]} + {current["Dd"]} 份，分母为 2 × 11。')
    lo, hi = options[-1]['D']/22, options[0]['D']/22
    if lo < .375 < hi:
        st.info(f'同样的颜色记录可以对应下降到 {lo:.1%}，也可以对应上升到 {hi:.1%}。试着找出这两种分配。')
    elif lo < hi:
        st.info(f'在给定的起始组成下，可能的频率从 {lo:.1%} 到 {hi:.1%}。这张图能确定变化方向，不能确定具体数值。')
    st.caption('这些基因型是数学假设。要推断下一代，还需要遗传和繁殖方面的证据。')


def challenge(key, senior):
    with st.expander('换一份记录，检验自己的解释'):
        st.caption('以下是虚构课堂案例，练习结果不写入报告。')
        pool = QUESTIONS if senior else QUESTIONS[:4]
        i = st.selectbox('选择案例', range(len(pool)), format_func=lambda n: pool[n]['title'], key=key+'case')
        q = pool[i]
        st.write(q['story'])
        answer = st.radio(q['ask'], q['options'], index=None, key=key+'option'+str(i))
        if answer:
            if answer == q['options'][q['correct']]:
                st.success('判断有依据。'+q['why'])
            else:
                st.info('再核对一下。'+q['why'])
            st.write('再想一步　'+q['teacher'])


def results(data, key, senior, sid=None):
    summary(data)
    with st.expander('回看四张图和点选顺序', key=key+'replay', on_change='rerun') as panel:
        if panel.open:
            replay(data)
    position_challenge(data, key)
    st.download_button('下载逐只观察表 · CSV', table(data), 'BioHPS-moths.csv', 'text/csv',
                       key=key+'csv', on_click='ignore')
    st.caption(moth.LIMIT)
    if senior:
        with st.expander('高中延伸　·　用刚才的点选记录推演基因频率'):
            genotype(data, key)
    challenge(key, senior)
    if sid is None:
        reading(key, False, sid)
    if senior or sid:
        reading(key, senior, sid)


def play(key, sid=None, ref=None):
    state = st.session_state
    if key+'seed' not in state:
        state[key+'seed'] = randbits(31)
    seed = state[key+'seed']
    ids = capture(seed, key+'field'+str(seed))
    if ids is not None:
        try:
            if sid is not None:
                moth.record(sid, ref, seed, ids)
            else:
                state[key+'result'] = moth.result(seed, ids)
        except ValueError as err:
            st.warning(str(err))
            if st.button('重新加载观察图', key=key+'retry'):
                state.pop(key+'seed', None)
                st.rerun()
            return
        st.rerun()


def panel(row, sid, route):
    data = row['data'].get('moth')
    key = route+'moth_'
    opened = st.session_state.get(key+'open')
    if not opened:
        if data:
            a, b = data['numbers']
            st.success(f'寻蛾记录已保存在证据 {a}、{b}。提交报告前可回看四张图。')
        elif len(row['data']['trials']) > 18:
            st.caption('本轮证据栏不足两条。下轮可以先完成林间寻蛾。')
            return False
        st.button('回看林间寻蛾' if data else '林间寻蛾　·　亲手观察四张图　→', key=key+'go',
                  type='secondary' if data else 'primary', on_click=st.session_state.update, args=({key+'open':True},))
        return False
    senior = row['lesson'] == 'H18'
    st.markdown('### 林间寻蛾')
    if data:
        a, b = data['numbers']
        st.success(f'已保留首轮完整观察，写入证据 {a}、{b}。提交报告后教师才可查看。')
        if senior:
            st.write('请将这两条记录与课内跨代数据区分开。思考还缺什么信息才能从颜色推到基因频率。')
        results(data, key, senior, sid)
    else:
        st.caption('每图深浅各 8 只。完成四图后自动加入两条证据。中途离开将丢失本次点选。')
        play(key, sid, row['id'])
    st.button('返回报告，选择证据　→' if data else '退出本次观察', key=key+'back',
              on_click=st.session_state.update, args=({key+'open':False},))
    return True


def _leave(lesson=None, read=False):
    s = st.session_state
    s['bio_moth_demo'] = False
    s.pop('moth_try_result', None)
    s.pop('moth_try_seed', None)
    if st.query_params.get('view') == 'moth':
        del st.query_params['view']
    if lesson:
        from .tasks import target
        sid = s.get('moth_learner') or 's1'
        s['demo_actor'] = {'s1':'学生A','s2':'学生B','s3':'学生C','s4':'学生D'}.get(sid, '学生A')
        if read:
            from .archive_ui import go
            go(sid, '高中' if lesson=='H18' else '初中', lesson)
        else:
            target(sid, lesson)


def _trial_review():
    _leave()
    st.session_state.update(demo_actor='教师',teacher_page='实验教学',ix_teacher='隔日独立作答',pb_demo_course='J46')


def run():
    from .atlas import stamp
    key = 'moth_try_'
    data = st.session_state.get(key+'result')
    with st.container(key='moth_view'):
        st.html('<style>.st-key-moth_view{max-width:1100px;margin:0 auto}.st-key-moth_view .nt-logo{margin:0}</style>')
        with st.container(key='moth_nav', horizontal=True, horizontal_alignment='distribute', vertical_alignment='center'):
            with st.container(width='content'):
                st.html(stamp())
            st.button('返回平台', key=key+'leave', on_click=_leave)
        st.html('''<style>
          .st-key-moth_view .field-heading{display:flex;align-items:center;gap:22px;margin:6px 0 3px;padding:18px 0 9px;border-top:1px solid #d7e2d6;color:#133c32}
          .field-heading .field-caption{display:flex;gap:10px;align-items:center;font-size:12px;color:#825424;font-weight:650;letter-spacing:.1em}
          .field-caption:before{content:"";width:28px;height:1px;background:currentColor}
          .field-heading .field-title{font:700 clamp(26px,3vw,38px)/1.36 var(--folio-serif,serif);margin-top:4px;letter-spacing:.04em}
          .field-deck{border-left:1px solid #d3ded2;margin-left:16px;padding:7px 0 7px 30px;font-size:15px;line-height:1.85}
          .field-heading .field-code{margin-left:auto;color:#946331;font:italic 19px Georgia,serif}
          .st-key-moth_view [data-testid=stCaptionContainer]{color:#49675c;opacity:1}
          .st-key-moth_view h4{font-family:var(--folio-serif,serif)}
          @media(max-width:740px){
            .st-key-moth_view .field-heading{display:block;margin:0;padding:12px 0 0}
            .field-heading .field-code{display:none}
            .field-deck{padding:5px 0 0;font-size:14px;border:0;margin:0;line-height:1.65}
          }
        </style>''')
        deck = ('对照两轮记录，看看你先找到了哪些颜色的纸蛾。' if data else
                '每张树皮上藏着 8 只浅蛾、8 只深蛾。换一种底色，你会先看到谁？')
        st.html('<div class="field-heading"><div><div class="field-caption">屏幕模拟　/　'+
                ('观察回放' if data else '保护色')+'</div>'+
                '<div class="field-title" role="heading" aria-level="1">林间寻蛾</div></div>'+
                '<div class="field-deck">'+deck+'</div><div class="field-code">J46　/　H18</div></div>')
        if data:
            results(data, key+str(data['seed']), True)
            st.button('换道题，试评两份虚构答卷　→', key=key+'review', on_click=_trial_review)
            st.button('换一组位置再观察', key=key+'again', on_click=st.session_state.update,
                      args=({key+'seed':randbits(31), key+'result':None},))
        else:
            play(key)
        st.caption('独立体验只在本页保留，刷新即清空。要交报告，请先进入课程做初判，再从课内开始观察。')
        junior, senior = st.columns(2)
        junior.button('初中　·　保护色实验　→', key=key+'junior', on_click=_leave, args=('J46',), width='stretch')
        senior.button('高中　·　自然选择模型　→', key=key+'senior', on_click=_leave, args=('H18',), width='stretch')
