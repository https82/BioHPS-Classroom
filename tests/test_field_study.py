from copy import deepcopy
from xml.etree.ElementTree import fromstring

import pytest
import demo_store
from inquiry import archive as a, bridge as b, bridge_trial as trial, records as db
from inquiry import field_study as f, change_one as c, wayfinder as wf, flora_art


@pytest.mark.parametrize('code,total,yes,missing,lo,hi',[
    ('J63',36,22,11,'61.11%','91.67%'), ('J51',50,32,10,'64%','84%')])
def test_all_hypothetical_states(code,total,yes,missing,lo,hi):
    mat=deepcopy(a.cases()[code]['steps'][1])
    before=deepcopy(mat)
    for n in range(missing+1):
        parts=f.bound(code,mat,n)
        assert parts['positive']==yes+n
        assert parts['yes']+parts['no']+parts['missing']==parts['total']==total
        assert (parts['lower'],parts['upper'])==(lo,hi)
        assert f.picture(parts).count('<i ')==total
        assert f.picture(parts).count('imagined')==n
        assert parts['target']==a.calculation(mat,mat['formula'])['answer']+'%'
    for bad in [-1,missing+1,True,1.5]:
        with pytest.raises(ValueError):f.bound(code,mat,bad)
    assert mat==before


@pytest.mark.parametrize('i',range(36))
def test_after_review_variants(i):
    t,k=divmod(i,3)
    card=b.materials(t+1)[k]
    row=dict(track=t+1,slot=k,phase='answered',data=dict(card=card,work=dict(formula=card['formula'])))
    with pytest.raises(ValueError):c.scenario(row)
    row['phase']='reviewed'
    before=deepcopy(row)
    q=c.scenario(row)
    assert q['first']!=q['next']
    assert float(q['new'])==c.CHANGES[i][2] and q['actual']==q['new']
    assert row==before
    changed=deepcopy(row)
    changed['data']['card']['title']='older version'
    with pytest.raises(ValueError):c.scenario(changed)


def test_recheck_uses_student_work_including_wrong_start():
    m=b.materials(5)[0]
    row=dict(track=5,slot=0,phase='reviewed',data=dict(card=m,work=dict(formula='100*(B-C)/A')))
    q=c.scenario(row)
    assert q['actual']=='42' and q['new']==q['old']=='84' and q['answer']==1
    row['data']['work']['formula']='B/(A-100)'
    assert c.scenario(row)['actual'] is None


@pytest.mark.parametrize('kind',['orchard','dianthus','cutting','fern','butterfly'])
def test_botanical_plate(kind):
    plate=flora_art.plate(kind)
    assert fromstring(plate).attrib['viewBox']=='0 0 240 240'
    assert '<script' not in plate and 'href=' not in plate
    assert 'data:image/svg+xml;base64' in flora_art.art(kind)


def test_priority_and_privacy(monkeypatch,tmp_path):
    monkeypatch.delenv('BIOHPS_LOCAL_CLASS',raising=False)
    monkeypatch.setenv('BIOHPS_DEMO_DB',str(tmp_path/'demo.sqlite'))
    demo_store.initialize()
    db.initialize()
    trial.seed()
    group=b.groups(a.classroom(trial.ROSTER))['s1',5]
    ref=b.issue(trial.ROSTER,'s1',5,[r['id'] for r in group],b.signature(group),0,'private')
    a.assign('J06',['s2'],'other private')
    a.assign('J05',['s1'],'read next')
    db.assign('H24',['s1','s2'],'lab next')
    rows=wf.agenda('s1',db.reports())
    assert rows[0]['kind']=='bridge' and rows[0]['ref']==ref and len(rows)==3
    assert 'private' not in str(rows) and 'J06' not in str(rows)
    x=group[0]
    a.feedback(trial.ROSTER,x['id'],x['revision'],'submitted',prompt='why')
    assert wf.agenda('s1',db.reports())[0]['ref']==x['id']
    assert not wf.agenda('s3',db.reports())
