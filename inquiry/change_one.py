"""One controlled change per authored card, available only after feedback."""
from . import archive

# One revised reading, expected result for regression checks and an interpretation.
CHANGES=(
    ('A',11,24,'标桩加密后，20 米被分成 10 段。每格边长减半，单格面积就只剩四分之一。'),
    ('A',4,62.8,'外圈不动，内圈缩小。新增的横截面积相应变大。'),
    ('C',1.8,0,'两个鱼塘的水深相同。平底直壁模型下，两者的容积差消失。'),
    ('B',12,75,'可辨行为的鸟少了，确认觅食的只数相同。比例上升不能说明所有水鸟觅食更多。'),
    ('C',1,4,'早晨张开后又闭合的花减少，达到中午相同的总数只需要更少的新开花朵。'),
    ('E',84,4,'鸣叫时长影响随机一个瞬间听见蝉声的机会，题目比较的却是每分钟的次数。'),
    ('A',90,20,'两根柱的差仍是 20 只，去年的实际记录数变为 100 只，百分比的分母变了。'),
    ('C',38,8,'后图相对岸石的位置变成 44 像素，前图是 40 像素。相对位移从向左变为向右。'),
    ('B',45,100,'投影等长依然不能证明真实翼展等长。斜拍仍会缩短投影。'),
    ('D',5,2,'停留更短而总用时没变，实际走动时间增加，同一路程的平均走动速率更低。'),
    ('B',6,4,'两段用时相同，快的一段权重变大。此时两个速率的算术平均值恰好适用。'),
    ('D',0.3,0.04,'两条记录合计最多抵消 0.6 米。即使取最不利情况，甲仍多游 0.4 米。'),
    ('A',100,84,'留到采收的 42 个仍来自 50 个幼果。把起点换成 100 朵花才会改变分母。'),
    ('C',50,30,'120 株幼苗中 60 株越冬。再取一半，剩下 30 株开花。'),
    ('D',8,70,'总共活了 36 株。补种苗中存活的少 2 株，原有树苗中存活的就多 2 株。'),
    ('B',3,16,'两天合计 6 个雏鸟日。投喂总次数相同，平均到每个雏鸟日的次数增加。'),
    ('F',5,0,'乙林多记录两天，总质量未变。两地折合后都是每平方米每天 30 克。'),
    ('D',8,1,'乙墙面积变大而叶片数不变，折算后两面墙都是每平方米 300 片。'),
    ('D',32,25,'树冠外的雨不经过枝叶，因此不进入树冠内的收支。'),
    ('D',7,-2,'离开气流后仍在下沉。下沉总量达到 22 米，超过气流带来的 20 米抬升。'),
    ('C',18,0,'傍晚 540 克盐分布在 18 升水中，浓度恰好等于上午的每升 30 克。'),
    ('B',10,90,'完整录音少到 20 夜，18 夜有鸣声。漏录的不一定安静。'),
    ('F',24,720,'深区样格均值从 3 片升到 6 片。按整个深区的 80 格推算，总数多了 240 片。'),
    ('B',15,46,'总来访和保存数都没有变，漏掉的仍是 23 次。漏拍原因的构成可能不同。'),
    ('F',25,1,'题目限定晴天。阴天紫花的记录不参与比较。'),
    ('D',31,0,'两桥都多了 17 次。按题设的同步变化假定，甲桥没有额外增加。'),
    ('C',9,0,'两种分歧方向各有 9 张。两组总体比例一致，仍有 18 张判断不同。'),
    ('C',28,40,'两室之间的搬运没有跨越蚁巢边界，不能重复记作外来新粮。'),
    ('C',17,0,'多 5 只从南林进入北林，北林增 5、南林减 5，原来的 10 只差距正好抵消。'),
    ('B',28,88,'第二晚少了 8 只次。跨夜是否为同一只，依然无法辨认。'),
    ('B',2,39.13,'18 张照片对应 9 只白纹幼鸟。合计 23 只，从个体数算得约 39.13%。'),
    ('B',4,75,'每只无斑的概率是二分之一。两只都无斑的概率是四分之一，取补集即可。'),
    ('C',30,51.2,'每个家系仍只独立抽一张卡。展示更多同一家系的后代不会增加抽卡次数。'),
    ('C',4,0,'两个果园都恰有 8 个巢箱入住，雏鸟数也相同，平均每窝没有差异。'),
    ('A',20,-1,'两园的早花和晚花比例一致后，每一批乙园都多 1 朵的差异显现出来。'),
    ('D',1,3,'乙洞高于上限的时间减少 3 小时，可活动的时间随之增加，两洞的差距缩小。'),
)
OPTIONS=('变小','不变','变大')


def scenario(row):
    from .bridge import materials
    if row['phase']!='reviewed':
        raise ValueError('收到教师反馈后再查看。')
    t,i,d=row['track'],row['slot'],row['data']
    old=d['card']
    if old!=materials(t)[i]:raise ValueError('这条旧记录保留原版的核对依据。')
    letter,next_value,_,why=CHANGES[(t-1)*3+i]
    j=archive.LETTERS.index(letter)
    table=[list(pair) for pair in old['data']]
    label,first=table[j]
    table[j][1]=next_value
    new=dict(old,data=table)
    before=archive.calculation(old,old['formula'])['answer']
    after=archive.calculation(new,new['formula'])['answer']
    try:actual=archive.calculation(new,d['work']['formula'])['value']
    except ValueError:actual=None
    answer=0 if float(after)<float(before) else 1 if before==after else 2
    return dict(label=label,letter=letter,first=first,next=next_value,old=before,new=after,
                unit=old['unit'],actual=actual,formula=d['work']['formula'],answer=answer,why=why)


def lesson(row,prefix):
    import streamlit as st
    try:q=scenario(row)
    except ValueError:return
    key=prefix+'change_'+str(row['id'])
    st.html('<div class="nt-title">改一个条件，再判断一次</div>')
    st.write(f"只改记录 {q['letter']}，{q['label']} 从 **{q['first']}** 改到 **{q['next']}**。其余记录不变。")
    st.caption('比较本题所求的数值。练习不改写已交记录，不计分。')
    state=key+'_result'
    if state not in st.session_state:
        with st.form(key+'form'):
            pick=st.radio('和原题参考值相比，新的值会怎样变化？',list(OPTIONS),index=None,horizontal=True,key=key+'pick')
            if st.form_submit_button('检验我的预测'):
                if pick is None:st.warning('请先选一个预测。')
                else:
                    st.session_state[state]=pick
                    st.rerun()
        return
    pick=st.session_state[state]
    expected=OPTIONS[q['answer']]
    (st.success if pick==expected else st.info)('你的预测是「'+pick+'」，核算后为「'+expected+'」。')
    st.html('<div class="fs-delta" style="display:flex;align-items:center;justify-content:space-around;gap:8px;padding:16px;background:#edf5ed;color:#11533e;border-radius:12px;font-size:19px;flex-wrap:wrap"><b>'+
            q['old']+' '+q['unit']+'</b> → <b>'+q['new']+' '+q['unit']+'</b></div>')
    st.write(q['why'])
    st.text('沿用你的原式 '+q['formula']+(' 得到 '+q['actual']+' '+q['unit'] if q['actual'] is not None else ' 在新记录下无法计算。'))
    st.button('重新预测',key=key+'reset',on_click=st.session_state.pop,args=(state,None))
