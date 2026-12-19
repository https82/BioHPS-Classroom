"""Known cases for the extension activities and the exported observations."""
import csv
from io import StringIO

import pytest

from inquiry import moth, review, records as db
from inquiry.moth_ui import table
from inquiry.moth_prompts import QUESTIONS


def test_following_old_locations_always_reverses_the_difference():
    for seed in range(12):
        p = [list(range(5)), list(range(8,13))]
        data = moth.result(seed, p + p[::-1])
        prediction = moth.position_test(data)
        assert prediction['delta'] == -data['rounds'][0]['delta']
        assert prediction['overlap'] == 10 and prediction['same_counts']
        assert prediction['same_delta'] and prediction['light'] == data['rounds'][1]['light']


def test_falsifying_the_location_hypothesis_even_when_counts_match():
    picks = [list(range(5)) for _ in range(4)]
    spots = moth.board(8, 3)['spots']
    picks[3][0] = next(i for i in range(5,16) if spots[0]['pale']==spots[i]['pale'])
    pred = moth.position_test(moth.result(8, picks))
    assert pred['overlap']==9 and pred['same_counts']


def test_genotype_copies_and_opposite_outcomes():
    for n in range(6):
        cases = moth.genotype_cases(n)
        assert len(cases) == min(4,n)-max(0,n-4)+1
        for c in cases:
            assert c['DD_removed']+c['Dd_removed']==n
            assert c['dd_removed']==5-n
            assert c['DD']+c['Dd']+c['dd']==11 and min(c.values())>=0
            assert c['D']==2*c['DD']+c['Dd']
            assert c['D']+2*c['DD_removed']+c['Dd_removed']==12
    assert [c['D'] for c in moth.genotype_cases(3)] == [9,8,7,6]
    assert 6/22 < 12/32 < 9/22
    for invalid in [True, 3.0, -1, 6, '4']:
        with pytest.raises(ValueError):
            moth.genotype_cases(invalid)


def test_full_table_and_local_prompt_provenance():
    p = [[9,0,4,10,2] for _ in range(4)]
    with db.rehearsal({}):
        ref = db.predict('s1','H18',2,'')
        moth.record('s1',ref,83,p)
        db.conclude('s1',ref,[1,3],2,'暂时无法推断。','还需繁殖数据。')
        row, = db.reports('s1')
        hints = review.observations(row)
        assert any('一种底色' in h for h in hints)
        assert any('跨代' in h for h in hints)
        draft = review.prompts(row)['从颜色到基因']
        db.publish(ref,draft,'还需追问',origin='从颜色到基因')
        assert db.reports('s1')[0]['data']['prompt']==draft
        text = table(row['data']['moth']).decode('utf-8-sig')
        rows = list(csv.reader(StringIO(text)))[1:]
        assert len(rows) == 64 and len([r for r in rows if r[8]])==20
        for i in range(4):
            sub = rows[16*i:16*i+16]
            order = sorted((int(r[8]),int(r[4])-1) for r in sub if r[8])
            assert [v for _,v in order] == p[i]
            assert sum(r[7]=='深' for r in sub)==8
            assert int(sub[0][-1])==sum(r[7]=='深' for r in sub if r[8])


def test_transfer_cards():
    assert len({q['title'] for q in QUESTIONS}) == 6
    for q in QUESTIONS:
        assert len(set(q['options'])) == 3
        assert 0<=q['correct']<3 and q['why'] and q['teacher']
