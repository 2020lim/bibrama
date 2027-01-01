#!/usr/bin/env python3
"""인터넷에 올릴 파일만 _site 폴더에 모은다. 주소와 검색 등록 번호는 data/config.json에서 읽는다."""
import hashlib, html, json, os, re, shutil, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / '_site'
e = lambda s: html.escape(s, quote=True)
# 방문 통계(Microsoft Clarity). data/config.json의 clarity 번호를 지우면 코드와 안내 문구가 함께 빠진다. 실제 주소에서만 기록한다
# 운영자 기기 빼기: 주소 뒤에 ?skip=on 을 붙여 한 번 열면 그 브라우저의 방문은 세지 않고, ?skip=off 로 되돌린다
STAT = """<script>(function(k,m,s,t){try{if(m)m[1]=="on"?localStorage.setItem(k,"1"):localStorage.removeItem(k);s=localStorage.getItem(k)}catch(e){t="저장하지 못했습니다. 시크릿 창이 아닌 보통 창에서 다시 열어 주세요."}if(m)addEventListener("load",function(){setTimeout(function(){alert(t||(s?"이제 이 브라우저로 들어온 방문은 통계에서 빠집니다.":"이제 이 브라우저로 들어온 방문도 통계에 넣습니다."))},300)});if(s||!/(^|\\.)DOMAIN$/.test(location.hostname))return;(function(c,l,a,r,i,t,y){c[a]=c[a]||function(){(c[a].q=c[a].q||[]).push(arguments)};t=l.createElement(r);t.async=1;t.src="https://www.clarity.ms/tag/"+i;y=l.getElementsByTagName(r)[0];y.parentNode.insertBefore(t,y)})(window,document,"clarity","script","NUMBER")})("bibrama-skip",/[?&]skip=(on|off)(&|$)/.exec(location.search));</script>"""
NOTE = '<p class="stat">더 나은 홈페이지를 만들기 위해 Microsoft Clarity로 방문 기록(본 화면, 누른 곳, 기기 종류)을 쿠키와 함께 모읍니다. <a href="https://privacy.microsoft.com/ko-kr/privacystatement" target="_blank" rel="noopener">Microsoft 개인정보처리방침</a></p>'

def fresh(h):
    """모양·동작 파일 주소에 내용 번호를 붙인다. 내용이 바뀌면 방문자의 브라우저가 옛 파일을 쓰지 않고 바로 새로 받는다."""
    for f in ('style.css', 'page.js', 'data/site.js'):
        n = hashlib.sha256((ROOT / f).read_bytes()).hexdigest()[:8]
        h = re.sub(rf'((?:href|src)="/?{re.escape(f)})"', rf'\1?v={n}"', h)
    return h

def main():
    cfg = json.loads((ROOT / 'data/config.json').read_text('utf-8'))
    dom = cfg.get('domain', '').strip().lower()
    if dom and not re.fullmatch(r'(?:[a-z0-9-]+\.)+[a-z]{2,}', dom):
        sys.exit(f'주소 형식이 잘못됨: {dom}')
    base = f'https://{dom}/' if dom else ''
    stat = cfg.get('clarity', '').strip()
    if stat and not re.fullmatch(r'[a-z0-9]{6,20}', stat):
        sys.exit(f'방문 통계 번호 형식이 잘못됨: {stat}')
    stat = STAT.replace('DOMAIN', dom.replace('.', '\\.')).replace('NUMBER', stat) if stat and dom else ''
    pages = sorted(p.name for p in ROOT.glob('*.html'))
    put, text = {}, (ROOT / 'data/site.js').read_text('utf-8') + (ROOT / 'style.css').read_text('utf-8')
    for f in pages:
        h = (ROOT / f).read_text('utf-8'); text += h
        title = html.unescape(re.search(r'<title>(.*?)</title>', h)[1])
        desc = html.unescape(re.search(r'<meta name="description" content="([^"]*)"', h)[1])
        still = re.search(r'<a class="stage".*?(?:poster|src)="([^"]+\.jpg)"', h, re.S)
        pic = still[1] if still else 'icon/share.jpg'
        url = base + ('' if f == 'index.html' else f)
        head = ['<link rel="icon" href="icon/symbol-48.png" sizes="48x48" type="image/png">', '<link rel="icon" href="icon/symbol-192.png" sizes="192x192" type="image/png">', '<link rel="apple-touch-icon" href="icon/symbol-180.png">',
                '<meta property="og:type" content="website">', '<meta property="og:site_name" content="비브라마">', '<meta property="og:locale" content="ko_KR">',
                f'<meta property="og:title" content="{e(title)}">', f'<meta property="og:description" content="{e(desc)}">', '<meta name="twitter:card" content="summary_large_image">']
        if base:
            head += [f'<link rel="canonical" href="{e(url)}">', f'<meta property="og:url" content="{e(url)}">', f'<meta property="og:image" content="{e(base + pic)}">']
        if f == 'index.html':
            head += [f'<meta name="google-site-verification" content="{e(cfg["google"])}">'] if cfg.get('google') else []
            head += [f'<meta name="naver-site-verification" content="{e(cfg["naver"])}">'] if cfg.get('naver') else []
        if stat:
            if h.count('</footer></div>') != 1:
                sys.exit(f'방문 통계 안내를 넣을 바닥글이 없음: {f}')
            head += [stat]; h = h.replace('</footer></div>', f'</footer>{NOTE}</div>')
        h = re.sub(r'<meta name="claude:search"[^>]*>\n?', '', h)
        put[f] = fresh(h.replace('</head>', '\n'.join(head) + '\n</head>', 1)).encode()
    lost = re.search(r'<nav.*?</nav>', put['index.html'].decode(), re.S)[0].replace('href="#top"', 'href="/"').replace('href="', 'href="/').replace('href="//"', 'href="/"').replace('href="/https', 'href="https')
    put['404.html'] = fresh(f'''<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>없는 화면입니다 | 비브라마</title><meta name="robots" content="noindex">
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/pretendard@1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css"><link rel="stylesheet" href="/style.css"></head><body>{lost}
<main class="page"><h1>찾으시는 화면이 없습니다</h1><p class="lead">주소가 바뀌었거나 내려간 화면입니다.</p><div class="jump"><a class="pill" href="/">처음으로</a><a class="pill soft" href="/life.html">모든 회차</a></div></main></body></html>''').encode()
    put['robots.txt'] = ('User-agent: *\nAllow: /\n' + (f'Sitemap: {base}sitemap.xml\n' if base else '')).encode()
    if base:
        put['sitemap.xml'] = ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            + ''.join(f'<url><loc>{e(base + ("" if f == "index.html" else f))}</loc></url>\n' for f in pages) + '</urlset>\n').encode()
        put['CNAME'] = (dom + '\n').encode()
    for f in ('style.css', 'page.js', 'data/site.js'):
        put[f] = (ROOT / f).read_bytes()
    put['favicon.ico'] = (ROOT / 'icon/favicon.ico').read_bytes()          # 주소 맨 앞에서 심볼을 찾는 브라우저와 404 화면용
    for d in ('v2', 'v3', 'v5', 'thumb', 'temple', 'auto', 'files', 'icon', 'sheet'):
        for p in sorted((ROOT / d).glob('*')) if (ROOT / d).exists() else []:
            rel = f'{d}/{p.name}'
            if p.name.startswith('.') or not p.is_file():
                continue
            if d in ('temple', 'thumb', 'icon', 'files', 'auto') and p.name not in ('hero.jpg', 'hero.mp4') or rel in text:
                put[rel] = p.read_bytes()
    need = set()
    for f in pages:
        need |= {re.split('[#?]', html.unescape(x))[0] for x in re.findall(r'(?:src|href|poster|data-src)="([^"$]+)"', put[f].decode()) if not re.match(r'https?:|mailto:|#', x)}
    miss = sorted(x for x in need if x and x not in put)
    if miss:
        sys.exit(f'없는 파일을 가리킴: {miss}')
    OUT.mkdir(exist_ok=True)
    for k, b in put.items():
        p = OUT / k; p.parent.mkdir(parents=True, exist_ok=True)
        if not p.exists() or p.read_bytes() != b:
            p.write_bytes(b)
    for p in [x for x in OUT.rglob('*') if x.is_file()]:          # 이 프로그램이 전에 만든 파일 중 남은 것
        if str(p.relative_to(OUT)) not in put:
            p.unlink()
    print(f'{len(put)}개 파일, {sum(map(len, put.values())) / 1048576:.1f}MB, 주소 {base or "(아직 없음)"}')

if __name__ == '__main__':
    main()
