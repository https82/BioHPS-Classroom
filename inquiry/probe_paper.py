"""Offline, printable independent tasks. Build the student file from visible fields only."""
from html import escape

from .catalog import lessons
from .probe_cases import PROBES


_STYLE = """
*{box-sizing:border-box}
:root{--ink:#153736;--green:#09685c;--quiet:#455f5c;--line:#abbfba}
body{margin:0;background:#edf3f0;color:var(--ink);font:16px/1.65 "Microsoft YaHei","PingFang SC",system-ui,sans-serif}
p,h1,h2,dl,dd{margin:0}
aside{text-align:center;color:var(--quiet);font-size:14px;margin:18px 12px}
article{display:flex;flex-direction:column;background:white;max-width:210mm;margin:0 auto 24px;
 padding:14mm 16mm;min-height:297mm;box-shadow:0 4px 20px #20342b12;overflow-wrap:anywhere}
header,.title,.identity,footer,.row,.brand{display:flex;align-items:center;gap:10px}
header,.title,.identity,footer{justify-content:space-between}
header{padding-bottom:12px;border-bottom:2px solid var(--green);font-size:14px;color:var(--green);font-weight:600}
.brand{font-size:18px;font-weight:750;gap:7px;white-space:nowrap}
.title{margin:22px 0 18px}
.tag{color:var(--quiet);font-size:13px;letter-spacing:.08em}
h1{font-size:25px;line-height:1.4;margin-top:4px}
.form{border:2px solid var(--green);color:var(--green);border-radius:9px;
 padding:4px 14px;font-size:16px;font-weight:bold;white-space:nowrap}
.form b{font:700 26px/1.5 Georgia,serif;margin-right:4px}
.identity{font-size:15px;flex-wrap:wrap;margin-bottom:22px}
.row{gap:6px}
.digits{display:flex;margin-left:4px;gap:3px}
.digits i{border:1px solid #64857e;border-radius:3px;width:8mm;height:9mm;
 display:grid;place-items:center;font:700 21px/1.1 Consolas,monospace}
.date i{border-bottom:1px solid #64857e;width:11mm;height:24px}
.date i:first-child{width:18mm}
.case{background:#f2f7f5;padding:14px 17px;border-left:4px solid #478d7b;line-height:1.8}
h2{font-size:16px;color:var(--green);margin-bottom:5px}
.prompt{font-weight:600;margin:16px 0 24px;line-height:1.8}
.response{display:flex;align-items:baseline;flex-wrap:wrap;column-gap:14px}
.response span,footer{color:var(--quiet);font-size:13px}
.writing{display:flex;flex-direction:column;flex:1 0 auto}
.writing i{display:block;border-bottom:1px solid #91a7a2;flex:1 0 9mm}
footer{border-top:1px solid var(--line);padding-top:10px;margin-top:24px}
.guide header{border-color:currentColor;color:#85531c}
.guide .title{margin:15px 0}
.guide .case,.guide .prompt{font-size:15px;line-height:1.6}
.guide .case{padding:10px 14px}
.guide .prompt{margin:12px 0 16px}
dl{border-top:1px solid var(--line);margin-bottom:16px;font-size:15px}
dl>div{display:grid;grid-template-columns:4.7em 1fr;gap:12px;border-bottom:1px solid var(--line);padding:10px 0}
dt{font-weight:bold;color:var(--green)}
.use{font-size:15px;line-height:1.65}
.use p{margin:6px 0}
.use strong{margin-right:.8em}
.timing{display:flex;gap:16px;margin:14px 0 20px;font-size:13px;color:var(--quiet)}
.timing p{flex:1;border-top:1px solid var(--line);padding-top:7px}
.timing b{display:block;margin-bottom:8px;color:var(--ink)}
.timing i{display:inline-block;width:2em;height:1em;border-bottom:1px solid #64857e}
.guide footer{margin-top:auto;padding-top:10px}
@media screen and (max-width:700px){
 article{padding:24px 18px;min-height:0}
 header,footer{flex-wrap:wrap;gap:6px}
 h1{font-size:21px}
 .form{padding:4px 10px}
 .writing i{flex-basis:36px}
 dl>div{display:block}
 .timing{display:block}
 .timing p{margin-top:10px}
 .guide footer{margin-top:18px}
}
@page{size:A4 portrait;margin:15mm 16mm}
@media print{
 aside{display:none}
 body{background:white}
 article{padding:0;min-height:264mm;margin:0;box-shadow:none}
 article+article{break-before:page}
}
"""

_BRAND = """
<span class="brand">
<svg width="27" height="27" viewBox="0 0 32 32" fill="none" stroke="currentColor"
 stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
 <rect x="1" y="1" width="30" height="30" rx="8"/>
 <path d="M8 24V11Q18 11 19 21M8 18Q12 6 24 7Q24 17 17 19"/>
</svg>探知 · BioHPS</span>
"""


def _identity(ticket):
    boxes = ''.join(f'<i>{digit}</i>' for digit in ticket) if ticket else '<i></i>' * 5
    return f"""
<div class="identity">
 <div class="row">匿名卷号<span class="digits">{boxes}</span></div>
 <div class="row date">日期<i></i>年<i></i>月<i></i>日</div>
</div>
"""


_USE = """
<section class="use">
 <h2>两次独立作答怎么安排</h2>
 <p><strong>分卷</strong>一组先做 A 卷再做 B 卷，另一组顺序相反。同一人两次用不同的五位随机卷号。教师单独保管配对表，学生只拿当次的一份题。</p>
 <p><strong>间隔</strong>第一次独立作答并收卷后开展教学，登记第一场收卷时间和教学结束时间。教学结束至少 24 小时后再开始第二场，登记开始时间。两次用时及条件尽量一致，均不提供提示。第二场收卷后再讲评题目。</p>
 <p><strong>核对</strong>遮住日期，混排两次答卷，按卷号逐份核对。每项选“已达到”或“待完善”，接受其他有依据的解释。若有一项无法判断，整份暂缓，保留未评。完成后再配对，单列缺交和未评。</p>
</section>
<div class="timing">
 <p><b>第一场收卷</b><i></i> 月 <i></i> 日 <i></i> 时 <i></i> 分</p>
 <p><b>课堂结束</b><i></i> 月 <i></i> 日 <i></i> 时 <i></i> 分</p>
 <p><b>第二场开始</b><i></i> 月 <i></i> 日 <i></i> 时 <i></i> 分</p>
</div>
"""


def _document(title, pages, notice=''):
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>{escape(title)} · 探知 BioHPS</title><style>{_STYLE}</style></head>
<body><aside>{notice}使用浏览器打印，选择 A4 纵向，关闭页眉和页脚。</aside>
<main>{pages}</main></body></html>"""


def _heading(code, form, role):
    lesson = lessons()[code]
    return f"""<header>{_BRAND}<span>{role}</span></header>
<div class="title">
 <div><p class="tag">{escape(lesson.stage)}生物学　/　{escape(code)}</p><h1>{escape(lesson.title)}</h1></div>
 <span class="form"><b>{form}</b>卷</span>
</div>"""


def _task(item):
    return f"""<section class="case"><h2>情境材料</h2><p>{escape(item['context'])}</p></section>
<p class="prompt">{escape(item['question'])}</p>"""


def _cases(code, cases):
    if cases is None:
        cases = PROBES.get(code)
    if code not in lessons() or not cases:
        raise ValueError('请选择有独立测查的课题。')
    return cases


def _student_page(code, form, pair, ticket=None):
    if form not in ('A', 'B'):
        raise ValueError('请选择有独立测查的课题和 A 卷或 B 卷。')
    lines = '<i></i>' * 11
    return f"""<article>
{_heading(code, form, '独立探究　/　学生用卷')}
{_identity(ticket)}
{_task(pair[form])}
<div class="response"><h2>我的解释</h2><span>请独立作答，卷面上无需写姓名。</span></div>
<div class="writing" aria-hidden="true">{lines}</div>
<footer><span>题中数据为教学示例</span><span>{escape(code)}　/　{form} 卷</span></footer>
</article>"""


def paper_html(code, form, *, cases=None):
    """One form on one A4 page, with no answer data or peer form in the file."""
    page = _student_page(code, form, _cases(code, cases))
    return _document(f'{code} 学生用卷 {form}', page)


def class_set_html(code, pairs, *, cases=None):
    """Preserve the teacher's handout order. Receive only anonymous tickets and forms."""
    pair = _cases(code, cases)
    pages, seen = [], set()
    for ticket, form in pairs:
        if (not isinstance(ticket, str) or len(ticket) != 5 or not ticket.isascii()
                or not ticket.isdigit() or ticket in seen):
            raise ValueError('请核对卷号。每份卷应有独立的五位数字。')
        seen.add(ticket)
        pages.append(_student_page(code, form, pair, ticket))
    if not pages:
        raise ValueError('没有可打印的学生卷。')
    return _document(f'{code} 整班打印', ''.join(pages),
                     f'共 {len(pages)} 份，请单面打印、逐人分发，勿将整班文件发给学生。<br>')


def guide_html(code, *, cases=None):
    """Two separate, self-contained marking sheets for the teacher."""
    pair = _cases(code, cases)
    pages = []
    for form in ('A', 'B'):
        item = pair[form]
        criteria = ''.join(
            f'<div><dt>{label}</dt><dd>{escape(note)}</dd></div>'
            for label, note in zip(('证据', '推理', '结论边界'), item['checks'], strict=True)
        )
        pages.append(f"""<article class="guide">
{_heading(code, form, '教师专用　/　请单独保管')}
{_task(item)}
<section><h2>各项达到什么要求</h2><dl>{criteria}</dl></section>
{_USE}
<footer><span>两卷难度未经等值验证。配对结果只描述本次表现，不能说明变化由何种因素引起。</span>
<span>{form} 卷</span></footer>
</article>""")
    return _document(f'{code} 教师核对要点', ''.join(pages))
