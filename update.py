#!/usr/bin/env python3
"""비브라마 홈페이지 새로고침: 유튜브 새 영상과 '소그룹자료' 폴더를 읽어 data/site.js를 다시 쓴다.
기준 자료는 data/site.json. lock이 있는 영상은 제목을 자동으로 바꾸지 않는다."""
import datetime as dt, hashlib, html, json, os, re, shutil, subprocess, sys, tempfile, unicodedata, urllib.error, urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pages

ROOT = Path(__file__).resolve().parent
LONG, SERIES = 'UULFqh0Fw6tr4t1eJeBsmzLBUg', 'PLRUdNrKf8sJA'   # 긴 영상 전체 / 예수님의 생애
KINDS = {'.pdf': 'PDF', '.hwp': '한글 파일', '.hwpx': '한글 파일', '.docx': '워드', '.pptx': '파워포인트', '.jpg': '그림', '.jpeg': '그림', '.png': '그림'}
KST = dt.timezone(dt.timedelta(hours=9))
A, Y, M = '{http://www.w3.org/2005/Atom}', '{http://www.youtube.com/xml/schemas/2015}', '{http://search.yahoo.com/mrss/}'

def get(url):
    r = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0', 'Accept-Language': 'ko'})
    with urllib.request.urlopen(r, timeout=20) as f:
        return f.read()

def feed(pid):
    out = []
    for e in ET.fromstring(get('https://www.youtube.com/feeds/videos.xml?playlist_id=' + pid)).findall(A + 'entry'):
        out.append({'id': e.findtext(Y + 'videoId'), 'full': e.findtext(A + 'title') or '', 'date': (e.findtext(A + 'published') or '')[:19] + 'Z',
                    'desc': e.findtext(f'{M}group/{M}description') or ''})
    return out

def series_ids():
    """재생목록 피드는 15개까지만 나와서, 재생목록 화면도 함께 읽는다."""
    ids = {v['id'] for v in feed(SERIES)}
    page = get(f'https://www.youtube.com/playlist?list={SERIES}&hl=ko').decode('utf-8', 'replace')
    m = re.search(r'ytInitialData\s*=\s*(\{.*?\});</script>', page, re.S)
    if m:
        ids |= set(re.findall(r'"(?:videoId|contentId)":"([\w-]{11})"', m[1]))
    return ids

def title_of(full):
    parts = [p.strip() for p in re.split(r'[|｜]', full)]
    ref = re.search(r'([가-힣]+(?:상|하|서|기|음|전|편|언|가|록)?)\s?(\d+(?:[~-]\d+)?)장', ' | '.join(parts[1:]) or full)
    return parts[0], f'{ref[1]} {ref[2]}장' if ref else ''

def frame(vid):
    """제목 글자가 박힌 썸네일 대신 영상 속 장면을 받는다."""
    (ROOT / 'auto').mkdir(exist_ok=True)
    for name in ('maxres2', 'maxres1', 'maxres3', 'maxresdefault', 'hqdefault'):
        try:
            b = get(f'https://i.ytimg.com/vi/{vid}/{name}.jpg')
        except urllib.error.HTTPError:
            continue
        if b[:2] == b'\xff\xd8' and len(b) > 5000:
            (ROOT / 'auto' / f'{vid}.jpg').write_bytes(b)
            return f'auto/{vid}.jpg'
    return ''

def alive(vid):
    try:
        get(f'https://www.youtube.com/oembed?format=json&url=https://www.youtube.com/watch?v={vid}')
    except urllib.error.HTTPError as e:
        return e.code not in (401, 403, 404)      # 비공개·삭제만 숨긴다
    except OSError:
        pass
    return True

def length(vid):
    try:
        m = re.search(r'"lengthSeconds":"(\d+)"', get(f'https://www.youtube.com/watch?v={vid}').decode('utf-8', 'replace'))
        return int(m[1]) if m else 0
    except OSError:
        return 0

def detail(det, f):
    """설명란에서 소개 글, 장면 시각, 성경 본문을 읽는다. 손으로 다듬은 글(hand)은 바꾸지 않는다."""
    d = det.setdefault(f['id'], {})
    if not d.get('dur'):
        d['dur'] = length(f['id'])
    p = pages.parse(f['desc'], d['dur'])
    if p['intro'] and not d.get('hand'): d['intro'] = p['intro']
    if len(p['chapters']) > 2 and not d.get('nochapters') and not d.get('handchapters'): d['chapters'] = p['chapters']
    if p['refs'] and not d.get('handrefs'): d['refs'] = p['refs']
    if p['rel']: d['rel'] = p['rel']
    if p['seen']: d['seen'] = True

def videos(db, det, log):
    new, series, known = feed(LONG), series_ids(), {v['id']: v for v in db['videos']}
    if not new:
        raise RuntimeError('유튜브 목록이 비어 있음')
    for f in sorted(new, key=lambda v: v['date']):
        title, ref = title_of(f['full'])
        detail(det, f)
        v = known.get(f['id'])
        if v:
            v['date'] = f['date']
            if not v.get('lock') and title and v['title'] != title:
                log.append(f"제목 바뀜: {title}"); v['title'] = title
            continue
        v = {'id': f['id'], 'title': title, 'ref': ref, 'date': f['date'], 'img': frame(f['id'])}
        if f['id'] in series or re.search(r'예수님의 생애\s*\d+화', f['full']):
            top = max([x['ep'] for x in db['videos'] if x['kind'] == 'life'] or [0])
            n = re.search(r'예수님의 생애\s*(\d+)화', f['full'])
            v |= {'kind': 'life', 'ep': int(n[1]) if n else top + 1}
        else:
            v |= {'kind': 'story', 'front': True}
        db['videos'].append(v); known[v['id']] = v
        log.append(f"새 영상: {title} ({'%d화' % v['ep'] if v['kind'] == 'life' else '이야기'})")
    for v in db['videos']:
        ok = alive(v['id'])
        if ok == bool(v.get('hide')):
            log.append(('다시 보임: ' if ok else '숨김(비공개·삭제): ') + v['title'])
        v.pop('hide', None)
        if not ok:
            v['hide'] = True

def cover(pdf, log):
    """나눔지 앞면을 작은 사진으로 만든다. 맥에서만 되고, 깃허브에서는 이미 만들어 둔 사진을 쓴다."""
    jpg = ROOT / 'sheet' / (pdf.stem + '.jpg')
    if not jpg.exists() and shutil.which('qlmanage'):
        jpg.parent.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory() as t:
            subprocess.run(['qlmanage', '-t', '-s', '1100', '-o', t, str(pdf)], capture_output=True, timeout=30)
            png = Path(t) / (pdf.name + '.png')
            if png.exists():
                subprocess.run(['sips', '-s', 'format', 'jpeg', '-s', 'formatOptions', '72', '--resampleHeight', '760', str(png), '--out', str(jpg)], capture_output=True, timeout=30)
        if not jpg.exists():
            log.append(f'앞면 사진을 만들지 못함: {pdf.name}')
    return f'sheet/{jpg.name}' if jpg.exists() else ''

def papers(log, old):
    src, out, items = ROOT / '소그룹자료', ROOT / 'files', []
    refs = json.loads((ROOT / 'data/sheets.json').read_text('utf-8'))             # 나눔지마다 함께 읽는 본문
    src.mkdir(exist_ok=True); out.mkdir(exist_ok=True)
    for p in sorted(src.iterdir()):
        if p.name.startswith(('.', '~')) or not p.is_file():
            continue
        name, ext = unicodedata.normalize('NFC', p.stem), p.suffix.lower()
        if ext not in KINDS:
            log.append(f'건너뜀(지원하지 않는 형식): {p.name}'); continue
        m = re.match(r'(\d{4})[-.](\d{1,2})[-.](\d{1,2})[ _.-]*(.+)', name)
        try:
            day = dt.date(int(m[1]), int(m[2]), int(m[3])) if m else None
        except ValueError:
            m = day = None
        body = p.read_bytes()
        if not body:
            log.append(f'건너뜀(빈 파일): {p.name}'); continue
        dst = out / (hashlib.sha256(body).hexdigest()[:16] + ext)
        day = day or dt.date.fromisoformat(old.get(f'files/{dst.name}') or dt.datetime.now(KST).date().isoformat())   # 이름에 날짜가 없으면 처음 올린 날
        if not dst.exists():
            shutil.copyfile(p, dst); log.append(f'새 자료: {name}')
        it = {'title': (m[4] if m else name).replace('_', ' ').strip(), 'date': day.isoformat(), 'type': KINDS[ext], 'size': len(body), 'file': f'files/{dst.name}'}
        s = re.fullmatch(r'(.+?) 나눔지 \((.+?) (\d+)화\)', it['title'])           # 예: 길을 나선 사람 나눔지 (아브라함 1화)
        if s and s[2] in pages.SETS:
            it |= {'name': s[1], 'series': s[2], 'ep': int(s[3]), 'set': pages.SETS[s[2]][0], 'title': f'{s[2]} {s[3]}화 {s[1]} 나눔지'}
            it |= {'ref': refs[s[2]][s[3]]} if s[3] in refs.get(s[2], {}) else {}
            pic = cover(dst, log) if ext == '.pdf' else ''
            it |= {'pic': pic} if pic else {}
        items.append(it)
    keep = {Path(i['file']).name for i in items}
    for f in out.iterdir():                       # 이 프로그램이 만든 사본만 지운다
        if re.fullmatch(r'[0-9a-f]{16}\.\w+', f.name) and f.name not in keep:
            f.unlink(); log.append('폴더에서 빠진 자료 내림')
    for f in (ROOT / 'sheet').glob('*.jpg'):
        if re.fullmatch(r'[0-9a-f]{16}', f.stem) and f'sheet/{f.name}' not in {i.get('pic') for i in items}:
            f.unlink()
    order = list(pages.SETS)
    rest = sorted((i for i in items if 'series' not in i), key=lambda i: (i['date'], i['title']), reverse=True)
    return sorted((i for i in items if 'series' in i), key=lambda i: (order.index(i['series']), i['ep'])) + rest     # 시리즈마다 1화부터

def save(path, text):
    t = path.with_name(path.name + '.tmp'); t.write_text(text, 'utf-8'); os.replace(t, path)

def main():
    src, log, bad = ROOT / 'data' / 'site.json', [], 0
    old = src.read_text('utf-8'); db = json.loads(old)
    dsrc = ROOT / 'data' / 'detail.json'
    dold = dsrc.read_text('utf-8') if dsrc.exists() else '{}'; det = json.loads(dold)
    try:
        videos(db, det, log)
    except Exception as e:                        # 유튜브가 안 되면 지난 목록을 그대로 둔다
        db, det, log, bad = json.loads(old), json.loads(dold), [f'유튜브를 읽지 못해 지난 목록을 유지함: {e}'], 1
    db['papers'] = papers(log, {p['file']: p['date'] for p in db.get('papers', [])})
    save(src, json.dumps(db, ensure_ascii=False, indent=1) + '\n')
    save(dsrc, json.dumps(det, ensure_ascii=False, indent=1) + '\n')
    pub = {'videos': [{**{k: x for k, x in v.items() if k != 'lock'}, 'page': pages.name(v)} for v in db['videos'] if not v.get('hide')], 'papers': db['papers']}
    save(ROOT / 'data' / 'site.js', 'window.BIBRAMA=' + json.dumps(pub, ensure_ascii=False) + ';\n')
    pages.build([v for v in db['videos'] if not v.get('hide')], det, db['papers'], save, log)
    print('\n'.join(log) or '바뀐 것 없음')
    return bad

if __name__ == '__main__':
    sys.exit(main())
