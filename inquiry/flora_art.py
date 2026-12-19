"""Small original botanical plates. SVG is produced entirely from local geometry."""
from base64 import b64encode
from functools import lru_cache
from math import cos, sin, radians
from random import Random

def _leaf(x,y,angle,size,hue='green',wide=1):
    veins=''
    for i in range(1,10):
        a=i*8
        w=sin(radians(a*2))*19
        for s in [-1,1]:
            veins+=f'<path d="M0 {-a}q{w*s:.1f} -6 {w*s:.1f} -16" opacity=".45"/>'
    return f'''<g transform="translate({x} {y}) rotate({angle}) scale({size})">
    <g transform="scale({wide} 1)"><path d="M0 0Q-46 -32 0 -101Q43 -31 0 0" fill="url(#{hue})"/>
    <path d="M0 0Q-46 -32 0 -101L0 0" fill="#143f32" opacity=".2"/>
    <g stroke="#ffeeb0" stroke-width=".85" fill="none"><path d="M0 4V-99"/>{veins}</g></g></g>'''


def _flower(x,y,scale,turn):
    rand=Random(x)
    petals=''
    for layer in range(2):
        for i in range(5):
            edge=''.join(f'L{j} {-49+round(j*j*.012)+rand.randint(-2,1)+(4 if j%4==0 else 0)}' for j in range(-26,27,2))
            ribs=''.join(f'<path d="M0 -8 Q{j/5} -29 {j} {-43+abs(j)*.19}" stroke="#8b2944" fill="none" stroke-width=".8" opacity=".32"/>' for j in range(-22,25,4))
            petals+=f'''<g transform="rotate({72*i+layer*34+rand.randint(-4,4)}) scale({1 if not layer else .7})">
            <path fill="url(#rose)" stroke="#983d51" stroke-width=".45" d="M0 2 Q-6 -29 -27 -36 {edge} Q7 -26 0 2Z"/>
            {ribs}<path d="M-8 -20L-3 -26L0 -22L5 -27L8 -21L0 0Z" fill="#a72045" opacity=".64"/></g>'''
    for i in range(12):
        petals+=f'<g transform="rotate({30*i})"><path d="M0 0Q4 -4 0 -12" fill="none" stroke="#fff3b5"/><ellipse cy="-12" rx="2" ry="1" fill="#ffdb64"/></g>'
    return f'<g transform="translate({x} {y}) rotate({turn}) scale({scale})">{petals}</g>'


def _sprig(bloom):
    if bloom:
        stems='M108 229 Q102 124 99 75 M106 174 Q158 130 172 100 M104 151Q67 124 51 93 M106 132 Q133 88 157 31'
        data=[(106,206,-50,.92),(106,206,65,1.05),(102,162,-64,.9),(101,135,22,.9),(141,139,68,.63),(138,140,3,.5),(69,121,-81,.55),(68,121,-2,.74),(130,83,68,.5)]
        tips=_flower(89,69,1.12,-8)+_flower(173,99,.78,18)
        for x,y,deg in [(51,93,-32),(157,31,32)]:
            tips+=f'<g transform="translate({x} {y}) rotate({deg})"><ellipse cy="-5" ry="16" rx="7" fill="url(#rose)"/><path d="M0 17Q-11 9 -8 -10L-3 -4L0 -13L3 -3L9 -10Q10 6 0 17" fill="url(#green)"/></g>'
    else:
        stems='M83 182 Q111 125 124 50 M106 120L58 102 M115 87L152 75 M98 144L153 140'
        data=[(61,103,-32,.75),(70,107,-79,.64),(116,88,-28,.81),(120,69,17,.66),(147,77,48,.72),(149,140,67,.76),(146,140,9,.63),(99,144,-74,.55)]
        tips=''.join(f'<path d="M{86+i*2} {177-i*4}q{j} 19 {j*1.5} 35l{j} 19" stroke="#99723f" stroke-width="1.6" fill="none"/>' for i,j in enumerate([-14,-3,6,19,-26,31]))
    body=f'<path d="{stems}" fill="none" stroke="#305c3c" stroke-width="{3 if bloom else 5}" stroke-linecap="round"/><path d="{stems}" fill="none" stroke="#b9b86c" stroke-width="1.2"/>'
    return body+''.join(_leaf(*d,'green' if i%3 else 'gold',.32 if bloom else 1) for i,d in enumerate(data))+tips


def _fern():
    body=''
    for x,y,angle,scale in [(95,233,-28,.83),(86,245,15,1.07),(110,244,49,.77)]:
        leaves=''
        for i in range(16):
            t=i/16
            ly=-47-t*160
            lx=round(16*t**2)
            w=(1-t**2)*44+5
            for s in [-1,1]:
                leaves+=f'<g transform="translate({lx} {ly}) scale({s} 1) rotate({-29-t*19})"><path d="M0 0Q{w*.4} 3 {w} -3" fill="none" stroke="#597442" stroke-width="1.2"/>'
                for j in range(8):
                    x0=w*j/8
                    z=(1-j/10)*w*.19
                    leaves+=f'<path d="M{x0:.1f} -1q1 {-z:.1f} {z:.1f} {-z:.1f}q-1 {z:.1f} {-z:.1f} {z:.1f}q2 {z:.1f} {z:.1f} {z:.1f}q-1 {-z:.1f} {-z:.1f} {-z:.1f}" fill="url(#{("green","gold")[int(i>10)]})"/>'
                leaves+='</g>'
        body+=f'<g transform="translate({x} {y}) rotate({angle}) scale({scale})"><path d="M0 0Q-7 -90 18 -210" fill="none" stroke="#748644" stroke-width="2"/>{leaves}</g>'
    return body


def _fruit():
    body='<path d="M9 198Q98 121 162 33M95 114L157 95M127 76L78 66" stroke="#866336" fill="none" stroke-width="5"/>'
    for i,d in enumerate([(54,162,-12,1.05),(75,139,96,1.27),(133,68,57,.94),(150,45,-43,.6),(103,82,-72,.92),(159,95,69,.68)]):
        body+=_leaf(*d,'green' if i%2 else 'gold')
    for x,y,s in [(78,101,.77),(158,133,1),(102,166,.97)]:
        body+=f'<g transform="translate({x} {y}) scale({s})"><circle r="39" fill="url(#fruit)"/><path d="M-12 -30L-3 -31L-8 -38L1 -33L9 -39L6 -31L14 -27L1 -29Z" fill="#466139"/><path d="M0 -31L-3 -46" stroke="#736035" stroke-width="3"/></g>'
    return body+_leaf(108,128,64,.84)


def _butterfly():
    body=''
    for sign in [-1,1]:
        wing='<path d="M0 6C28 -79 108 -99 106 -68C106 -31 94 5 61 11C106 55 48 97 21 55L0 25Z" fill="#213e34"/>'
        for i in range(6):
            wing+=f'<g transform="rotate({-64+i*12})"><path d="M8 0Q40 -6 {60+16*sin(i*.62):.1f} 0Q54 10 8 0" fill="url(#fruit)"/></g>'
        for i in range(5):
            wing+=f'<path transform="rotate({15+i*13})" d="M8 0Q38 -5 51 0Q39 17 8 0" fill="#e5a441"/>'
        for i in range(7):
            wing+=f'<ellipse cx="{89+i*1.3}" cy="{-15-i*9}" rx="3" ry="2" fill="#ffefbb" transform="rotate({i*1.4})"/>'
        wing+='<path d="M0 -15Q12 -53 25 -55" stroke="#213e34" stroke-width="2" fill="none"/>'
        body+=f'<g transform="scale({sign} 1)">{wing}</g>'
    return '<g transform="translate(121 120) rotate(-16)">'+body+'<ellipse rx="7" ry="43" cy="13" fill="#253e38"/><circle r="7" cy="-22" fill="#20372f"/></g>'


@lru_cache(maxsize=8)
def plate(kind):
    body={'dianthus':lambda:_sprig(True),'cutting':lambda:_sprig(False),'fern':_fern,'orchard':_fruit,
          'butterfly':_butterfly}[kind]()
    defs=''
    for name,colors in [('green',['#124633','#478455','#9ca951']),('gold',['#487038','#8aab56','#c9c96c']),
                        ('rose',['#b22b4f','#ea536b','#ffb1a0'])]:
        defs+=f'<linearGradient id="{name}" x1="0" y1="1" x2=".65" y2="0"><stop stop-color="{colors[0]}"/><stop offset=".68" stop-color="{colors[1]}"/><stop offset="1" stop-color="{colors[2]}"/></linearGradient>'
    defs+='<radialGradient id="fruit" cx=".3" cy=".3" r=".72"><stop stop-color="#ffe07d"/><stop offset=".56" stop-color="#ed9b32"/><stop offset="1" stop-color="#c85624"/></radialGradient>'
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 240 240"><defs>{defs}</defs>{body}</svg>'


@lru_cache(maxsize=8)
def art(kind):
    src=b64encode(plate(kind).encode()).decode()
    return f'<img class="flora {kind}" alt="" src="data:image/svg+xml;base64,{src}">'
