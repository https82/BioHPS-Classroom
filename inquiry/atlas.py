"""Visual language and reusable navigation for the classroom."""
from html import escape as e
from base64 import b64encode
from .flora_art import art

LOGO='<svg xmlns="http://www.w3.org/2000/svg" width="36" height="36" viewBox="0 0 36 36" aria-hidden="true"><rect width="36" height="36" rx="12" fill="#0b503f"/><path d="M9 26C5 17 10 11 27 7Q29 27 14 27L23 13L9 26Z" fill="#e4efbb"/><circle cx="25" cy="26" r="3" fill="#f5a560"/></svg>'

def stamp():
    icon=b64encode(LOGO.encode()).decode()
    return '<div class="nt-logo"><img width="32" alt="" src="data:image/svg+xml;base64,'+icon+'"><strong>探知 <i>BioHPS</i></strong></div>'


def cover(kicker,heading,note,kind='fern',dark=False):
    return ('<div class="nt-cover '+('forest' if dark else '')+'"><div class="nt-cover-copy"><small>'+
            e(kicker)+'</small><div class="nt-heading">'+e(heading)+'</div><p>'+e(note)+'</p></div>'+
            '<div class="nt-drawing">'+art(kind)+'</div></div>')


def chapter(top,title,note,kind):
    return ('<div class="nt-intro"><div><small>'+e(top)+'</small><strong>'+e(title)+'</strong>'+
            '<span>'+e(note)+'</span></div>'+art(kind)+'</div>')


def figures(items):
    return '<div class="nt-figures">'+''.join('<div><b>'+e(str(value))+'</b><span>'+e(label)+'</span></div>' for label,value in items)+'</div>'


STYLE="""
:root{--nt-ink:#113c33;--nt-dim:#536861;--nt-rule:#dce3da;--nt-brand:#106048;--nt-paper:#f6f6ef;--nt-type:"Songti SC","STSong","Noto Serif CJK SC",SimSun,serif}
body [data-testid="stAppViewContainer"],body [data-testid="stApp"],body [data-testid="stMainBlockContainer"]{background:#f6f6ef!important;color:#173b33}
body header[data-testid="stHeader"]{background:transparent!important;height:0!important;min-height:0!important;border:none!important}
body [data-testid="stMainBlockContainer"].block-container{max-width:1560px!important;padding:18px 28px 60px!important}
body [data-testid="stMainBlockContainer"] [data-testid="stVerticalBlock"]{gap:.66rem}
body [data-testid="stMarkdownContainer"] h1,body [data-testid="stMarkdownContainer"] h2,body [data-testid="stMarkdownContainer"] h3{color:var(--nt-ink);letter-spacing:0}
body [data-testid="stMainBlockContainer"] [data-testid="stElementContainer"]:has(>.stMarkdown>div>style:only-child){display:none}
body [data-testid="stApp"] .stButton button, body [data-testid="stApp"] .stDownloadButton button,body [data-testid="stApp"] [data-testid="stFormSubmitButton"] button{border-radius:10px!important;transition:background .16s,border-color .16s;box-shadow:none!important;min-height:40px}
body [data-testid="stApp"] .stButton button[kind=secondary],body [data-testid="stApp"] .stDownloadButton button{border:1px solid #cddbd1!important;color:#1c5143!important;background:#fff!important}
body [data-testid="stApp"] .stButton button[kind=secondary]:hover,body [data-testid="stApp"] .stDownloadButton button:hover{background:#e9f2eb!important;border-color:#86ac99!important}
body [data-testid="stApp"] .stButton button[kind=primary],body [data-testid="stApp"] [data-testid="stFormSubmitButton"] button[kind*=primary]{background:#0e604b!important;border:1px solid #0e604b!important;color:white!important}
body [data-testid="stApp"] .stButton button[kind=primary]:hover,body [data-testid="stApp"] [data-testid="stFormSubmitButton"] button[kind*=primary]:hover{background:#074432!important}
body [data-testid="stApp"] button:focus-visible,body [data-testid="stApp"] label:has(input:focus-visible){outline:3px solid #d58439!important;outline-offset:3px}
body [data-testid="stApp"] button:disabled{opacity:.55}
body [data-testid="stForm"],body [data-testid="stExpander"] details{background:#fff;border-color:var(--nt-rule);border-radius:14px}
body [data-testid="stApp"] .st-key-bio_toolbar{border:none!important;border-radius:0!important;background:transparent!important;padding:0!important;margin:0!important;box-shadow:none!important}
body .st-key-bio_toolbar [data-testid="stColumn"]{align-self:center}
body .st-key-bio_toolbar .db-toplabel{font-size:12px!important;color:#526a60!important}
body .st-key-bio_toolbar .db-topname{font-size:20px!important;color:var(--nt-ink)!important}
body .st-key-bio_toolbar [data-testid="stTextInput"] [data-baseweb=input],body .st-key-bio_toolbar [data-baseweb=select]>div{background:white!important;border:1px solid #d8e0d7!important;border-radius:10px!important}
body [data-testid="stColumn"]:has(.db-workspace-nav-marker){background:#fffefa!important;border:1px solid var(--nt-rule)!important;border-radius:20px!important;min-height:82vh!important;box-shadow:0 6px 20px #143c3105!important;padding:17px 14px!important}
body [data-testid="stColumn"]:has(.db-workspace-nav-marker) .db-side-caption{color:#60726c!important;font-size:12px;letter-spacing:1px}
body [data-testid="stColumn"]:has(.db-workspace-nav-marker) .stButton button[kind=secondary]{border-color:transparent!important;background:transparent!important;color:#37544a!important}
body [data-testid="stColumn"]:has(.db-workspace-nav-marker) .stButton button[kind=secondary]:hover{background:#edf3eb!important}
body [data-testid="stColumn"]:has(.db-workspace-nav-marker) .stButton button[kind=primary]{color:white!important;background:#124f3e!important;border-color:#124f3e!important}
body [data-testid="stColumn"]:has(.db-workspace-nav-marker) .stButton button p{font-size:15px!important;font-weight:580!important;letter-spacing:.01em}
body [data-testid="stColumn"]:has(.db-workspace-nav-marker) .db-side-rule{margin:5px 0}
body [data-testid="stColumn"]:has(.db-workspace-nav-marker) .db-side-person{background:#f4f5ed;border:0;color:#436053;font-size:13px}
.nt-logo{display:flex;align-items:center;gap:9px;white-space:nowrap;color:#113e33}
.nt-logo strong{font-size:19px;font-weight:820;letter-spacing:.02em}.nt-logo i{font:italic bold 20px Georgia,serif;color:#1f644f}
.nt-logo svg{flex:none}
.nt-cover,.nt-intro,.nt-figures{font-family:inherit;color:var(--nt-ink);position:relative;isolation:isolate;overflow:hidden}
.nt-cover{background:#e5edde;border-radius:19px;display:flex;align-items:center;padding:24px 4%;min-height:156px;border:1px solid #d8e3d3}
.nt-cover-copy{width:73%;z-index:2}
.nt-cover-copy small,.nt-intro small,.nt-overline{display:block;color:#277257;font-size:12px;line-height:1.4;letter-spacing:.09em;font-weight:700}
.nt-cover-copy .nt-heading{font:800 clamp(23px,2.2vw,34px)/1.38 var(--nt-type);letter-spacing:.015em;margin:.36em 0 .25em;text-wrap:balance}
.nt-cover-copy p{margin:0!important;line-height:1.65!important;font-size:15px!important;color:#36564a!important;max-width:640px}
.nt-cover.forest{background:linear-gradient(110deg,#113b33,#165540);color:#fffdf4;border:none}
.nt-cover.forest small{color:#c3dda8}.nt-cover.forest .nt-cover-copy p{color:#deebdb!important}
.nt-drawing{position:absolute;display:grid;place-items:center;width:27%;height:100%;right:1%;bottom:0;isolation:isolate}
.nt-drawing:before{content:"";position:absolute;width:85%;aspect-ratio:1;border-radius:50%;background:#f6f1d3;z-index:-1;top:12%;box-shadow:0 0 0 12px #ffffff1a,0 0 0 13px #f7f0cc70,0 0 0 30px #ffffff0c}
.nt-drawing img.flora{width:min(114%,235px);height:100%;position:absolute;bottom:-3%;object-fit:contain;filter:drop-shadow(1px 4px 3px #0d35211a)}
.st-key-nt_main .nt-cover{min-height:197px}
.nt-drawing img.butterfly{width:89%;height:86%;bottom:7%}
.nt-intro{display:flex;justify-content:space-between;gap:6px;align-items:center;min-height:112px}
.nt-intro img.flora{width:30%;max-width:116px;min-width:60px;align-self:center}
.nt-intro strong{display:block;font:800 21px/1.5 var(--nt-type);margin:5px 0}
.nt-intro span{display:block;color:var(--nt-dim);font-size:14px;line-height:1.55}
.nt-figures{display:flex;gap:0;flex-wrap:wrap;background:#fffefa;border:1px solid #dde4d9;border-radius:15px;padding:13px 0}
.nt-figures>div{flex:1;min-width:105px;padding:2px 16px;display:flex;flex-direction:column;gap:2px;border-right:1px solid #e4e7df}
.nt-figures>div:last-child{border:none}.nt-figures b{color:#11523e;font:650 26px/1.1 Georgia,serif;font-variant-numeric:tabular-nums}
.nt-figures span{font-size:13px;color:#53675e}
.nt-title{color:#103e34;font-weight:730;font-size:19px;line-height:1.42;margin:13px 0 2px;letter-spacing:.02em}
.nt-title small{font-size:13px;color:#5f7168;font-weight:500;margin-left:15px}
.nt-note{font-size:12px;color:#596f62;line-height:1.6}
.nt-note b{color:#9e581c;font-weight:650;margin-right:9px}
body [data-testid="stApp"] :is(.st-key-nt_cards,.st-key-nt_main,.st-key-nt_teacher) [data-testid="stVerticalBlockBorderWrapper"]{background:#fffefa;border-color:var(--nt-rule);border-radius:15px}
body [data-testid="stApp"] :is(.st-key-nt_cards,.st-key-nt_teacher) [data-testid="stVerticalBlock"]:has(>div .nt-intro):not(:has([data-testid="stColumn"])){background:#fffefa;border-radius:15px;padding:14px;border:1px solid var(--nt-rule)}
body [data-testid="stApp"] .st-key-ix_teacher [role=radiogroup],body [data-testid="stApp"] .st-key-bx_mode [role=radiogroup],body [data-testid="stApp"] [class*="st-key-ix_active_"][class*="view"] [role=radiogroup]{display:flex;gap:5px;flex-wrap:wrap}
:is(.st-key-ix_teacher,.st-key-bx_mode,[class*="st-key-ix_active_"][class*="view"]) [role=radiogroup] label{padding:7px 10px!important;margin:0!important;border-radius:9px;background:#fffefa;box-shadow:inset 0 0 0 1px #dce5da;color:#446459}
:is(.st-key-ix_teacher,.st-key-bx_mode,[class*="st-key-ix_active_"][class*="view"]) [role=radiogroup] label>div:first-child{position:absolute;opacity:0;width:1px;height:1px}
:is(.st-key-ix_teacher,.st-key-bx_mode,[class*="st-key-ix_active_"][class*="view"]) [role=radiogroup] label p{font-size:14px!important;margin:0!important;color:inherit!important}
:is(.st-key-ix_teacher,.st-key-bx_mode,[class*="st-key-ix_active_"][class*="view"]) [role=radiogroup] label:has(input:checked){color:#fff;background:#14583f;box-shadow:none}
@media(max-width:1060px){.nt-logo strong{font-size:17px}.nt-logo i{font-size:18px}.nt-logo{gap:6px}.nt-logo svg{width:28px}}
@media(max-width:740px){
body [data-testid="stMainBlockContainer"].block-container{padding:12px 14px 40px!important}
.nt-cover{padding:19px;min-height:130px}.nt-cover-copy{width:100%}.nt-cover-copy .nt-heading{font-size:23px;max-width:77%}
.st-key-nt_main .nt-cover{min-height:145px}.nt-cover-copy p{font-size:14px!important}.nt-drawing{width:26%;height:85px;right:1%;top:0}.nt-drawing:before{width:87%}
.nt-intro{min-height:88px}.nt-intro img.flora{max-width:90px}.nt-figures>div{min-width:44%;padding:8px 15px}
.nt-title small{display:block;margin:4px 0}.nt-cover-copy small{max-width:74%}
}

@media(max-width:740px){
body [data-testid=stMainBlockContainer] [data-testid=stHorizontalBlock]:not(.st-key-bio_toolbar *){
 display:flex!important;flex-direction:column!important;align-items:stretch!important;gap:12px!important;flex-wrap:nowrap!important;
}
body [data-testid=stMainBlockContainer] [data-testid=stHorizontalBlock]:not(.st-key-bio_toolbar *)>[data-testid=stColumn]{
 flex:1 1 auto!important;width:100%!important;max-width:100%!important;min-width:0!important;box-sizing:border-box!important;
}
body [data-testid=stMainBlockContainer] .st-key-bio_toolbar [data-testid=stHorizontalBlock]{display:grid!important;grid-template-columns:1fr 1fr!important}
.nt-cover{padding:16px}.nt-cover-copy .nt-heading{font-size:22px}.nt-cover-copy p{margin-top:9px!important}
.nt-logo img{width:26px}
.nt-figures>div{min-width:45%}
body [data-testid=stMainBlockContainer] .st-key-nt_cards [data-testid=stColumn] .nt-intro{min-height:84px}
.nt-intro img.flora{max-width:88px}
}
"""
