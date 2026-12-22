"""공유 미리보기(OG) 이미지 1200×630 — 캔버스 「OG A」: 초록 바탕 가운데 은은한 빛, 위에 응댕이 얼굴, 아래 흰 워드마크. 글은 넣지 않는다.
대부분의 페이지가 언어별로 한 장을 같이 쓴다 (assets/og/poopiemate-{ko,en}.jpg). 이야기·공지는 따로 (story-{ko,en}.jpg, notice.jpg).
크롬 headless로 그려 JPG로 저장한다.

python3 src/og.py
"""
import subprocess
import tempfile
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
TMP = ROOT / '.cache/og'
FACE = Path.home() / 'Desktop/응가메이트/홈페이지_v3_레이어/응댕이/포즈/얼굴.png'
CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
# 헤드리스 전용 셸이 있으면 그걸로 — 일반 크롬보다 훨씬 빨리 뜬다 (Playwright가 받아 둔 것)
_SHELL = sorted(Path.home().glob('Library/Caches/ms-playwright/chromium_headless_shell-*/chrome-headless-shell-*/chrome-headless-shell'))
SHOT = str(_SHELL[-1]) if _SHELL else CHROME
# 워드마크 폭·위치 — 한국어 500px(위 398), 영어 560px(위 404)
LOGO = {'ko': (500, 398), 'en': (560, 404)}


def html(lang):
    w, top = LOGO[lang]
    a = ROOT / 'assets'
    return f'''<!doctype html><html><head><meta charset="utf-8"><style>
html,body{{margin:0}}
.c{{position:relative;width:1200px;height:630px;overflow:hidden;background:#18955A}}
.glow{{position:absolute;left:50%;top:50%;width:1000px;height:1000px;margin:-500px 0 0 -500px;border-radius:50%;background:radial-gradient(circle,rgba(255,255,255,.15),rgba(255,255,255,0) 60%)}}
.face{{position:absolute;left:50%;top:66px;width:380px;transform:translateX(-50%);filter:drop-shadow(0 22px 36px rgba(6,60,34,.4))}}
.logo{{position:absolute;left:50%;top:{top}px;width:{w}px;transform:translateX(-50%)}}
</style></head><body><div class="c"><span class="glow"></span>
<img class="face" src="file://{FACE}"><img class="logo" src="file://{a}/brand/wordmark-{lang}-white.svg"></div></body></html>'''


# 이야기 — 홈 「응가메이트 이야기」처럼 폴라로이드 두 장을 크림 바탕 가운데에 (지금 우리 집은 웃는 여왕님 사진). 목록 썸네일·글 머리(16:10)와 공유 이미지에 같이 쓴다
STORY_CAP = {'ko': ('분홍이 시절', '우리 집 메로나'), 'en': ('Bunhong days', 'Melona at home')}


def story_html(lang, w, h, zoom):
    a = ROOT / 'assets'
    cap = STORY_CAP[lang]
    fig = lambda name, c, pos: (f'<figure style="{pos}"><img src="file://{a}/img/photo/{name}-900.webp"><figcaption>{c}</figcaption></figure>')
    return f'''<!doctype html><html><head><meta charset="utf-8"><style>
@font-face{{font-family:N;src:url("file://{a}/fonts/NanumSquareNeo-dEb.woff2");font-weight:800}}
html,body{{margin:0}}
.c{{display:grid;place-items:center;width:{w}px;height:{h}px;overflow:hidden;background:#FFF6D6}}
.p{{position:relative;top:14px;width:384px;height:330px;zoom:{zoom}}}
figure{{position:absolute;margin:0;width:196px;padding:10px 10px 0;box-sizing:border-box;background:#FFFFFF;border-radius:8px;box-shadow:0 12px 26px rgba(25,31,40,.18)}}
img{{display:block;width:176px;height:216px;object-fit:cover;object-position:50% 35%;border-radius:4px}}
figcaption{{padding:10px 0 12px;text-align:center;font:800 16px N,sans-serif;color:#4E5968}}
</style></head><body><div class="c"><div class="p">
{fig('kennel', cap[0], 'left:0;top:18px;transform:rotate(-6deg)')}{fig('home-now', cap[1], 'right:0;top:0;transform:rotate(5deg)')}
</div></div></body></html>'''


# 공지 — 앱 공지 상세의 초록 무대(src/render/notice_hero.html)를 같은 초록 바탕 가운데에 크게
def notice_html():
    app = Path.home() / 'project/poopiemate'
    src = (ROOT / 'src/render/notice_hero.html').read_text(encoding='utf-8').replace('APP/', f'file://{app}/')
    return src.replace('html,body{margin:0;background:transparent}',
                       'html,body{margin:0;background:#18955A}body{display:grid;place-items:center;width:1200px;height:630px;overflow:hidden}.card{zoom:3.468}')


def shot(src, png, w, h):
    h_ = TMP / (png.stem + '.html')
    h_.write_text(src, encoding='utf-8')
    for i in range(3):  # 헤드리스 크롬이 가끔 그냥 실패한다 — 두 번 더. 프로필은 매번 새로(같이 쓰면 잠금 때문에 느려진다)
        with tempfile.TemporaryDirectory(prefix='og-chrome-') as prof:
            r = subprocess.run([SHOT] + ([] if SHOT != CHROME else ['--headless=new']) + [ f'--user-data-dir={prof}', '--disable-gpu', '--hide-scrollbars', '--allow-file-access-from-files', '--use-mock-keychain', '--password-store=basic', '--no-first-run', '--disable-extensions', '--disable-sync', '--disable-background-networking', f'--window-size={w},{h}',
                                '--virtual-time-budget=2000', f'--screenshot={png}', f'file://{h_}'], capture_output=True)
        if r.returncode == 0:
            break
    r.check_returncode()
    return Image.open(png).convert('RGB')


def pages():
    out = ROOT / 'assets/og'
    for lang in ('ko', 'en'):
        shot(story_html(lang, 1200, 630, 2.0), TMP / f'story-{lang}.png', 1200, 630).save(out / f'story-{lang}.jpg', quality=88, optimize=True, progressive=True)
        shot(story_html(lang, 1600, 1000, 3.1), TMP / f'story-thumb-{lang}.png', 1600, 1000).save(ROOT / f'assets/img/story-thumb-{lang}.webp', 'WEBP', quality=84, method=6)
        print('og story', lang)
    shot(notice_html(), TMP / 'notice.png', 1200, 630).save(out / 'notice.jpg', quality=88, optimize=True, progressive=True)
    print('og notice')


# ═════════════════════════════════════════════════════════ 페이지별 OG — 응댕이 포즈 + 페이지 제목 (build.py가 남긴 .cache/og/pages.json)
POSES = Path.home() / 'Desktop/응가메이트/홈페이지_v3_레이어/응댕이/포즈'
# 종류별 바탕 · 강조색 · 글자색 — 앱 토큰 색(브랜드 초록, 파스텔 틴트)에서
THEME = {
    'poop': ('#FFF3CC', '#8A5E0A', '#191F28'), 'walk': ('#DDEFFB', '#1E6FA8', '#191F28'), 'tool': ('#18955A', '#FFE27A', '#FFFFFF'),
    'story': ('#FFE9D6', '#B5531F', '#191F28'), 'notice': ('#EDE3FF', '#6B4BC2', '#191F28'), 'brand': ('#18955A', '#FFE27A', '#FFFFFF'),
    'plain': ('#E8F5EE', '#127F4A', '#191F28'),
}


def head_size(head):
    longest = max(len(x) for x in head.split('<br>'))
    if '<br>' in head:
        return 64 if longest <= 14 else 56
    n = len(head)
    return 84 if n <= 9 else 74 if n <= 14 else 64 if n <= 22 else 54 if n <= 40 else 46


def app_copy(p):
    """앱 썸네일 글 — (큰 제목, 부제). 「질문<br>제목」(도구)은 제목이 크게·질문이 부제,
    「…: 덧붙임」으로 잘린 제목은 덧붙임을 부제 앞으로 옮긴다"""
    head, sub = p['head'], p['sub'] or ''
    if '<br>' in head:
        q, title = head.split('<br>', 1)
        return title, q
    if ': ' in head:
        head, rest = head.split(': ', 1)
        sub = f'{rest}, {sub}' if sub else rest
    return head, sub


APP_TITLE_PX = 76


def page_html(p, slug='', app=False, hero=False):
    from og_scenes import stage_html
    a = ROOT / 'assets'
    sc = stage_html(slug, hero)
    full = Path(__file__).resolve().parent / 'art/scenes' / f'{slug.removeprefix("en-")}.png'  # ChatGPT로 그린 장면 한 장(네이버 커버와 같은 그림) — 캔버스 전체에, 오른쪽 아래 기준
    if full.exists() and not app and not hero:  # 글자 없는 히어로는 글 머리와 같은 포즈 하나로(장면 그림은 오른쪽에 치우쳐 있다)
        bg, accent, _ = THEME[p['kind']]
        ground = 'transparent'
        scene = f'<img src="file://{full}" style="position:absolute;inset:0;width:1200px;height:630px;object-fit:cover;object-position:right bottom;z-index:0">'
    elif sc:
        (bg, accent, ground), scene = sc
    else:  # 장면이 없는 페이지는 예전처럼 포즈 하나
        bg, accent, _ = THEME[p['kind']]
        ground = 'rgba(25,31,40,.08)'
        new = Path(__file__).resolve().parent / 'art/poses-new' / f'{p["pose"]}.png'
        scene = f'<img class="it sh" src="file://{new if new.exists() else POSES / (p["pose"] + ".png")}" style="left:930px;bottom:34px;height:420px;transform:translateX(-50%);z-index:5">'
    if hero:  # 무대(x≈930)를 가운데(600)로
        scene = f'<div style="position:absolute;left:-330px;top:0;width:1700px;height:630px">{scene}</div>'
    dark = bg in ('#18955A',)
    fg = '#FFFFFF' if dark else '#191F28'
    mark = f'{a}/brand/wordmark-{p["lang"]}-{"white" if dark else "green"}.svg'
    # 앱 썸네일(가이드 카드·상세 위) — 작은 화면이라 로고·칩 없이 위쪽에 큰 제목 + 부제 두 줄, 오른쪽 장면
    head, app_sub = app_copy(p) if app else (p['head'], p['sub'])
    sub = f'<p class="sub">{app_sub}</p>' if app_sub else ''
    # 앱은 모든 글이 같은 크기(제목 76 · 부제 40) — 글마다 크기가 달라 보이지 않게
    size = APP_TITLE_PX if app else head_size(p['head'])
    if hero:
        text = '<style>.glow{left:150px}.ground{left:160px;right:160px}</style>'
    else:
        text = (f'<div class="t">' + ('' if app else f'<img class="mark" src="file://{mark}">') + '<div class="copy">'
                + ('' if app else f'<span class="chip">{p["chip"]}</span>') + f'<h1>{head}</h1>{sub}</div></div>')
    return f'''<!doctype html><html lang="{p['lang']}"><head><meta charset="utf-8"><style>
@font-face{{font-family:N;src:url("file://{a}/fonts/NanumSquareNeo-dEb.woff2");font-weight:800}}
@font-face{{font-family:N;src:url("file://{a}/fonts/NanumSquareNeo-cBd.woff2");font-weight:700}}
html,body{{margin:0}}
.c{{position:relative;width:1200px;height:630px;overflow:hidden;background:{bg};font-family:N,sans-serif;color:{fg};word-break:keep-all}}
.glow{{position:absolute;left:560px;top:-200px;width:900px;height:900px;border-radius:50%;background:radial-gradient(circle,rgba(255,255,255,{.14 if dark else .6}),rgba(255,255,255,0) 62%)}}
.ground{{position:absolute;left:560px;right:-60px;bottom:-150px;height:260px;border-radius:50%;background:{ground};opacity:{.55 if dark else .5}}}
.t{{position:absolute;left:{64 if app else 76}px;top:{50 if app else 70}px;bottom:{50 if app else 70}px;width:{640 if app else 580 if p['sub'] or len(p['head']) > 9 else 560}px;display:flex;flex-direction:column;z-index:10}}
.mark{{height:{44 if p['lang'] == 'ko' else 32}px;width:auto;align-self:flex-start}}
.copy{{margin-top:auto;margin-bottom:auto;padding-top:{0 if app else 8}px}}
.chip{{display:inline-block;padding:9px 18px;border-radius:999px;background:{'rgba(255,255,255,.16)' if dark else 'rgba(255,255,255,.88)'};color:{accent if not dark else '#FFFFFF'};font-size:24px;font-weight:800}}
h1{{text-wrap:{'pretty' if app else 'balance'};margin:{0 if app else 22}px 0 0;font-size:{size}px;line-height:1.24;font-weight:800;letter-spacing:-.035em}}
.sub{{text-wrap:pretty;margin:{22 if app else 20}px 0 0;font-size:{40 if app else 30}px;line-height:1.4;font-weight:700;color:{'rgba(255,255,255,.86)' if dark else '#4E5968'};letter-spacing:-.02em;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}}
.it{{position:absolute;width:auto}}
.sh{{filter:drop-shadow(0 18px 26px rgba(6,40,24,{.3 if dark else .14}))}}
.fl{{filter:drop-shadow(0 10px 14px rgba(25,31,40,.16))}}
.ic{{border-radius:34px;box-shadow:0 18px 36px rgba(6,40,24,.35)}}
.ph{{position:absolute;margin:0;padding:12px 12px 0;box-sizing:border-box;background:#FFFFFF;border-radius:10px;box-shadow:0 18px 36px rgba(25,31,40,.2)}}
.ph img{{display:block;width:100%;aspect-ratio:4/5;object-fit:cover;object-position:50% 35%;border-radius:5px}}
.ph figcaption{{padding:12px 0 14px;text-align:center;font-size:20px;font-weight:800;color:#4E5968}}
.ph:not(:has(figcaption)){{padding-bottom:12px}}
</style></head><body><div class="c"><span class="glow"></span><span class="ground"></span>
{text}
{scene}</div></body></html>'''


def page_ogs(only=None):
    """바뀐 페이지만 다시 그린다 — 그린 내용은 .cache/og/done.json에 기억. 네 장씩 같이 그린다."""
    import hashlib, json, threading
    from concurrent.futures import ThreadPoolExecutor
    specs = json.loads((TMP / 'pages.json').read_text(encoding='utf-8'))
    done_f = TMP / 'done.json'
    done = json.loads(done_f.read_text()) if done_f.exists() else {}
    out = ROOT / 'assets/og/p'
    out.mkdir(parents=True, exist_ok=True)
    lock = threading.Lock()

    def one(slug, src, h):
        shot(src, TMP / f'p-{slug}.png', 1200, 630).save(out / f'{slug}.jpg', quality=86, optimize=True, progressive=True)
        with lock:  # 중간에 멈춰도 그린 것과 기록이 어긋나지 않게 한 장마다
            done[slug] = h
            done_f.write_text(json.dumps(done, indent=1))
            print('og', slug, flush=True)

    hout = ROOT / 'assets/og/h'  # 글자 없는 히어로 그림 — 가이드 글의 공유 이미지(제목은 og:title이 말한다)
    hout.mkdir(parents=True, exist_ok=True)

    def one_hero(slug, src, h):
        shot(src, TMP / f'h-{slug}.png', 1200, 630).save(hout / f'{slug}.jpg', quality=86, optimize=True, progressive=True)
        with lock:
            done['h:' + slug] = h
            done_f.write_text(json.dumps(done, indent=1))
            print('og hero', slug, flush=True)

    jobs, hjobs = [], []
    for slug, p in specs.items():
        if only and slug not in only:
            continue
        src = page_html(p, slug)
        h = hashlib.sha1(src.encode()).hexdigest()
        if done.get(slug) != h or not (out / f'{slug}.jpg').exists():
            jobs.append((slug, src, h))
        if p.get('hero'):
            src = page_html(p, slug, hero=True)
            h = hashlib.sha1(src.encode()).hexdigest()
            if done.get('h:' + slug) != h or not (hout / f'{slug}.jpg').exists():
                hjobs.append((slug, src, h))
    with ThreadPoolExecutor(4) as ex:
        for f in [ex.submit(one_hero, *j) for j in hjobs]:
            f.result()
    with ThreadPoolExecutor(4) as ex:
        for f in [ex.submit(one, *j) for j in jobs]:
            f.result()
    # 더는 없는 페이지의 이미지는 지운다
    scenes = {x.stem for x in (Path(__file__).resolve().parent / 'art/scenes').glob('*.png')}
    for f in out.glob('*.jpg'):
        if f.stem not in specs and f.stem.removeprefix('en-') not in scenes:  # 예약 글(아직 안 연 글)의 이미지는 남긴다
            f.unlink()


def main():
    TMP.mkdir(parents=True, exist_ok=True)
    out = ROOT / 'assets/og'
    out.mkdir(parents=True, exist_ok=True)
    for lang in ('ko', 'en'):
        h = TMP / f'og-{lang}.html'
        h.write_text(html(lang), encoding='utf-8')
        png = TMP / f'og-{lang}.png'
        subprocess.run([CHROME, '--headless=new', '--disable-gpu', '--hide-scrollbars', '--allow-file-access-from-files', '--window-size=1200,630',
                        '--virtual-time-budget=2000', f'--screenshot={png}', f'file://{h}'], check=True, capture_output=True)
        img = Image.open(png).convert('RGB')
        img.save(out / f'poopiemate-{lang}.jpg', quality=88, optimize=True, progressive=True)
        # 예전 주소로 공유된 링크도 새 이미지를 보게
        img.save(ROOT / f'assets/og-image-{lang}.jpg', quality=88, optimize=True, progressive=True)
        print('og', lang)
    pages()
    page_ogs()


def app_guide_thumbs(slugs, out):
    """앱 가이드 썸네일 — 홈페이지 공유 이미지와 같은 장면, 제목만 크게(로고·칩·부제 없음). out/<slug|en-slug>.jpg"""
    import json
    from concurrent.futures import ThreadPoolExecutor
    specs = json.loads((TMP / 'pages.json').read_text(encoding='utf-8'))
    out.mkdir(parents=True, exist_ok=True)
    keys = [k for s in slugs for k in (s, f'en-{s}') if k in specs]

    def one(k):
        shot(page_html(specs[k], k, app=True), TMP / f'app-{k}.png', 1200, 630).save(out / f'{k}.jpg', quality=84, optimize=True, progressive=True)
        print('app thumb', k, flush=True)
    with ThreadPoolExecutor(4) as ex:
        for f in [ex.submit(one, k) for k in keys]:
            f.result()
    return keys


if __name__ == '__main__':
    import sys
    if sys.argv[1:] == ['app-guides']:  # 앱 가이드 썸네일: python3 src/og.py app-guides → output/app-guides/
        from build import GUIDE_CARDS
        TMP.mkdir(parents=True, exist_ok=True)
        app_guide_thumbs(list(GUIDE_CARDS), ROOT / 'output/app-guides')
    elif sys.argv[1:] == ['pages']:  # 페이지별 OG만: python3 src/og.py pages
        TMP.mkdir(parents=True, exist_ok=True)
        page_ogs()
    else:
        main()
