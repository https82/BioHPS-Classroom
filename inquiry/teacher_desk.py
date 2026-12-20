"""Teaching priorities from submitted work. No drafts, names or free answers on the front page."""
from html import escape

import streamlit as st

from . import archive, practice, records
from .catalog import lessons


STYLE = """
<style>
.desk-title{display:flex;align-items:center;gap:13px;margin-top:9px;color:#143d34}
.desk-title b{font:700 clamp(20px,1.6vw,24px)/1.5 var(--folio-serif,serif)}
.desk-title span{font-size:13px;color:#54675d}
.desk-title:after{content:"";flex:1;height:1px;background:#d8dfd4}
body [data-testid=stMainBlockContainer] .st-key-teach_prompt{padding:clamp(18px,1.8vw,27px) 2.8%;border-radius:19px;
 background:linear-gradient(115deg,#f7f0da,#fcf9ed 60%,#edf0df);border:1px solid #e3dfc9}
.desk-note{display:flex;align-items:center;gap:11px;color:#845923;font-size:13px;letter-spacing:.08em;font-weight:650}
.desk-note:before{content:"";width:23px;height:1px;background:currentColor}
.desk-title2{font:700 clamp(20px,1.7vw,28px)/1.42 var(--folio-serif,serif);margin:8px 0 6px;color:#143d34;text-wrap:balance}
.desk-desc{font-size:14px;line-height:1.72;color:#485c4f;text-wrap:pretty}
.desk-reading{padding:0 0 0 20px;border-left:1px solid #d7d9c2;display:grid;gap:10px;align-content:center}
.desk-quote{background:#fffef9;border:1px solid #eae6d6;border-radius:14px;display:flex;align-items:center;gap:15px;
 padding:14px 18px;color:#264438;font-size:15px;line-height:1.72;box-shadow:0 3px 15px #513d1d04}
.desk-quote b{display:grid;place-items:center;border-radius:100%;font:700 18px/1.1 var(--folio-serif,serif);
 width:34px;height:34px;background:#e7eddd;color:#1f543f;flex:none}
.desk-quote+.desk-quote b{color:#79511f;background:#f3e5cd}
.desk-legend{display:flex;gap:9px 14px;flex-wrap:wrap;align-items:center;color:#566e61;font-size:13px}
.desk-legend b{font-weight:650;color:#164833}
.desk-scale{display:flex;gap:5px;margin:12px 0}
.desk-scale i{height:6px;min-width:6px;border-radius:5px;background:#1b6551}
.desk-legend i{display:inline-block;width:8px;height:8px;border-radius:50%;background:#1b6551;margin-right:6px}
.desk-legend i.c1{background:#b3823e}.desk-legend i.c2{background:#517786}.desk-legend i.c3{background:#82764d}
.desk-list{padding:18px 24px;background:#fffefa;border:1px solid #dce2d5;border-radius:15px}
.desk-line{display:grid;grid-template-columns:minmax(110px,1.5fr) minmax(70px,2fr) auto;gap:14px;align-items:center;font-size:14px;line-height:1.55;color:#1b4639}
.desk-line+.desk-line{margin-top:12px}
.desk-line i{height:7px;border-radius:10px;background:#eef1ea;overflow:hidden}
.desk-line em{height:100%;display:block;border-radius:10px;background:#266954}
.desk-line span{font-size:13px;color:#55685b;text-align:right}
body [data-testid=stApp] .st-key-teach_prompt .stButton button[kind=primary]{border-radius:24px!important;padding:8px 21px;font-weight:650}
body [data-testid=stMainBlockContainer] .st-key-teach_prompt [data-testid=stHorizontalBlock]{align-items:center;gap:1rem}
@media(max-width:900px){
 .desk-reading{border:0;padding:0}
 .desk-quote{padding:10px 13px;gap:10px;font-size:14px}
 .desk-title{flex-wrap:wrap;gap:4px 10px}
 .desk-title:after{display:none}
 .desk-desc{font-size:13px}
 .desk-list{padding:14px 16px}
 .desk-line{grid-template-columns:1fr auto;gap:8px}
 .desk-line i{display:none}
 body [data-testid=stMainBlockContainer] .st-key-teach_prompt{padding:18px}
}
</style>
"""


def groups(raw, readings, transfers, roster):
    """Give replies priority within each work type, then the lowest record ID."""
    reports = sorted((r for r in raw if r['step'] in (2, 4) and 'submitted' in r['data']),
                     key=lambda r: (r['step'] != 4, r['id']))
    history = sorted((r for r in readings if r['phase'] in ('submitted', 'replied')),
                     key=lambda r: (r['phase'] != 'replied', r['id']))
    cross = sorted((r for r in transfers if r['phase'] == 'answered'), key=lambda r: r['id'])
    drills = sorted((r for r in practice.teacher_view(raw, roster)
                     if 'review' not in r['data']['practice']), key=lambda r: r['id'])
    return [reports, history, cross, drills]


def target(index, row=None):
    view = ('报告复核', '证据研读', '跨课复核', '练习点评')[index]
    args = dict(teacher_page='实验教学', ix_teacher=view)
    if index == 2:
        args['bx_mode'] = '作答与反馈' if row else '比较与布置'
    if not row:
        return args
    if index == 0:
        code = row['lesson']
        status = records.STATUS[row['step']]
        args.update({'ix_focus': code, 'ix_filter'+code: status, 'ix_focus_'+code+status: row['id']})
    elif index == 1:
        args.update(arc_code=row['code'], arc_kind=archive.STATE[row['phase']], arc_select=row['id'])
    elif index == 2:
        args.update(bx_record=row['id'])
    else:
        code = row['lesson']
        args.update({'pr_filter': code, 'pr_pending_'+code: True, 'pr_review_'+code+'True': row['id']})
    return args


def heading(title, detail):
    st.html(f'<div class="desk-title"><b>{escape(title)}</b><span>{escape(detail)}</span></div>')


NAMES = ('实验报告', '证据研读', '跨课复核', '巩固练习')


def followup(work):
    counts = list(map(len, work))
    total = sum(counts)
    if not total:
        return
    # Finish a dialogue before starting a new one. Never rank students.
    priority = [bool(work[0] and work[0][0]['step'] == 4),
                bool(work[1] and work[1][0]['phase'] == 'replied'), bool(work[2]), False]
    index = max(range(4), key=lambda i: (priority[i], counts[i]))
    row = work[index][0]
    if index == 0:
        title = lessons()[row['lesson']].title
        detail = ('学生已回复。对照原解释，看看哪一句得到了新证据的支持。' if priority[0] else
                  '报告已提交。把学生选用的证据和最终判断放在一起读。')
    elif index == 1:
        title = row['data']['case']['title']
        detail = ('已收到研读回复。核对修订的判断是否回应了上次追问。' if priority[1] else
                  '已收到研读记录。对照两次计算，追问学生为什么保留或修改原判断。')
    elif index == 2:
        title = row['data']['card']['title']
        detail = '学生已完成跨课作答。换了材料，看看解释中是否仍有相同的推断。'
    else:
        title = lessons()[row['lesson']].title
        detail = '学生已提交巩固练习。比对原反馈与新解释，指出一句可以改进的地方。'
    heading('先看这一份', '优先跟进已回复的任务')
    with st.container(key='teach_prompt'):
        left, right = st.columns([1.35, 1], gap='medium', vertical_alignment='center')
        with left:
            st.html(f'<div class="desk-note">{NAMES[index]}　/　记录 #{row["id"]}</div>'
                    f'<div class="desk-title2">{escape(title)}</div><div class="desk-desc">{detail}</div>')
            st.button('打开这份记录　→', key='desk_next', type='primary',
                      on_click=st.session_state.update, args=(target(index, row),))
        with right:
            bars = ''.join(f'<i style="flex:{n};background:{color}"></i>' for n,color in
                           zip(counts, ('#1b6551','#b3823e','#517786','#82764d')) if n)
            legend = ''.join(f'<span><i class="c{i}"></i>{NAMES[i]} <b>{n} 份</b></span>'
                             for i,n in enumerate(counts) if n)
            st.html(f'<div class="desk-note">待处理　/　共 {total} 份</div>'
                    f'<div class="desk-scale" aria-hidden="true">{bars}</div>'
                    f'<div class="desk-legend">{legend}</div>')


def rehearsal(active):
    if active:
        st.button('师生试讲　·　两人都选对了，该追问谁？',key='open_trial',
                  on_click=st.session_state.update,args=({'bio_showcase':True},),width='stretch')
        return
    from .showcase import EXAMPLES
    snippets = [entry[1].rstrip('。').rsplit('。', 1)[-1]+'。' for entry in EXAMPLES['H24'][2]]
    heading('试着追问', '当前没有待批阅的提交')
    with st.container(key='teach_prompt'):
        left, right = st.columns([1, 1.14], gap='medium', vertical_alignment='center')
        with left:
            st.html('<div class="desk-note">师生试讲　/　两份虚构作答</div>'
                    '<div class="desk-title2">都算出平均值，该追问谁？</div>'
                    '<div class="desk-desc">三个样方各 1 平方米，分别有 3、8、10 株车前草。<br>'
                    '两人都算出平均每平方米 7 株。</div>')
            st.button('对照原答，试着追问　→', key='open_trial',type='primary',
                      on_click=st.session_state.update,args=({'bio_showcase':True},))
        with right:
            st.html('<div class="desk-reading">'+''.join(
                f'<div class="desk-quote"><b>{label}</b><span>{escape(sentence)}</span></div>'
                for label, sentence in zip(('甲','乙'), snippets))+'</div>')


def signals(report):
    observed = [p for p in report['focus'] if p['wrong'] or p['questions']]
    if not observed:
        return
    heading('备课线索','最近 100 条提问、2,000 次练习作答以内')
    observed.sort(key=lambda p: (-p['wrong'], -p['questions'], p['topic']))
    maximum = max(p['wrong'] + p['questions'] for p in observed)
    lines = ''
    for p in observed[:4]:
        extent = (p['wrong']+p['questions'])/maximum*100
        lines += (f'<div class="desk-line"><b>{escape(p["topic"])}</b>'
                  f'<i aria-hidden="true"><em style="width:{extent:.2f}%"></em></i>'
                  f'<span>{p["wrong"]} 次答错　·　{p["questions"]} 次提问</span></div>')
    st.html('<div class="desk-list">'+lines+'</div>')
    st.caption('条形长度按答错和提问的总次数绘制。重复作答会计入次数，不能据此判断有多少人仍未掌握。')
