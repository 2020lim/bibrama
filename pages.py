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
    jump = ''.join(f'<a class="pill soft" href="#{x[1]}">{x[0]}</a>' for x in TEMPLES)
    body = f'''<section class="page"><div class="top"><h1>성막과 성전 안으로</h1><p class="lead">성경과 옛 문헌의 기록으로 되살린 3D 영상입니다. 기록이 없는 부분은 추정으로 채웠습니다. 1규빗은 약 0.45~0.52미터입니다. 성전마다 여덟 장면이 이어서 나오고, 작은 그림을 누르면 그 장면부터 볼 수 있습니다.</p><div class="jump">{jump}</div></div>
<div class="stage low"><video src="temple/gate.mp4" poster="temple/gate.jpg" muted loop playsinline data-play></video></div></section>{body}'''
    return shell('temple.html', '성막과 성전 3D | 비브라마', '성막, 솔로몬 성전, 스룹바벨 성전, 헤롯 성전을 3D 영상 32장면으로 둘러봅니다.', body, 'temple.html')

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
