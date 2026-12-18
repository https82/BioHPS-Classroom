"""A zero-account copy for independent home practice. Never include teacher review notes."""
from functools import lru_cache
from pathlib import Path
import json

from .practice import FOCUS
from .transfer_cases import CASES

LESSONS = {
    'H24': '草地调查',
    'J01': '显微镜与标尺',
    'J34': '呼吸运动',
    'J24': '光合作用',
    'H07': '质壁分离与复原',
    'H16': '遗传与概率',
}
VISIBLE=('context','question','correct','foil','why','hint','reflect')


@lru_cache(maxsize=1)
def workbook():
    payload={code:dict(title=title,cases=[dict(focus=name,**{k:CASES[code][key][k] for k in VISIBLE})
              for key,name in FOCUS.items()]) for code,title in LESSONS.items()}
    sheet=Path(__file__).with_name('workbook.html').read_text(encoding='utf-8')
    content=json.dumps(payload,ensure_ascii=False,separators=(',',':')).replace('<',r'\u003c')
    return sheet.replace('__COURSES__',content).encode('utf-8')


if __name__=='__main__':
    Path('BioHPS_Practice.html').write_bytes(workbook())
