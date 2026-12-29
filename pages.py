"""회차, 이야기, 성전, 자료실, 소개 화면을 만든다. update.py가 부른다.
위쪽 메뉴와 맨 아래는 index.html의 것을 그대로 가져다 쓴다."""
import html, json, os, re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LIST = 'PLRUdNrKf8sJA'
MARK = '<!-- update.py가 만든 화면 -->'
OUT = 'target="_blank" rel="noopener"'
PLAY = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 3.5v17l15-8.5z"/></svg>'
e = lambda s: html.escape(str(s or ''), quote=True)

# ── 유튜브 설명란 읽기 ──
SKIP = re.compile(r'https?://|구독|좋아요|댓글|믿음 고백|믿음 선포|#\S|AI')

def parse(desc, dur=0):
    lines = [l.strip() for l in (desc or '').replace('\r', '').split('\n')]
    head = next((re.sub(r'^\W+', '', l) for l in lines if len(l) > 15), '')
    ch, first = [], None
    for i, l in enumerate(lines):
        m = re.match(r'^\(?((?:\d{1,2}:)?\d{1,2}:\d{2})\)?\s*[-–—]?\s*(.+)$', l)
        if not m:
            continue
        first = i if first is None else first
        t = 0
        for x in m[1].split(':'):
            t = t * 60 + int(x)
        name = re.sub(r'^(\[Intro\]|인트로:|오프닝:)\s*', '', re.sub(r'\s+', ' ', m[2].strip()))
        if head and head[:20] in name:                    # 설명란 첫 문단이 잘못 붙은 줄
            name = name[:name.index(head[:20])].strip()
        if name and (not ch or t > ch[-1][0]) and (not dur or t < dur):
            ch.append([t, name])
    ch = [c for c in ch if '예고' not in c[1]]
    intro = ''
    keep = [re.sub(r'^[^\w"\'“‘]+', '', l) for l in lines[:first if first is not None else 12]]
    keep = [l for l in keep if l and not SKIP.search(l) and not re.match(r'^(챕터|타임|영상 타임|본문|성경 본문|목격자의 이야기는)', l)
            and not re.fullmatch(r'[가-힣]+ ?\d+:\d[\d–~-]*( · 개역\S*)?', l)]
    for s in re.findall(r'[^.?!]+(?:[.?!]+["”]?|$)', ' '.join(keep)):
        if intro and len(intro) + len(s) > 220:
            break
        intro += s
    refs = []
    for i, l in enumerate(lines):
        if re.search(r'^\W*(함께 읽을 |성경 )?(본문|성경)\W*$', l):
            for r in lines[i + 1:i + 9]:
                if not r or r[0] in '▶📌🔔#👉🎬':
                    if refs:
                        break
                    continue
                refs += [re.sub(r'\s*\(.*\)$', '', x).strip(' -·') for x in re.split(r'\s[·/]\s|\s*/\s*', r) if x.strip(' -·')]
            break
    rel = re.search(r'전체 이야기[^\n]*\n\s*https://youtu\.be/([\w-]{11})', desc or '')
    return {'intro': intro.strip(), 'chapters': ch, 'refs': refs[:12], 'rel': rel[1] if rel else '', 'seen': '목격자의 이야기는' in (desc or '')}

# ── 공통 ──
def name(v):
    return f"life-{v['ep']}.html" if v['kind'] == 'life' else f"story-{v['id']}.html"

def yt(v, t=0):
    return f"https://www.youtube.com/watch?v={v['id']}" + (f'&list={LIST}' if v['kind'] == 'life' else '') + (f'&t={t}s' if t else '')

def mins(s):
    if not s: return ''
    m = max(1, round(s / 60))
    return f'{m // 60}시간 {m % 60}분' if m >= 60 else f'{m}분'

def clock(t):
    return f'{t // 3600}:{t % 3600 // 60:02d}:{t % 60:02d}' if t >= 3600 else f'{t // 60}:{t % 60:02d}'

def img(v, y=40, lazy=True):
    return f'<img src="{e(v["img"])}" alt=""{" loading=lazy" if lazy else ""} style="object-position:{e(v.get("x", "50%"))} {y}%">' if v.get('img') else ''

def shell(file, title, desc, body, nav=''):
    home = (ROOT / 'index.html').read_text('utf-8')
    menu = re.search(r'<nav.*?</nav>', home, re.S)[0].replace('href="#top"', 'href="index.html"')
    end = re.search(r'<div class="end">.*?</footer></div>', home, re.S)[0]
    if nav:
        menu = menu.replace(f'href="{nav}"', f'href="{nav}" aria-current="page"')
    end = end.replace(f'<a href="{file}">', f'<a href="{file}" aria-current="page">')
    font = re.search(r'<link rel="stylesheet" href="https://cdn[^>]*>', home)[0]
    return f'''<!DOCTYPE html>
{MARK}
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title>
<meta name="claude:search" content="성경 드라마 유튜브 채널 비브라마 홈페이지의 {e(title)} 화면.">
<meta name="description" content="{e(desc[:150])}">
{font}
<link rel="stylesheet" href="style.css"></head><body>
{menu}
<main>{body}</main>
{end}
<script src="page.js"></script></body></html>
'''

def tile(v, big=False, d=None, tag='h3'):
    sub = f"{v['ep']}화, {v.get('ref')}" if v['kind'] == 'life' and v.get('ref') else f"{v['ep']}화" if v['kind'] == 'life' else v.get('ref')
    if big:
        return f'<a class="big" href="{name(v)}"><div class="pic">{img(v, lazy=False)}</div><div><h2>{e(v["title"])}</h2><p>{e(sub)}</p></div></a>'
    return f'<a href="{name(v)}"><div class="pic">{img(v)}</div><{tag}>{e(v["title"])}</{tag}><p>{e(sub)}</p></a>'

# ── 나눔지 안내: 회차·이야기 화면에서 '유튜브에서 보기' 바로 아래에 나온다 ──
save = lambda p: f'href="{e(p["file"])}" download="{e(p["title"] + os.path.splitext(p["file"])[1])}"'
FULL = {'x6eOvayuAGM': ('예수님의 생애', 1, 4), 'KfYXp8vEbZw': ('아브라함', 1, 99), '0j3CQJhWYXQ': ('이삭과 야곱', 1, 99), 'GkX-KkAE-gQ': ('요셉', 1, 99)}   # 전편마다 이어지는 나눔지

def sheet(v, rel, papers):
    """회차는 그 화의 나눔지, 짧은 이야기는 이어지는 본편의 나눔지, 전편은 시리즈 나눔지를 보여 준다."""
    pics = lambda ps: ''.join(f'<img src="{e(p["pic"])}" alt="" loading="lazy">' for p in ps if p.get('pic'))
    if v['id'] in FULL:
        s, a, b = FULL[v['id']]
        ps = [p for p in papers if p.get('series') == s and a <= p['ep'] <= b]
        if not ps:
            return ''
        more = f'group.html#{SETS[s][0]}'
        text = f'<p>{e(s)} {ps[0]["ep"]}~{ps[-1]["ep"]}화 소그룹 나눔지 {len(ps)}편입니다. A4 앞뒤 한 장씩이고, 가입 없이 무료로 받습니다.</p><div class="jump"><a class="pill" href="{more}">나눔지 {len(ps)}편 보기</a></div>'
        return f'<section class="give"><a class="pics fan" href="{more}" tabindex="-1" aria-hidden="true">{pics(ps[:3])}</a><div><h2>이 이야기로 모임하기</h2>{text}</div></section>'
    ep = v if v['kind'] == 'life' else rel if rel and rel['kind'] == 'life' else None
    p = ep and next((p for p in papers if p.get('series') == '예수님의 생애' and p['ep'] == ep['ep']), None)
    if not p:
        return ''
    return f'''<section class="give one"><a class="pics" {save(p)} tabindex="-1" aria-hidden="true">{pics([p])}</a><div><h2>이 이야기로 모임하기</h2>
<p><b>소그룹 나눔지 「{e(p["name"])}」</b><br>{e(p.get("ref"))}<br>A4 앞뒤 한 장, 가입 없이 무료</p><div class="jump"><a class="pill" {save(p)}>{DOWN}나눔지 받기</a><a class="more" href="group.html">다른 나눔지</a></div></div></section>'''

# ── 화면들 ──
def watch(v, d, sibs, by, papers=()):
    life = v['kind'] == 'life'
    up = ('life.html', f"예수님의 생애 {v['ep']}화") if life else ('stories.html', '창세기 인물 전편' if v['kind'] == 'film' else '한 편으로 만나는 이야기')
    media = (f'<video src="{e(v["clip"])}" poster="{e(v["img"])}" muted loop playsinline data-play style="object-position:{e(v.get("x", "50%"))} 50%"></video>'
             if v.get('clip') else img(v, 40, False))
    length = mins(d.get('dur'))
    left = ''
    if d.get('intro'):
        left += f'<h2>어떤 이야기인가요</h2><p class="txtb">{e(d["intro"])}</p>'
    if d.get('seen'):
        left += '<p class="note">목격자의 이야기는 성경 본문과 역사 자료를 바탕으로 한 상상 재구성입니다.</p>'
    refs = d.get('refs') or ([re.sub(r',.*', '', v['ref'])] if re.search(r'\d장', v.get('ref', '')) else [])
    if refs:
        left += '<h2>함께 읽을 성경</h2><ul class="refs">' + ''.join(f'<li>{e(r)}</li>' for r in refs) + '</ul>'
    rel = by.get(d.get('rel'))
    if rel:
        left += f'<h2>이 장면의 전체 이야기</h2><a class="more" href="{name(rel)}">{e(rel["title"])}</a>'
    left += f'<h2>이 이야기 나누기</h2><p class="txtb">보면서 떠오른 생각이나 궁금한 점을 유튜브 댓글로 남겨 주세요.</p><div class="jump"><a class="pill soft" href="{e(yt(v))}" {OUT}>유튜브 댓글로 나누기</a></div>'
    right = ''
    if len(d.get('chapters') or []) > 2:
        right = '<h2>장면별로 보기</h2><ol class="ch">' + ''.join(f'<li><a href="{e(yt(v, t))}" {OUT}><span>{clock(t)}</span>{e(n)}</a></li>' for t, n in d['chapters']) + '</ol>'
    i = sibs.index(v)
    near = [(sibs[i - 1], '이전 화' if life else '이전 이야기')] if i else []
    near += [(sibs[i + 1], '다음 화' if life else '다음 이야기')] if i + 1 < len(sibs) else []
    pn = ''.join(f'<a href="{name(n)}"><div>{img(n)}</div><div><p>{t}</p><h3>{e(n["title"])}</h3></div></a>' for n, t in near)
    body = f'''<section class="page"><div class="top"><a class="up" href="{up[0]}">{e(up[1])}</a><h1>{e(v["title"])}</h1></div>
<a class="stage" href="{e(yt(v))}" {OUT} aria-label="{e(v["title"])}, 유튜브에서 보기">{media}<span class="pill">{PLAY}유튜브에서 보기{", " + length if length else ""}</span></a>
{sheet(v, rel, papers)}<div class="two"><div>{left}</div><div>{right}</div></div></section>
{f'<section class="sec"><div class="pn">{pn}</div></section>' if pn else ''}'''
    return shell(name(v), f"{v['title']} | 비브라마", d.get('intro') or v['title'], body, 'life.html' if life else 'stories.html')

def life_page(life):
    new = life[-1]
    body = f'''<section class="page"><div class="top"><h1>예수님의 생애</h1><p class="lead">탄생부터 차례로 따라가는 드라마입니다. 처음이시면 1화부터 보세요.</p><div class="jump"><a class="pill" href="{name(life[0])}">1화부터 보기</a><a class="pill soft" href="{name(new)}">최신 {new["ep"]}화</a></div></div>
<div class="wall">{"".join(tile(v) for v in life)}</div></section>'''
    return shell('life.html', '예수님의 생애 모든 회차 | 비브라마', '예수님의 생애를 1화부터 차례로 볼 수 있습니다.', body, 'life.html')

def stories_page(tale, films):
    body = f'''<section class="page"><div class="top"><h1>한 편으로 만나는 이야기</h1><p class="lead">앞 이야기를 몰라도 바로 볼 수 있는 이야기들입니다.</p></div>
<div class="wall">{tile(tale[0], True)}{"".join(tile(v) for v in tale[1:])}</div></section>
<section class="sec"><div class="head"><h2>창세기 인물 전편</h2></div><div class="wall">{"".join(tile(v) for v in films)}</div></section>'''
    return shell('stories.html', '한 편으로 만나는 성경 이야기 | 비브라마', '크리스마스, 동방박사, 노아의 홍수처럼 한 편으로 끝나는 성경 이야기와 창세기 인물 전편.', body, 'stories.html')

TEMPLES = [
 ('성막', 'tabernacle', '이스라엘이 광야를 지나는 동안 옮겨 다니며 세운 천막 성소입니다.',
  [('100 × 50규빗', '뜰의 크기, 출애굽기 27:18'), ('널판 48장', '금을 입혀 세운 벽, 출애굽기 26:15-29'), ('놋받침 60개', '울타리 기둥마다 하나씩, 출애굽기 27:10-17')],
  [('광야 한가운데의 성막', '출애굽기 40장'), ('뜰로 들어가는 문', '출애굽기 27:16'), ('번제단 너머로 보이는 성막', '출애굽기 27:1-8'), ('물두멍과 성막 문', '출애굽기 30:17-21'), ('겹겹이 덮은 지붕', '출애굽기 26:1-14'), ('성소 안의 등잔대와 떡상', '출애굽기 26:35'), ('지성소의 언약궤', '출애굽기 25:10-22'), ('세마포 울타리', '출애굽기 27:9-19')], ''),
 ('솔로몬 성전', 'solomon', '예루살렘에 처음 세운 돌 성전입니다.',
  [('60 × 20 × 30규빗', '성전 안의 길이, 너비, 높이, 열왕기상 6:2'), ('18규빗', '두 놋기둥 야긴과 보아스의 높이, 열왕기상 7:15'), ('소 열둘', '놋바다를 받친 놋소, 열왕기상 7:25')],
  [('하늘에서 본 성전과 뜰', '열왕기상 6장'), ('놋제단 너머로 보이는 성전', '열왕기상 8:22'), ('두 기둥, 야긴과 보아스', '열왕기상 7:15-22'), ('놋바다와 열두 소', '열왕기상 7:23-26'), ('물두멍 받침과 옆 다락', '열왕기상 7:27-39'), ('금을 입힌 성소 안', '열왕기상 6:20-22'), ('지성소의 두 그룹', '열왕기상 6:23-28'), ('안뜰 문으로 들어가며', '열왕기상 6:36')], ''),
 ('스룹바벨 성전', 'zerubbabel', '바벨론에서 돌아온 사람들이 폐허 위에 다시 지은 성전입니다. 남은 기록이 매우 적어 모습은 대부분 추정입니다.',
  [('제단이 먼저', '성전 기초를 놓기 전에 쌓았다, 에스라 3:2-6'), ('통곡과 함성', '기초를 놓던 날, 에스라 3:12-13'), ('다리오 왕 6년', '성전을 완공한 해, 에스라 6:15')],
  [('폐허에 다시 쌓은 제단', '에스라 3:1-6'), ('새로 놓은 기초', '에스라 3:10-13'), ('풀이 자란 멈춘 공사장', '에스라 4:24'), ('다시 올라가는 벽', '에스라 5:1-8'), ('완공된 성전', '에스라 6:14-18'), ('무너진 성읍 속의 성전', '느헤미야 1:3'), ('등잔대가 있는 성소', ''), ('언약궤가 없는 지성소', '')], ''),
 ('헤롯 성전', 'herod', '예수님이 오가신 성전입니다. 치수는 유대 문헌 미쉬나의 기록을 따랐습니다.',
  [('100규빗', '성소의 길이와 앞면 너비, 높이, 미쉬나 미돗 4:6-7'), ('계단 15단', '여인의 뜰에서 안뜰로, 미쉬나 미돗 2:5'), ('46년', '사람들이 말한 공사 기간, 요한복음 2:20')],
  [('여인의 뜰 위에서 본 성소', '마가복음 12:41-44'), ('감람산에서 본 성전산', '마가복음 13:3'), ('올려다본 성소', '마가복음 13:1'), ('제단 너머의 성소 문', '누가복음 1:8-10'), ('니카노르 문으로 오르는 계단', '누가복음 2:22-35'), ('솔로몬 행각', '요한복음 10:23'), ('성전 꼭대기에서 내려다본 골짜기', '마태복음 4:5'), ('하늘에서 본 성전 전체', '마가복음 11:15')], '8,5,1'),
]

# 성막 물건: 바로 가기 이름, 이름, 그림 속 자리(x, y), 이름표 자리(x, y), 쓰임, [(항목, 내용)]. 자리는 가로 1600, 세로 80~820으로 자른 temple/plan.jpg의 값
# 사진은 temple/i{번호}.jpg, 영상은 temple/i{번호}.mp4. 본문은 개역개정으로 확인하고, 구절 전문은 싣지 않고 장절만 적는다
THINGS = [
 ('gate', '울타리와 문', (1488, 440), (1390, 250), '거룩한 뜰과 바깥 진영을 나누었습니다. 기둥 예순 개에 흰 세마포를 걸어 둘렀고, 문은 동쪽에 하나만 냈습니다. 제물을 가져온 사람은 이 문으로 들어왔습니다.',
  [('쓰는 사람', '제물을 가져온 사람과 제사장'), ('크기', '뜰 100 × 50규빗, 울타리 높이 5규빗, 문 너비 20규빗'), ('본문', '출애굽기 27:9-19, 레위기 1:3'), ('추정', '기둥의 재질, 문에 수놓은 무늬')]),
 ('altar', '번제단', (1172, 450), (1172, 610), '제물을 불에 태워 하나님께 드리던 제단입니다. 제물을 가져온 사람이 짐승의 머리에 손을 얹고 직접 잡았습니다. 제사장은 그 피를 제단 둘레에 뿌리고 제물을 불 위에 올렸습니다.',
  [('언제', '날마다 아침과 저녁에 어린 양 한 마리씩, 그리고 사람들이 제물을 가져올 때마다. 불은 꺼뜨리지 않았습니다.'), ('크기', '가로세로 5규빗, 높이 3규빗. 나무에 놋을 입혔습니다.'), ('본문', '출애굽기 27:1-8, 29:38-39, 레위기 1:3-9, 6:13'), ('추정', '놋그물의 짜임, 뿔의 생김새')]),
 ('laver', '물두멍', (950, 486), (950, 610), '제사장이 손과 발을 씻던 놋 대야입니다. 씻지 않고 들어가면 죽는다고 했습니다. 성막 문에서 일하던 여인들의 놋거울로 만들었습니다.',
  [('언제', '제사장이 성막에 들어갈 때와 제단에 가까이 갈 때'), ('크기', '기록이 없습니다.'), ('본문', '출애굽기 30:17-21, 38:8'), ('추정', '크기와 모양 모두')]),
 ('cover', '널판과 덮개', (770, 378), (842, 245), '성막의 벽과 지붕입니다. 금을 입힌 널판 마흔여덟 장을 은 받침에 끼워 벽을 세우고, 천과 가죽을 네 겹으로 덮었습니다. 길을 떠날 때는 걷어서 옮겼습니다.',
  [('쓰는 사람', '레위 사람들. 게르손 자손이 천과 덮개를, 므라리 자손이 널판과 받침을 맡았습니다.'), ('크기', '널판 높이 10규빗, 너비 1.5규빗'), ('본문', '출애굽기 26:1-30, 민수기 4:24-32'), ('추정', '지붕의 모양, 맨 위 가죽의 종류(번역이 갈립니다)')]),
 ('lampstand', '등잔대', (612, 494), (706, 610), '창이 없는 성소를 밝히던 등불입니다. 순금 한 달란트를 두드려 한 덩이로 만들었고 등잔은 일곱입니다. 백성이 가져온 감람기름으로 불을 켰습니다.',
  [('언제', '저녁부터 아침까지 제사장이 보살폈습니다.'), ('크기', '금 한 달란트, 약 30kg대. 높이는 기록이 없습니다.'), ('본문', '출애굽기 25:31-40, 27:20-21'), ('추정', '높이, 받침의 모양')]),
 ('table', '떡을 차리는 상', (614, 404), (622, 245), '떡 열두 개를 여섯씩 두 줄로 차려 두던 상입니다. 이 떡을 진설병이라고 부릅니다. 레위기는 이 떡이 이스라엘 자손을 위한 것이며 영원한 언약이라고 말합니다.',
  [('언제', '안식일마다 새 떡으로 바꾸었습니다. 물린 떡은 제사장들이 거룩한 곳에서 먹었습니다.'), ('크기', '길이 2규빗, 너비 1규빗, 높이 1.5규빗. 금을 입혔습니다.'), ('본문', '출애굽기 25:23-30, 레위기 24:5-9'), ('추정', '떡을 쌓은 모양(해석이 갈립니다)')]),
 ('incense', '분향단', (549, 452), (566, 610), '휘장 바로 앞에서 향을 피우던 작은 금 제단입니다. 이 위에서는 번제를 드리지 않았습니다. 시편과 요한계시록은 향을 기도에 견줍니다.',
  [('언제', '아침에 등불을 손질할 때와 저녁에 등불을 켤 때. 한 해에 한 번은 뿔에 속죄제의 피를 발랐습니다.'), ('크기', '가로세로 1규빗, 높이 2규빗'), ('본문', '출애굽기 30:1-10, 시편 141:2, 요한계시록 5:8'), ('추정', '향을 담은 모습')]),
 ('veil', '휘장', (518, 388), (446, 245), '성소와 지성소를 나누던 천입니다. 날개 달린 그룹을 수놓았습니다. 훗날 예수님이 숨을 거두실 때 성전의 휘장이 위로부터 아래까지 찢어졌습니다.',
  [('쓰는 사람', '대제사장만 한 해에 하루, 대속죄일에 이 안으로 들어갔습니다.'), ('크기', '두께와 무게는 기록이 없습니다.'), ('본문', '출애굽기 26:31-33, 레위기 16:2, 마태복음 27:51'), ('추정', '수놓은 그룹의 모습')]),
 ('ark', '언약궤와 속죄소', (452, 452), (368, 610), '십계명 돌판을 넣어 둔 상자입니다. 뚜껑을 속죄소라고 부릅니다. 하나님은 속죄소 위, 두 그룹 사이에서 모세를 만나 말씀하겠다고 하셨습니다.',
  [('언제', '대속죄일에 대제사장이 향 연기로 속죄소를 가리고 피를 뿌렸습니다.'), ('크기', '길이 2.5규빗, 너비와 높이 1.5규빗. 안팎을 금으로 쌌습니다.'), ('본문', '출애굽기 25:10-22, 레위기 16:12-15, 히브리서 9:4'), ('추정', '그룹의 생김새')]),
]
# 네 성전 비교. 칸 순서는 ROWS와 같다. (내용, 근거)
ROWS = ('지은 때', '지은 까닭', '재료', '안의 크기', '성소의 기구', '지성소', '그 뒤')
COMPARE = {
 'tabernacle': [('모세 때, 광야에서', '출애굽기 40:17'), ('광야를 지나는 백성 가운데 하나님이 계실 곳으로 지었습니다. 구름이 떠오르면 길을 떠났으니 걷어서 옮길 수 있는 천막으로 만들었습니다.', '출애굽기 25:8, 40:36-37'), ('금을 입힌 널판, 천과 가죽', '출애굽기 26장'), ('길이 30규빗, 너비 약 10규빗', '널판의 수와 크기로 셈한 값'), ('등잔대 하나, 상 하나, 분향단', '출애굽기 40:22-27'), ('언약궤', '출애굽기 40:20-21'), ('솔로몬 성전이 서자 궤와 회막과 기구를 성전으로 메어 올렸습니다.', '열왕기상 8:4')],
 'solomon': [('솔로몬 왕 4년에 시작해 7년 동안', '열왕기상 6:1, 38'), ('백성이 땅에 자리를 잡고 왕국이 선 뒤입니다. 다윗은 자기는 백향목 궁에 사는데 하나님의 궤는 휘장 가운데 있다고 했고, 아들 솔로몬이 성전을 지었습니다.', '사무엘하 7:2, 열왕기상 5-6장'), ('다듬은 돌, 백향목, 금', '열왕기상 5:17, 6:15-22'), ('길이 60규빗, 너비 20규빗, 높이 30규빗. 길이와 너비가 성막의 두 배쯤입니다.', '열왕기상 6:2'), ('등잔대 열, 상 열, 금 제단', '역대하 4:7-8, 19'), ('언약궤와 날개를 편 큰 그룹 둘', '열왕기상 6:23-28, 8:6'), ('바벨론 군대가 불태웠습니다.', '열왕기하 25:8-9')],
 'zerubbabel': [('바벨론에서 돌아온 뒤. 다리오 왕 6년에 완공', '에스라 6:15'), ('불탄 성전의 자리에 포로에서 돌아온 사람들이 다시 지었습니다. 첫 성전을 보았던 노인들은 새로 놓은 기초 앞에서 통곡했습니다.', '에스라 1:3, 3:12, 학개 2:3'), ('큰 돌과 나무', '에스라 5:8, 6:4'), ('기록이 없습니다.', '왕의 조서에는 높이와 너비 60규빗, 에스라 6:3'), ('금 제단, 등잔대, 상', '약 350년 뒤의 기록, 마카베오상 1:21-22'), ('언약궤가 없었습니다.', '유대 문헌 미쉬나 요마 5:2'), ('헤롯이 이 성전을 크게 고쳐 지었습니다.', '요세푸스 유대 고대사 15권')],
 'herod': [('주전 20년 무렵부터', '요세푸스 유대 고대사 15.380'), ('헤롯 왕이 자기 이름을 오래 남길 일로 여겨 성전을 새로 짓고, 둘레의 뜰을 두 배로 넓혔습니다. 예수님이 오가신 성전입니다.', '요세푸스 유대 고대사 15.380, 유대 전쟁사 1.401'), ('희고 단단한 큰 돌, 금', '요세푸스 유대 고대사 15.392, 유대 전쟁사 5.222'), ('성소 40규빗, 지성소 20규빗, 너비 20규빗', '미쉬나 미돗 4:6-7'), ('등잔대 하나, 상 하나, 분향단', '요세푸스 유대 전쟁사 5.216'), ('아무것도 없었습니다.', '요세푸스 유대 전쟁사 5.219'), ('주후 70년 로마 군대와 싸우던 때에 불타 무너졌습니다.', '요세푸스 유대 전쟁사 6권')],
}

def things():
    """위에서 본 성막 그림과 물건 아홉 가지 설명. 그림의 이름이나 단추를 누르면 그 물건 설명이 나온다."""
    pin = ''.join(f'<button type="button" style="left:{lx / 16:.2f}%;top:{(ly - 80) / 7.4:.2f}%" aria-controls="{k}" aria-pressed="{"true" if n == 1 else "false"}">{t}</button>' for n, (k, t, _, (lx, ly), _, _) in enumerate(THINGS, 1))
    line = ''.join(f'<path d="M{lx} {ly}L{x} {y}"/><circle cx="{x}" cy="{y}" r="7"/>' for _, _, (x, y), (lx, ly), _, _ in THINGS)
    line = ''.join(f'<g{" class=on" if n == 1 else ""}>{g}</g>' for n, g in enumerate(re.findall(r'<path.*?<circle.*?/>', line), 1))
    pick = ''.join(f'<button type="button" aria-controls="{k}" aria-pressed="{"true" if n == 1 else "false"}">{t}</button>' for n, (k, t, *_) in enumerate(THINGS, 1))
    clip = lambda n: f'<video src="temple/i{n}.mp4" muted playsinline preload="none" aria-hidden="true"></video>' if (ROOT / f'temple/i{n}.mp4').exists() else ''
    item = ''.join(f'''<article id="{k}"><div class="shot"><img src="temple/i{n}.jpg" alt="3D로 되살린 {e(t)}" loading="lazy">{clip(n)}</div><div><h3>{t}</h3><p>{use}</p><dl>{"".join(f"<div><dt>{a}</dt><dd>{b}</dd></div>" for a, b in rows)}</dl></div></article>''' for n, (k, t, _, _, use, rows) in enumerate(THINGS, 1))
    return f'''<section class="sec things" id="things"><div class="head"><div><h2>성막의 물건은 무엇에 썼을까</h2><p>지붕을 걷고 위에서 본 성막입니다. 오른쪽이 문이 있는 동쪽입니다. 이름을 누르면 쓰임을 볼 수 있습니다.</p></div><div class="arr"><button type="button" aria-label="앞 물건"><svg viewBox="0 0 24 24"><path d="M14.5 5.5 8 12l6.5 6.5"/></svg></button><button type="button" aria-label="다음 물건"><svg viewBox="0 0 24 24"><path d="M9.5 5.5 16 12l-6.5 6.5"/></svg></button></div></div>
<div class="plan"><img src="temple/plan.jpg" alt="위에서 본 성막. 동쪽 문 안쪽으로 번제단과 물두멍이 있고, 서쪽 천막 안에 상, 등잔대, 분향단, 휘장, 언약궤가 있다" loading="lazy"><svg viewBox="0 80 1600 740" aria-hidden="true">{line}</svg>{pin}</div>
<div class="pick">{pick}</div>{item}</section>'''

def compare():
    col = ''
    for n, (t, key, *_) in enumerate(TEMPLES, 1):
        rows = ''.join(f'<div><dt>{r}</dt><dd>{a}<small>{b}</small></dd></div>' for r, (a, b) in zip(ROWS, COMPARE[key], strict=True))
        col += f'<div class="col"><a href="#{key}"><img src="temple/{n}-1.jpg" alt="" loading="lazy"><h3>{t}</h3></a><dl>{rows}</dl></div>'
    return f'''<section class="sec" id="compare"><div class="head"><div><h2>성막과 세 성전은 왜 서로 달랐을까</h2><p>지을 때 백성의 형편이 저마다 달랐습니다. 광야를 걷던 때, 왕국이 선 때, 포로에서 돌아온 때, 로마의 다스림을 받던 때입니다. 뜰의 제단을 지나 성소로, 휘장 너머 지성소로 이어지는 순서는 네 곳이 같습니다.</p></div></div><div class="cmp">{col}</div></section>'''

def temple_page(life):
    eps, body = {str(v['ep']): v for v in life}, ''
    # temple/tour-{n}.mp4는 여덟 장면을 이은 60초 영상. k번째 장면은 7.5*(k-1)초에 시작한다
    film = lambda n, t: f'<video src="temple/tour-{n}.mp4" muted loop playsinline preload="none" aria-label="{e(t)} 여덟 장면을 이은 영상"></video><button type="button" class="hold">재생</button>' if (ROOT / f'temple/tour-{n}.mp4').exists() else ''
    for n, (t, key, line, facts, shots, rel) in enumerate(TEMPLES, 1):
        th = ''.join(f'<button type="button" data-src="temple/{n}-{k}.jpg" data-t="{e(a)}" data-r="{e(b)}" aria-label="{e(a)}"{" class=on aria-pressed=true" if k == 1 else " aria-pressed=false"}><img src="temple/s{n}-{k}.jpg" alt="" loading="lazy"></button>' for k, (a, b) in enumerate(shots, 1))
        links = [eps[i] for i in rel.split(',') if i in eps]
        more = ('<div class="sec" style="padding-inline:0;padding-top:clamp(40px,5vw,70px)"><div class="head"><h2 style="font-size:clamp(23px,1.9vw,28px)">이 성전이 나오는 회차</h2></div><div class="wall">' + ''.join(tile(v) for v in links) + '</div></div>') if links else ''
        body += f'''<section class="sec tb" id="{key}"><div class="head"><div><h2>{t}</h2><p>{line}</p></div></div>
<div class="shot"><img src="temple/{n}-1.jpg" alt="{e(t)}, {e(shots[0][0])}" loading="lazy">{film(n, t)}</div><div class="cap"><h3>{e(shots[0][0])}</h3><span>{e(shots[0][1])}</span></div><div class="th">{th}</div>
<dl class="fact">{"".join(f"<div><dt>{a}</dt><dd>{b}</dd></div>" for a, b in facts)}</dl>{more}</section>'''
        if n == 1:
            body += things()
    body += compare()
    links = [(x[1], x[0]) for x in TEMPLES]
    links[1:1] = [('things', '성막 물건의 쓰임')]
    jump = ''.join(f'<a class="pill soft" href="#{k}">{t}</a>' for k, t in links + [('compare', '한눈에 비교')])
    body = f'''<section class="page"><div class="top"><h1>성막과 성전 안으로</h1><p class="lead">성경과 옛 문헌의 기록으로 되살린 3D 영상입니다. 기록이 없는 부분은 추정으로 채웠습니다. 1규빗은 약 0.45~0.52미터입니다. 성전마다 여덟 장면이 이어서 나오고, 작은 그림을 누르면 그 장면부터 볼 수 있습니다.</p><div class="jump">{jump}</div></div>
<div class="stage low"><video src="temple/gate.mp4" poster="temple/gate.jpg" muted loop playsinline data-play></video></div></section>{body}'''
    return shell('temple.html', '성막의 구조와 성막 물건의 쓰임, 성전 비교 | 비브라마', '성막의 번제단, 물두멍, 등잔대, 떡상, 분향단, 언약궤를 무엇에 썼는지, 성막과 솔로몬, 스룹바벨, 헤롯 성전이 왜 달랐는지 3D 영상으로 알아봅니다.', body, 'temple.html')

def size(n):
    return f'{max(1, round(n / 1024))}KB' if n < 1048576 else f'{n / 1048576:.1f}MB'

# 나눔지 묶음: 이름 → (바로 가기 이름, 사진, 사진 자리). 자료실에는 이 순서로 나온다.
# 새 시리즈는 여기에 한 줄 더하고, 파일 이름을 '제목 나눔지 (시리즈 N화).pdf'로 넣는다
SETS = {'예수님의 생애': ('jesus', 'v2/e8.jpg', '64%'), '아브라함': ('abraham', 'v5/n-abraham.jpg', '50%'),
        '이삭과 야곱': ('jacob', 'v5/n-jacob.jpg', '50%'), '요셉': ('joseph', 'v5/n-joseph.jpg', '50%')}
DOWN = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 4v11m-5-4.5 5 5 5-5M5 20h14"/></svg>'

def group_page(papers, short):
    jump, sets = '', ''
    for s, (key, pic, x) in SETS.items():
        ps = [p for p in papers if p.get('series') == s]
        if not ps:
            continue
        jump += f'<a class="pill soft" href="#{key}">{e(s)}&nbsp;<span>{len(ps)}</span></a>'
        rows = ''.join(f'<li><a {save(p)}><span>{p["ep"]}화</span><div><h3>{e(p["name"])}</h3><p>{e(p.get("ref"))}</p></div>{DOWN}</a></li>' for p in ps)
        sets += f'<div class="set" id="{key}"><div><div class="pic"><img src="{pic}" alt="" style="object-position:{x} 40%"></div><h2>{e(s)}</h2><p>나눔지 {len(ps)}편</p></div><ol>{rows}</ol></div>'
    rest = ''
    for p in (p for p in papers if not p.get('series')):
        y, m, d = p['date'].split('-')
        rest += f'<a {save(p)}><h3>{e(p["title"])}</h3><span>{y}년 {int(m)}월 {int(d)}일, {p["type"]} {size(p["size"])}</span></a>'
    if rest:
        rest = f'<section class="sec"><div class="box" style="grid-template-columns:minmax(0,1fr)"><div>{"<h2>그 밖의 자료</h2>" if sets else ""}<div class="list">{rest}</div></div></div></section>'
    none = '' if papers else '<p class="none">첫 자료를 준비하고 있습니다.</p>'
    lead = '가입 없이 누구나 내려받을 수 있습니다.' + ('<br>나눔지는 모두 A4 앞뒤 한 장이고, 제목을 누르면 받아집니다.' if sets else ' 제목을 누르면 받아집니다.' if papers else '')
    more = f'<section class="sec"><div class="head"><h2>모임에서 함께 보기 좋은 짧은 영상</h2></div><div class="wall">{"".join(tile(v) for v in short)}</div></section>' if short else ''
    body = f'''<section class="page"><div class="top"><h1>구역·소그룹 나눔지</h1><p class="lead">{lead}</p>{f'<div class="jump">{jump}</div>' if jump else ''}</div>{sets}{none}</section>
{rest}<section class="sec"><div class="box"><div><h2>자료 요청·질문</h2><p>모임에 필요한 자료나 궁금한 점을 이메일로 보내 주세요.</p></div><div style="align-self:center"><a class="mail" href="mailto:bibrama1004@gmail.com?subject=%EC%9E%90%EB%A3%8C%20%EC%9A%94%EC%B2%AD">bibrama1004@gmail.com</a></div></div></section>{more}'''
    have = ', '.join(s for s in SETS if any(p.get('series') == s for p in papers))
    return shell('group.html', '구역·소그룹 나눔지 무료 내려받기 | 비브라마', f'{have + " " if have else ""}소그룹 나눔지를 가입 없이 무료로 내려받습니다. 구역과 소그룹 모임에서 인쇄해 바로 쓸 수 있습니다.', body, 'group.html')

def about_page(life, tale, films):
    full = next((v for v in tale if v['id'] == 'x6eOvayuAGM'), None)
    ways = [(name(life[0]), '차례로 보고 싶다면', f'예수님의 생애 1화부터 지금 {life[-1]["ep"]}화까지 이어집니다.')]
    if full:
        ways.append((name(full), '한 번에 보고 싶다면', '예수님 탄생 이야기 전편, 53분입니다.'))
    ways += [('stories.html', '궁금한 것부터 보고 싶다면', '크리스마스, 동방박사, 노아의 홍수 이야기를 한 편씩 볼 수 있습니다.'), ('temple.html', '그때 그 장소가 궁금하다면', '성막과 세 성전을 3D 영상으로 둘러봅니다.')]
    hero = next((v for v in life if v['ep'] == 7), life[0])
    media = f'<video src="{e(hero["clip"])}" poster="{e(hero["img"])}" muted loop playsinline data-play></video>' if hero.get('clip') else img(hero, 40, False)
    body = f'''<section class="page"><div class="top"><h1>성경의 그날을<br>드라마로 봅니다</h1><p class="lead">비브라마는 성경 장면을 드라마로 보여 드리고, 그때 그곳의 배경까지 함께 알려 드리는 유튜브 채널입니다.</p></div><div class="stage">{media}</div>
<div class="two"><div><h2>이렇게 만듭니다</h2><p class="txtb">그림과 영상, 목소리는 AI로 만들고, 기획과 대본, 해석, 편집은 제작자가 직접 합니다. 성경 구절은 6화까지 개역한글, 7화부터 개역개정을 따릅니다.</p><h2>새 영상</h2><p class="txtb">예수님의 생애는 금요일 저녁에 새 화가 올라옵니다.</p></div>
<div><h2>처음 오셨다면</h2><ul class="howto">{"".join(f'<li><a href="{a}"><h3>{b}</h3><p>{c}</p></a></li>' for a, b, c in ways)}</ul></div></div></section>
<section class="sec"><div class="box"><div><h2>문의</h2><p>영상 제안이나 자료 문의를 보내 주세요.</p></div><div style="align-self:center"><a class="mail" href="mailto:bibrama1004@gmail.com">bibrama1004@gmail.com</a></div></div></section>'''
    return shell('about.html', '채널 소개 | 비브라마', '성경 장면을 드라마로 보고 그때 그곳의 배경까지 함께 만나는 유튜브 채널, 비브라마를 소개합니다.', body)

def build(vs, det, papers, write, log):
    life = sorted((v for v in vs if v['kind'] == 'life'), key=lambda v: v['ep'])
    tale = sorted((v for v in vs if v['kind'] == 'story'), key=lambda v: v['date'], reverse=True)
    films = [v for v in vs if v['kind'] == 'film']
    by, out = {v['id']: v for v in vs}, {}
    for group in (life, tale, films):
        for v in group:
            out[name(v)] = watch(v, det.get(v['id'], {}), group, by, papers)
    short = [v for v in tale if 0 < det.get(v['id'], {}).get('dur', 0) <= 660][:3]
    out |= {'life.html': life_page(life), 'stories.html': stories_page(tale, films), 'temple.html': temple_page(life),
            'group.html': group_page(papers, short), 'about.html': about_page(life, tale, films)}
    for f, t in out.items():
        p = ROOT / f
        if not p.exists() and re.match(r'(life|story)-', f):
            log.append(f'소개 화면 만듦: {f}')
        if not p.exists() or p.read_text('utf-8') != t:
            write(p, t)
    for p in [*ROOT.glob('life-*.html'), *ROOT.glob('story-*.html')]:      # 이 프로그램이 만든 화면만 내린다
        if p.name not in out and MARK in p.read_text('utf-8')[:200]:
            p.unlink(); log.append(f'소개 화면 내림: {p.name}')
