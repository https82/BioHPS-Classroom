"""Portable classroom. Only curated teaching content goes into the generated pages."""
import base64
from functools import lru_cache
import json
from pathlib import Path

from .field_lab import FIELDS, ROUNDS, SIZES, draw


def field_data():
    return dict(maps=FIELDS, sizes=SIZES,
                samples=[[draw(max(SIZES), i, near) for i in range(1, ROUNDS+1)]
                         for near in (False, True)])


def room(pages=None):
    attachments={name:base64.b64encode(data).decode('ascii') for name,data in (pages or {}).items()}
    template=Path(__file__).with_name('field_room.html').read_text(encoding='utf-8')
    return (template.replace('__FIELD_DATA__',json.dumps(field_data(),ensure_ascii=False,separators=(',',':')))
            .replace('__ATTACHMENTS__',json.dumps(attachments,separators=(',',':')))).encode('utf-8')


def resources():
    from .studio_book import book
    from .probe_kit import kit
    from .workbook import workbook
    return {'studio.html':book(), 'catalog.html':Path(__file__).with_name('handbook.html').read_bytes(),
            'teacher.html':kit(), 'practice.html':workbook()}


@lru_cache(maxsize=1)
def portable():
    return room(resources())
