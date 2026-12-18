"""Standalone teacher preview. No database, no learner records, no network."""
from functools import lru_cache
import json
from pathlib import Path

from .probe_cases import PROBES
from .probe_paper import paper_html, guide_html
from .workbook import LESSONS

GRASS = {
    'B': '只有三块地，30 除以 6 得到每平方米 5 株。重复算甲会多算低密度的位置，算成 3.8。复核可以检查计数，其他地方有多少株还不知道。',
    'A': '一共查了五次，4 加 8 加三个 12 得到 48，除以 10 得每平方米 4.8 株。两人都数过了，我觉得这个数可以代表整块草地。',
}

# These deliberately include mixed and regressing performances. The teacher
# makes all three judgements before seeing the order and discussion prompt.
EXAMPLES = {
    'H24': GRASS,
    'J01': {
        'B':'直径 220，半径就是 110。丁离中心 80，还看得到。丙离中心 140，已经在圆外，所以丙肯定还在叶子上。',
        'A':'甲距中心 90，乙距中心 170，都比 260 小，应该都在里面。如果没看到乙，应该是乙移动了。',
    },
    'J24': {
        'B':'高档 10 减 5，多了 5 格。低档 3 减 1，多了 2 格。高档变化大，下一档肯定会多出 8 格。',
        'A':'弱光 3 减 2 多 1 格，强光 8 减 4 多 4 格。强光下变化更大，但没有再强一档的记录，我算不出那一档的差值。',
    },
    'J34': {
        'B':'囊内 63，比外面 60 高。丙关着没有气流，丁打开就向外流。只有“无净气流”也可能是开着但两边等压，不能断定关了。',
        'A':'外面 50，里面 48，甲和乙都是外面压力大，应该都向里面流。看到无净气流就知道关上了。',
    },
    'H07': {
        'B':'从 120 降到 80，先失去 40。后来到了 110，水净流入补回了 30，补回的比例为 30/40。还差 10 格，上缘贴壁也不能说明全都恢复了。',
        'A':'100 先到 70 又升到 94，水进来了。已经补回 94%，但我只看到了左侧贴回去，其他位置要再看。',
    },
    'H16': {
        'B':'丙的后代有四个等可能组合，bb 占一个。丁的两个组合有一个是 bb。三株都窄叶分别为 1/64 和 1/8，所以一定来自丁。',
        'A':'红花在甲的四个组合里有三个，乙有一半是红花。三株全红的概率分别是 27/64 和 1/8，甲大一些，但乙也可能出现三株全红。',
    },
}

DISCUSSION = {
    'H24': '请学生画出三块地，再标出五条记录各自对应的位置。复核为什么能帮助检查计数，却没有增加实际调查面积？',
    'J01': '学生第二次已改用半径，但说丙“肯定还在”。请他画出两种不同的真实情况，让换镜后的视野里都只剩丁。',
    'J24': '两次差值都算对了。请学生指出哪条记录能支持下一档“肯定会多出 8 格”，再举一个与已有记录相容的不同结果。',
    'J34': '请学生给出两个无净气流的时刻，一个阀门打开，一个阀门关闭。每个时刻的内外气压各是多少？',
    'H07': '学生第一次写了 94%，第二次用了 30/40。请他分别说出“恢复到初始体积的几成”和“补回失水量的几成”各用哪个分母。',
    'H16': '两次概率都算对了，第二次却说“一定来自丁”。请学生举出丙程序也可能产生这份记录的一条路径。',
}

TARGETS = {
    'H24':'复核记录算不算新样方？',
    'J01':'没看见的物点去了哪里？',
    'J34':'没有气流，能断定气道关闭吗？',
    'J24':'提高一个条件，效果总是一样吗？',
    'H07':'一侧重新贴壁，能判断完全复原吗？',
    'H16':'三个后代表型相同，能锁定亲本吗？',
}


@lru_cache(maxsize=1)
def kit():
    folder = Path(__file__).parent
    data = {c:dict(title=LESSONS[c], target=TARGETS[c], cases=PROBES[c],
                   pages={f:paper_html(c, f) for f in 'AB'}, guide=guide_html(c)) for c in TARGETS}
    payload = json.dumps(dict(materials=data, samples=EXAMPLES, discussion=DISCUSSION), ensure_ascii=False,
                         separators=(',', ':')).replace('<', r'\u003c')
    template = (folder/'probe_kit.html').read_text(encoding='utf-8')
    return template.replace('__KIT__',payload).encode('utf-8')


if __name__ == '__main__':
    Path('BioHPS_Teacher.html').write_bytes(kit())
