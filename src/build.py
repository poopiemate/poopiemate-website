import json
"""응가메이트 웹사이트 빌드 — 한국어(/)·영어(/en/) 페이지를 같은 틀로 만든다.

python3 src/build.py          # 페이지 HTML + sitemap.xml
에셋 준비는 src/prepare_assets.py, OG 이미지는 src/og.py.
"""
import html as html_mod, json, re, subprocess
from html import escape
from pathlib import Path
from PIL import Image

import tools
import guide_doc

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / 'src'
SITE = 'https://poopiemate.com'
ASSET_V = '201'  # css·js 캐시 갱신용 — 바꿀 때마다 올린다

# 한국어 페이지는 한국 스토어, 영어 페이지는 나라를 고정하지 않은 링크 (PC 브라우저는 나라 없는 App Store 링크를 미국 스토어로 연다)
APPSTORE = {'ko': 'https://apps.apple.com/kr/app/%EC%9D%91%EA%B0%80%EB%A9%94%EC%9D%B4%ED%8A%B8/id6781981502', 'en': 'https://apps.apple.com/app/id6781981502'}
PLAY = {'ko': 'https://play.google.com/store/apps/details?id=com.pixelberry.poopiemate&hl=ko', 'en': 'https://play.google.com/store/apps/details?id=com.pixelberry.poopiemate&hl=en'}
SNS = {
    'youtube': ('YouTube', 'https://www.youtube.com/@poopiemate'),
    'instagram': ('Instagram', {'ko': 'https://www.instagram.com/poopiemate_kr', 'en': 'https://www.instagram.com/poopiemate'}),
    'threads': ('Threads', 'https://www.threads.com/@poopiemate_kr'),  # 통합 브랜드전략(12-15) — TikTok·LinkedIn은 전략 채널이 아니라 뺐다
    'naverblog': ('네이버 블로그', {'ko': 'https://blog.naver.com/poopiemate', 'en': None}),  # 한국어 페이지만 — 네이버 검색의 주력 채널(11-11)
    'kakao': ('카카오톡 채널', {'ko': 'https://pf.kakao.com/_cypWX', 'en': None}),  # 한국어 페이지만 — Daum 검색등록 채널 소유 확인용으로 메인 화면에 노출
    'email': ('Email', 'mailto:poopiemate@pixelberry.io'),
}
EMAIL = 'poopiemate@pixelberry.io'

# 홈페이지 방문 통계 — 앱과 같은 PostHog 프로젝트. 쿠키 없이(localStorage) 페이지뷰만 세고, 자동 클릭 수집·세션 녹화는 끈다
POSTHOG_KEY = 'phc_vCXzLCCFmhfLTks3Cn4ZNK99JiPnmcwByxnnhCApaVt7'
POSTHOG = ('<script>\n'
           + '!function(t,e){var o,n,p,r;e.__SV||(window.posthog=e,e._i=[],e.init=function(i,s,a){function g(t,e){var o=e.split(".");2==o.length&&(t=t[o[0]],e=o[1]),t[e]=function(){t.push([e].concat(Array.prototype.slice.call(arguments,0)))}}(p=t.createElement("script")).type="text/javascript",p.crossOrigin="anonymous",p.async=!0,p.src=s.api_host.replace(".i.posthog.com","-assets.i.posthog.com")+"/static/array.js",(r=t.getElementsByTagName("script")[0]).parentNode.insertBefore(p,r);var u=e;for(void 0!==a?u=e[a]=[]:a="posthog",u.people=u.people||[],u.toString=function(t){var e="posthog";return"posthog"!==a&&(e+="."+a),t||(e+=" (stub)"),e},u.people.toString=function(){return u.toString(1)+".people (stub)"},o="init capture register register_once unregister opt_out_capturing has_opted_out_capturing opt_in_capturing reset isFeatureEnabled onFeatureFlags getFeatureFlag getFeatureFlagPayload reloadFeatureFlags group updateEarlyAccessFeatureEnrollment getEarlyAccessFeatures on onSessionId getSurveys getActiveMatchingSurveys renderSurvey canRenderSurvey identify setPersonProperties alias get_distinct_id get_property getSessionId getSessionReplayUrl".split(" "),n=0;n<o.length;n++)g(u,o[n]);e._i.push([i,s,a])},e.__SV=1)}(document,window.posthog||[]);' + '\n'
           + "posthog.init('" + POSTHOG_KEY + "',{api_host:'https://us.i.posthog.com',persistence:'localStorage',autocapture:false,capture_pageleave:true,disable_session_recording:true,disable_surveys:true,person_profiles:'never'});\n"
           + '</script>\n')
# 유튜브 채널 @poopiemate에 올라간 영상
YT = {
    'service_long': {'ko': 'cnmU1xI7sSg', 'en': 'xiX6nDBh7yE'},
}


def icon(name, cls=''):
    s = (SRC / f'icons/{name}.svg').read_text()
    s = re.sub(r'<title>.*?</title>', '', s)
    s = s.replace('<svg ', f'<svg aria-hidden="true" focusable="false" fill="currentColor" {f"class={chr(34)}{cls}{chr(34)} " if cls else ""}', 1).replace(' role="img"', '')
    return s


CHEV = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m{d}"/></svg>'
ARROW_R = CHEV.replace('m{d}', 'M5 12h14M13 6l6 6-6 6')
CHEV_L = CHEV.replace('m{d}', 'M15 18l-6-6 6-6')
CHEV_R = CHEV.replace('m{d}', 'M9 18l6-6-6-6')
SHARE_ICON = CHEV.replace('m{d}', 'M12 15V3M7 8l5-5 5 5M5 13v6a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2v-6')
EXT_ICON = CHEV.replace('m{d}', 'M15 3h6v6M10 14 21 3M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6')
CHEV_D = CHEV.replace('m{d}', 'M6 9l6 6 6-6')
PLAY_ICON = '<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M8 5.14v13.72a1 1 0 0 0 1.52.85l10.6-6.86a1 1 0 0 0 0-1.7L9.52 4.29A1 1 0 0 0 8 5.14Z"/></svg>'
MENU_ICON = '<svg viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" aria-hidden="true"><path d="M4 7h16M4 12h16M4 17h16"/></svg>'
CLOSE_ICON = '<svg viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" aria-hidden="true"><path d="M6 6l12 12M18 6 6 18"/></svg>'
PRETENDARD = ('<link rel="preconnect" href="https://cdn.jsdelivr.net" crossorigin>\n'
              '<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css">')
GPLAY = ('<svg viewBox="0 0 27 30" aria-hidden="true"><mask id="gpm"><path d="M2.6 4.42 L 21.65 15 L 2.6 25.58 Z" fill="#fff" stroke="#fff" stroke-width="5.2" stroke-linejoin="round"/></mask>'
         '<g mask="url(#gpm)"><path d="M0 0 L 16.4 15 L 0 30 Z" fill="#4285F4"/><path d="M0 0 L 20.6 11.1 L 16.4 15 Z" fill="#34A853"/>'
         '<path d="M0 30 L 20.6 18.9 L 16.4 15 Z" fill="#EA4335"/><path d="M20.6 11.1 L 27 15 L 20.6 18.9 L 16.4 15 Z" fill="#FBBC04"/></g></svg>')
ANDROID = ('<svg class="ic-android" viewBox="0 0 24 24" aria-hidden="true"><path d="M5.6 5.2 8 9.4M18.4 5.2 16 9.4" fill="none" stroke="#3DDC84" stroke-width="1.5" stroke-linecap="round"/>'
           '<path d="M1 19.5a11 11 0 0 1 22 0Z" fill="#3DDC84"/><circle cx="7.3" cy="14.6" r="1.25" fill="#fff"/><circle cx="16.7" cy="14.6" r="1.25" fill="#fff"/></svg>')

# ── 공통 문구
T = {
    'ko': {
        'name': '응가메이트', 'nav': [('story', '이야기'), ('guide', '가이드'), ('notice', '공지사항')], 'cta': '무료로 시작하기', 'cta_short': '무료로 시작하기',
        'menu': '메뉴 열기', 'close': '메뉴 닫기', 'skip': '본문으로 건너뛰기', 'get': '무료로 시작하기', 'lang_label': '언어',
        'f_links': [('고객 지원', '/support/'), ('개인정보 처리방침', '/privacy/'), ('이용약관', '/terms/'), ('위치기반서비스 이용약관', '/location-terms/'), ('오픈소스 라이선스', '/licenses/')],
        'operator': f'운영 픽셀베리 · 문의 <a href="mailto:{EMAIL}">{EMAIL}</a> · 카카오톡 채널 <a href="{SNS["kakao"][1]["ko"]}" target="_blank" rel="noopener">응가메이트 (pf.kakao.com/_cypWX)</a>', 'copy': '© 2026 픽셀베리 · 응가메이트',
        'play': '영상 재생', 'more': '자세히 보기', 'back': '목록으로', 'share': '공유하기', 'copied': '링크를 복사했어요', 'next': '다음 글', 'read': '이야기 읽기',
    },
    'en': {
        'name': 'POOPIEMATE', 'nav': [('story', 'Stories'), ('guide', 'Guides'), ('notice', 'Notices')], 'cta': 'Start free', 'cta_short': 'Start free',
        'menu': 'Open menu', 'close': 'Close menu', 'skip': 'Skip to content', 'get': 'Download on the', 'lang_label': 'Language',
        'f_links': [('Support', '/en/support/'), ('Privacy Policy', '/en/privacy/'), ('Terms of Service', '/en/terms/'), ('Location Terms', '/en/location-terms/'), ('Open-source licenses', '/en/licenses/')],
        'operator': f'Operated by Pixelberry · <a href="mailto:{EMAIL}">{EMAIL}</a>', 'copy': '© 2026 Pixelberry · POOPIEMATE',
        'play': 'Play video', 'more': 'Learn more', 'back': 'Back to list', 'share': 'Share', 'copied': 'Link copied', 'next': 'Next story', 'read': 'Read the story',
    },
}
# 페이지 키 → (한국어 경로, 영어 경로)
PATHS = {
    'home': ('/', '/en/'), 'how': ('/how-it-works/', '/en/how-it-works/'), 'story': ('/story/', '/en/story/'),
    'why': ('/story/why-i-built-poopiemate/', '/en/story/why-i-built-poopiemate/'),
    'solo': ('/story/developer-to-solo-builder/', '/en/story/developer-to-solo-builder/'), 'guide': ('/guide/', '/en/guide/'), 'notice': ('/notice/', '/en/notice/'),
    'privacy': ('/privacy/', '/en/privacy/'), 'terms': ('/terms/', '/en/terms/'), 'location': ('/location-terms/', '/en/location-terms/'), 'support': ('/support/', '/en/support/'), 'licenses': ('/licenses/', '/en/licenses/'),
}


def url(key, lang):
    return PATHS[key][0 if lang == 'ko' else 1]



def stores(lang, cls=''):
    t = T[lang]
    return (f'<div class="stores {cls}">'
            f'<a class="store" href="{APPSTORE[lang]}" rel="noopener">{icon("apple")}<span><small>{t["get"]}</small><b>App Store</b></span></a>'
            f'<a class="store" href="{PLAY[lang]}" rel="noopener">{GPLAY}<span><small>{"무료로 시작하기" if lang == "ko" else "Get it on"}</small><b>Google Play</b></span></a></div>')


def sns_links(lang):
    out = []
    for key, (label, href) in SNS.items():
        h = href[lang] if isinstance(href, dict) else href
        if h is None:
            continue
        if key == 'email':
            label = f'{"이메일" if lang == "ko" else "Email"} {EMAIL}'
        out.append(f'<a href="{h}"{"" if key == "email" else " target=" + chr(34) + "_blank" + chr(34) + " rel=" + chr(34) + "noopener" + chr(34)} aria-label="{label}">{icon(key)}</a>')
    return '<div class="sns">' + ''.join(out) + '</div>'


def org_ld(lang):
    """운영사 — 이메일과 모든 SNS를 sameAs로 묶어 검색엔진·AI가 같은 브랜드로 알아보게."""
    return {'@type': 'Organization', 'name': '응가메이트' if lang == 'ko' else 'POOPIEMATE', 'alternateName': ['PoopieMate', 'POOPIEMATE', 'Poopie Mate', '응가메이트', '픽셀베리', 'Pixelberry'],
            'url': SITE, 'logo': f'{SITE}/assets/icons/apple-touch-icon.png', 'email': EMAIL,
            'contactPoint': {'@type': 'ContactPoint', 'contactType': 'customer support', 'email': EMAIL, 'availableLanguage': ['ko', 'en']},
            'sameAs': [SNS['youtube'][1], SNS['instagram'][1]['ko'], SNS['instagram'][1]['en'], SNS['threads'][1], SNS['kakao'][1]['ko'], SNS['naverblog'][1]['ko']]}


def author_ld(lang):
    """글쓴이 — 가이드·이야기 모두 진(Jin). 검색엔진·AI가 누가 썼는지 보고 출처를 고른다(E-E-A-T)"""
    return {'@type': 'Person', 'name': 'Jin', 'url': f'{SITE}{"" if lang == "ko" else "/en"}/story/why-i-built-poopiemate/',
            'jobTitle': '메로나 보호자 · 응가메이트를 만든 사람' if lang == 'ko' else 'Melona’s owner, maker of POOPIEMATE',
            'worksFor': {'@type': 'Organization', 'name': '응가메이트' if lang == 'ko' else 'POOPIEMATE', 'url': SITE}}


TODAY = __import__('datetime').date.today().isoformat()


def git_date(*paths):
    """파일들이 마지막으로 바뀐 날 — 커밋 안 된 변경이 있으면 오늘. 사이트맵 lastmod·글 dateModified에 쓴다"""
    rel = [str(Path(p).relative_to(ROOT)) for p in paths if Path(p).exists()]
    if not rel:
        return TODAY
    dirty = subprocess.run(['git', 'status', '--porcelain', '--', *rel], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    if dirty:
        return TODAY
    out = subprocess.run(['git', 'log', '-1', '--format=%cs', '--', *rel], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    return out or TODAY


def guide_modified(slug, lang):
    """가이드 글 내용이 마지막으로 바뀐 날 — 그 언어의 원고(json) 기준, 처음 올린 날보다 앞이면 올린 날"""
    src = SRC / f'legacy/guides/{"en/" if lang == "en" else ""}{slug}.json'
    return max(git_date(src), guide_date(slug))


def lang_links(lang, ko_path, en_path, cls):
    return (f'<a href="{ko_path}" hreflang="ko" lang="ko"{" aria-current=" + chr(34) + "true" + chr(34) if lang == "ko" else ""}>한국어</a>'
            f'{"<i></i>" if cls == "gnb" else ""}'
            f'<a href="{en_path}" hreflang="en" lang="en"{" aria-current=" + chr(34) + "true" + chr(34) if lang == "en" else ""}>English</a>')


def header(lang, active, ko_path, en_path):
    t = T[lang]
    nav = ''.join(f'<a href="{url(k, lang)}"{" aria-current=" + chr(34) + "page" + chr(34) if k == active else ""}>{label}</a>' for k, label in t['nav'])
    gl = lang_links(lang, ko_path, en_path, 'gnb').replace('>한국어<', '>KO<').replace('>English<', '>EN<')
    logo = f'<img src="/assets/brand/wordmark-{lang}-green.svg" alt="{t["name"]}" width="{"120" if lang == "ko" else "158"}" height="32">'
    return (f'<a class="skip" href="#main">{t["skip"]}</a>'
            f'<header class="gnb"><div class="wrap gnb-in">'
            f'<a class="gnb-logo" href="{url("home", lang)}">{logo}</a>'
            f'<nav class="gnb-nav" aria-label="{"주 메뉴" if lang == "ko" else "Main menu"}">{nav}</nav>'
            f'<div class="gnb-side"><nav class="gnb-lang" aria-label="{t["lang_label"]}">{gl}</nav>'
            f'<a class="gnb-cta" href="/download/?lang={lang}&amp;from=header">{t["cta"]}</a>'
            f'<button class="gnb-menu" type="button" aria-label="{t["menu"]}" aria-controls="menu" aria-expanded="false" data-menu-open>{MENU_ICON}</button></div>'
            f'</div></header>'
            f'<div class="sheet" id="menu" tabindex="-1" role="dialog" aria-modal="true" aria-label="{t["name"]}" aria-hidden="true">'
            f'<div class="sheet-top"><a href="{url("home", lang)}">{logo}</a><button type="button" class="gnb-menu" aria-label="{t["close"]}" data-menu-close>{CLOSE_ICON}</button></div>'
            f'<nav aria-label="{"모바일 메뉴" if lang == "ko" else "Mobile menu"}">{nav}<a href="/download/?lang={lang}&amp;from=menu">{t["cta"]}</a></nav>'
            f'<div class="sheet-lang">{lang_links(lang, ko_path, en_path, "sheet")}</div>{sns_links(lang)}</div>')


def footer(lang, ko_path, en_path):
    t = T[lang]
    links = [(label, url(k, lang)) for k, label in t['nav']] + t['f_links']
    priv = next(label for label, h in t['f_links'] if 'privacy' in h)
    nav = ''.join(f'<a href="{h}"{" class=" + chr(34) + "strong" + chr(34) if label == priv else ""}>{label}</a>' for label, h in links)
    tag = ({'ko': '실외배변 강아지 보호자를 위한 기록 앱. “응댕이 똥 쌌어?” 이제 안 물어봐도 돼요.',
            'en': 'The shared potty & walk log for dogs who only go outside. “Did Poochie poop?” You don’t have to ask anymore.'})[lang]
    chan = [('App Store', APPSTORE[lang]), ('Google Play', PLAY[lang]),
            ('메로나 @melona.is.puppy' if lang == 'ko' else 'Melona @melona.is.puppy', 'https://www.instagram.com/melona.is.puppy'),
            ('만든 사람 @jinyi.zip' if lang == 'ko' else 'Made by @jinyi.zip', 'https://www.threads.com/@jinyi.zip')]
    chan_html = ''.join(f'<a href="{h}" target="_blank" rel="noopener">{label}</a>' for label, h in chan)
    return (f'<footer class="footer"><div class="wrap">'
            f'<div class="f-row"><img src="/assets/brand/wordmark-{lang}-green.svg" alt="{t["name"]}" width="{"105" if lang == "ko" else "140"}" height="28">{sns_links(lang)}</div>'
            f'<p class="f-tag">{tag}</p><nav class="f-chan" aria-label="{"앱·채널" if lang == "ko" else "App & channels"}">{chan_html}</nav>'
            f'<div class="f-mid"><nav class="f-links" aria-label="{"사이트 링크" if lang == "ko" else "Site links"}">{nav}</nav>'
            f'<span class="lang-switch">{lang_links(lang, ko_path, en_path, "foot")}</span></div>'
            f'<div class="f-bottom"><span>{t["operator"]}</span><span>{t["copy"]}</span></div>'
            f'</div></footer>')


# ═════════════════════════════════════════════════════════ 페이지별 공유 이미지(OG)
# 페이지마다 다른 OG 이미지 — 응댕이 포즈 + 페이지 제목을 src/og.py가 1200×630으로 그린다 (assets/og/p/<slug>.jpg).
# 홈만 브랜드 이미지(poopiemate-{ko,en}.jpg). 빌드가 그릴 목록을 .cache/og/pages.json에 남긴다.
OG_PAGES = {}
OG_CHIP = {'ko': {'poop': '강아지 가이드', 'walk': '강아지 가이드', 'tool': '무료 도구', 'story': '이야기', 'notice': '공지사항', 'brand': '응가메이트', 'plain': '응가메이트'},
           'en': {'poop': 'Dog guide', 'walk': 'Dog guide', 'tool': 'Free tool', 'story': 'Stories', 'notice': 'Notices', 'brand': 'POOPIEMATE', 'plain': 'POOPIEMATE'}}
# 「응가메이트」 칩은 바로 위 로고와 겹쳐서 — 페이지 성격으로
OG_CHIP_SLUG = {s: {'ko': '이용 안내', 'en': 'Policies'} for s in ('privacy', 'terms', 'location-terms', 'licenses')}
OG_CHIP_SLUG.update({'support': {'ko': '고객 지원', 'en': 'Support'}, 'how-it-works': {'ko': '이렇게 써요', 'en': 'How it works'},
                     'invite': {'ko': '가족 초대', 'en': 'Family invite'}, 'invite-friend': {'ko': '친구 초대', 'en': 'Friend invite'}, 'invite-trip': {'ko': '나들이 초대', 'en': 'Trip invite'}, 'w': {'ko': '똥책지도', 'en': 'Walk map'}, '404': {'ko': '길을 잃었어요', 'en': 'Lost'}})
# 응댕이 포즈 — 승인된 9개 중에서 (~/Desktop/응가메이트/홈페이지_v3_레이어/응댕이/포즈/)
OG_POSE = {'poop': '응가중', 'walk': '안녕', 'tool': '응가중', 'story': '배보여주기', 'notice': '귀쫑긋', 'brand': '안녕', 'plain': '앉아있기'}
OG_POSE_SLUG = {  # 가이드 글 머리 포즈 — OG 장면(src/og_scenes.py)과 같은 포즈. 2026-10-30에 만든 주제별 포즈(src/art/poses-new) 포함
    'walk-safety-index': 'leash', 'dog-diarrhea-causes': 'tummy', 'dog-constipation-causes': '응가전', 'yellow-gray-dog-poop': '귀쫑긋', 'how-to-get-golden-poop': 'golden',
    'kibble-vs-cooked-vs-raw-poop': 'bowl', 'puppy-potty-count-by-size': 'family', 'dog-outdoor-potty-why': '응가중', 'outdoor-potty-holding-risks': 'door',
    'why-dogs-kick-after-pooping': 'kick', 'potty-interval': 'clock', 'jindo-mix-potty-training': '귀쫑긋', 'outdoor-potty-dog-tracking': 'phone',
    'dual-income-dog-walk-schedule': 'laptop', 'share-dog-potty-log-with-family': 'letter', 'multi-dog-household-tracking': 'baby-walk', 'poop-condition-guide': 'magnify',
    'leave-heating-on-for-dog': 'blanket', 'why-dogs-poop-on-dry-leaves': 'leaves', 'dog-evacuation-war-disaster': 'evac',
    'dog-winter-food-and-clothes': 'coat', 'poopiemate-meal-gauge-meds': 'meds', 'dog-winter-walk-temperature': 'leash',
    'jindo-outdoor-potty-why': 'stubborn', 'large-dog-outdoor-potty-why': 'bigwalk',
    'cruelty-free-korean-brands': 'picket', 'heartworm-treatment-shortage': 'meds',
    'winter-paw-pad-deicer': 'coat', 'winter-dog-water-urine': 'bowl', 'winter-dog-ticks': 'magnify', 'dog-tooth-brushing': '애교', 'dogs-and-snow': 'blanket', 'double-coat-winter-shedding': '배보여주기', 'winter-dog-constipation': '응가전', 'heartworm-prevention-winter': 'meds', 'dog-christmas-gift': 'trophy', 'dog-scarf-warmth': 'coat', 'dog-favorite-potty-spots': 'leaves', 'korean-winter-foods-for-dogs': 'bowl', 'holiday-toxic-foods': 'tummy', 'winter-nose-color': 'magnify', 'mixed-dog-day': 'family', 'shelter-dog-day': 'door',
    'outdoor-potty-dog-traits': 'door', 'outdoor-potty-breed-ranking': 'trophy', 'outdoor-to-indoor-potty-training': 'leaves', 'outdoor-vs-indoor-potty-lifespan': 'clock', 'large-dog-anal-glands': 'bigwalk', 'outdoor-potty-dog-water-intake': 'bowl',
    'do-dogs-know-they-age': 'clock', 'older-dog-outdoor-potty-change': 'stubborn', 'dog-poop-mucus-frequent': 'magnify', 'dog-potty-after-meal-time': 'clock', 'dog-squats-but-little-pee': 'magnify', 'senior-dog-sudden-accident': 'tummy', 'dog-wont-poop-with-dad': 'leash', 'dog-wont-potty-after-moving': 'door', 'dog-holds-pee-on-trips': 'bigwalk', 'adopted-dog-first-week-potty': 'blanket', 'adult-dog-poop-count-per-day': '응가전', 'dog-poop-hard-then-soft': 'magnify', 'dog-takes-forever-to-poop': 'leaves', 'dog-misses-pee-pad-edge': 'stubborn', 'outdoor-potty-dog-after-surgery': 'meds', 'dog-black-poop-vs-red-blood': 'magnify', 'outdoor-potty-dog-home-alone-work': 'clock', 'dog-pees-when-excited': 'family', 'dog-wakes-at-3am-to-potty': 'clock', 'dog-poop-undigested-food': 'bowl', 'quick-potty-walk-cold-wave': 'coat', 'outdoor-potty-dog-no-poop-today': '응가전', 'dog-poop-photo-for-vet': 'phone', 'dog-potty-log-one-month': 'trophy',
    'guide': '안녕', 'notice': '귀쫑긋', 'support': 'letter', 'how-it-works': 'phone', 'invite': 'letter', 'invite-friend': '안녕', 'invite-trip': 'leash', 'w': 'leash', '404': '긁기',
}


# 포즈 → 사이트에 올린 웹용 이미지 (assets/img/mascot/)
POSE_WEB = {'응가중': 'pooping', '응가전': 'squat', '귀쫑긋': 'ears', '긁기': 'scratch', '배보여주기': 'belly', '안녕': 'hello', '앉아있기': 'sit', '애교': 'beg',
            **{k: k for k in ('magnify', 'tummy', 'bowl', 'clock', 'kick', 'leash', 'phone', 'laptop', 'mic', 'letter', 'trophy', 'golden', 'door', 'baby', 'baby-ball', 'family', 'baby-walk', 'blanket', 'leaves', 'evac', 'coat', 'meds', 'stubborn', 'bigwalk', 'picket')}}


def og_image_for(path, lang, title, body, kind, desc=''):
    """이 페이지만의 OG 이미지 주소를 정하고, 그릴 내용(제목·부제·포즈·바탕)을 OG_PAGES에 남긴다."""
    slug = path.strip('/').replace('/', '-') or 'home'
    m = re.search(r'<h1[^>]*>(.*?)</h1>', body, re.S)
    head = m.group(1) if m else re.split(r' [|—] ', title)[0]
    sub = ''
    sm = re.search(r'<span>(.*?)</span>', head, re.S)  # 가이드 글 제목은 <span>에 부제가 들어 있다
    if sm:
        sub, head = html_mod.unescape(sm.group(1)).strip(), head.replace(sm.group(0), '')
    head = html_mod.unescape(re.sub(r'<(?!br)[^>]+>', '', re.sub(r'<br\s*/?>', '<br>', head))).strip()
    # 「제목, 부제」「제목? 부제」는 두 줄로 — 큰 제목은 짧게
    if '<br>' not in head:
        parts = re.split(r'(?<=[?？])\s+|,\s+', head, maxsplit=1)
        if len(parts) == 2 and len(parts[0]) >= 6:
            head, sub = parts[0], parts[1]
    # 「이야기」「공지사항」처럼 짧은 제목은 설명 첫 문장을 부제로
    if not sub and '<br>' not in head and len(head) < 12 and desc:
        sub = re.split(r'(?<=[.!?])\s', desc)[0].rstrip('.')
    base = slug[3:] if slug.startswith('en-') else slug
    chip = OG_CHIP_SLUG.get(base, {}).get(lang) or OG_CHIP[lang][kind]
    OG_PAGES[slug] = {'lang': lang, 'head': head, 'sub': sub, 'chip': chip, 'kind': kind,
                      'pose': OG_POSE_SLUG.get(base, OG_POSE[kind])}
    if base in GUIDE_CARDS or base in tools.TOOL_SLUGS:
        # 가이드 글의 공유 이미지는 글 머리 그림(글자 없는 장면, src/og.py가 assets/og/h/에 그린다) — 제목·설명은 og:title·og:description이 말한다(12-22).
        # 제목이 들어간 카드(assets/og/p/)는 목록·관련 글 썸네일로 계속 쓴다.
        OG_PAGES[slug]['hero'] = True
        return f'/assets/og/h/{slug}.jpg'
    return f'/assets/og/p/{slug}.jpg'


GUIDE_COPY_NAME = {'ko': '강아지 가이드', 'en': 'Dog guides', 'story': {'ko': '이야기', 'en': 'Stories'}, 'notice': {'ko': '공지사항', 'en': 'Notices'}}


def default_og(lang):
    """기본 공유 이미지 — 다운로드 페이지와 같은 그림(산책하는 응댕이 + 워드마크, download-{ko,en}-v2.jpg). 영어판은 한국어 그림 왼쪽 글자만 바꿔 만들었다(12-23).
    홈과 이야기·가이드·공지사항 목록, 머리 그림이 없는 공지 글이 쓴다. 초록 바탕 문구 그림(home-{lang}.jpg)은 12-23에 되돌렸다."""
    return f'/assets/og/download-{lang}-v2.jpg?v={ASSET_V}'


def crumbs_ld(lang, *trail):
    """홈 › 목록 › 글 — 검색 결과에 주소 대신 길이 보이게. trail = (이름, 경로)…"""
    items = [(T[lang]['name'], url('home', lang)), *trail]
    return {'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': [
        {'@type': 'ListItem', 'position': i + 1, 'name': n, 'item': f'{SITE}{p_}'} for i, (n, p_) in enumerate(items)]}


def list_ld(lang, name, path, entries):
    """목록 페이지(가이드·이야기·공지사항) — 글 이름과 주소를 순서대로"""
    return {'@context': 'https://schema.org', '@type': 'CollectionPage', 'name': name, 'url': f'{SITE}{path}', 'inLanguage': lang, 'publisher': org_ld(lang),
            'mainEntity': {'@type': 'ItemList', 'itemListElement': [{'@type': 'ListItem', 'position': i + 1, 'name': n, 'url': f'{SITE}{u}'} for i, (n, u) in enumerate(entries)]}}


def og_kind(path, active):
    slug = path.strip('/').split('/')[-1]
    if slug in tools.TOOL_SLUGS and not path.startswith('/en/'):
        return 'tool'
    if slug in GUIDE_CARDS:
        return 'poop' if GUIDE_CARDS[slug] == 1 else 'walk'
    return {'guide': 'poop', 'story': 'story', 'notice': 'notice', 'how': 'brand'}.get(active, 'plain')


def page(lang, key, title, desc, body, og_image, active=None, ko_path=None, en_path=None, og_type='website', ld=(), extra_head='', noindex=False, keywords='', intro=False, snap=False, og_title=None, og_desc=None, analytics=True, og_fixed=False):
    ko_path = ko_path or url(key, 'ko')
    en_path = en_path or (url(key, 'en') if key in PATHS else None)
    path = ko_path if lang == 'ko' else en_path
    if key != 'home' or noindex:
        given = og_image
        og_image = og_image_for('/404/' if noindex and key == 'home' else path, lang, title, body, og_kind(path, active), desc)
        if og_fixed and given:  # 목록(이야기·가이드·공지사항)은 기본 공유 이미지, 이야기·공지 글은 그 글의 머리 그림 — 페이지별 카드는 사이트 안 썸네일로만
            og_image = given
    alt = ''
    if en_path and not noindex:
        alt = (f'<link rel="alternate" hreflang="ko" href="{SITE}{ko_path}">\n<link rel="alternate" hreflang="en" href="{SITE}{en_path}">\n'
               f'<link rel="alternate" hreflang="x-default" href="{SITE}{ko_path}">\n')
    ld_html = ''.join(f'<script type="application/ld+json">{json.dumps(x, ensure_ascii=False) if not isinstance(x, str) else x}</script>\n' for x in ld)
    t = T[lang]
    return f'''<!doctype html>
<html lang="{lang}"{' class="snap"' if snap else ''}>
<head>
<meta charset="utf-8">
<script>document.documentElement.classList.add('js'){";try{if(!localStorage.getItem('pm_intro'))document.documentElement.classList.add('show-intro')}catch(e){}" if intro else ""}</script>
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{escape(title)}</title>
<meta name="description" content="{escape(desc)}">
{f'<meta name="keywords" content="{escape(keywords)}">' if keywords else ''}
<meta name="robots" content="{'noindex, follow' if noindex else 'index, follow, max-image-preview:large'}">
{'' if noindex else f'<link rel="canonical" href="{SITE}{path}">'}
{alt}<link rel="alternate" type="application/rss+xml" title="{t['name']}" href="{SITE}{'/rss.xml' if lang == 'ko' else '/en/rss.xml'}">
<meta name="theme-color" content="#18955A">
<meta property="og:type" content="{og_type}">
<meta property="og:site_name" content="{t['name'] if lang == 'en' else '응가메이트 PoopieMate'}">
<meta property="og:title" content="{escape(og_title or title)}">
<meta property="og:description" content="{escape(og_desc or desc)}">
<meta property="og:url" content="{SITE}{path}">
<meta property="og:image" content="{SITE}{og_image}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:locale" content="{'ko_KR' if lang == 'ko' else 'en_US'}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{escape(og_title or title)}">
<meta name="twitter:description" content="{escape(og_desc or desc)}">
<meta name="twitter:image" content="{SITE}{og_image}">
<link rel="icon" href="/favicon.ico" sizes="48x48">
<link rel="icon" type="image/png" sizes="32x32" href="/assets/icons/favicon-32.png">
<link rel="icon" type="image/png" sizes="16x16" href="/assets/icons/favicon-16.png">
<link rel="apple-touch-icon" sizes="180x180" href="/assets/icons/apple-touch-icon.png">
<link rel="manifest" href="/site.webmanifest">
<link rel="preload" href="/assets/fonts/NanumSquareNeo-cBd.woff2" as="font" type="font/woff2" crossorigin>
{PRETENDARD}
<link rel="stylesheet" href="/assets/css/site.css?v={ASSET_V}">
{POSTHOG if analytics else ''}{extra_head}{ld_html}</head>
<body>
{intro_screen(lang) if intro else ''}{header(lang, active, ko_path, en_path or '/en/')}
<main id="main">
{body}
</main>
{footer(lang, ko_path, en_path or '/en/')}
<script src="/assets/js/store-region.js?v={ASSET_V}" defer></script>
<script src="/assets/js/site.js?v={ASSET_V}" defer></script>
</body>
</html>
'''


def intro_screen(lang):
    """첫 방문 로딩 — 앱 스플래시처럼 초록 바탕 + 응댕이 얼굴 + 흰 로고 + 세 점 (최대 1.2초, 한 번만)."""
    return (f'<div class="intro" aria-hidden="true"><img class="face" src="/assets/img/mascot/face.webp" alt="">'
            f'<img class="logo" src="/assets/brand/wordmark-{lang}-white.svg" alt=""><div class="dots"><i></i><i></i><i></i></div></div>\n')


def reel(key, lang, label):
    """릴스 모션그래픽 — 그 화면(단계)이 들어오면 재생된다 (site.js)."""
    return (f'<video data-step muted loop playsinline preload="none" controlslist="nodownload noremoteplayback" disablepictureinpicture poster="/assets/video/{key}-{lang}.webp?v={ASSET_V}" aria-label="{escape(label)}">'
            f'<source src="/assets/video/{key}-{lang}.mp4?v={ASSET_V}" type="video/mp4"></video>')


SOUND_OFF = '<svg class="i-off" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M11 5 6 9H3v6h3l5 4V5Z"/><path d="m22 9-6 6M16 9l6 6"/></svg>'
SOUND_ON = '<svg class="i-on" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M11 5 6 9H3v6h3l5 4V5Z"/><path d="M15.5 8.5a5 5 0 0 1 0 7M19 5a10 10 0 0 1 0 14"/></svg>'


def intro_film(lang, label):
    """첫 화면 — 서비스 소개 영상(우리 사이트에 올린 mp4)이 화면 가득 바로 재생. 유튜브 버튼 없이, 소리는 버튼으로."""
    on, off = {'ko': ('소리 켜기', '소리 끄기'), 'en': ('Sound on', 'Sound off')}[lang]
    return (f'<section class="film" data-film aria-label="{escape(label)}">'
            f'<video data-film-video muted loop playsinline autoplay preload="auto" controlslist="nodownload noremoteplayback" disablepictureinpicture aria-label="{escape(label)}"'
            f' data-land="/assets/video/intro-{lang}.mp4?v={ASSET_V}" data-port="/assets/video/intro-{lang}-v.mp4?v={ASSET_V}" data-land-poster="/assets/video/intro-{lang}.webp?v={ASSET_V}" data-port-poster="/assets/video/intro-{lang}-v.webp?v={ASSET_V}">'
            f'<source src="/assets/video/intro-{lang}-v.mp4?v={ASSET_V}" type="video/mp4" media="(max-aspect-ratio: 1/1)">'
            f'<source src="/assets/video/intro-{lang}.mp4?v={ASSET_V}" type="video/mp4"></video>'
            f'<button class="film-sound" type="button" data-sound data-on="{on}" data-off="{off}" aria-pressed="false">{SOUND_OFF}{SOUND_ON}<span>{on}</span></button>'
            f'<a class="film-down" href="#start" aria-label="{"아래로" if lang == "ko" else "Scroll down"}">{CHEV_D}</a></section>')


def sb(text):
    """문장이 끝나면 줄을 바꾼다 (한국어·영어 모두) — 설명 글이 문장 중간에서 어색하게 꺾이지 않게."""
    # 「네.」「Yes.」처럼 한 낱말짜리 대답 뒤에서는 끊지 않는다
    text = re.sub(r'(^|<br>|\s)([^\s<]+?[.!?。])\s+(?=[^\s<])', lambda m: m.group(0) if len(m.group(2)) <= 4 and m.group(1) in ('', '<br>') else f'{m.group(1)}{m.group(2)}<br>', text)
    return re.sub(r'([!?][”’"])\s+(?=[A-Z])', r'\1<br>', text)


def new_badge(date):
    """새 글 표시 — 올린 날부터 14일 동안만 보인다 (site.js가 오늘 날짜로 판단)."""
    return f'<span class="new-badge" data-new="{date}" hidden>NEW</span>'


def empty_state(lang, kind):
    """글이 없을 때 — 머리 긁는 응댕이 + 가벼운 한마디 (분류 탭에 글이 없거나 목록이 비면 site.js가 보여 준다)."""
    t = {('ko', 'story'): ('아직 아무 이야기도 없어요 ^^;;', '응댕이가 열심히 쓰는 중이에요.<br>곧 채워 넣을게요!'),
         ('ko', 'notice'): ('아직 아무 소식도 없어요 ^^;;', '새 소식이 생기면 제일 먼저 여기 올릴게요.<br>조금만 기다려 주세요!'),
         ('en', 'story'): ('Nothing here yet ^^;;', 'Poochie is busy writing.<br>We’ll fill this up soon!'),
         ('en', 'notice'): ('No news yet ^^;;', 'When something new happens, it lands here first.<br>Hang tight!')}[(lang, kind)]
    return (f'<div class="empty" hidden><img src="/assets/img/mascot/dig.webp" alt="" width="160" height="142" loading="lazy">'
            f'<b>{t[0]}</b><p>{t[1]}</p></div>')


def list_head(icon_name, h, sub):
    """이야기·공지사항 목록 머리 — 3D 아이콘 + 제목 + 한 줄 설명 (공지사항 시안)."""
    return (f'<div class="list-head"><img src="/assets/img/emoji/{icon_name}.webp" alt="" width="56" height="56">'
            f'<div><h1 class="list-h1">{h}</h1><p class="list-sub">{sb(sub)}</p></div></div>')


def label(text, cls=''):
    return f'<p class="label{" " + cls if cls else ""}">{text}</p>'


def cta_band(lang, cls='', lead=None, button=None, visual=None, title=None):
    """다운로드 — 하늘색 카드, 왼쪽 글·스토어 버튼, 바탕에 산책하는 응댕이와 다리 그림(src/art/banner/cta-walk.png, CSS 배경).
    인자 없이 부르면(이야기 글·도구 가이드 하단) 홈 맨 아래 CTA와 같은 문구가 나온다(12-23). 홈은 cls='sb-cta'와 공원 그림을 따로 넘긴다."""
    c = HOME_SB7[lang]
    return (f'<section class="sec-cta {cls}"><div class="wrap"><div class="cta-card rise">'
            f'<div class="cta-text"><h2 class="h2" data-mo>{title or c["cta_title"]}</h2>{"" if lead == "" else f"<p>{lead or c['cta_lead']}</p>"}</div>{button or stores(lang)}{visual or ""}</div></div></section>')


def cta_soft(lang):
    """다운로드 — 연한 초록 상자 (v2 이렇게 써요 아래)."""
    c = {'ko': ('가족에게 매번 물어본다면,<br>같이 깔아보세요', '초대도 기록도 알림도 무료예요'),
         'en': ('Always asking your family?<br>Get it together.', 'Invites, logs and alerts are all free.')}[lang]
    return (f'<section class="sec-soft"><div class="wrap-mid"><div class="soft-cta rise"><div><h2 class="h3">{c[0]}</h2><p>{sb(c[1])}</p></div>{stores(lang)}</div></div></section>')


# ── 리뷰 — 앱스토어·구글 플레이의 실제 별 5개 리뷰를 원문 그대로(길면 「…」로만 자름). 이름은 첫 글자만 두고 가린다(11-08)
# 평점만 보여주고 평가한 사람 수는 안 보여준다. 제목이 없는 구글 플레이 리뷰는 원문 첫머리를 제목으로.
STORE_RATING = {'App Store': '5.0', 'Google Play': '5.0'}
REVIEWS = {'ko': [
    ('산만한 인간', 'App Store', '진짜 필요했던 앱이에요.', '매번 실외배변 시키는거, 산책시키는거 루틴 맞춰가며 하긴했는데 이렇게 체계적으로 알림도오고, 꾸준히 체크할 수 있게 해주니깐 너무 편해요. 게이지 차오르는것도 너무 귀엽구요ㅎㅎ'),
    ('정혜윤', 'Google Play', '광고도 없고 앱 편리하고 좋아요', '매일 가족이랑 따로 연락하고 확인 안해도 되서 좋아요!!'),
    ('예지다아', 'App Store', '소형견주도 잘써요', '소형견주입니다 실외배변이랑 산책으로 매번 가족들한테 물어보고 확인받는 번거로움이 사라져서 좋아요 화면도 유저친화적이고 이름도 넘 기여워요👍'),
    ('두두콩', 'Google Play', '강아지가 장이 약한편이라', '언제 응가했고 어떤 형태의 응가를 했는지 중요한데 덕분에 체크할수있고 날씨도 알려줘서 너무좋아요🫶'),
    ('시츄왕 김꼼지', 'App Store', '너무 귀여운 앱이 생겼어요...', '가족들이랑 같이 공유할 수도 있고… 산책하기 좋은 날씨인지 안전도 표시해주는게 진짜 킥인거같아요!'),
    ('지콩언니', 'App Store', '산책 기록뿐 아니라 산책하기 좋은날까지 추천해주네요', '체계적으로 울 막내 산책 관리할 수 있어서 좋아요! 행복한 강아지가 되기 위한 필수 앱입니다! 🐾'),
]}
STAR5 = ''.join('<svg viewBox="0 0 20 20" aria-hidden="true"><path d="M10 1.6l2.6 5.3 5.8.8-4.2 4.1 1 5.8L10 14.9l-5.2 2.7 1-5.8L1.6 7.7l5.8-.8z"/></svg>' for _ in range(5))


def mask_name(n):
    """첫 글자(영문은 세 글자)만 남기고 * — 「산만한 인간」 → 「산*****」"""
    n = n.strip()
    keep = 3 if re.match(r'[A-Za-z0-9]', n) else 1
    return n[:keep] + '*' * max(2, len(n.replace(' ', '')) - keep)


def reviews_block(lang):
    items = REVIEWS.get(lang)
    if not items:
        return ''
    h = {'ko': '견주들이 남긴 한마디'}[lang]
    scores = ''.join(f'<div class="rv-score"><span class="rv-store">{icon("apple") if k == "App Store" else GPLAY}{k}</span><b>{v}</b><span class="rv-stars">{STAR5}</span></div>' for k, v in STORE_RATING.items())
    cards = ''.join(f'<figure class="rv-card"><span class="rv-stars" aria-label="별 5개">{STAR5}</span><figcaption>{escape(t)}</figcaption>'
                    f'<blockquote>{escape(b)}</blockquote><footer><b>{escape(mask_name(n))}</b><span>{s}</span></footer></figure>' for n, s, t, b in items[:3])
    return (f'<section class="sec-reviews"><div class="wrap">{label("REVIEW")}<h2 class="h2" data-mo>{h}</h2>'
            f'<div class="rv-scores rise">{scores}</div><div class="rv-grid">{cards}</div></div>'
            f'<img class="rv-dog" src="/assets/img/mascot/reviews.webp" alt="" loading="lazy" width="714" height="633"></section>')


def faq_block(lang, items):
    h = {'ko': '자주 묻는 질문', 'en': 'Frequently asked questions'}[lang]
    rows = ''.join(f'<details{" open" if i == 0 else ""}><summary><span>{escape(q)}</span>{CHEV_D}</summary><p>{sb(escape(a))}</p></details>' for i, (q, a) in enumerate(items))
    return f'<section class="sec-faq"><div class="wrap-faq">{label("FAQ")}<h2 class="h2" data-mo>{h}</h2><div class="faq rise">{rows}</div></div></section>'


def faq_ld(items):
    return {'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': [
        {'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in items]}


def video_ld(vid, name, desc, lang):
    return {'@context': 'https://schema.org', '@type': 'VideoObject', 'name': name, 'description': desc, 'inLanguage': lang,
            'thumbnailUrl': f'https://i.ytimg.com/vi/{vid}/hqdefault.jpg', 'uploadDate': '2026-10-09T12:00:00+09:00',  # 시간대까지 — 날짜만 있으면 구글이 잘못됨으로 본다
            'embedUrl': f'https://www.youtube.com/embed/{vid}', 'contentUrl': f'{SITE}/assets/video/intro-{lang}.mp4', 'duration': 'PT1M7S'}


def write(path, html):
    p = ROOT / path.lstrip('/') / 'index.html'
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(re.sub(r'\n{3,}', '\n\n', html), encoding='utf-8')


# ═════════════════════════════════════════════════════════ 홈 (캔버스 「v3 지도 아래」)
FEATURES = {  # 여섯 가지 카드 — 바탕색, 칩, 제목, 설명, 3D 아이콘
    'ko': [('#EDE3FF', '가족 기록 공유', '한 명이 누르면<br>가족 폰이 울려요', '“응댕이 똥 쌌어?” 대신 알림 하나. 누가 산책하고 치웠는지 한눈에 봐요.', 'house'),
           ('#FFE9D6', '돌봄 부탁', '바쁜 날엔<br>버튼으로 부탁해요', '전화 대신 버튼으로 부탁해요. 누가 맡았는지 바로 보여요.', 'love_letter'),
           ('#FFE3F0', '하트', '다녀오면<br>고맙다고 하트', '가족이 남긴 기록에 하트를 보내요. 산책 당번이 덜 외로워져요.', 'growing_heart'),
           ('#FFE3F7', '응가 · 쉬 신호', '마지막 기록과 신호를<br>한눈에', '배변 텀으로 게이지가 차올라요. 가득 차면 가족에게 알림이 가요.', 'pile_of_poo'),
           ('#FFF3CC', '산책 루틴', '정해 둔 시간에<br>같이 알려줘요', '산책 시간을 정해 두세요. 가족 모두에게 같은 시간에 알려줘요.', 'alarm_clock'),
           ('#DDF4E6', '산책 안전도', '오늘 언제 나가면<br>좋을까요', '체형·털·나이와 날씨를 더해요. 다음 산책하기 좋은 때를 알려줘요.', 'sun_behind_small_cloud')],
    'en': [('#EDE3FF', 'Shared family log', 'One tap,<br>every phone buzzes', 'One alert, no more asking. See who walked and cleaned up.', 'house'),
           ('#FFE9D6', 'Help requests', 'Busy day?<br>Ask with a button', 'Ask for a walk with one button. See who picked it up.', 'love_letter'),
           ('#FFE3F0', 'Hearts', 'Back from a walk?<br>Send a heart', 'Send a heart on a family log. Walk duty feels less lonely.', 'growing_heart'),
           ('#FFE3F7', 'Potty signals', 'Last log and signals<br>at a glance', 'Gauges fill with your dog’s rhythm. The family hears when they’re full.', 'pile_of_poo'),
           ('#FFF3CC', 'Walk routines', 'Set the time,<br>everyone gets reminded', 'Pick your walk times. Everyone gets the same reminder.', 'alarm_clock'),
           ('#DDF4E6', 'Walk safety', 'When is it safe<br>to head out?', 'We add up body, coat, age and weather. Then show the next good time to walk.', 'sun_behind_small_cloud')],
}
HOME_FAQ = {
    'ko': [('가족 여러 명이 같이 쓸 수 있나요?', '네. 카톡이나 문자로 초대 코드를 보내면 같은 강아지를 함께 기록해요. 누가 기록해도 다른 가족 모두에게 바로 알림이 가요. 초대도 기록도 알림도 무료예요.'),
           ('맞벌이인데 산책·배변 당번을 나눠서 기록해도 되나요?', '네. 가족이 각자 다른 시간에 기록해도 하나의 강아지 프로필에 실시간으로 모여요. 오늘 누가 산책하고 기록했는지 바로 보여서, 바쁜 날엔 버튼 하나로 산책을 부탁할 수도 있어요.'),
           ('실외배변하는 강아지도 쓸 수 있나요?', '네. 응가메이트는 집에서는 안 싸고 산책에서만 싸는 강아지를 키우며 만들었어요. 산책 중 기록, 배변 텀 게이지, 산책 루틴 알림으로 실외배변 습관을 함께 챙길 수 있어요. 실내배변하는 강아지도 똑같이 쓸 수 있어요.'),
           ('강아지가 여러 마리여도 되나요?', '네. 강아지를 여러 마리 등록하고 위에서 바로 바꿔 가며 기록할 수 있어요. 가족도 강아지마다 함께 볼 수 있어요.'),
           ('산책 안전도는 어떻게 계산하나요?', '체형, 단두종 여부, 털 길이, 나이, 심장·호흡기 질환 여부 같은 강아지 정보에 실시간 체감온도와 강수확률을 더해 1~5단계로 알려줘요. 반려견 온열질환 예방 가이드를 참고해 만들었어요.')],
    'en': [('Can the whole family use it together?', 'Yes. Send an invite code by message and everyone logs the same dog. Whoever logs it, everyone else gets an alert right away. Invites, logs and alerts are all free.'),
           ('We both work. Can we split walk and potty duty?', 'Yes. Logs from different people at different times land on one shared dog profile in real time. You can see who walked today, and on busy days ask someone else to take the walk with one button.'),
           ('Does it work for dogs that only go outside?', 'Yes. POOPIEMATE was built by a family whose dog only goes on walks, never indoors. Logging on walks, potty gauges and walk reminders keep that routine on track. Indoor-trained dogs work just as well.'),
           ('Can I add more than one dog?', 'Yes. Add as many dogs as you have and switch between them from the top of the screen. Family members can follow each dog too.'),
           ('How is the walk safety score calculated?', 'It looks at your dog’s body type, short nose, coat, age and heart or breathing health. It adds the live feels-like temperature and rain chance. The result is a 1–5 score based on heatstroke-prevention guidance for dogs.')],
}



# 홈 「강아지 가이드」 — 이렇게 같이 돌봐요 위에 가이드 여섯 개 (도구 둘 먼저)
HOME_GUIDES = {
    'ko': [('poop-condition-guide', '오늘 응가, 괜찮을까? 강아지 똥 상태 체크'), ('walk-safety-index', '오늘 산책해도 될까? 강아지 산책 안전도 계산기'),
           ('dog-diarrhea-causes', None), ('how-to-get-golden-poop', None), ('outdoor-potty-holding-risks', None), ('potty-interval', None)],
    'en': [('poop-condition-guide', None), ('walk-safety-index', None), ('potty-interval', None),
           ('jindo-mix-potty-training', None), ('dual-income-dog-walk-schedule', None), ('multi-dog-household-tracking', None)],
}


# 새로 올린 가이드 — 홈 4칸에 이 순서로 세우고, 홈과 가이드 목록 모두 NEW (올린 날부터 NEW_DAYS_PINNED일)
HOME_PINNED = ['dog-potty-log-one-month', 'dog-poop-photo-for-vet', 'outdoor-potty-dog-no-poop-today', 'quick-potty-walk-cold-wave', 'dog-poop-undigested-food', 'dog-wakes-at-3am-to-potty', 'dog-pees-when-excited', 'outdoor-potty-dog-home-alone-work', 'dog-black-poop-vs-red-blood', 'outdoor-potty-dog-after-surgery', 'dog-misses-pee-pad-edge', 'dog-takes-forever-to-poop', 'dog-poop-hard-then-soft', 'adult-dog-poop-count-per-day', 'adopted-dog-first-week-potty', 'dog-holds-pee-on-trips', 'dog-wont-potty-after-moving', 'dog-wont-poop-with-dad', 'senior-dog-sudden-accident', 'dog-squats-but-little-pee', 'dog-potty-after-meal-time', 'dog-poop-mucus-frequent', 'older-dog-outdoor-potty-change', 'do-dogs-know-they-age', 'outdoor-potty-dog-water-intake', 'large-dog-anal-glands', 'outdoor-vs-indoor-potty-lifespan', 'outdoor-to-indoor-potty-training', 'outdoor-potty-breed-ranking', 'outdoor-potty-dog-traits', 'shelter-dog-day', 'mixed-dog-day', 'dog-christmas-gift', 'winter-dog-water-urine', 'holiday-toxic-foods', 'korean-winter-foods-for-dogs', 'dog-favorite-potty-spots', 'dog-scarf-warmth', 'heartworm-prevention-winter', 'winter-dog-constipation', 'double-coat-winter-shedding', 'dogs-and-snow', 'dog-tooth-brushing', 'winter-dog-ticks', 'winter-nose-color', 'winter-paw-pad-deicer', 'heartworm-treatment-shortage', 'cruelty-free-korean-brands', 'large-dog-outdoor-potty-why', 'jindo-outdoor-potty-why', 'dog-winter-walk-temperature', 'dog-winter-food-and-clothes']
NEW_DAYS_PINNED = 1  # 11-26: NEW는 그날 아침 열린 글에만 (예전 30일)
HOME_GUIDE_COUNT = 4  # 홈 가이드 카드는 4개로 고정: 계절 가이드 1 + 기존 가이드 3


def home_guides(lang):
    picks = [(x, None) for x in HOME_PINNED if live(x) and guide_json(x, lang)] + [x for x in HOME_GUIDES[lang] if x[0] not in HOME_PINNED]
    cards = ''
    for slug, title in picks[:HOME_GUIDE_COUNT]:
        g = guide_json(slug, lang)
        badge = (f'<span class="new-badge" data-new="{guide_date(slug)}" data-new-days="{NEW_DAYS_PINNED}" hidden>NEW</span>'
                 if slug in HOME_PINNED else '')
        cards += (f'<a class="post-card" href="{"" if lang == "ko" else "/en"}/{slug}/"><span class="thumb og">'
                  f'<img src="/assets/og/p/{slug if lang == "ko" else "en-" + slug}.jpg" alt="" width="1200" height="630" loading="lazy">{badge}</span>'
                  f'<b>{escape(title or g["og_title"])}</b></a>')
    tag, h, more = (('강아지 가이드', '같이 돌볼 때 알아 두면 좋은 것들', '가이드 전체 보기') if lang == 'ko' else
                    ('Dog guides', 'Good to know when you share one dog', 'See all guides'))
    return (f'<section class="sec-guides"><div class="wrap"><div class="guides-head"><div>{label(tag)}<h2 class="h2" data-mo>{h}</h2></div>'
            f'<a class="more-link" href="{url("guide", lang)}">{more}{ARROW_R}</a></div><div class="post-grid">{cards}</div></div></section>')


# ═════════════════════════════════════════════════════════ 홈 (한국어) — SB7 리뉴얼 (2026-12-15 브리프)
# 디자인은 지금 홈 그대로(인트로 영상·파스텔 카드·3D 이모지·이야기 카드·가이드·산책 CTA). 바뀌는 건 글과 순서뿐.
# 순서: 첫 화면 → 난관 → 실패 장면 → 가이드(이야기) → 3단계 → 기능 → 성공 장면 → 가이드 글 → 마지막 행동 촉구. 문구는 브리프 확정본.
def emoji(name, size=56):
    return f'<img src="/assets/img/emoji/{name}.webp" alt="" width="{size}" height="{size}" loading="lazy">'


def pm_noti(title, body, time='지금', lang='ko'):
    """앱 푸시 알림 모양 — 인트로 영상의 알림 카드와 같은 모양."""
    return (f'<div class="pm-noti"><img src="/assets/icons/icon-192.png" alt="" width="40" height="40" loading="lazy">'
            f'<div><span class="app">{"응가메이트" if lang == "ko" else "POOPIEMATE"}<time>{time}</time></span><b>{title}</b><span>{body}</span></div></div>')


# ═════════════════════════════════════════════════════════ 홈 — 통합 브랜드전략 SB7 (12-15)
# 순서: 첫 화면 → 난관 → 실패 → 가이드 → 3단계 → 기능(실패를 막는 장치) → 성공 → 마지막 행동 촉구. 한국어 문구는 브리프 확정본.
# 영어는 브리프 4-2(헤드라인·서브·CTA·마지막 줄·메타 확정) + 같은 장면을 영어 생활 언어로 다시 쓴 것(직역 아님).
# 그림은 전략에 맞는 실제 사진·화면이 준비될 때까지 회색 자리표시 — 자리 안에 들어갈 그림을 적어 둔다(작업 메모라 한국어).
HOME_SB7 = {
    'ko': {
        'title': '응가메이트 — "똥 쌌어?" 이제 안 물어봐도 돼요 | 실외배변 강아지 가족 기록 앱',
        'desc': '실외배변 강아지 보호자를 위한 기록 앱. 마지막 배변이 한눈에 보이고, 가족이 기록하면 바로 알림이 와요. 혼자서도 가족과도 무료.',
        'og_title': '응댕이 똥 쌌어? 이제 안 물어봐도 돼요',
        'og_desc': '실외배변 강아지 보호자를 위한 기록 앱. 밖에서도 안심하세요. 무료로 시작하기.',
        'keywords': '응가메이트, 실외배변 강아지 앱, 강아지 배변 기록 앱, 강아지 가족 공유, 진도믹스 산책, 반려견 산책 기록, 배변 텀 알림, 산책 안전도',
        'h1': '“응댕이 똥 쌌어?”<br><span class="hl">이제 안 물어봐도 돼요</span>',
        'lead': '실외배변 강아지 보호자를 위한 앱',
        'start': '무료로 시작하기', 'how': '필수 가이드 읽기', 'free': '무료예요. 혼자서도, 가족과도.',
        'hero_ph': ('첫 화면 — 알림이 울리는 폰 + 메로나 산책 사진', '성공 장면. 보호자 손의 폰 잠금화면에 실제 앱 알림 "아침 응가 완료 · 아빠 8:12", 옆이나 뒤로 산책 중인 메로나 실사. 주인공은 폰을 든 보호자(고객), 메로나는 성공 장면의 얼굴. 가로 16:9, 모바일은 4:5로 잘림'),
        'p_label': '이런 적 있나요', 'p_h': '단톡방에 쌓이는<br><span class="mk">강아지 질문들</span>',
        'bubbles': ['응댕이 똥 쌌어?', '쉬는?', '산책 했어?', '밥 줬어?'],
        'p_ph': ('가족 단톡방 캡처', '실제 가족 단톡방. 똥 사진과 "쌌어?" "쉬는?" 메시지만 쌓인 화면. 이름·프로필은 흐리게'),
        'f_label': '확인이 안 되면', 'f_h': '이런 일이 <span class="mk">없도록</span>', 'f_sub': '확인 하나면 돼요.',
        # v3 실패 목록: 오래 참음 · 반복 전화·재촉 · 한 사람에게 쏠림 · 가족 갈등 (불안·죄책감은 난관 제목에). 공포를 과장하지 않는다
        'fails': [('오래 참는 강아지', '오래 참지 않도록', '빈 집 현관 앞에서 리드줄 옆에 앉아 기다리는 강아지. 오후 햇빛, 사람은 없음'),
                  ('반복되는 전화·재촉', '전화로 재촉하지 않도록', '출근길, "쌌어?"가 줄줄이 쌓인 메신저를 보는 손'),
                  ('한 사람에게 쏠린 돌봄', '한 사람 몫이 되지 않도록', '비 오는 저녁, 혼자 리드줄을 잡고 나가는 보호자 뒷모습'),
                  ('밥 두 번', '밥을 두 번 주지 않도록', '저녁 거실, 소파 양 끝에서 각자 폰을 보는 두 사람의 뒷모습. 사이에 강아지')],
        'g_ph': [('분홍이 시절', '구조 단체 공고 속 분홍이(메로나) 사진. 기존 사진 그대로 써도 됨'), ('지금 우리 집', '집에 온 메로나. 기존 사진 그대로 써도 됨')],
        'g_label': '메로나의 이야기', 'g_h': '실외배변 강아지를 입양하면서<br><span class="mk">만들게 됐어요</span>',
        'g_2': '응가메이트를 만든 저희는 임시보호하던 메로나를 입양했어요.<br>매일 “똥 쌌어?” 전화하다가 <b class="mk">안 물어봐도 되는 앱</b>을 만들었어요.',
        'g_more': '이야기 더 보기',
        'r_h': '보호자들이 직접 보내 준 <span class="mk">후기</span>',
        's_label': '시작하기', 's_h': '시작은 <span class="mk">세 단계</span>면 돼요', 's_step': '{i}단계', 's_subs': ['이름과 사진이면 끝', '링크 하나로 초대', '알림으로 같이 확인'],
        'steps': ['강아지 등록', '가족 초대·기록', '함께 돌보고 안심'],
        # v3: 배변 게이지 = 안심(설치 이유), 가족 알림 = 공동 돌봄(계속 쓰는 이유)
        'feats2': [('#FFE3F7', '배변 게이지', '언제 쌌는지<br>한눈에', '앱 화면 — 배변 게이지', '마지막 배변 시간과 차오른 응가·쉬 게이지가 보이는 홈 화면 (실제 스크린샷)'),
                   ('#EDE3FF', '가족 알림', '한 명이 기록하면<br>모두 알아요', '앱 화면 — 가족 알림', '한 사람이 기록한 순간 다른 가족 폰에 뜬 알림 (실제 스크린샷)')],
        'w_ph': ('성공 장면 — 밖에서도 안심', '실사. 회사나 외출 중에 폰의 "아침 응가 완료" 알림을 보고 웃는 보호자. 메로나는 이 장면의 얼굴로 함께'),
        'notis': [('아침 응가 완료', '응댕이 · 출근길 8:12', '8:12')],
        'w_label': '응가메이트를 쓰면', 'w_h': '<span class="mk">밖에서도 안심</span>이 돼요',
        # 성공 장면은 제목 + 한 줄 + 장면 하나. 
        'w_line': '전화 대신 <b class="mk">알림 하나</b>.',
        'cta_title': '오늘부터 <em>같이 돌봐요</em>', 'cta_lead': '무료예요. 혼자서도, 가족과도.',
        'cta_ph': ('마지막 행동 촉구 — 둘이 같이', '실사. 리드줄 하나를 두 사람이 함께 잡고 걷는 뒷모습. 또는 지금의 응댕이 3D 산책 그림 유지'),
    },
    'en': {
        'title': 'PoopieMate — Potty & walk log for dogs who only go outside',
        'desc': 'The potty & walk log for dogs who only go outside. See the last poop at a glance, and your family gets the alert. Free, on your own or with family.',
        'og_title': 'Did Poochie poop? You don\'t have to ask anymore.',
        'og_desc': 'The potty log for dogs who only go outside. Peace of mind, even when you’re out. Start free.',
        'keywords': 'dog potty tracker, shared dog care app, family dog walk log, outdoor potty dog',
        'h1': '“Did Poochie poop?”<br><span class="hl">You don’t have to ask anymore</span>',
        'lead': 'For dogs who only go outside',
        'start': 'Start free', 'how': 'Read the essential guide', 'free': 'Free. On your own, or with family.',
        'hero_ph': ('첫 화면 — 알림이 울리는 폰 + 메로나 산책 사진 (영문)', '한국어판과 같은 장면. 잠금화면 알림은 영문 앱 화면 "Morning poop done · Dad 8:12". 가로 16:9, 모바일은 4:5로 잘림'),
        'p_label': 'Sound familiar?', 'p_h': 'The dog questions that<br><span class="mk">pile up in the family chat</span>',
        'bubbles': ['Did Poochie poop?', 'Pee too?', 'Walked her?', 'Fed her?'],
        'p_ph': ('가족 단톡방 캡처 (영문)', '영어 문자·단톡 화면. 똥 사진과 "Did she go?" "Pee?" 메시지만 쌓인 화면. 이름·프로필은 흐리게'),
        'f_label': 'When nobody knows', 'f_h': 'So this <span class="mk">doesn’t happen</span>', 'f_sub': 'One quick check is all it takes.',
        'fails': [('Holding it too long', 'No more long holds', '빈 집 현관 앞에서 리드줄 옆에 앉아 기다리는 강아지. 오후 햇빛, 사람은 없음'),
                  ('Calls and nagging', 'No more nagging calls', '출근길, "Did she go?"가 줄줄이 쌓인 메시지를 보는 손'),
                  ('All on one person', 'Not all on one person', '비 오는 저녁, 혼자 리드줄을 잡고 나가는 보호자 뒷모습'),
                  ('Fed twice', 'No more double dinners', '저녁 거실, 소파 양 끝에서 각자 폰을 보는 두 사람의 뒷모습. 사이에 강아지')],
        'g_ph': [('분홍이 시절', '구조 단체 공고 속 분홍이(메로나) 사진. 기존 사진 그대로 써도 됨'), ('지금 우리 집', '집에 온 메로나. 기존 사진 그대로 써도 됨')],
        'g_label': 'Melona’s story', 'g_h': 'We built it after adopting<br><span class="mk">an outdoor-potty dog</span>',
        'g_2': 'We’re the makers of PoopieMate. We fostered Melona, then adopted her.<br>After calling home every day to ask “did she poop?”, we built an app where <b class="mk">nobody has to ask</b>.',
        'g_more': 'Read our story',
        'r_h': 'Sent to us by <span class="mk">real families</span>',
        's_label': 'Getting started', 's_h': '<span class="mk">Three steps</span>, and you’re set', 's_step': 'Step {i}', 's_subs': ['A name and a photo', 'One link to invite', 'Alerts keep you in sync'],
        'steps': ['Add your dog', 'Invite family & log', 'Care together, worry less'],
        'feats2': [('#FFE3F7', 'Potty gauge', 'When she last went,<br>at a glance', '앱 화면 — 배변 게이지 (영문)', '마지막 배변 시간과 게이지가 보이는 영문 홈 화면'),
                   ('#EDE3FF', 'Family alerts', 'One of you logs it,<br>everyone knows', '앱 화면 — 가족 알림 (영문)', '다른 가족 폰에 뜬 영문 알림')],
        'w_ph': ('성공 장면 — 밖에서도 안심', '실사. 회사나 외출 중에 폰의 "아침 응가 완료" 알림을 보고 웃는 보호자. 메로나는 이 장면의 얼굴로 함께'),
        'notis': [('Morning poop: done', 'Poochie · 8:12 on the commute', '8:12')],
        'w_label': 'With PoopieMate', 'w_h': 'Peace of mind, <span class="mk">even when you’re out</span>',
        'w_line': '<b class="mk">One alert</b> instead of a call.',
        'cta_title': 'Start caring <em>together today</em>', 'cta_lead': 'Free. On your own, or with family.',
        'cta_ph': ('마지막 행동 촉구 — 둘이 같이', '실사. 리드줄 하나를 두 사람이 함께 잡고 걷는 뒷모습. 또는 지금의 응댕이 3D 산책 그림 유지'),
    },
}


# 가이드의 권위 — 스토어에 실제로 보이는 값만, 확인한 날짜와 함께 (통합 브랜드전략 8장 5번, 브리프 2장 4번)
# 갱신: App Store는 itunes.apple.com/lookup?id=6781981502&country=kr, Google Play는 스토어 페이지에서 확인
STORE_PROOF = {'checked': '2026-12-22', 'app': (4.8, 19), 'play': (5.0, 13)}


# 실제 스토어 후기 (2026-12-15 수집, 모두 별 5개). 이름은 첫 글자만 남기고 가린다(정** 님). 원문 그대로 — 고치지 않는다. 길면 앞뒤만 잘라 「…」로 표시.
# 브리프 핵심(전화·확인 없이, 가족 공유)에 가까운 것만. 영어판은 번역임을 밝힌다.
# 「이진」(Google Play)은 사용자 지시로 맨 앞에 넣음(12-15). 의료 효능처럼 읽히는 후기는 제외.
REVIEWS = [
    # 보호자들이 직접 보내 준 후기만 (드라이브 「응가메이트_후기모음」, 12-22). 공개 허락: 하몽·설이·Dongchi. 리사·사주는 허락 확인 전.
    # 원문에서 한 구절만 잘라 쓰고(…), 맞춤법은 고치지 않는다. 사진은 그 강아지 실사. Dongchi는 영어 페이지 전용
    {'langs': ('ko', 'en'), 'who': {'ko': '리사 보호자', 'en': 'Lisa’s family'},
     'ko': '<span class="mk">주변 사람들이 먼저 뭐냐고 물어보는</span> 어플..!',
     'en': 'the app <span class="mk">people around me ask about first</span>!',
     'img': 'lisa'},
    {'langs': ('ko', 'en'), 'who': {'ko': '하몽 보호자', 'en': 'Hamong’s family'},
     'ko': '<span class="mk">따로 물어보지 않아</span> 편하고 좋았어요!',
     'en': '<span class="mk">we don’t have to ask each other</span>. So easy!',
     'img': 'hamong'},
    {'langs': ('ko', 'en'), 'who': {'ko': '설이 보호자', 'en': 'Seol’s family'},
     'ko': '<span class="mk">꾸준히 살펴볼 수 있다는 점</span>이 가장 마음에 들어요.',
     'en': 'I can <span class="mk">keep an eye on her patterns</span>. I love that most.',
     'img': 'seol'},
    # ⚠ 사주·리사: 후기모음 문서상 「홈페이지 게시 허락 확인 전」. 로컬 미리보기용 — 배포 전에 허락 확인 필수
    {'langs': ('ko', 'en'), 'who': {'ko': 'Dongchi 보호자', 'en': 'Dongchi’s family'},
     'ko': '개발자가 반응이 빨라서 <span class="mk">계속 고치고 개선해요.</span>',
     'en': 'a very reactive developer that <span class="mk">correct and improve the app constantly</span>',
     'img': 'dongchi'},
]


def store_reviews(lang, ph):
    rs = [r for r in REVIEWS if lang in r['langs']]
    def name(r):
        return r['who'][lang].replace(' 보호자', '') if lang == 'ko' else r['who'][lang].replace('’s family', '')
    who = '보호자' if lang == 'ko' else 'family'
    def card(r):
        big = r.get('big')
        w, h = (720, 1280) if big else (640, 800)
        return (f'<figure class="sb-rv{" big" if big else ""}">'
                f'<img src="/assets/img/reviews/{r["img"]}.webp?v={ASSET_V}" alt="{name(r)}{" 사진" if lang == "ko" else ", photo"}" width="{w}" height="{h}" loading="lazy" decoding="async">'
                f'<figcaption><b>{name(r)}</b><blockquote>“{r[lang]}”</blockquote></figcaption></figure>')
    note = '' if lang == 'ko' else '<p class="sb-proof-note">Korean reviews translated.</p>'
    return f'<div class="wrap sb-reviews"><div class="sb-rv-grid">{"".join(card(r) for r in rs)}</div>{note}</div>'


def store_proof(lang):
    a, p, d = STORE_PROOF['app'], STORE_PROOF['play'], STORE_PROOF['checked']
    if lang == 'ko':
        rows = [(APPSTORE[lang], a[0], 'App Store'), (PLAY[lang], p[0], 'Google Play')]
        note = f'{int(d[:4])}년 {int(d[5:7])}월 {int(d[8:])}일 스토어 기준'
    else:
        rows = [(APPSTORE['ko'], a[0], 'App Store (Korea)'), (PLAY[lang], p[0], 'Google Play')]
        note = 'As shown in the stores on Dec 15, 2026'
    pills = ''.join(f'<a href="{h}" target="_blank" rel="noopener"><i aria-hidden="true">★★★★★</i><b>{v:.1f}</b><span>{GPLAY if 'Google' in t else icon("apple")}{t}</span></a>'
                    for h, v, t in rows)
    return f'<p class="sb-rating" title="{note}">{pills}</p>'


# 홈 이미지 자리 → 실제 이미지 (12-22). 앱 화면은 앱스토어 2.4.0 스크린샷(ko/en)에서 베젤·상태바 없이 필요한 부분만 오려 냄
#   photo = 메로나 실사 · app = 화면을 박스 비율로 꽉 채움 · frag = 화면 조각을 그대로 얹음 · stack = 실제 알림 배너 여러 장
HOME_PICS = {
    # art = 박스 설명에 맞춰 GPT로 만든 응댕이 3D 장면 (12-22, 글자 없음) · art-noti = 그 위에 실제 알림 배너를 얹음
    '첫 화면 — 알림이 울리는 폰 + 메로나 산책 사진': ('art-noti', 'hero', '한강공원에서 응댕이와 산책하는 보호자, 뒤로 남산타워와 다른 산책하는 강아지들'),  # 앱스토어 첫 장 그림 그대로
    '앱 화면 — 강아지 등록': ('art', 's1', '응댕이 사진을 찍어 등록하는 모습'),
    '앱 화면 — 가족 초대': ('art', 's2', '가족에게 초대 링크를 보내는 모습'),
    '앱 화면 — 가족 기록': ('art', 's3', '가족이 함께 응댕이를 돌보며 안심하는 모습'),
    '오래 참기': ('art', 'f1', '현관 앞에서 참으며 기다리는 응댕이'),
    '전화·재촉': ('art', 'f2', '걱정하며 전화하는 보호자'),
    '한 사람 몫': ('art', 'f3', '비 오는 저녁 혼자 산책시키는 보호자'),
    '가족 다툼': ('art', 'f4', '둘 다 밥그릇을 들고 온 부부와 응댕이'),
    '앱 화면 — 배변 게이지': ('row', ('g-poop', 'g-pee'), '응가 게이지와 쉬 게이지'),
    '앱 화면 — 가족 알림': ('stack', ('n-poop', 'n-walk', 'n-heart'), '가족이 기록하면 오는 알림들'),
    '성공 장면 — 밖에서도 안심': ('art-noti', 'win', '일하다가 알림을 보고 안심하는 보호자'),
    '앱 화면 — 똥책 영수증': ('app', 'receipt', '똥책 영수증'),
    '앱 화면 — 산책 영수증': ('print', 'month-receipt', '12월 산책 영수증 — 달력에 날마다 걸은 거리'),  # 12-27 영수증이 뽑혀 나오는 모션
    '앱 화면 — 배변 지도': ('app', 'map', '응가·쉬 위치가 찍힌 지도'),
    '분홍이 시절': ('photo', 'rescue-solo', '임시보호 전, 보호소 시절의 메로나'),
    '지금 우리 집': ('photo', 'home-first', '집에 온 메로나'),
    '마지막 행동 촉구 — 둘이 같이': ('art', 'cta', '손잡고 응댕이와 공원을 산책하는 부부'),
}


FAIL_KEYS = ('오래 참기', '전화·재촉', '한 사람 몫', '가족 다툼')


def home_sb7(lang):
    c = HOME_SB7[lang]

    def ph(title, desc, ratio='4 / 3', cls=''):
        pic = HOME_PICS.get(title.replace(' (영문)', ''))
        if pic:  # 실제 사진·앱 화면 (12-22)
            kind, name, alt = pic
            alt = alt if lang == 'ko' else ''
            if kind in ('art', 'art-noti'):
                noti = f'<img class="pic-noti" src="/assets/img/app/{"n-mom" if name == "hero" else "n-poop"}-{lang}.webp?v={ASSET_V}" alt="" loading="lazy" decoding="async">' if kind == 'art-noti' else ''
                if name == 'hero':
                    noti += f'<img class="pic-noti n2" src="/assets/img/app/n-dadheart-{lang}.webp?v={ASSET_V}" alt="">'
                if name == 'win' and lang == 'ko':
                    noti += f'<img class="pic-noti n2" src="/assets/img/app/n-walkdone-ko.webp?v={ASSET_V}" alt="" loading="lazy" decoding="async">'
                return (f'<div class="ph-img pic art {cls}" style="aspect-ratio:{ratio}">'
                        f'<img src="/assets/img/art/{name}.webp?v={ASSET_V}" alt="{alt}" '
                        + ('width="1536" height="1024" fetchpriority="high" decoding="async">' if name == 'hero' else 'loading="lazy" decoding="async">')  # 첫 화면 그림은 미루지 않고 먼저 받는다(LCP)
                        + f'{noti}</div>')
            if kind == 'print':  # 영수증이 뽑혀 나오는 모션 (12-27) — 앱의 똥책 영수증 그림이 위 틈에서 내려온다
                return (f'<div class="ph-img pic print {cls}" style="aspect-ratio:{ratio}" role="img" aria-label="{alt or "Walk receipt"}">'
                        f'<img src="/assets/img/app/{name}-{lang}.webp?v={ASSET_V}" alt="" width="900" height="1350" loading="lazy" decoding="async"><i class="print-slot"></i></div>')
            names = name if kind in ('stack', 'row') else (name,)
            imgs = ''.join(f'<img src="{f"/assets/img/photo/{n}-900.webp" if kind == "photo" else f"/assets/img/app/{n}-{lang}.webp"}?v={ASSET_V}" '
                           f'alt="{alt if i == 0 else ""}" {"width=\"900\" height=\"1350\"" if n == "month-receipt" else "loading=\"lazy\""} decoding="async">' for i, n in enumerate(names))
            return f'<div class="ph-img pic {kind} {cls}" style="aspect-ratio:{ratio}">{imgs}</div>'
        return (f'<div class="ph-img {cls}" style="aspect-ratio:{ratio}" role="img" aria-label="이미지 자리: {escape(title)}">'
                f'<span class="ph-tag">이미지 자리</span><b>{title}</b><span>{desc}</span></div>')
    start = lambda pos: f'<a class="btn-start" href="/download/?lang={lang}&amp;from={pos}">{c["start"]}</a>'
    # 난관 = 답 없는 가족 단톡방(카톡 모양) + 양옆 색 말풍선 (12-22). 말풍선 색: 응가 핑크 · 쉬 민트 · 산책 보라 · 밥 노랑
    ko = lang == 'ko'
    rows = ((c['bubbles'][0], '오전 8:12'), ('밥은?', '오후 12:40'), ('설사했어?', '오후 3:05')) if ko else \
           ((c['bubbles'][0], '8:12 AM'), ('Fed her?', '12:40 PM'), ('Any diarrhea?', '3:05 PM'))
    bubbles = ''.join(f'<span class="sb-bub b{i}">{q}</span>' for i, q in enumerate(c['bubbles'], 1))
    chat = (f'<div class="sb-bub-stage rise"><div class="sb-chat" role="img" aria-label="{"답이 없는 가족 단톡방" if ko else "A family group chat with no replies"}">'
            f'<div class="sb-chat-top"><b>{"우리 가족" if ko else "Family"}</b><span>3</span></div>'
            f'<p class="sb-chat-day"><span>{"2026년 12월 22일 화요일" if ko else "Tuesday, December 22"}</span></p>'
            + ''.join(f'<p class="sb-chat-row"><small><i>2</i>{tm}</small><span>{q}</span></p>' for q, tm in rows)
            + f'</div>{bubbles}</div>')
    fail_cards = ''.join(f'<article class="sb-fail over">{ph(FAIL_KEYS[i], d, "1 / 1")}<h3>{chip}</h3></article>'
                         for i, (t, chip, d) in enumerate(c['fails']))
    step_ph = [('앱 화면 — 강아지 등록', '이름·사진을 넣는 강아지 등록 화면 (실제 스크린샷)'),
               ('앱 화면 — 가족 초대', '초대 링크를 보내는 화면, 또는 가족이 함께 기록한 목록 (실제 스크린샷)'),
               ('앱 화면 — 가족 기록', '가족이 함께 남긴 기록 목록 (실제 스크린샷)')]
    steps = ''.join(f'<li style="background:{bg}"><div class="sb-step-top"><span>{i}</span><b>{t}</b></div>{ph(*sp, "3 / 2")}</li>'
                    for i, (t, sub, bg, sp) in enumerate(zip(c['steps'], c['s_subs'], ('#EDE3FF', '#DDF4E6', '#FFE3F0'), step_ph), 1))
    # 실제 앱과 다른 그림은 넣지 않는다 (12-22) — 실제 스크린샷이 올 때까지 이미지 자리
    feats_more = [('#DDF4E6', '밖에서도 안심' if ko else 'Peace of mind', '전화 대신<br>알림 하나' if ko else 'One alert<br>instead of a call', c['w_ph'][0], c['w_ph'][1]),
                  ('#FFF3C4', '산책 영수증' if ko else 'Walk receipt', '한 달 산책이<br>영수증 한 장' if ko else 'A month of walks<br>on one receipt', '앱 화면 — 산책 영수증', '한 달 산책 영수증')]
    feats2 = ''.join(f'<article class="fcard sb-lead rise" style="background:{bg}"><div><span class="chip">{chip}</span><h3 class="h2">{h}</h3></div>{ph(t, d, "3 / 2" if HOME_PICS.get(t.replace(" (영문)", ""), ("",))[0].startswith("art") else "4 / 5" if HOME_PICS.get(t.replace(" (영문)", ""), ("",))[0] == "print" else "16 / 9")}</article>'
                     for bg, chip, h, t, d in list(c['feats2']) + feats_more)
    notis = ''.join(pm_noti(t, b, tm, lang) for t, b, tm in c['notis'])
    # 마지막 행동 촉구: 한 줄 설명 + 핵심 세 가지 + 스토어 버튼 (12-22, 글이 너무 적다는 피드백)
    pts = (c['feats2'][0][2], c['feats2'][1][2], re.sub(r'<[^>]+>', '', c['w_line']).rstrip('.'))
    cta_pts = '</p><ul class="sb-cta-pts">' + ''.join(f'<li>{x.replace("<br>", " ")}</li>' for x in pts) + '</ul><p hidden>'
    body = f"""
<section class="hero sb-hero" id="start" data-sec="hero"><div class="wrap">
<h1 class="hero-h1" data-mo>{c['h1']}</h1>
<p class="hero-lead mo-fade">{c['lead']}</p>
<div class="sb-ctas mo-fade">{stores(lang)}</div>
<div class="sb-hero-visual mo-fade"><div class="sb-hero-notis rise">{ph(*c['hero_ph'], '3 / 2')}</div></div>
</div></section>

<section class="sec-sb" data-sec="problem"><div class="wrap sb-center">
<h2 class="h2" data-mo>{c['p_h']}</h2>
{chat}
</div></section>

<section class="sec-feat sb-fails-sec" data-sec="failure">
<div class="wrap sb-center"><h2 class="h2" data-mo>{c['f_h']}</h2></div>
<div class="wrap"><div class="sb-fails rise">{fail_cards}</div></div>
</section>

<section class="sec-sb sb-proof-sec" data-sec="proof"><div class="wrap sb-center">
<h2 class="h2" data-mo>{c['r_h']}</h2>
{store_proof(lang)}</div>
{store_reviews(lang, ph)}</section>

<section class="sec-sb" id="plan" data-sec="plan"><div class="wrap sb-center">
<h2 class="h2" data-mo>{c['s_h']}</h2>
<ol class="sb-steps rise">{steps}</ol>
<div class="sb-plan-cta rise"><img class="sb-plan-art" src="/assets/img/art/band.webp?v={ASSET_V}" alt="{'응댕이와 나란히 선 부부' if lang == 'ko' else 'A couple standing with their dog'}" width="760" height="613" loading="lazy" decoding="async"><p><b>{'가족과 함께, <span class="mk">지금 무료로</span>' if lang == 'ko' else 'With your family, <span class="mk">free today</span>'}</b></p>{stores(lang)}</div>
</div></section>

<section class="sec-feat" data-sec="features"><div class="wrap">
<div class="sb-feats2">{feats2}</div></div>
</section>


<section class="sec-story" data-sec="guide"><div class="wrap"><div class="story-card rise">
<div class="sb-polaroids">{''.join(ph(t, d, '1 / 1') for t, d in c['g_ph'])}</div>
<div class="story-text"><span class="chip">{c['g_label']}</span><h2 class="h2" data-mo>{c['g_h']}</h2>
<p>{c['g_2']}</p>
<a class="more-link" href="{url('why', lang)}">{c['g_more']}{ARROW_R}</a></div>
</div></div></section>

{cta_band(lang, cls='sb-cta', title=c['cta_title'], lead=c['cta_lead'] + cta_pts, button=stores(lang), visual=ph(*c['cta_ph'], '4 / 3'))}
<script>
{{
  // 홈 — 섹션 도달(어디서 떠나는지)을 PostHog로. 버튼 클릭은 site.js의 store_click(position = 링크의 from=)이 모든 페이지에서 잡는다
  const cap = (e, p) => {{ try {{ window.posthog && posthog.capture(e, p); }} catch (err) {{}} }};
  const seen = new Set();
  const so = new IntersectionObserver(es => es.forEach(en => {{
    const k = en.target.dataset.sec;
    if (en.isIntersecting && !seen.has(k)) {{ seen.add(k); cap('home_section_viewed', {{ section: k, depth: seen.size }}); }}
  }}), {{ threshold: .35 }});
  document.querySelectorAll('[data-sec]').forEach(s => so.observe(s));
}}
</script>
"""
    name = '응가메이트' if lang == 'ko' else 'POOPIEMATE'
    app_ld = {'@context': 'https://schema.org', '@type': 'MobileApplication', 'name': name,
              'alternateName': ['PoopieMate', 'POOPIEMATE', 'Poopie Mate', '응가메이트'], 'operatingSystem': ['iOS', 'Android'], 'applicationCategory': 'LifestyleApplication',
              'description': c['desc'], 'url': f'{SITE}{url("home", lang)}', 'inLanguage': lang,
              'offers': {'@type': 'Offer', 'price': '0', 'priceCurrency': 'KRW' if lang == 'ko' else 'USD'}, 'author': org_ld(lang),
              'aggregateRating': {'@type': 'AggregateRating', 'ratingValue': str(STORE_PROOF['app'][0]), 'ratingCount': str(STORE_PROOF['app'][1]), 'bestRating': '5'},
              'sameAs': [SNS['youtube'][1], SNS['instagram'][1][lang], SNS['threads'][1], APPSTORE[lang], PLAY[lang]]}
    site_ld = {'@context': 'https://schema.org', '@type': 'WebSite', 'name': name, 'alternateName': ['PoopieMate', 'POOPIEMATE', 'Poopie Mate', '응가메이트'],
               'url': f'{SITE}{url("home", lang)}', 'inLanguage': lang, 'publisher': org_ld(lang)}
    verify = ('<meta name="google-site-verification" content="vezMm0ELRBYYTtSoNa8gk8Smo0MrxGzfDn1pjxSJAa0">\n'
              '<meta name="naver-site-verification" content="a236950cd48d38555cc3d88c121cdfe2971aa08c">\n'
              '<meta name="msvalidate.01" content="71EA6D0F5FA0EFBBA4609AA122BA853D">\n')
    write(url('home', lang), page(lang, 'home', c['title'], c['desc'], body, default_og(lang),  # 전략: 초록 바탕 + 핵심 한 줄 + 로고
                                  ld=[app_ld, site_ld], extra_head=verify + f'<link rel="preload" as="image" href="/assets/img/art/hero.webp?v={ASSET_V}" fetchpriority="high">\n', og_title=c['og_title'], og_desc=c['og_desc'], keywords=c['keywords']))


def home(lang):
    return home_sb7(lang)

# ═════════════════════════════════════════════════════════ 이렇게 써요 (캔버스 「v2 이렇게 써요」 + 풀페이지)


# ── 앱 홈 게이지(FillGauge·GaugeJelly·GaugeFace)를 웹 SVG로 — 모양·물결·얼굴 좌표는 앱 값 그대로
SHAPE_VB_W, SHAPE_VB_H = 94.46, 97.05
POOP_OUTER = ('M85.45,63.64c4.04-7.85,1.59-20.37-8.66-22.29,1.53-6.86-2.08-15.66-10.68-16.58,4.09-11.71-9.8-22.06-17.32-23.58-5.4-.57.17,11.38-4.24,16.58-3.75,6.32-9.39,7.7,'
              '-15.66,7-8.04-.41-12.3,9.04-10.68,16.58-9.45,1.18-13.17,14.06-9.03,22.29-13.8,5.61,-11.28,32.01,5.34,32.24h65.76c7.74,0,13.82-6.26,13.82-13.45.54-7.14-.72-15.01,-8.66-18.79h0Z')
DROP_OUTER = ('M47.58,97.05c-22.57,0-38.49-16.75-38.49-37.8,0-13.29,10.38-27.83,19.66-39.04L45.78.83c.42-.42,1.11-.83,1.8-.83s1.38.28,1.8.83l16.47,19.38c9.28,11.35,19.52,'
              '25.75,19.52,38.9-.14,20.49-15.23,37.93-37.8,37.93Z')
GAUGE_SHINE = {'poop': 'M14.5 70 Q15.5 64.5 20 62.5', 'pee': 'M22 58 Q22.5 47 30 37.5'}
SHAPE_K = min(115 / SHAPE_VB_W, 118 / SHAPE_VB_H)


def wave_path(length, amp, start, width, bottom=112):
    """수면(y=0)이 물결치는 채움 — 앱 staticWavePath와 같은 모양, x=start부터."""
    d, x = f'M{start} 0', start
    while x < start + width:
        d += f' Q{x + length / 4:g} {-amp} {x + length / 2:g} 0 T{x + length:g} 0'
        x += length
    return d + f' L{x:g} {bottom} L{start} {bottom} Z'


def gauge_card(kind, mood):
    """카드 169×196pt(앱 크기). 모양 무대 115×118은 가운데 위 34pt. 얼굴·숫자·말풍선은 앱 좌표."""
    outer = POOP_OUTER if kind == 'poop' else DROP_OUTER
    ink = '#A2479A' if kind == 'poop' else '#1F6F5B'
    blush = 'rgba(200,101,188,.45)' if kind == 'poop' else 'rgba(31,111,91,.28)'
    ey, by = (46, 58) if kind == 'poop' else (44, 56)

    def eyes(d_l, d_r=None):
        return ''.join(f'<path d="{d}" transform="translate({x} {ey})"/>' for x, d in ((34.5, d_l), (68.5, d_r or d_l)))
    cheeks = f'<rect x="26.5" y="{by}" width="11" height="6" rx="3"/><rect x="77.5" y="{by}" width="11" height="6" rx="3"/>'
    faces = {'now': eyes('M2.5 1.5L9.5 5L2.5 8.5', 'M9.5 1.5L2.5 5L9.5 8.5'), 'relief': eyes('M1.5 2.5Q6 9 10.5 2.5'), 'calm': eyes('M1.5 7.5Q6 1 10.5 7.5')}
    shown = ('now', 'relief', 'calm') if kind == 'poop' else ('calm',)
    face = ''.join(f'<g class="f f-{f}">{faces[f]}</g>' for f in shown)
    # 움직이는 건 안쪽 path(CSS transform), 자리는 바깥 g(transform 속성) — CSS transform이 속성 transform을 덮어쓰지 않게
    stink = ''.join(f'<g transform="translate({27 + x} 48)"><path class="st" style="--o:{o}" d="M6 26c-3-4 3-6 0-10s3-6 0-10"/></g>' for x, o in ((76, 0), (88, .33), (100, .66))) if kind == 'poop' else ''
    sparks = ''.join(f'<g transform="translate({27 + x} {34 + y}) scale({sz / 10})"><path class="sp" style="--o:{o}" d="M5 0L6.2 3.8L10 5L6.2 6.2L5 10L3.8 6.2L0 5L3.8 3.8Z"/></g>'
                     for x, y, sz, o in ((8, 26, 14, 0), (94, 40, 11, .14), (100, 16, 8, .26))) if kind == 'poop' else ''
    dots = ''.join(f'<circle cx="{x}" cy="{y}" r="{r}"/>' for x, y, r in ((20.5, 24.5, 4.5), (34, 46, 2), (15, 121, 3), (151, 169, 5), (142, 122, 2)))
    level = 100 if kind == 'poop' else 36
    fill_y = SHAPE_VB_H * (1 - level / 100)
    svg = (f'<svg viewBox="0 0 169 196" aria-hidden="true"><defs><clipPath id="hh-clip-{kind}"><path d="{outer}"/></clipPath></defs>'
           f'<g class="dots">{dots}</g>'
           f'<g transform="translate(27 34) scale({SHAPE_K:.4f})"><path d="{outer}" fill="rgba(255,255,255,.32)"/>'
           f'<g clip-path="url(#hh-clip-{kind})"><g class="lvl" style="transform:translateY({fill_y:.2f}px)"><g class="slosh">'
           f'<g class="wb"><path d="{wave_path(60, 2.2, -120, SHAPE_VB_W + 180)}" transform="translate(0 1.5)" fill="rgba(255,255,255,.6)"/></g>'
           f'<g class="wf"><path d="{wave_path(48, 2.8, -48, SHAPE_VB_W + 144)}" fill="#fff"/></g></g></g></g>'
           f'<path d="{GAUGE_SHINE[kind]}" fill="none" stroke="rgba(255,255,255,.75)" stroke-width="3.4" stroke-linecap="round"/></g>'
           f'<g transform="translate(27 34)"><g class="face" fill="none" stroke="{ink}" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round">{face}</g>'
           f'<g class="cheek" fill="{blush}">{cheeks}</g></g>'
           f'<g class="stink" fill="none" stroke="#fff" stroke-width="2.4" stroke-linecap="round">{stink}</g><g class="sparks" fill="#fff">{sparks}</g></svg>')
    if kind == 'poop':
        bubble = (f'<span class="mood m-now">{mood["now"]}</span><span class="mood m-relief">{mood["relief"]}</span>'
                  f'<span class="mood m-calm">{mood["calm"]}</span><span class="puff">{mood["puff"]}</span>')
    else:
        bubble = f'<span class="mood m-calm">{mood["calm"]}</span>'
    return (f'<div class="hh-g g-{kind}">{svg}<span class="num"><b></b>%</span>{bubble}'
            f'<span class="plus"><svg viewBox="0 0 14 14"><path d="M7 2v10M2 7h10"/></svg></span>'
            f'{"<span class=tap></span>" if kind == "poop" else ""}</div>')


ROW_ICON = {
    'poop': '<img src="/assets/img/emoji/pile_of_poo.webp" alt="">',
    'walk': '<img src="/assets/img/emoji/paw_prints.webp" alt="">',
}


def how(lang):
    c = {
        'ko': {'title': '이렇게 써요 — 가족이 같이 쓰는 법 | 응가메이트', 'desc': '초대 → 기록 → 알림, 세 단계면 끝. 돌봄 부탁·하트·산책 안전도까지 영상으로 보세요.',
               'h': '산책하다 응가하면<br><em>응가 게이지를 톡.</em>', 'lede': '게이지가 비워지고, 가족 모두의 폰에 바로 알림이 가요.',
               'dog': '응댕이',
               'route': [('가족 초대', '카톡으로 코드만 보내요'), ('게이지 톡', '응가·쉬 게이지를 눌러요'), ('모두에게 알림', '가족 폰이 바로 울려요')],
               'mood': {'now': '지금 나가야 해요!', 'relief': '개운해요!', 'calm': '여유 있어요', 'puff': '휴~'},
               'push': ('응가메이트', '지금', '응가 게이지가 비워졌어요', '방금 응가 기록을 남겼어요'),
               'rows': [('08:40', '나', 'poop', '응가', '개운해요'), ('08:12', '나', 'walk', '산책', '충분해요 · 32분')],
               'cap': '엄마·아빠 폰에도 같은 알림이 가요',
               'steps': [('코드 하나면<br><em>가족 모두 함께</em>', '마이 탭에서 초대 코드를 보내면 같은 강아지를 함께 기록해요.', 'invite', 'house', 'purple'),
                         ('<em>가족 모두의 기록</em>을<br>한눈에', '누가 언제 산책하고 치웠는지 하루 타임라인으로 모아 보여줘요.', 'record', 'pile_of_poo', 'pink'),
                         ('배변 신호·산책 루틴을<br><em>미리 챙겨요</em>', '게이지가 차거나 산책 시간이 되면 알려주고, 산책 시간에 비가 오면 먼저 알려줘요.', 'alerts', 'mobile_phone', 'green'),
                         ('<em>가족과 함께</em> 돌봐요', '고마운 기록엔 하트가 날아오고, 바쁠 땐 가족에게 돌봄을 부탁해요.', 'family', 'love_letter', 'peach'),
                         ('댕댕이 맞춤<br><em>산책 안전도</em>', '체형·털에 날씨를 더해 계산하고, 시간별 안전도와 다음 산책까지 알려줘요.', 'walk', 'sun_behind_small_cloud', 'sky')],
               'labels': {'invite': '가족 초대하는 법 모션그래픽', 'record': '기록과 가족 알림 모션그래픽', 'alerts': '배변 신호 모션그래픽', 'family': '돌봄 부탁과 하트 모션그래픽', 'walk': '산책 루틴과 안전도 모션그래픽'},
               'more_tag': '더 함께 돌보는 기능', 'more_h': '산책은 나눠서 해도,<br>기록은 <em>가족 모두가</em> 함께 봐요',
               'b1': ('가족 기록 공유', '한 명이 누르면<br>가족 폰이 울려요', '“응댕이 똥 쌌어?” 대신 알림 하나. 누가 언제 산책하고 치웠는지 하루 타임라인으로 모아 봐요.'),
               'toasts': [('응댕이가 응가를 했어요 💩', '엄마가 방금 기록했어요', '방금'), ('아빠가 하트를 보냈어요 💜', '아침 산책 기록에', '1분 전')],
               'b2': ('돌봄 부탁 · 하트', '바쁜 날엔 부탁,<br>다녀오면 하트', '“저녁 산책 부탁해!” 전화 대신 버튼 하나로.'),
               'b3': ('가족 초대', '가족 초대는<br>코드 하나면 끝', '카톡으로 코드만 보내면 같은 강아지를 함께 기록해요.'),
               'b4': ('산책 루틴 · 안전도', '오늘 언제 나가면<br>좋을까요?', '산책 시간이 되면 가족 모두에게 알려줘요. 날씨와 우리 강아지 몸에 맞춘 산책 안전도도 보여줘요.')},
        'en': {'title': 'How it works — Sharing dog care with family | POOPIEMATE', 'desc': 'Invite, log, get alerts — three steps. Watch how help requests, hearts and walk safety work.',
               'h': 'Pooped on the walk?<br><em>Tap the poop gauge.</em>', 'lede': 'It empties, and everyone’s phone gets the alert right away.',
               'dog': 'Poochie',
               'route': [('Invite family', 'Send one code by message'), ('Tap the gauge', 'Tap it when they go'), ('Everyone knows', 'Every phone buzzes')],
               'mood': {'now': 'Time to go!', 'relief': 'All clear!', 'calm': 'All good', 'puff': 'Phew~'},
               'push': ('POOPIEMATE', 'now', 'Poopie Gauge is empty', 'A poop was just logged'),
               'rows': [('8:40', 'Me', 'poop', 'Poop', 'All clear'), ('8:12', 'Me', 'walk', 'Walk', 'Plenty · 32 min')],
               'cap': 'Mom and Dad get the same alert',
               'steps': [('One code brings<br><em>everyone in</em>', 'Send an invite code from the My tab and log the same dog together.', 'invite', 'house', 'purple'),
                         ('<em>Every family log</em><br>at a glance', 'See who walked and cleaned up, and when — all in one daily timeline.', 'record', 'pile_of_poo', 'pink'),
                         ('Stay ahead of<br><em>potty & walks</em>', 'Alerts when a gauge fills or it’s walk time, plus a heads-up when rain is coming.', 'alerts', 'mobile_phone', 'green'),
                         ('<em>Care together</em><br>as a family', 'Hearts fly in for your care logs, and family can lend a hand when you’re busy.', 'family', 'love_letter', 'peach'),
                         ('Walk safety made<br><em>for your dog</em>', 'Scored from body type, coat and weather, with hourly safety and your next walks.', 'walk', 'sun_behind_small_cloud', 'sky')],
               'labels': {'invite': 'How to invite your family, motion graphic', 'record': 'Logging and family alerts, motion graphic', 'alerts': 'Potty signals, motion graphic', 'family': 'Help requests and hearts, motion graphic', 'walk': 'Walk routine and safety, motion graphic'},
               'more_tag': 'More ways to care together', 'more_h': 'Split the walks,<br>share the log with <em>everyone</em>',
               'b1': ('Shared family log', 'One tap,<br>every phone buzzes', '“Did Poochie poop?” becomes one alert. See who walked and cleaned up on one timeline.'),
               'toasts': [('Poochie just pooped 💩', 'Mom logged it just now', 'now'), ('Dad sent a heart 💜', 'On the morning walk', '1m ago')],
               'b2': ('Requests · Hearts', 'Ask on busy days,<br>thank with a heart', 'Ask for the evening walk with one button. No phone call needed.'),
               'b3': ('Family invites', 'One code<br>brings them in', 'Send a code by message. Then log the same dog together.'),
               'b4': ('Walk routine · Safety', 'When should<br>we head out?', 'Everyone gets the walk reminder. Plus a safety score for the weather and your dog.')},
    }[lang]
    steps = ''
    for i, (h, p, key, _, tone) in enumerate(c['steps'], 1):
        steps += (f'<section class="how-step snap-sec t-{tone}" id="step-{i}" data-live><div class="wrap-mid step-grid">'
                  f'<div class="step-text"><span class="step-num">{i:02d}<i>/ {len(c['steps']):02d}</i></span><h2 class="h2" data-mo>{h}</h2><p class="mo-fade">{sb(p)}</p></div>'
                  f'<div class="step-media">'
                  f'<div class="step-phone">{reel(key, lang, c["labels"][key])}</div></div></div></section>')
    toasts = ''.join(f'<div class="toast"><img src="/assets/icons/apple-touch-icon.png" alt="" width="36" height="36"><span><b>{b}</b><i>{sub}</i></span><time>{t}</time></div>'
                     for b, sub, t in c['toasts'])
    # 첫 화면 — 앱 홈의 응가·쉬 게이지 그대로. 꽉 찬 응가 게이지를 톡 → 쏴아 비워지고 → 알림이 내려오고 기록이 한 줄 생긴다 (한 바퀴 10초)
    route = ''.join(f'<li><a href="#step-{i}"><b>{i:02d}</b><strong>{h}</strong><span>{d}</span></a></li>' for i, (h, d) in enumerate(c['route'], 1))
    app, now, title, sub = c['push']
    m = c['mood']
    rows = ''.join(f'<div class="hh-row r-{kind}{" new" if i == 0 else ""}"><div class="hh-row-in"><span class="tm"><b>{tm}</b><i>{who}</i></span><span class="av">{who[0]}</span>'
                   f'<span class="pill"><span class="ic">{ROW_ICON[kind]}</span><span class="tx"><b>{name}</b><i>{note}</i></span></span></div></div>'
                   for i, (tm, who, kind, name, note) in enumerate(c['rows']))
    fam = ''.join(f'<i>{x}</i>' for x in (('엄', '아') if lang == 'ko' else ('M', 'D')))
    scene = (f'<figure class="hh-scene"><div class="hh-app" aria-hidden="true">'
             f'<div class="hh-push"><img src="/assets/icons/apple-touch-icon.png" alt="" width="36" height="36"><div><p><b>{app}</b><time>{now}</time></p><strong>{title}</strong><span>{sub}</span></div></div>'
             f'<div class="hh-head"><span class="pic"><img src="/assets/img/mascot/sit.webp" alt="" width="480" height="522"></span><b>{c["dog"]}</b></div>'
             f'<div class="hh-gauges">{gauge_card("poop", m)}{gauge_card("pee", m)}</div>'
             f'<div class="hh-rows">{rows}</div></div>'
             f'<figcaption class="hh-cap"><span class="fam">{fam}</span>{c["cap"]}</figcaption></figure>')
    bento = f'''
<div class="bento">
<div class="bento-col">
<a class="bcard b-pink tall" href="#step-2"><span class="chip">{c['b1'][0]}</span><h3 class="h3">{c['b1'][1]}</h3><p>{sb(c['b1'][2])}</p>
<div class="toasts" aria-hidden="true">{toasts}</div><img class="dog" src="/assets/img/mascot/pooping.webp" alt="" loading="lazy"><span class="go">{ARROW_R}</span></a>
<a class="bcard b-lav" href="#step-4"><span class="chip">{c['b2'][0]}</span><h3 class="h3">{c['b2'][1]}</h3><p>{sb(c['b2'][2])}</p>
<img class="obj" src="/assets/img/emoji/love_letter.webp" alt="" loading="lazy"><span class="go">{ARROW_R}</span></a>
</div>
<div class="bento-col">
<a class="bcard b-green" href="#step-1"><span class="chip">{c['b3'][0]}</span><h3 class="h3">{c['b3'][1]}</h3><p>{sb(c['b3'][2])}</p><span class="go">{ARROW_R}</span></a>
<a class="bcard b-photo tall" href="#step-5"><img class="bg" src="/assets/img/photo/lawn-walk-900.webp" alt="{'잔디밭을 산책하는 강아지' if lang == 'ko' else 'A dog walking on the lawn'}" loading="lazy"><span class="chip">{c['b4'][0]}</span><h3 class="h3">{c['b4'][1]}</h3><p>{sb(c['b4'][2])}</p><span class="go">{ARROW_R}</span></a>
</div>
</div>'''
    body = f'''
<section class="how-hero snap-sec"><div class="wrap hh-grid">
<div class="hh-text"><h1 class="h1" data-mo>{c['h']}</h1><p class="lead mo-fade">{c['lede']}</p>
</div>
{scene}
<ol class="hh-steps">{route}</ol>
</div></section>
{steps}
<section class="sec-more snap-sec"><div class="wrap"><div class="center-head rise"><span class="pill-tag">{c['more_tag']}</span><h2 class="h2">{c['more_h']}</h2></div>{bento}</div></section>
{faq_block(lang, HOME_FAQ[lang])}
{cta_soft(lang)}
'''
    write(url('how', lang), page(lang, 'how', c['title'], c['desc'], body, f'/assets/og/poopiemate-{lang}.jpg', active='how', ld=[faq_ld(HOME_FAQ[lang])]))


# ═════════════════════════════════════════════════════════ 이야기 (캔버스 「v2 이야기」)
STORY = {  # 12-15 다시 씀 — 통합 브랜드전략: 고객(둘이서 실외배변 강아지를 돌보는 집)의 전화 문제 → 버튼 하나 → 세 단계, 메로나는 증거와 얼굴. 사실은 10-07 원글 그대로
    'ko': {
        'title': '저희도 매일 “똥 쌌어?” 전화했어요', 'cat': '우리 강아지 이야기', 'date': '2026.10.07', 'by': '메로나 보호자, 진',
        'excerpt': '실외배변 진도믹스를 맞벌이 둘이서 돌보며 하루에도 몇 번씩 하던 확인 전화. 그 전화를 버튼 하나로 바꾼 이야기예요.',
        'blocks': [
            ('p', '“로나 똥 쌌어?” 저희 부부는 하루에도 몇 번씩 이 전화를 했어요. 아침에 누가 나갔는지, 응가는 했는지, 쉬는 몇 번 했는지. 실외배변 강아지를 둘이서 돌보는 집이라면 아마 익숙한 전화일 거예요.'),
            ('h2', '집에서는 절대 안 싸는 아이'),
            ('p', '저희 집 강아지 메로나는 네 살, 13kg의 하얀 진도믹스예요. 응가도 쉬도 꼭 밖에서만 해요. 패드를 깔아 줘도, 아무리 오래 참아도 꼭 밖에 나가야 해요. 나가고 싶을 때는 현관에서 신발을 물어 와요.'),
            ('p', '한국 토종개인 진돗개는 열에 아홉이 실외배변을 한다고 할 만큼, 집 안에서는 볼일을 보지 않는 견종으로 알려져 있어요. 진돗개와 비숑이 섞인 메로나도 그 습관을 그대로 물려받았어요. 그래서 비가 오나 눈이 오나 하루 세 번, 꼭 산책을 나가요.'),
            ('clips', [('potty-morning', '아침 산책에서도'), ('potty-pee', '쉬도 꼭 밖에서')], '오늘의 똥 스팟을 찾아서'),
            ('h2', '하루에도 몇 번씩 하던 전화'),
            ('p', '저희 부부는 둘 다 일을 해서 산책을 나눠서 해요. 문제는 그다음이었어요. 아침에 몇 시에 나가서 산책을 얼마나 했는지, 응가는 했는지, 쉬는 몇 번 했는지. 매번 전화해서 확인해야 했거든요.'),
            ('quote', ['로나 똥 쌌어?', '아침 산책에 몇 번 똥 쌌어?', '저녁엔 누가 나갈래?'], '하루에도 몇 번씩 오가던 전화'),
            ('p', '누가 언제 산책을 나갈지도 매번 전화로 맞춰야 했는데, 생각보다 쉽지 않았어요. 실외배변만 하는 아이라 응가를 언제 했는지는 건강과도 바로 이어졌어요. 하루 종일 참고 있는 건 아닌지, 마지막 응가가 몇 시간 전이었는지 늘 마음이 쓰였어요.'),
            ('p', '결국 엄마인 저는 재택근무를 할 수 있는 일을 하게 됐어요. 그리고 생각했어요. 매번 이렇게 연락하는 것보다, 차라리 앱을 만들자.'),
            ('h2', '그 전화를 버튼 하나로'),
            ('p', '그렇게 만든 게 응가메이트예요. 한 사람이 응가·쉬를 기록하면 가족 모두의 폰에 바로 알림이 가요. 누가 언제 산책하고 치웠는지는 하루 타임라인으로 모아 보고, 바쁜 날엔 산책을 부탁하고, 다녀오면 고맙다고 하트를 보내요.'),
            ('p', '배변 텀으로 차오르는 응가·쉬 게이지는 “오늘은 좀 오래 참고 있네”를 가족 모두가 같이 알아차리게 해 줘요. 한여름에는 언제 나가야 발바닥이 뜨겁지 않을지가 늘 고민이어서, 체형과 털, 나이에 날씨를 더한 산책 안전도도 넣었어요.'),
            ('h2', '시작은 세 단계면 돼요'),
            ('p', '강아지 프로필을 만들고, 링크 하나로 가족을 초대하고, 다녀오면 버튼 하나. 설치부터 첫 기록까지 1분이면 돼요. 가족 초대도, 기록도, 알림도 무료예요.'),
            ('h2', '메로나는 이렇게 우리 집에 왔어요'),
            ('p', '메로나의 엄마는 시골에서 짧은 목줄에 묶여 살던 강아지였어요. 원래 서울에서 키우던 강아지였는데, 주인이 시골에 버려두고 떠나 버렸대요. 그곳에서 들개와의 사이에 새끼들이 태어났고, 메로나는 그중 한 마리예요. 어디론가 팔려 갈 뻔했던 그때, 동물 구조 단체 WithAllAnimals(WAA)가 새끼들을 구조했어요.'),
            ('img', 'pair-rescue', 'WAA 인스타그램에서 처음 본 분홍이'),
            ('p', '저는 WAA 인스타그램에 올라온 사진에서 이 아이를 처음 봤어요. 그때 이름은 ‘분홍이’였어요. 임시보호로 시작했는데, 해외 입양을 생각하며 ‘로나’라는 영어 이름에 성 ‘메’를 붙여 메로나가 됐어요. 그러다 남편이 먼저 말했어요. 이 아이 없이는 못 살겠다고, 우리가 입양하자고요. 그렇게 임시보호는 입양이 됐어요.'),
            ('clips', [('first-meet', '처음 만난 날 밤'), ('first-lick', '바로 다음날!')], '우리 집에 온 첫날과 그다음 날'),
            ('p', '지금도 낯선 사람과 큰 소리, 트럭과 움직이는 사다리를 무서워하는 겁쟁이예요. 그래도 먹을 것 앞에서는 누구보다 용감한 먹보예요. 당근과 닭가슴살을 제일 좋아하고, 배가 고프면 앞발을 공손하게 내밀어요.'),
            ('mix', ['park-run', 'clip:paw'], '운동장에서 뛰놀고, 배고프면 공손하게 앞발'),
            ('h2', '응댕이는 메로나를 닮았어요'),
            ('p', '응가메이트의 캐릭터 응댕이는 메로나에서 왔어요. 똥 모양 얼굴에 축 처진 큰 귀, 먹보에 겁쟁이, 배고프면 앞발을 내미는 것까지요. 메로나는 저희 결혼식에서 화견도 했고, 그 뒤로 해마다 셋이 가족사진을 찍어요.'),
            ('img', 'pair-family', '2025년 가족사진'),
            ('p', '실외배변 강아지를 둘이서 돌본다면, 응가메이트가 “똥 쌌어?” 전화를 줄여 주면 좋겠어요. 오늘도 메로나는 최고의 똥 스팟을 찾아 산책을 나가요.'),
        ]},
    'en': {
        'title': '“Did she poop?” We used to call every day, too', 'cat': 'Our dog', 'date': 'Oct 7, 2026', 'by': 'Jin, Melona’s owner',
        'excerpt': 'Two working parents, one Jindo mix who only goes outside, and the check-in calls we made every day, until we turned them into one tap.',
        'blocks': [
            ('p', '“Did Lona poop?” My husband and I made that call several times a day. Who took her out this morning? Did she poop? How many pees? If you share a dog who only goes outside, you probably know that call too.'),
            ('h2', 'A dog who never goes indoors'),
            ('p', 'Our dog Melona is four, a 13 kg white Jindo mix. She only poops and pees outside. Not on a pad, not even when she’s been holding it for hours. When she wants to go out, she brings us a shoe from the doorway.'),
            ('p', 'The Jindo, Korea’s native breed, is known for refusing to go indoors. It’s often said nine in ten Jindos only go outside, and our Jindo-Bichon mix inherited that habit, all of it. So rain or snow, she goes out three times a day.'),
            ('clips', [('potty-morning', 'On the morning walk'), ('potty-pee', 'Pees outside too')], 'Searching for today’s poop spot'),
            ('h2', 'The calls we made every day'),
            ('p', 'We both work, so we split the walks. The trouble came after. What time did she go out this morning, and how long was the walk? Did she poop? How many pees? We had to call and check every time.'),
            ('quote', ['Did Lona poop?', 'How many poops on the morning walk?', 'Who’s going out tonight?'], 'The calls we traded every single day'),
            ('p', 'Lining up who walks her when, one phone call after another, was harder than it sounds. For a dog who only goes outside, when she last pooped is a health question too. We always wondered whether she’d been holding it all day.'),
            ('p', 'In the end, I — Mom — found work I could do from home. And I thought: rather than calling like this every time, why not build an app?'),
            ('h2', 'Turning that call into a button'),
            ('p', 'That app is POOPIEMATE. One person logs a poop or pee and everyone in the family gets an alert right away. A daily timeline shows who walked and cleaned up, you can ask someone else to take the walk on a busy day, and send a heart when they’re back.'),
            ('p', 'The potty gauges fill up with her rhythm, so the whole family notices when she’s been holding it a little too long. And because hot pavement worried us every summer, we added a walk safety score that combines body type, coat and age with the weather.'),
            ('h2', 'Three steps to start'),
            ('p', 'Make your dog’s profile, invite your family with one link, and tap one button after every walk. From install to first log takes about a minute. Invites, logs and alerts are all free.'),
            ('h2', 'How Melona came home'),
            ('p', 'Her mother lived on a short chain in the countryside. She had been someone’s dog in Seoul, until her owner abandoned her out there and left. She had puppies with a stray dog, and Melona is one of them. They were about to be sold off to who knows where when the animal rescue group WithAllAnimals (WAA) rescued them.'),
            ('img', 'pair-rescue', 'Bunhong, as I first saw her on WAA’s Instagram'),
            ('p', 'I first saw her in a photo on WAA’s Instagram, back when she was called “Bunhong” — little pinky. We started by fostering her. Hoping to find her a home abroad, I gave her an English name, Lona, and the family name Me, and she became Melona. Then my husband said it first: we can’t live without her, let’s adopt her. And so fostering turned into adoption.'),
            ('clips', [('first-meet', 'The night we first met'), ('first-lick', 'The very next day!')], 'Her first night with us, and the day after'),
            ('p', 'She’s still a scaredy-cat around strangers, loud voices, trucks and moving ladders, but the bravest of us all in front of food. She loves carrots and chicken breast, and when she’s hungry she politely offers a paw.'),
            ('mix', ['park-run', 'clip:paw'], 'Running at the dog park, and a polite paw when she’s hungry'),
            ('h2', 'Poochie looks just like her'),
            ('p', 'Our mascot Poochie comes straight from Melona: a poop-shaped face, big floppy ears, a foodie and a scaredy-cat who offers a paw when she’s hungry. Melona was even the flower dog at our wedding, and ever since, the three of us take a family photo every year.'),
            ('img', 'pair-family', 'Our 2025 family photo'),
            ('p', 'If you share a dog who only goes outside, we hope POOPIEMATE cuts down on the “Did she poop?” calls. And today, as always, Melona is out looking for the best poop spot.'),
        ]},
}


# 링크드인에 올린 글(2026.10.24)을 옮긴 것 — 사진은 src/prepare_assets.py solo
SOLO = {
    'ko': {
        'title': '개발자에서 1인 빌더로, 응가메이트 이야기', 'cat': '만드는 이야기', 'date': '2026.10.28', 'by': '응가메이트를 만든 개발자, 진',
        'excerpt': 'ComfyUI를 나와 기획, 디자인, 개발, 영상, 스토어 심사, 마케팅까지 혼자 해 온 이야기. 첫 버전 120명에서 가족 돌봄 앱 2.0.0까지.',
        'blocks': [
            ('h2', 'AI가 개발자의 일을 대신하기 시작했을 때'),
            ('p', '실리콘밸리 AI 스타트업 ComfyUI에서 원격 개발자로 일하면서 뛰어난 동료들에게 많이 배우고 성장했어요. 그런데 프론트엔드 개발자의 많은 일이 AI로 대체되는 걸 보면서 제 직업에 대해 다시 생각해 보게 됐어요.'),
            ('p', '항상 ‘AI가 개발자를 대체할 테니 그 전까지 한탕 벌고 은퇴하겠다’는 말을 농담처럼 했는데, 정말 그 시기가 눈앞에 다가오니 고민이 많아졌어요. 그래서 ComfyUI를 나와 제 서비스를 만들어 보기로 했어요.'),
            ('p', '3월에 수원창업지원센터 입주기업으로 선정됐고, 4월에 퇴사했어요. 그렇게 1인 빌더로 응가메이트를 만들었어요. 기획, 디자인, 개발, 영상 제작, 스토어 심사, 마케팅까지 전부 다요!'),
            ('h2', '응가메이트는 이런 앱이에요'),
            ('p', '응가메이트는 실외배변 강아지의 배변을 기록하고 실시간 알림을 주는 앱이에요. 가족 중 한 사람이 기록하면 모두에게 바로 알림이 가고, 누가 언제 산책하고 기록했는지 하루 타임라인으로 모아 봐요. 바쁜 날엔 다른 가족에게 산책을 부탁할 수 있어요.'),
            ('p', '강아지 체형 같은 자세한 정보를 바탕으로 산책 안전도를 알려 주고, 산책 루틴 시간에 비 소식이 있으면 미리 알림을 보내서 비 오기 전에 산책을 다녀올 수 있게 해 줘요.'),
            ('img', 'solo-app-ko', '가족과 함께 챙기는 댕댕이 응가·산책'),
            ('h2', '시작은 우리 집 강아지 메로나'),
            ('p', '시작은 우리 집 강아지 메로나였어요. 학대받던 곳에서 WAA가 구조한 진도믹스인데, 진돗개가 대부분 그렇듯 응가도 쉬도 밖에서만 해요. 그래서 비가 오나 눈이 오나 하루 세 번은 나가야 해요.'),
            ('p', f'맞벌이라 산책을 나눠 하다 보니 “로나 똥 쌌어?” 하는 전화를 하루에도 몇 번씩 했어요. 그 전화를 버튼 하나로 바꾸고 싶었어요. 메로나 이야기는 <a href="{PATHS["why"][0]}">응가메이트를 만든 이유</a>에 더 자세히 적어 두었어요.'),
            ('h2', '첫 버전, 그리고 데이터가 알려 준 것'),
            ('p', '전에 네이버 클로바X 해커톤에서 젤리레터로 우수 프로젝트에 선정된 적이 있어요. 응가메이트는 처음에 젤리레터의 디자인과 개발 소스를 이용해 빠르게 만들었고, 첫 버전으로 유저 120명을 모았어요.'),
            ('row', ['solo-jelly-letter', 'solo-jelly-app'], '세상을 떠난 반려동물이 보호자에게 편지를 보내 주는 젤리레터'),
            ('p', '그런데 데이터를 보니 혼자 강아지를 돌보는 유저는 거의 다 떠났어요. 남은 건 강아지를 여러 마리 키우는 집과, 한 마리를 가족이 같이 돌보는 집이었어요. 그래서 다견 기능을 먼저 냈어요.'),
            ('h2', '노트북 없이 떠난 3주'),
            ('p', '그동안 쉴 새 없이 달리며 일했어요. 번아웃에서 좀 회복하고 싶어서 혼자 3주 동안 유럽 여행을 다녀왔어요. 노트북도 두고 가서 강제로 디지털 디톡스를 했는데, 그동안 ‘돌아가면 응가메이트 디자인을 다시 하고 꼭 잘 만들어야지’ 하는 생각을 했어요.'),
            ('mix', ['solo-trip-cliffs', 'solo-trip-italy', 'solo-trip-dog-sofa'], '노트북 없이 떠난 3주, 그리고 머물던 에어비앤비의 강아지'),
            ('p', '마침 그 3주 사이에 좋은 AI 모델들이 나와서 개발도, 디자인도, 모션그래픽도 훨씬 쉬워져 있었어요. 돌아와서 응가메이트를 가족 돌봄 앱으로 바꿨고, 일주일 만에 2.0.0을 직접 다시 디자인하고 개발하고, Claude로 모션그래픽까지 만들어 SNS 계정도 열었어요.'),
            ('h2', '물어볼 필요 없어요, 응가메이트가 알려줘요'),
            ('p', '처음 문구는 “비가 오나 눈이 오나, 실외배변 루틴을 지켜요”였어요. 지금은 응댕이라는 캐릭터를 만들고 이렇게 바꿨어요.'),
            ('quote', ['“응댕이 아침에 똥 쌌어?”', '물어볼 필요 없어요.', '응가메이트가 알려줘요.'], '지금의 응가메이트 문구'),
            ('p', '기록하는 과정에는 게이미피케이션을 넣었어요. 온보딩에서 입력한 산책 루틴을 기준으로 응가 게이지와 쉬야 게이지의 표정이 바뀌어서 ‘오늘 좀 오래 참고 있네’를 가족이 같이 알아채고, 산책을 다녀온 가족에게는 고맙다고 하트를 보내요. 곧 나올 2.1.0에서는 산책 부탁이 종이비행기로 날아가고, 받은 하트가 분홍 편지에서 쏟아져요.'),
            ('p', '지금 유저는 150명 정도예요. 매일 기록하는 사람이 10명, 일주일에 4일 이상 기록하는 사람이 30명쯤 돼요. 작은 숫자지만 저한테는 아주 큰 힘이 돼요.'),
            ('h2', '응가메이트로 하고 싶은 일'),
            ('p', '응가메이트는 실외배변을 하는 중대형견의 돌봄 난이도를 낮추려고 만든 서비스예요. 돌보는 일이 쉬워지면 진돗개와 진도믹스를 가족으로 맞는 집도 늘어날 거라고 믿어요. 저를 아는 분들은 다 아시겠지만, 저는 WAA 구조단체 스태프로도 일했고 강아지에 진심이에요.'),
            ('img', 'park-run', '운동장에서 뛰노는 우리 집 진도믹스, 메로나'),
            ('p', 'AI 시대에는 목표와 가치를 스스로 만드는 사람이 되는 게 중요하다고 생각해요. 제 목표는 우리나라 토종견들이 보호소에서 안락사당하지 않게 하는 것이고, 제 가치는 중대형견이 가정 안에서 사랑받으며 행복한 산책을 하도록 돕는 거예요.'),
        ]},
    'en': {
        'title': 'From developer to solo builder: the POOPIEMATE story', 'cat': 'Making the app', 'date': 'Oct 28, 2026', 'by': 'Jin, developer of POOPIEMATE',
        'excerpt': 'Leaving ComfyUI and building POOPIEMATE alone, from design and code to store reviews and marketing: 120 first users, then the 2.0.0 family care app.',
        'blocks': [
            ('h2', 'When AI started doing a developer’s job'),
            ('p', 'Working remotely as a developer at ComfyUI, a Silicon Valley AI startup, I learned a lot from brilliant teammates and grew. But as AI took over more and more of a frontend developer’s work, I started rethinking my job.'),
            ('p', 'I used to joke that AI would replace developers someday and that I’d cash in and retire before then. Now that the moment is actually here, I’ve had a lot to think about. So I decided to leave ComfyUI and build my own product.'),
            ('p', 'In March, the Suwon Startup Support Center selected me as a resident company, and in April I left. I built POOPIEMATE as a solo builder. Planning, design, development, video, store reviews, marketing: all of it!'),
            ('h2', 'What POOPIEMATE does'),
            ('p', 'POOPIEMATE is an app that logs an outdoor-only dog’s poops and pees and sends real-time alerts. When one family member logs one, everyone gets a notification right away, and a daily timeline shows who walked and logged, and when. On a busy day you can ask someone else to walk.'),
            ('p', 'It scores walk safety from details like your dog’s build, and if rain is forecast for your walk time, it alerts you early so you can walk before it.'),
            ('img', 'solo-app-en', 'POOPIEMATE today'),
            ('h2', 'It started with our dog Melona'),
            ('p', 'It started with our dog Melona, a Jindo mix WAA rescued from abuse. Like most Jindos, she only goes outside, so rain or snow, she needs three walks a day.'),
            ('p', f'We both work and split the walks, so we kept calling each other to ask, “Did Lona poop?” I wanted to turn that call into one tap. I wrote more about Melona in <a href="{PATHS["why"][1]}">Why I built POOPIEMATE</a>.'),
            ('h2', 'The first version, and what the data said'),
            ('p', 'My JellyLetter was picked as an outstanding project at a Naver CLOVA X hackathon. I built POOPIEMATE’s first version quickly on top of JellyLetter’s design and code, and it reached 120 users.'),
            ('row', ['solo-jelly-letter', 'solo-jelly-app'], 'JellyLetter, where a pet who has passed away sends letters to their family'),
            ('p', 'Then the data showed that people caring for a dog alone almost all left. Multi-dog homes and families sharing one dog stayed. So I shipped multi-dog support first.'),
            ('h2', 'Three weeks without a laptop'),
            ('p', 'After running nonstop, I went to Europe alone for three weeks to recover from burnout. I left my laptop at home, a forced digital detox, and kept thinking: when I get back, I’ll redesign POOPIEMATE and build it properly.'),
            ('mix', ['solo-trip-cliffs', 'solo-trip-italy', 'solo-trip-dog-sofa'], 'Three weeks without a laptop, and the dog at the Airbnb where I stayed'),
            ('p', 'Better AI models came out in those three weeks, and development, design and even motion graphics got much easier. When I got back, I turned POOPIEMATE into a family care app. In one week I redesigned and built 2.0.0 myself, made motion graphics with Claude and set up our social accounts.'),
            ('h2', 'No need to ask. POOPIEMATE tells you'),
            ('p', 'The first tagline was “Keep the outdoor potty routine, rain or snow.” Now we have a character, Poochie, and a new line.'),
            ('quote', ['“Did Poochie poop this morning?”', 'No need to ask.', 'POOPIEMATE tells you.'], 'Our tagline today'),
            ('p', 'Logging is gamified. The poop and pee gauges change their faces based on the walk routine you set during onboarding, so the family can see when she’s been holding it, and you send a thank-you heart to whoever walked her. In 2.1.0, coming soon, walk requests fly off as paper planes and hearts pour out of a pink letter.'),
            ('p', 'About 150 people use it now. Around 10 log every day, and about 30 log four or more days a week. Small numbers, but they keep me going.'),
            ('h2', 'What I want POOPIEMATE to do'),
            ('p', 'POOPIEMATE exists to make caring for medium and large outdoor-only dogs easier. I believe that when care gets easier, more families will welcome Jindos and Jindo mixes. As most people who know me probably know, I’ve also worked as staff at the rescue group WAA, and I’m all in when it comes to dogs.'),
            ('img', 'park-run', 'Our Jindo mix Melona, running at the dog park'),
            ('p', 'In the age of AI, I think it matters to be someone who creates their own goals and values. My goal is that Korea’s native dogs are no longer euthanized in shelters. The value I want to create is helping medium and large dogs be loved at home and go on happy walks.'),
        ]},
}
# 글 키 → (본문, 올린 날, 고친 날, 분류 번호, 목록 썸네일·글 머리, 공유 이미지) — 목록에는 새 글이 먼저
POSTS = {  # 'solo'(개발자에서 1인 빌더로)는 12-15에 내렸다 — 통합 브랜드전략: 개인 브랜딩 서사는 지니 스레드의 이야기. 글은 SOLO에 그대로 있다
    'why': (STORY, '2026-10-07', '2026-12-15', 1, '/assets/img/story-thumb-{lang}.webp', '/assets/og/story-{lang}.jpg'),
}


THUMB_POS = {'park-run': '50% 60%'}  # 썸네일에서 강아지가 가운데 오게 — 사진마다 잘라 보일 위치
LANDSCAPE = {'pair-rescue', 'pair-wedding', 'pair-family', 'solo-app-ko', 'solo-app-en'}  # 나머지 사진은 세로 — 원본 비율 그대로, 폭만 좁게


def post_head(meta, title, art):
    return f'<p class="post-meta">{meta}</p><h1 class="post-h1">{title}</h1>{art}'


def story_list(lang):
    c = {'ko': ('이야기', '응가메이트를 만든 가족이 겪은 이야기를 모아요', '이야기 — 응가메이트를 만든 가족 이야기', '응가메이트를 만든 가족과 우리 집 강아지 이야기. “우리 강아지 똥 쌌어?” 전화가 버튼 하나가 되기까지를 기록해요.',
                ['전체', '우리 강아지 이야기', '보호자 이야기'],
                [('우리 강아지 이야기', '[다음 글] 비가 오나 눈이 오나, 똥책 사계절', '밖에서만 싸는 강아지와 보내는 사계절. 날씨 따라 달라지는 산책 루틴 이야기.', 'photo:park-run')], '준비 중'),
         'en': ('Stories', 'Notes from the family behind POOPIEMATE', 'Stories — The family behind POOPIEMATE', 'Stories from the family and the rescued Jindo mix behind POOPIEMATE, and how “Did she poop?” calls turned into one tap.',
                ['All', 'Our dog', 'Owner stories'],
                [('Our dog', '[Coming up] Rain or snow: a year of potty walks', 'Four seasons with a dog who only goes outside, and how the walk routine changes with the weather.', 'photo:park-run')], 'Coming soon')}[lang]
    cats = c[4]
    chips = ''.join(f'<button type="button" data-cat="{"all" if i == 0 else i}" aria-pressed="{"true" if i == 0 else "false"}">{x}</button>' for i, x in enumerate(cats))
    first = ''
    for key, (src, date, _, cat, thumb, _) in POSTS.items():
        s = src[lang]
        first += (f'<a class="post-card" data-cat="{cat}" href="{url(key, lang)}"><span class="thumb"><img src="{thumb.format(lang=lang)}" alt="{escape(_text(s['title']))}" loading="lazy" width="1600" height="1000">{new_badge(date)}</span>'
                  f'<span class="cat">{cats[cat]}</span><b>{s["title"]}</b><span class="ex">{sb(s["excerpt"])}</span><time datetime="{date}">{s["date"]}</time></a>')
    soon = ''
    for cat, t, ex, art in c[5]:
        pos = THUMB_POS.get(art[6:])
        thumb = (f'<img src="/assets/img/photo/{art[6:]}-900.webp" alt="{escape(_text(t))}" loading="lazy"{f" style={chr(34)}object-position:{pos}{chr(34)}" if pos else ""}>' if art.startswith('photo:')
                 else '<span class="emoji-tile"><img src="/assets/img/emoji/house.webp" alt=""><img src="/assets/img/emoji/growing_heart.webp" alt=""></span>')
        soon += (f'<div class="post-card soon" data-cat="{cats.index(cat)}" aria-disabled="true"><span class="thumb">{thumb}</span>'
                 f'<span class="cat">{cat}</span><b>{t}</b><span class="ex">{sb(ex)}</span><span class="date">{c[6]}</span></div>')
    body = f'''
<section class="list-page"><div class="wrap-list">
{list_head('love_letter', c[0], c[1])}
<div class="chips" data-filter role="group" aria-label="{c[0]}">{chips}</div>
<div class="post-grid">{first}{soon}</div>
{empty_state(lang, 'story')}
</div></section>
'''
    write(url('story', lang), page(lang, 'story', c[2] + (' | 응가메이트' if lang == 'ko' else ''), c[3], body, default_og(lang), active='story', og_fixed=True,
                                  ld=[list_ld(lang, c[2], url('story', lang), [(_text((POSTS[k][0])[lang]['title']), url(k, lang)) for k in POSTS]), crumbs_ld(lang, (GUIDE_COPY_NAME['story'][lang], url('story', lang)))]))


def photo_size(name):
    from PIL import Image
    with Image.open(ROOT / f'assets/img/photo/{name}-1600.webp') as im:
        return im.size


def photo_img(name, sizes, alt=''):
    w, h = photo_size(name)
    return (f'<img src="/assets/img/photo/{name}-1600.webp" srcset="/assets/img/photo/{name}-900.webp 900w, /assets/img/photo/{name}-1600.webp 1600w" '
            f'sizes="{sizes}" width="{w}" height="{h}" alt="{escape(alt)}" loading="lazy">')


def clip_size(name):
    out = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height', '-of', 'csv=p=0',
                          str(ROOT / f'assets/video/story-{name}.mp4')], capture_output=True, text=True).stdout
    return tuple(int(x) for x in re.findall(r'\d+', out)[:2])  # 새 ffprobe는 값 사이에 빈 줄을 넣기도 한다


def story_clip(name, label, lang, cap=True):
    """글 사이 세로 영상 — 화면에 들어오면 소리 없이 돌고, 버튼으로 원본 소리를 켠다 (site.js)."""
    on, off = {'ko': ('소리 켜기', '소리 끄기'), 'en': ('Sound on', 'Sound off')}[lang]
    has_sound = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'a', '-show_entries', 'stream=index', '-of', 'csv=p=0',
                                str(ROOT / f'assets/video/story-{name}.mp4')], capture_output=True, text=True).stdout.strip()
    sound = (f'<button class="clip-sound" type="button" data-clip-sound data-on="{on}" data-off="{off}" aria-pressed="false" aria-label="{on}">{SOUND_OFF}{SOUND_ON}</button>'
             if has_sound else '')
    w, h = clip_size(name)
    ratio = '' if (w, h) == (720, 1280) else f' style="aspect-ratio:{w} / {h}"'  # 기본은 9:16 (css), 잘라 낸 영상만 제 비율로
    return (f'<div class="clip" data-clip><div class="clip-box"{ratio}><video muted loop playsinline preload="none" controlslist="nodownload noremoteplayback" disablepictureinpicture '
            f'poster="/assets/video/story-{name}.webp?v={ASSET_V}" width="{w}" height="{h}" aria-label="{escape(label)}"><source src="/assets/video/story-{name}.mp4?v={ASSET_V}" type="video/mp4"></video>'
            f'{sound}</div>'
            f'{f"<span class=\"clip-cap\">{label}</span>" if cap else ""}</div>')


def next_post(lang, key):
    """글 끝의 다음 글 — 홈의 이야기 카드(크림 바탕, 그림 + 라벨·제목·요약·더 보기)와 같은 모양.
    목록 순서(새 글 먼저)로 다음 것, 마지막 글이면 맨 앞 글로."""
    keys = list(POSTS)
    if len(keys) < 2:  # 글이 하나뿐이면 자기 자신을 가리키게 되니 다음 글 카드는 없다
        return ''
    nxt = keys[(keys.index(key) + 1) % len(keys)]
    src, _, _, _, thumb, _ = POSTS[nxt]
    s = src[lang]
    # 카드 전체가 링크 — 그림·제목·요약 어디를 눌러도 다음 글로
    return (f'<a class="story-card next-card" href="{url(nxt, lang)}"><span class="next-art"><img src="{thumb.format(lang=lang)}" alt="{escape(_text(s['title']))}" width="1600" height="1000" loading="lazy"></span>'
            f'<div class="story-text">{label(T[lang]["next"], "gold")}<h2 class="h2">{s["title"]}</h2><p>{s["excerpt"]}</p>'
            f'<span class="more-link">{T[lang]["read"]}{ARROW_R}</span></div></a>')


def story_post(lang, key):
    src, date, modified, _, thumb, og = POSTS[key]
    s = src[lang]
    out = []
    for b in s['blocks']:
        if b[0] == 'p':
            out.append(f'<p>{b[1]}</p>')
        elif b[0] == 'quote':
            lines = ''.join(f'<p>{x}</p>' for x in b[1])
            out.append(f'<blockquote class="pull">{lines}<cite>{b[2]}</cite></blockquote>')
        elif b[0] == 'img':
            o = 'l' if b[1] in LANDSCAPE else 'p'
            out.append(f'<figure class="fig {o}">{photo_img(b[1], "(min-width: 1100px) 1040px, 96vw" if o == "l" else "(min-width: 600px) 480px, 92vw", b[2])}<figcaption>{b[2]}</figcaption></figure>')
        elif b[0] == 'clips':
            out.append(f'<figure class="fig clips"><div class="clip-row">{"".join(story_clip(n, lab, lang) for n, lab in b[1])}</div><figcaption>{b[2]}</figcaption></figure>')
        elif b[0] == 'row':
            # 같은 높이로 나란히 — 사진 비율만큼 폭을 나눠 가진다
            # 사진마다 그림 설명(캡션)을 alt로 — 비워 두면 네이버 사이트 진단이 「Alt 속성 누락」으로 잡는다(11-06)
            imgs = ''.join(f'<span style="flex:{photo_size(n)[0] / photo_size(n)[1]:.3f}">{photo_img(n, "(min-width: 800px) 360px, 46vw", _text(b[2]))}</span>' for n in b[1])
            out.append(f'<figure class="fig row"><div class="row-in">{imgs}</div><figcaption>{b[2]}</figcaption></figure>')
        elif b[0] == 'mix':
            # 사진과 세로 영상을 같은 높이로 나란히 — 'clip:이름'은 영상
            cells = []
            for n in b[1]:
                if n.startswith('clip:'):
                    cells.append(f'<div style="flex:{clip_size(n[5:])[0] / clip_size(n[5:])[1]:.3f}">{story_clip(n[5:], b[2], lang, cap=False)}</div>')  # 영상 칸은 div — span 안에 div를 넣을 수 없다
                else:
                    cells.append(f'<span style="flex:{photo_size(n)[0] / photo_size(n)[1]:.3f}">{photo_img(n, "(min-width: 1100px) 600px, 54vw", _text(b[2]))}</span>')
            out.append(f'<figure class="fig l row mix"><div class="row-in">{"".join(cells)}</div><figcaption>{b[2]}</figcaption></figure>')
        elif b[0] == 'h2':
            out.append(f'<h2>{b[1]}</h2>')
    # 목록 썸네일과 같은 그림(홈의 폴라로이드 두 장, src/og.py)을 글 머리에 — 목록에서 누른 그 그림으로 글이 열리게
    art = f'<div class="post-hero"><img src="{thumb.format(lang=lang)}" alt="{escape(s["title"])}" width="1600" height="1000"></div>'
    body = f'''
<article class="post"><div class="wrap-post">
{post_head(f'<time datetime="{date}">{s["date"]}</time> · {s["by"]}', s['title'], art)}
<div class="prose">{''.join(out)}</div>
{next_post(lang, key)}
<div class="post-end two"><button class="btn-block btn-dark" type="button" data-share data-title="{escape(s['title'])}" data-copied="{T[lang]['copied']}">{SHARE_ICON}<span aria-live="polite">{T[lang]['share']}</span></button><a class="btn-block btn-grey" href="{url('story', lang)}">{T[lang]['back']}</a></div>
</div></article>
{cta_band(lang)}
'''
    ld = {'@context': 'https://schema.org', '@type': 'Article', 'headline': s['title'], 'description': s['excerpt'], 'datePublished': date, 'dateModified': modified, 'inLanguage': lang,
          'image': SITE + og.format(lang=lang), 'author': author_ld(lang),
          'publisher': org_ld(lang)}
    title = s['title'] + (' | 응가메이트 이야기' if lang == 'ko' else ' | POOPIEMATE')
    write(url(key, lang), page(lang, key, title, s['excerpt'], body, og.format(lang=lang), active='story', og_type='article', ld=[ld, crumbs_ld(lang, (GUIDE_COPY_NAME['story'][lang], url('story', lang)), (_text(s['title']), url(key, lang)))], og_fixed=True, og_title=_text(s['title']), og_desc=s['excerpt']))


# ═════════════════════════════════════════════════════════ 공지사항 — 앱에 올린 공지·업데이트 소식과 같은 글 (12-15)
# 글은 앱 DB(public.notices)가 원본이다. 앱에 소식을 올리거나 고친 날: python3 src/notices_sync.py → python3 src/build.py → 커밋·푸시.
# src/notices.json = [{id, slug, kind(newsletter·notice), date, expires, pinned, cta_url, ko:{title, body, cta}, en:{…}|null}] — 본문은 앱 글 그대로(빈 줄로 문단, 「- 」로 기능 제목)
NOTICES = json.loads((SRC / 'notices.json').read_text(encoding='utf-8')) if (SRC / 'notices.json').exists() else []
NOTICE_COPY = {
    'ko': {'h': '공지사항', 'sub': '앱 업데이트와 이벤트 소식을 알려드려요', 'title': '공지사항 | 응가메이트',
           'desc': '실외배변 강아지 보호자를 위한 기록 앱, 응가메이트의 업데이트와 이벤트 소식이에요. 앱에 올린 소식을 여기에도 같이 올려요.',
           'update': '업데이트', 'event': '이벤트', 'notice': '공지', 'new': '새 기능', 'closed': '마감된 공지예요', 'by': '응가메이트 팀', 'heads': '새로 생긴 것: ', 'suffix': ' | 응가메이트 공지사항'},
    'en': {'h': 'Notices', 'sub': 'App updates and events from POOPIEMATE', 'title': 'Notices | POOPIEMATE',
           'desc': 'Updates and events from POOPIEMATE, the shared potty & walk log for dogs who only go outside. Everything we post in the app, we post here too.',
           'update': 'Update', 'event': 'Event', 'notice': 'Notice', 'new': 'New', 'closed': 'This notice has ended', 'by': 'POOPIEMATE team', 'heads': 'What’s new: ', 'suffix': ' | POOPIEMATE Notices'},
}
NOTICE_TILES = ['#DDF4E6', '#EDE3FF', '#FFF3CC', '#FFE3F0', '#FFE9D6']  # 홈 기능 카드와 같은 파스텔
_EMOJI = re.compile('[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F\u200d]+')


def notice_path(n, lang):
    return f'{"" if lang == "ko" else "/en"}/notice/{n["slug"]}/'


def notice_body(text):
    """앱 글 본문(빈 줄로 문단) → HTML. 「- 제목」 또는 짧은 첫 줄은 기능 제목(h3), 「•」 줄은 목록, 「📲」로 시작하는 안내는 회색 상자.
    돌려주는 것: (html, 기능 제목들, 일반 문단들)"""
    out, heads, paras = [], [], []
    for blk in re.split(r'\n\s*\n', (text or '').strip()):
        lines = [l.strip() for l in blk.split('\n') if l.strip()]
        if not lines:
            continue
        if lines[0].startswith('📲'):
            out.append(f'<p class="nt-note">{"<br>".join(escape(_EMOJI.sub("", l).strip()) for l in lines)}</p>')
            continue
        if len(lines) > 1 and all(l.startswith(('•', '· ')) for l in lines):
            out.append('<ul>' + ''.join(f'<li>{escape(l.lstrip("•· ").strip())}</li>' for l in lines) + '</ul>')
            continue
        first = lines[0]
        short_head = len(lines) > 1 and len(first) <= 24 and not re.search(r'[,.!?。:]', first) and not _EMOJI.search(first) and not first.endswith('요')
        if first.startswith('- ') or short_head:
            h = first[2:].strip() if first.startswith('- ') else first
            heads.append(h)
            out.append(f'<h3>{escape(h)}</h3>')
            if lines[1:]:
                out.append('<p>' + '<br>'.join(escape(l) for l in lines[1:]) + '</p>')
            continue
        paras.append(' '.join(lines))
        out.append('<p>' + '<br>'.join(escape(l) for l in lines) + '</p>')
    return ''.join(out), heads, paras


def notice_live(n):
    return not n['expires'] or n['expires'] >= TODAY_KST


def notice_pic(n, lang):
    """앱 공지의 그림(src/notices_sync.py가 assets/img/notice/에 내려받는다). 없으면 None — 앱처럼 초록 무대를 쓴다"""
    p_ = (n.get('image') or {}).get(lang)
    return p_ if p_ and (ROOT / p_.lstrip('/')).exists() else None


def notice_og(n, lang):
    """공지 글의 공유 이미지 — 그 글의 그림을 1200×630으로(가운데 기준). 그림이 없으면 초록 무대"""
    pic = notice_pic(n, lang)
    if not pic:
        return '/assets/og/notice.jpg'
    src = ROOT / pic.lstrip('/')
    out = ROOT / 'assets/og/n' / (src.stem + '.jpg')
    if not out.exists() or out.stat().st_mtime < src.stat().st_mtime:
        out.parent.mkdir(parents=True, exist_ok=True)
        im = Image.open(src).convert('RGB')
        w = round(im.width * 630 / im.height)
        im = im.resize((w, 630), Image.LANCZOS).crop(((w - 1200) // 2, 0, (w - 1200) // 2 + 1200, 630))
        im.save(out, quality=88, optimize=True, progressive=True)
    return f'/assets/og/n/{out.name}'


def notice_meta(n, lang):
    """카드·검색 설명 한 줄, 종류 이름, 카드 그림 글자(버전)"""
    c, d = NOTICE_COPY[lang], n[lang]
    _, heads, paras = notice_body(d['body'])
    ver = re.search(r'(\d+\.\d+(?:\.\d+)?)', d['title'])
    if n['kind'] == 'newsletter':
        kind = c['update']
        summary = c['heads'] + ' · '.join(heads[:5]) if heads else (paras[0] if paras else d['title'])
    else:
        kind = c['event'] if n['cta_url'] else c['notice']
        body = [_EMOJI.sub('', p).strip() for p in paras if not re.match(r'(안녕하세요|Hi\b|Hello)', p)]
        body = [p if re.search(r'[.!?…]$', p) else p + '.' for p in (body[:1] + body[-1:] if len(body) > 1 else body)]
        summary = ' '.join(body) or d['title']
    summary = re.sub(r'\s+', ' ', _EMOJI.sub('', summary)).strip()
    if len(summary) > 150:
        summary = summary[:148].rsplit(' ', 1)[0] + '…'
    return summary, kind, (ver.group(1) if ver else (c['new'] if n['kind'] == 'newsletter' else kind))


def notice_date(d, lang):
    import datetime as _date
    return d.replace('-', '.') if lang == 'ko' else _date.date.fromisoformat(d).strftime('%b %-d, %Y')


def notice_list(lang):
    c = NOTICE_COPY[lang]
    items = sorted([n for n in NOTICES if n[lang]], key=lambda n: n['date'], reverse=True)
    items.sort(key=lambda n: not (n['pinned'] and notice_live(n)))  # 고정 글 먼저, 나머지는 최신순
    cards = ''
    for i, n in enumerate(items):
        d = n[lang]
        summary, kind, tile = notice_meta(n, lang)
        pic = notice_pic(n, lang)
        if pic:  # 앱 공지에 올린 그림 그대로(12-22) — 홈페이지 글이 앱과 다른 그림을 쓰지 않는다
            # 그림(2:1)을 자르지 않고 통째로 — 카드 바탕은 그림의 바탕색으로 이어서 상하좌우에 여백이 남는다
            bg = '#%02x%02x%02x' % Image.open(ROOT / pic.lstrip('/')).convert('RGB').getpixel((6, 6))
            thumb = f'<span class="thumb nt-pic" style="background:{bg}"><img src="{pic}?v={ASSET_V}" alt="" loading="lazy" width="1440" height="720">{new_badge(n["date"])}</span>'
        else:  # 그림 없는 글은 앱처럼 초록 무대
            thumb = f'<span class="thumb green"><img src="/assets/img/notice-hero.webp" alt="" loading="lazy" width="1038" height="510">{new_badge(n["date"])}</span>'
        cards += (f'<a class="post-card" href="{notice_path(n, lang)}">{thumb}<span class="cat">{kind}{"" if notice_live(n) else " · " + c["closed"]}</span>'
                  f'<b>{escape(d["title"])}</b><span class="ex">{escape(summary)}</span><time datetime="{n["date"]}">{notice_date(n["date"], lang)}</time></a>')
    body = f'''
<section class="list-page"><div class="wrap-list">
{list_head('megaphone', c['h'], c['sub'])}
<div class="post-grid">{cards}</div>
{empty_state(lang, 'notice')}
</div></section>
{faq_block(lang, HOME_FAQ[lang])}
{cta_band(lang)}
'''
    write(url('notice', lang), page(lang, 'notice', c['title'], c['desc'], body, default_og(lang), active='notice', ld=[faq_ld(HOME_FAQ[lang]), list_ld(lang, c['title'], url('notice', lang), [(n[lang]['title'], notice_path(n, lang)) for n in NOTICES if n[lang]]), crumbs_ld(lang, (GUIDE_COPY_NAME['notice'][lang], url('notice', lang)))], og_fixed=True))


def notice_posts(lang):
    c = NOTICE_COPY[lang]
    for n in NOTICES:
        d = n[lang]
        if not d:
            continue
        html_body, _, _ = notice_body(d['body'])
        summary, kind, _ = notice_meta(n, lang)
        pic = notice_pic(n, lang)
        art = (f'<img class="notice-hero pic" src="{pic}?v={ASSET_V}" alt="{escape(d["title"])}" width="1440" height="720">' if pic
               else '<img class="notice-hero" src="/assets/img/notice-hero.webp" alt="" width="1038" height="510">')
        og_img = notice_og(n, lang)
        back = f'<a class="btn-block btn-grey" href="{url("notice", lang)}">{T[lang]["back"]}</a>'
        if not notice_live(n):
            end = f'<p class="nt-note">{c["closed"]}</p><div class="post-end">{back}</div>'
        else:
            href = n['cta_url'] if n['cta_url'] and n['cta_url'].startswith('http') else ''
            if href.startswith(SITE + '/'):  # 우리 사이트 주소는 언어에 맞게
                href = href[len(SITE):]
                if lang == 'en' and not href.startswith('/en/'):
                    href = '/en' + href
            label = d['cta'] if href and d['cta'] else T[lang]['cta']
            href = escape(href) if href else f'/download/?lang={lang}&amp;from=notice'  # 앱 안 주소(app:home)나 버튼 없는 소식은 무료로 시작하기
            end = f'<div class="post-end two">{back}<a class="btn-block btn-dark" href="{href}">{escape(label)}</a></div>'
        body = f'''
<article class="post"><div class="wrap-post">
{post_head(f'{kind} · <time datetime="{n["date"]}">{notice_date(n["date"], lang)}</time> · {c["by"]}', escape(d['title']), art)}
<div class="prose nt-body">{html_body}</div>
{end}
</div></article>
{cta_band(lang)}
'''
        write(notice_path(n, lang), page(lang, 'notice_post', d['title'] + c['suffix'], summary, body, og_img, active='notice', og_fixed=True, og_title=d['title'], og_desc=summary,
                                         ko_path=notice_path(n, 'ko'), en_path=notice_path(n, 'en') if n['en'] else None, og_type='article',
                                         ld=[{'@context': 'https://schema.org', '@type': 'Article', 'headline': d['title'], 'description': summary, 'inLanguage': lang, 'datePublished': n['date'], 'dateModified': n['date'],
                                              'mainEntityOfPage': f'{SITE}{notice_path(n, lang)}', 'image': SITE + og_img, 'author': org_ld(lang), 'publisher': org_ld(lang)},
                                             crumbs_ld(lang, (GUIDE_COPY_NAME['notice'][lang], url('notice', lang)), (d['title'], notice_path(n, lang)))]))


# ═════════════════════════════════════════════════════════ 정책 (옛 poopiemate-legal에서 옮겨 옴 — 본문은 그대로, 겉모양만)
LEGAL_DESC = {
    'privacy': ('응가메이트가 어떤 개인정보를 왜 모으고 어떻게 지키는지 알려드려요. 수집 항목, 이용 목적, 보관 기간, 이용자의 권리를 담았어요.',
                'What personal data POOPIEMATE collects, why, how long we keep it and how we protect it, plus your rights under Korean, UK and EU law.'),
    'terms': ('응가메이트를 쓸 때 지켜야 할 약속과 서비스 이용 조건을 담은 이용약관이에요. 금지 콘텐츠 신고 방법도 안내해요.',
              'The terms for using POOPIEMATE: your account, family sharing, prohibited content and how to report it, and our responsibilities.'),
    'location': ('응가메이트가 산책 위치와 배변 자리를 어떻게 받고, 가족에게 어떻게 보여 주고, 언제 지우는지 정한 위치기반서비스 이용약관이에요.',
                 'How POOPIEMATE receives your walk location and potty spots, shows them to your family, and deletes them: our location-based services terms.'),
    'support': ('응가메이트를 쓰다 궁금한 점이 생기면 이메일로 물어봐 주세요. 자주 묻는 질문과 계정 삭제 방법도 안내해요.',
                'Questions about POOPIEMATE? Email us. Answers to common questions and how to delete your account.'),
    'licenses': ('응가메이트 앱에 쓰인 오픈소스 소프트웨어와 각 라이선스 전문을 모았어요.',
                 'Open-source software used in the POOPIEMATE app, with the full text of each license.'),
}


def legal(name, lang):
    src = (SRC / f'legal/{name}-{lang}.html').read_text(encoding='utf-8')
    title = html_mod.unescape(re.search(r'<title>(.*?)</title>', src, re.S).group(1)).strip()
    m = re.search(r'<div class="container">(.*)</div>\s*(<script>.*?</script>)?\s*</body>', src, re.S)
    inner, script = m.group(1), m.group(2) or ''
    inner = re.sub(r'\s*<footer>.*?</footer>', '', inner, flags=re.S)
    inner = re.sub(r'\s*<div class="app-name">.*?</div>', '', inner, flags=re.S)
    inner = re.sub(r'\s*<div class="lang-switch">.*?</div>', '', inner, flags=re.S)
    inner = inner.replace('<header>', '<div class="legal-head">', 1).replace('</header>', '</div>', 1)
    inner = inner.replace('<h1>', '<h1 class="post-h1">', 1)
    inner = re.sub(r'href="\./(privacy|terms|location|support|licenses)-(ko|en)(#[^"]*)?"', lambda m: f'href="{url(m.group(1), m.group(2))}{m.group(3) or ""}"', inner)
    if name == 'support':  # 문의 메일은 응가메이트 대표 메일로
        inner = inner.replace('jin@pixelberry.io', EMAIL)
    body = f'<article class="post legal"><div class="wrap-post"><div class="prose">{inner}</div></div></article>\n{script}'
    write(url(name, lang), page(lang, name, title, LEGAL_DESC[name][0 if lang == 'ko' else 1], body, f'/assets/og/poopiemate-{lang}.jpg', active=None))


# ═════════════════════════════════════════════════════════ 검색 가이드 (옛 글 — 새 디자인으로)
def guide_json(slug, lang):
    f = SRC / f'legacy/guides/{"en/" if lang == "en" else ""}{slug}.json'
    return json.loads(f.read_text(encoding='utf-8')) if f.exists() else None


GUIDE_COPY = {
    'ko': {'by': '글 · Jin', 'list': '강아지 가이드', 'toc': '이 글의 순서', 'read': '{n}분 읽기', 'updated': '업데이트', 'related': '같이 보면 좋은 글',
           'app_h': '“응댕이 똥 쌌어?” 이제 안 물어봐도 돼요', 'app_p': '실외배변 강아지를 둘이 돌본다면, 다녀와서 버튼 하나면 가족 모두의 폰이 울려요.<br>보호자가 직접 만든 앱이고, 가족 초대·기록·알림은 무료예요.', 'app_free': '보호자가 직접 만든 앱이고, 가족 초대·기록·알림은 무료예요.', 'app_btn': '무료로 시작하기', 'faq': '자주 묻는 질문', 'warn': '알아 두세요'},
    'en': {'by': 'By Jin', 'list': 'Dog guides', 'toc': 'In this guide', 'read': '{n} min read', 'updated': 'Updated', 'related': 'Keep reading',
           'app_h': '“Did Poochie poop?” You don’t have to ask anymore.', 'app_p': 'Raising a dog who only goes outside with someone else? One tap after the walk, and every phone in the family knows.<br>Made by a dog parent. Invites, logs and alerts are free.', 'app_free': 'Made by a dog parent. Invites, logs and alerts are free.', 'app_btn': 'Start free', 'faq': 'Frequently asked questions', 'warn': 'Good to know'},
}
WARN_ICON = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 9v4M12 17h.01"/><path d="M10.3 3.9 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0Z"/></svg>'


def _text(h):
    return html_mod.unescape(re.sub(r'<[^>]+>', '', h)).strip()


def guide_article(slug, lang, g):
    """가이드 글 — 옛 글 HTML(src/legacy/guides)을 받아 히어로·목차·카드형 표·앱 카드·FAQ·관련 글 카드로 다시 짠다."""
    c = GUIDE_COPY[lang]
    main = re.sub(r'\s(style|class)="(margin[^"]*)"', '', g['main'])
    main = re.sub(r'href="https://poopiemate\.com/', 'href="/', main)
    h1 = _text(re.search(r'<h1[^>]*>(.*?)</h1>', main, re.S).group(1))
    main = re.sub(r'<h1[^>]*>.*?</h1>', '', main, count=1, flags=re.S)
    lede_m = re.search(r'<p class="lede">(.*?)</p>', main, re.S) or re.search(r'<p>(.*?)</p>', main, re.S)
    lede = lede_m.group(1).strip()
    main = main.replace(lede_m.group(0), '', 1)
    # FAQ — 아래 사이트 공통 아코디언으로 따로 그린다
    faqs = [(_text(q), _text(a)) for q, a in re.findall(r'<details class="faq-item">\s*<summary>(.*?)</summary>\s*<p[^>]*>(.*?)</p>\s*</details>', main, re.S)]
    main = re.sub(r'<h2>[^<]*(자주 묻는 질문|Frequently Asked Questions|FAQ)[^<]*</h2>', '', main, flags=re.I)
    main = re.sub(r'\s*<details class="faq-item">.*?</details>', '', main, flags=re.S)
    # 관련 글 — 썸네일 카드로
    rel = []
    rm = re.search(r'<p class="related">(.*?)</p>', main, re.S)
    if rm:
        for href, label in re.findall(r'<a href="([^"]+)">(.*?)</a>', rm.group(1)):
            rs = href.strip('/').split('/')[-1]
            if rs and rs != slug and (rs not in GUIDE_DATES or live(rs)):
                rel.append((href, _text(label), (f'en-{rs}' if lang == 'en' else rs)))
        main = main.replace(rm.group(0), '')
    # 앱 카드 — 「응가메이트로…」 소제목 + 카드 + 버튼을 한 장으로
    app_text, app_href = '', f'/download/?lang={lang}&amp;from=guide_end'
    am = re.search(r'(?:<h2>[^<]*</h2>\s*)?<div class="card">\s*(?:<p>)?(.*?)(?:</p>)?\s*</div>\s*(?:<a class="cta" href="([^"]+)">[^<]*</a>)?', main, re.S)
    if am:
        app_text = am.group(1).strip()
        main = main.replace(am.group(0), '')
    main = re.sub(r'\s*<a class="cta" href="[^"]*">[^<]*</a>', '', main)
    # 안내 상자 · 표 · 소제목
    main = re.sub(r'<div class="warn">(.*?)</div>', lambda m: f'<aside class="g-warn">{WARN_ICON}<div><b>{c["warn"]}</b><p>{m.group(1).strip()}</p></div></aside>', main, flags=re.S)
    main = re.sub(r'<table>(.*?)</table>', r'<div class="g-table"><table>\1</table></div>', main, flags=re.S)
    toc = []

    def h2(m):
        i = len(toc) + 1
        inner = re.sub(r'^\s*\d+\.\s*', '', m.group(1))  # 옛 글의 「1. 」 번호는 빼고 순서 번호만
        toc.append(_text(inner))
        return f'<h2 id="s{i}"><span class="g-num">{i:02d}</span>{inner}</h2>'
    main = re.sub(r'<h2>(.*?)</h2>', h2, main, flags=re.S)

    kind = 'poop' if GUIDE_CARDS.get(slug, 1) == 1 else 'walk'
    pose = OG_POSE_SLUG.get(slug, OG_POSE[kind])
    pweb = POSE_WEB[pose] + ('-en' if lang == 'en' and (ROOT / f'assets/img/mascot/{POSE_WEB[pose]}-en.webp').exists() else '')  # 글자 들어간 포즈는 영어판 따로
    pw, ph = Image.open(ROOT / f'assets/img/mascot/{pweb}.webp').size
    head, sub = h1, ''
    parts = re.split(r'(?<=[?？])\s+|,\s+', h1, maxsplit=1)
    if len(parts) == 2 and len(parts[0]) >= 6:
        head, sub = parts
    minutes = max(2, round(len(_text(g['main'])) / (500 if lang == 'ko' else 1100)))
    base = '' if lang == 'ko' else '/en'
    toc_html = ''.join(f'<li><a href="#s{i + 1}">{escape(t)}</a></li>' for i, t in enumerate(toc))
    # 글마다 있던 긴 앱 소개 대신 짧은 두 줄 — 전략(12-15): 모든 글의 끝은 가이드 소개 + 무료로 시작하기
    app_h, app_p = GUIDE_APP[lang][GUIDE_TOPIC.get(slug, 'outdoor')]  # 분류의 기능 하나 + 공통 끝줄
    # 글 끝 앱 카드(응가하는 응댕이 + 주제별 문구)는 뺐다(12-23) — 대신 페이지 맨 아래에 이야기 글과 같은 산책 카드(cta_band)
    app = (f'<section class="g-app"><div><h2>{app_h}</h2><p>{app_p}<br>{c["app_free"]}</p>'
           f'<a class="g-app-btn" href="{app_href}">{c["app_btn"]} {ARROW_R}</a></div>'
           f'<img src="/assets/img/mascot/pooping.webp" alt="" width="240" height="240" loading="lazy"></section>')
    rel_html = ''
    if rel:
        rel_html = ('<section class="g-rel"><div class="wrap-list"><h2 class="h3">' + c['related'] + '</h2><div class="post-grid">' + ''.join(
            f'<a class="post-card" href="{h}"><span class="thumb og"><img src="/assets/og/p/{o}.jpg" alt="" width="1200" height="630" loading="lazy"></span><b>{escape(t)}</b></a>'
            for h, t, o in rel[:3]) + '</div></div></section>')
    # 글 끝 — 이야기 글과 같은 「공유하기 · 목록으로」. 공유 창에 뜨는 제목은 글 제목 전체
    g_title = f'{head} {sub}'.strip() if sub else head
    return f'''
<section class="g-hero k-{kind}"><div class="wrap-g">
<p class="post-meta"><a href="{url("home", lang)}">{T[lang]["name"]}</a> › <a href="{url("guide", lang)}">{c["list"]}</a></p>
<div class="g-hero-grid"><div>
<h1 class="g-h1">{escape(head)}{f'<span>{escape(sub)}</span>' if sub else ''}</h1>
<p class="g-lede">{lede}</p>
<p class="g-meta"><span>{c["by"]}</span><span>{c["read"].format(n=minutes)}</span><span><time datetime="{guide_date(slug)}">{guide_date(slug).replace("-", ".")}</time></span></p>
</div><div class="g-art"><img class="g-pose" src="/assets/img/mascot/{pweb}.webp" alt="" width="{pw}" height="{ph}"></div></div>
</div></section>
<div class="wrap-g g-body">
<aside class="g-toc" aria-label="{c["toc"]}"><b>{c["toc"]}</b><ol>{toc_html}</ol></aside>
<article class="g-article prose">{main.strip()}</article>
</div>
<div class="g-faq">{faq_block(lang, faqs) if faqs else ''}</div>
{rel_html}
<div class="wrap-g g-actions"><div class="post-end two"><button class="btn-block btn-dark" type="button" data-share data-title="{escape(g_title)}" data-copied="{T[lang]['copied']}">{SHARE_ICON}<span aria-live="polite">{T[lang]['share']}</span></button><a class="btn-block btn-grey" href="{url('guide', lang)}">{T[lang]['back']}</a></div></div>
{cta_band(lang)}
<script src="/assets/js/guide.js?v={ASSET_V}" defer></script>
'''


def guides():
    for f in sorted((SRC / 'legacy/guides').glob('*.json')):
        slug = f.stem
        if not live(slug):  # 아직 안 연 글 — 미리보기(PREVIEW_ALL)로 그려 둔 페이지가 있으면 지운다
            import shutil
            for d in (ROOT / slug, ROOT / 'en' / slug):
                if d.exists():
                    shutil.rmtree(d)
            continue
        has_en = guide_json(slug, 'en') is not None
        for lang in ('ko', 'en') if has_en else ('ko',):
            if lang == 'ko' and slug in tools.TOOL_SLUGS:  # 한국어는 도구 페이지가 같은 주소를 쓴다 (src/tools.py)
                continue
            g = guide_json(slug, lang)
            path = f'/{slug}/' if lang == 'ko' else f'/en/{slug}/'
            h1 = _text(re.search(r'<h1[^>]*>(.*?)</h1>', g['main'], re.S).group(1))
            # 글 정보 — 누가(Jin)·언제 썼고 언제 고쳤는지. 공유 이미지(OG)는 page()가 정하는 주소와 같다
            article = {'@context': 'https://schema.org', '@type': 'Article', 'headline': h1, 'description': g['description'], 'inLanguage': lang,
                       'datePublished': guide_date(slug), 'dateModified': guide_modified(slug, lang),
                       'mainEntityOfPage': f'{SITE}{path}', 'image': f'{SITE}/assets/og/h/{path.strip("/").replace("/", "-")}.jpg',
                       'author': author_ld(lang), 'publisher': org_ld(lang)}
            write(path, page(lang, None, g['title'], g['description'], guide_article(slug, lang, g), None, ko_path=f'/{slug}/', en_path=f'/en/{slug}/' if has_en else None,
                             active='guide', og_type='article', ld=[*g['ld'], article], keywords=g['keywords'], og_title=h1, og_desc=g['description'],
                             extra_head=f'<link rel="stylesheet" href="/assets/css/tools.css?v={ASSET_V}">\n'))


# 가이드 목록 — 분류 번호(1 배변, 2 산책·가족). 카드 썸네일은 그 글의 OG 이미지(응댕이 + 제목)
# 가이드 분류(12-15) — 목록 칩과 글 끝 카드. 분류마다 기능 하나(그 기능이 막는 실패)로 나눠 소개한다(브리프: 기능을 같은 비중으로 나열하지 않는다).
# 앱(guides.cat 'poop'|'walk')과 공유 이미지 포즈는 아래 GUIDE_CARDS(1 배변 · 2 산책·가족)를 그대로 쓴다.
GUIDE_TOPIC_SLUGS = {
    'outdoor': ['outdoor-potty-dog-tracking', 'jindo-mix-potty-training', 'dog-outdoor-potty-why', 'outdoor-potty-holding-risks', 'jindo-outdoor-potty-why',
                'large-dog-outdoor-potty-why', 'potty-interval', 'puppy-potty-count-by-size', 'dog-favorite-potty-spots', 'why-dogs-kick-after-pooping',
                'why-dogs-poop-on-dry-leaves', 'winter-dog-water-urine',
                'outdoor-potty-dog-traits', 'outdoor-potty-breed-ranking', 'outdoor-to-indoor-potty-training', 'outdoor-vs-indoor-potty-lifespan', 'outdoor-potty-dog-water-intake',
                'older-dog-outdoor-potty-change', 'dog-potty-after-meal-time', 'dog-wont-poop-with-dad', 'dog-wont-potty-after-moving', 'dog-holds-pee-on-trips', 'adopted-dog-first-week-potty', 'dog-takes-forever-to-poop', 'dog-misses-pee-pad-edge', 'outdoor-potty-dog-after-surgery', 'outdoor-potty-dog-home-alone-work', 'dog-pees-when-excited', 'dog-wakes-at-3am-to-potty', 'quick-potty-walk-cold-wave', 'dog-potty-log-one-month'],
    'health': ['poop-condition-guide', 'dog-diarrhea-causes', 'dog-constipation-causes', 'how-to-get-golden-poop', 'yellow-gray-dog-poop',
               'kibble-vs-cooked-vs-raw-poop', 'winter-dog-constipation', 'winter-nose-color', 'large-dog-anal-glands',
               'do-dogs-know-they-age', 'dog-poop-mucus-frequent', 'dog-squats-but-little-pee', 'senior-dog-sudden-accident', 'adult-dog-poop-count-per-day', 'dog-poop-hard-then-soft', 'dog-black-poop-vs-red-blood', 'dog-poop-undigested-food', 'outdoor-potty-dog-no-poop-today', 'dog-poop-photo-for-vet'],
    'walk': ['walk-safety-index', 'dog-winter-walk-temperature', 'winter-paw-pad-deicer', 'dogs-and-snow', 'dog-scarf-warmth'],
    'food': ['poopiemate-meal-gauge-meds', 'dog-winter-food-and-clothes', 'korean-winter-foods-for-dogs', 'holiday-toxic-foods', 'heartworm-treatment-shortage',
             'heartworm-prevention-winter', 'winter-dog-ticks'],
    'family': ['dual-income-dog-walk-schedule', 'share-dog-potty-log-with-family', 'multi-dog-household-tracking', 'leave-heating-on-for-dog',
               'dog-evacuation-war-disaster', 'cruelty-free-korean-brands', 'dog-christmas-gift', 'mixed-dog-day', 'shelter-dog-day', 'dog-tooth-brushing',
               'double-coat-winter-shedding'],
}
GUIDE_TOPIC = {slug: t for t, slugs in GUIDE_TOPIC_SLUGS.items() for slug in slugs}
TOPIC_ORDER = list(GUIDE_TOPIC_SLUGS)
GUIDE_TOPICS = {'ko': {'outdoor': '실외배변', 'health': '건강 신호', 'walk': '산책', 'food': '밥·약', 'family': '가족·생활'},
                'en': {'outdoor': 'Outdoor potty', 'health': 'Health signs', 'walk': 'Walks', 'food': 'Food & meds', 'family': 'Family & life'}}
# 글 끝 카드 — 분류의 기능과 그 기능이 막는 실패 (문구는 홈 기능 카드·브리프 6번에서)
GUIDE_APP = {
    'ko': {'outdoor': ('“응댕이 똥 쌌어?” 이제 안 물어봐도 돼요', '다녀와서 버튼 하나면 가족 모두의 폰이 울려요. 게이지가 차오르면 나갈 때를 알려줘서, 오후까지 참는 아침이 없어요.'),
           'health': ('“어제 몇 시에 쌌지?” 가족 모두 같은 기록을 봐요', '누가 언제 어떤 응가를 봤는지 한 기록에 남고, 사진도 붙일 수 있어요. 변화를 빨리 알아채고 병원에서도 바로 보여 줄 수 있어요.'),
           'walk': ('오늘 산책, 누가 다녀왔는지 묻지 않아도 돼요', '정해 둔 산책 시간에 가족 모두에게 알려주고, 날씨와 체형·나이로 나가기 좋은 때를 알려줘요.'),
           'food': ('“밥 줬어?” 두 번 주기 전에 확인해요', '누가 밥·간식·약을 줬는지 가족 모두 바로 봐요. 중복 급여와 약 놓침을 막아요.'),
           'family': ('돌봄은 한 사람 몫이 아니에요', '바쁜 날엔 전화 대신 버튼으로 부탁하고, 다녀온 가족에게 하트를 보내요.')},
    'en': {'outdoor': ('“Did Poochie poop?” You don’t have to ask anymore.', 'One tap after the walk and every phone in the family knows. The gauge fills up and tells you when it’s time to go, so nobody holds it till the afternoon.'),
           'health': ('“What time did she go yesterday?” Everyone sees the same log.', 'Who saw which poop, and when, stays in one shared log, with photos if you like. Spot changes early and have it ready for the vet.'),
           'walk': ('No more asking who walked her today.', 'Walk reminders reach the whole family at the times you set, and weather, size and age tell you a good time to head out.'),
           'food': ('“Did you feed her?” Check before she eats twice.', 'Everyone sees who gave meals, treats and meds. No double breakfasts, no missed pills.'),
           'family': ('Caring for a dog isn’t a one-person job.', 'Busy day? Ask with a button, not a call, and send a heart to whoever did the walk.')},
}


GUIDE_CARDS = {
    'poop-condition-guide': 1,
    'potty-interval': 1,
    'outdoor-potty-dog-tracking': 1,
    'jindo-mix-potty-training': 1,
    'dog-diarrhea-causes': 1,
    'dog-constipation-causes': 1,
    'how-to-get-golden-poop': 1,
    'yellow-gray-dog-poop': 1,
    'kibble-vs-cooked-vs-raw-poop': 1,
    'puppy-potty-count-by-size': 1,
    'dog-outdoor-potty-why': 1,
    'outdoor-potty-holding-risks': 1,
    'why-dogs-kick-after-pooping': 1,
    'why-dogs-poop-on-dry-leaves': 1,
    'jindo-outdoor-potty-why': 1,
    'large-dog-outdoor-potty-why': 1,
    'walk-safety-index': 2,
    'dual-income-dog-walk-schedule': 2,
    'share-dog-potty-log-with-family': 2,
    'multi-dog-household-tracking': 2,
    'leave-heating-on-for-dog': 2,
    'dog-evacuation-war-disaster': 2,
    'dog-winter-food-and-clothes': 2,
    'poopiemate-meal-gauge-meds': 2,
    'dog-winter-walk-temperature': 2,
    'cruelty-free-korean-brands': 2,
    'heartworm-treatment-shortage': 2,
    'winter-paw-pad-deicer': 2,
    'winter-dog-water-urine': 1,
    'winter-dog-ticks': 2,
    'dog-tooth-brushing': 1,
    'dogs-and-snow': 2,
    'double-coat-winter-shedding': 2,
    'winter-dog-constipation': 1,
    'heartworm-prevention-winter': 2,
    'dog-christmas-gift': 2,
    'dog-scarf-warmth': 2,
    'dog-favorite-potty-spots': 1,
    'korean-winter-foods-for-dogs': 1,
    'holiday-toxic-foods': 1,
    'winter-nose-color': 2,
    'mixed-dog-day': 2,
    'shelter-dog-day': 2,
    'outdoor-potty-dog-traits': 1,
    'outdoor-potty-breed-ranking': 1,
    'outdoor-to-indoor-potty-training': 1,
    'outdoor-vs-indoor-potty-lifespan': 1,
    'large-dog-anal-glands': 1,
    'outdoor-potty-dog-water-intake': 1,
    'do-dogs-know-they-age': 1,
    'older-dog-outdoor-potty-change': 1,
    'dog-poop-mucus-frequent': 1,
    'dog-potty-after-meal-time': 1,
    'dog-squats-but-little-pee': 1,
    'senior-dog-sudden-accident': 1,
    'dog-wont-poop-with-dad': 1,
    'dog-wont-potty-after-moving': 1,
    'dog-holds-pee-on-trips': 1,
    'adopted-dog-first-week-potty': 1,
    'adult-dog-poop-count-per-day': 1,
    'dog-poop-hard-then-soft': 1,
    'dog-takes-forever-to-poop': 1,
    'dog-misses-pee-pad-edge': 1,
    'outdoor-potty-dog-after-surgery': 1,
    'dog-black-poop-vs-red-blood': 1,
    'outdoor-potty-dog-home-alone-work': 1,
    'dog-pees-when-excited': 1,
    'dog-wakes-at-3am-to-potty': 1,
    'dog-poop-undigested-food': 1,
    'quick-potty-walk-cold-wave': 1,
    'outdoor-potty-dog-no-poop-today': 1,
    'dog-poop-photo-for-vet': 1,
    'dog-potty-log-one-month': 1,
}


# 블로그 글을 처음 올린 날 (git 첫 커밋 기준) — 목록은 최신순, 카드·글머리에 날짜, 최근 글은 NEW
GUIDE_DATES = {
    # 2027년 1월 묶음 — 하루 한 편
    'do-dogs-know-they-age': '2027-01-01',
    'older-dog-outdoor-potty-change': '2027-01-02',
    'dog-poop-mucus-frequent': '2027-01-03',
    'dog-potty-after-meal-time': '2027-01-04',
    'dog-squats-but-little-pee': '2027-01-05',
    'senior-dog-sudden-accident': '2027-01-06',
    'dog-wont-poop-with-dad': '2027-01-07',
    'dog-wont-potty-after-moving': '2027-01-08',
    'dog-holds-pee-on-trips': '2027-01-09',
    'adopted-dog-first-week-potty': '2027-01-10',
    'adult-dog-poop-count-per-day': '2027-01-11',
    'dog-poop-hard-then-soft': '2027-01-12',
    'dog-takes-forever-to-poop': '2027-01-13',
    'dog-misses-pee-pad-edge': '2027-01-14',
    'outdoor-potty-dog-after-surgery': '2027-01-15',
    'dog-black-poop-vs-red-blood': '2027-01-16',
    'outdoor-potty-dog-home-alone-work': '2027-01-17',
    'dog-pees-when-excited': '2027-01-18',
    'dog-wakes-at-3am-to-potty': '2027-01-19',
    'dog-poop-undigested-food': '2027-01-20',
    'quick-potty-walk-cold-wave': '2027-01-21',
    'outdoor-potty-dog-no-poop-today': '2027-01-22',
    'dog-poop-photo-for-vet': '2027-01-23',
    'dog-potty-log-one-month': '2027-01-24',
    # 2026-12-24 실외배변 심화 묶음 — 하루 한 편
    'outdoor-potty-dog-traits': '2026-12-26',
    'outdoor-potty-breed-ranking': '2026-12-27',
    'outdoor-to-indoor-potty-training': '2026-12-28',
    'outdoor-vs-indoor-potty-lifespan': '2026-12-29',
    'large-dog-anal-glands': '2026-12-30',
    'outdoor-potty-dog-water-intake': '2026-12-31',
    # 2026-11-26 겨울 묶음 — 이 날짜 아침 8시(KST)에 공개된다 (GitHub Actions 매일 빌드, live())
    'winter-paw-pad-deicer': '2026-11-26',
    'winter-dog-water-urine': '2026-12-09',
    'winter-dog-ticks': '2026-11-28',
    'dog-tooth-brushing': '2026-11-29',
    'dogs-and-snow': '2026-11-30',
    'double-coat-winter-shedding': '2026-12-01',
    'winter-dog-constipation': '2026-12-02',
    'heartworm-prevention-winter': '2026-12-03',
    'dog-christmas-gift': '2026-12-23',
    'dog-scarf-warmth': '2026-12-05',
    'dog-favorite-potty-spots': '2026-12-06',
    'korean-winter-foods-for-dogs': '2026-12-07',
    'holiday-toxic-foods': '2026-12-08',
    'winter-nose-color': '2026-11-27',
    'mixed-dog-day': '2026-12-02',  # 믹스견의 날 (12/02 바로 공개)
    'shelter-dog-day': '2026-12-03',  # 보호소 강아지의 날 (12/03 08:00 공개)
    'heartworm-treatment-shortage': '2026-11-19',
    'cruelty-free-korean-brands': '2026-11-16',
    'large-dog-outdoor-potty-why': '2026-11-14',
    'jindo-outdoor-potty-why': '2026-11-13',
    'dog-winter-walk-temperature': '2026-11-11',
    'dog-winter-food-and-clothes': '2026-11-08', 'poopiemate-meal-gauge-meds': '2026-11-08',
    'dog-evacuation-war-disaster': '2026-11-05',
    'why-dogs-poop-on-dry-leaves': '2026-11-04', 'leave-heating-on-for-dog': '2026-11-04',
    'yellow-gray-dog-poop': '2026-10-30', 'why-dogs-kick-after-pooping': '2026-10-30', 'puppy-potty-count-by-size': '2026-10-30',
    'outdoor-potty-holding-risks': '2026-10-30', 'kibble-vs-cooked-vs-raw-poop': '2026-10-30', 'how-to-get-golden-poop': '2026-10-30',
    'dog-outdoor-potty-why': '2026-10-30', 'dog-diarrhea-causes': '2026-10-30', 'dog-constipation-causes': '2026-10-30',
}
GUIDE_DATE_DEFAULT = '2026-08-27'
NEW_DAYS_GUIDE = 1  # 오늘 올린 글만 NEW (11-26, 매일 아침 예약 공개)


def guide_date(slug):
    return GUIDE_DATES.get(slug, GUIDE_DATE_DEFAULT)


# 예약 공개 — 올린 날(GUIDE_DATES)이 오늘(한국 시간) 이후인 글은 페이지·목록·사이트맵·RSS·앱 목록에서 모두 뺀다.
# .github/workflows/scheduled-publish.yml 이 매일 08:00 KST에 다시 빌드해서 그날 글을 연다. PREVIEW_ALL=1 이면 로컬에서 미리 다 그린다.
import os as _os
from datetime import datetime as _dt, timezone as _tz, timedelta as _td
TODAY_KST = _dt.now(_tz(_td(hours=9))).date().isoformat()


def live(slug):
    return _os.environ.get('PREVIEW_ALL') == '1' or guide_date(slug) <= TODAY_KST


def guide_list(lang):
    c = {'ko': ('강아지 가이드', '배변 상태부터 산책 당번까지, 강아지를 같이 돌볼 때 알아 두면 좋은 것들을 모아요', ['전체'] + [GUIDE_TOPICS['ko'][t] for t in TOPIC_ORDER], '강아지 가이드 | 응가메이트',
                '강아지 응가 상태, 배변 텀, 실외배변, 산책 안전, 맞벌이 산책 당번, 다견가정 기록까지. 가족이 같이 강아지를 돌볼 때 알아 두면 좋은 가이드를 모았어요.'),
         'en': ('Dog guides', 'From poop checks to walk duty: what helps when a family looks after one dog together', ['All'] + [GUIDE_TOPICS['en'][t] for t in TOPIC_ORDER], 'Dog guides | POOPIEMATE',
                'Poop color and texture, potty intervals, outdoor-only dogs, walk safety, walk duty for working parents and multi-dog homes, for families who share one dog.')}[lang]
    cats = c[2]
    chips = ''.join(f'<button type="button" data-cat="{"all" if i == 0 else i}" aria-pressed="{"true" if i == 0 else "false"}">{x}</button>' for i, x in enumerate(cats))
    cards = ''
    order = sorted([kv for kv in GUIDE_CARDS.items() if live(kv[0])], key=lambda kv: guide_date(kv[0]), reverse=True)  # 최신순 (같은 날은 원래 순서), 예약 글은 공개일부터
    for slug, cat in order:
        g = guide_json(slug, lang)
        if not g:
            continue
        og_slug = slug if lang == 'ko' else f'en-{slug}'
        if og_slug in OG_PAGES and lang == 'ko' and slug in tools.TOOL_SLUGS:  # 한국어 도구 페이지는 도구 제목으로
            h1 = OG_PAGES[og_slug]['head'].replace('<br>', ' ')
        else:
            h1 = html_mod.unescape(re.sub(r'<[^>]+>', '', re.search(r'<h1[^>]*>(.*?)</h1>', g['main'], re.S).group(1))).strip()
        d = guide_date(slug)
        cat = TOPIC_ORDER.index(GUIDE_TOPIC.get(slug, 'outdoor')) + 1  # 목록 분류(칩 번호) — 앱 분류(1·2)와 따로
        cards += (f'<a class="post-card" data-cat="{cat}" href="{"" if lang == "ko" else "/en"}/{slug}/"><span class="thumb og">'
                  f'<img src="/assets/og/p/{og_slug}.jpg" alt="" width="1200" height="630" loading="lazy">'
                  f'<span class="new-badge" data-new="{d}" data-new-days="{NEW_DAYS_PINNED if slug in HOME_PINNED else NEW_DAYS_GUIDE}" hidden>NEW</span></span>'
                  f'<span class="cat">{cats[cat]}</span><b>{escape(h1)}</b><span class="ex">{sb(escape(g["description"]))}</span>'
                  f'<time datetime="{d}">{d.replace("-", ".")}</time></a>')
    body = f'''
<section class="list-page"><div class="wrap-list">
{list_head('paw_prints', c[0], c[1])}
<div class="chips" data-filter role="group" aria-label="{c[0]}">{chips}</div>
<div class="post-grid">{cards}</div>
{empty_state(lang, 'story')}
</div></section>
'''
    write(url('guide', lang), page(lang, 'guide', c[3], c[4], body, default_og(lang), active='guide', og_fixed=True,
                                  ld=[list_ld(lang, c[3], url('guide', lang), [(e['h1'], e['url'][len(SITE):]) for e in guide_entries(lang)]), crumbs_ld(lang, (GUIDE_COPY_NAME[lang], url('guide', lang)))]))
    guide_feed(lang, order)


APP_GUIDE_ROWS = {}
# 앱 가이드 썸네일 — 앱용으로 따로 그린 그림(src/og.py app-guides → output/app-guides, 우리 저장소 guide-thumbnails 버킷에 올린다).
# 주소에 그림 해시를 붙여 그림을 다시 그리면 앱이 새 그림을 받게. 아직 안 그린 글은 홈페이지 공유 이미지
APP_THUMB_BASE = 'https://mjdgzdurhzickxombuuh.supabase.co/storage/v1/object/public/guide-thumbnails/app-guides'
# 앱 가이드 본문 중간 강아지 사진(11-08) — src/app_guide_photos.json {slug: [{src, w, h}]}, 카드뉴스 사진을 저장소 app-guides/photos/에 올린 것
APP_GUIDE_PHOTOS = json.loads((SRC / 'app_guide_photos.json').read_text()) if (SRC / 'app_guide_photos.json').exists() else {}


def app_thumb(slug, lang):
    import hashlib
    key = slug if lang == 'ko' else f'en-{slug}'
    f = ROOT / 'output/app-guides' / f'{key}.jpg'
    if f.exists():
        return f'{APP_THUMB_BASE}/{key}.jpg?v={hashlib.sha1(f.read_bytes()).hexdigest()[:10]}'
    return f'{SITE}/assets/og/p/{key}.jpg'


def guide_feed(lang, order):
    """앱의 「강아지 가이드」 목록이 받는 JSON — /guide/guides.json, /en/guide/guides.json (최신순, 목록 카드와 같은 제목)"""
    items = []
    for slug, cat in order:
        g = guide_json(slug, lang)
        if not g:
            continue
        og_slug = slug if lang == 'ko' else f'en-{slug}'
        if og_slug in OG_PAGES and lang == 'ko' and slug in tools.TOOL_SLUGS:
            title = OG_PAGES[og_slug]['head'].replace('<br>', ' ')
        else:
            title = html_mod.unescape(re.sub(r'<[^>]+>', '', re.search(r'<h1[^>]*>(.*?)</h1>', g['main'], re.S).group(1))).strip()
        items.append({'slug': slug, 'cat': 'poop' if cat == 1 else 'walk', 'title': title, 'description': g['description'],
                      'date': guide_date(slug), 'url': f'{SITE}{"" if lang == "ko" else "/en"}/{slug}/',
                      'image': f'{SITE}/assets/img/mascot/{POSE_WEB[OG_POSE_SLUG.get(slug, OG_POSE["poop" if cat == 1 else "walk"])]}.webp'})
    p = ROOT / url('guide', lang).lstrip('/') / 'guides.json'
    p.write_text(json.dumps({'newDays': NEW_DAYS_GUIDE, 'guides': items}, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
    # 앱 가이드(목록·상세)는 우리 DB public.guides에서 읽는다 — 그 표를 이 글들과 똑같이 맞추는 SQL을 만든다.
    # 올리기: (앱 저장소에서) npx supabase db query --linked -f ../poopiemate-website/output/guides_upsert.sql
    for item in items:
        g = guide_json(item['slug'], lang)
        doc = guide_doc.guide_blocks(g['main'], item['slug'], APP_GUIDE_PHOTOS.get(item['slug']))
        APP_GUIDE_ROWS[(item['slug'], lang)] = {
            'slug': item['slug'], 'lang': lang, 'cat': item['cat'], 'title': guide_doc._plain(item['title']), 'summary': guide_doc._plain(item['description']), 'image': item['image'],
            # 목록 카드·상세 위 썸네일 — 홈페이지 가이드 카드와 같은 공유 이미지(언어마다 제목이 다르다)
            'thumbnail': app_thumb(item['slug'], lang),
            'published_on': item['date'], 'minutes': max(2, round(len(_text(g['main'])) / (500 if lang == 'ko' else 1100))),
            'lede': doc['lede'], 'blocks': doc['blocks'], 'faqs': doc['faqs'],
            # 같이 보면 좋은 글 — 앱도 썸네일 카드로 보여 준다(홈페이지 관련 글 카드와 같은 이미지)
            'related': [{**r, 'thumbnail': app_thumb(r['slug'], lang)} for r in doc['related']]}
    out = ROOT / 'output'
    out.mkdir(exist_ok=True)
    (out / 'guides_upsert.sql').write_text(guide_doc.guides_upsert_sql(list(APP_GUIDE_ROWS.values())), encoding='utf-8')


# ═════════════════════════════════════════════════════════ 쉬고 있는 사용자 1분 설문 (폼·스크립트는 그대로, 겉모양만)
def churn_survey():
    """쉬고 있는 사용자 1분 설문(/churn/, 한국어만) — 푸시로만 들어온다.
    유저 인터뷰 설문(/interview/)은 12-23에 끝냈다 — 옛 주소는 MOVED가 공지사항으로 넘긴다"""
    lang = 'ko'
    s = (SRC / 'legacy/churn.html').read_text(encoding='utf-8')
    s = re.sub(r'\n\s*@font-face \{ font-family:"NanumSquareNeo";[^}]*\}', '', s)
    # 옛 헤더·푸터 규칙은 새 헤더·푸터와 겹치지 않게 본문(main)에만
    s = re.sub(r'header, main, footer \{', 'main.iv {', s, count=1)
    s = re.sub(r'\n\s*header \{ padding-top: 28px; padding-bottom: 8px; \}', '', s)
    s = re.sub(r'\n\s*footer \{[^}]*\}\n\s*footer a \{[^}]*\}', '', s)
    s = s.replace('진도믹스 메로나 보호자예요.', '하얀 진도믹스를 키우는 보호자예요.')  # 공개 문구에 실제 이름은 쓰지 않는다
    s = s.replace('--bg: #ebf7f2;', '--bg: #F2F4F6;').replace('--ink: #1d1f1f;', '--ink: #191F28;').replace('--muted: #56655c;', '--muted: #4E5968;').replace('--line: #d8ebe3;', '--line: #E5E8EB;')
    s = re.sub(r'\n\s*h1 \{', '\n    main.iv h1 {', s, count=1)
    s = re.sub(r'\n\s*h2 \{', '\n    main.iv h2 {', s, count=1)
    s = s.replace('font-family: "NanumSquareNeo", -apple-system', 'font-family: "Pretendard Variable", Pretendard, -apple-system', 1)
    s = s.replace('  <link rel="icon" type="image/png" href="https://poopiemate.com/assets/favicon.png">\n', '')
    s = s.replace('  <link rel="apple-touch-icon" href="https://poopiemate.com/assets/favicon.png">\n', '')
    path = '/churn/'
    alt = ('/churn/', '/churn/')
    og = ('응가메이트', '응가메이트 1분 설문', '응가메이트를 쉬고 계신 이유를 1분만 들려주세요. 답하면 투썸플레이스 아메리카노를 드려요.')
    head_add = (PRETENDARD + '\n<link rel="stylesheet" href="/assets/css/site.css?v=' + ASSET_V + '">\n'
                '<link rel="icon" href="/favicon.ico" sizes="48x48"><link rel="apple-touch-icon" href="/assets/icons/apple-touch-icon.png">\n'
                f'<meta property="og:type" content="website">\n<meta property="og:site_name" content="{og[0]}">\n<meta property="og:title" content="{og[1]}">\n'
                f'<meta property="og:description" content="{og[2]}">\n<meta property="og:url" content="{SITE}{path}">\n'
                f'<meta property="og:image" content="{SITE}{og_image_for(path, lang, og[1], f"<h1>{og[1]}</h1>", "plain")}">\n<meta name="twitter:card" content="summary_large_image">\n<meta name="robots" content="noindex, follow">\n'
                + '<style>:root{--pink-dark:#A2479A}</style>\n' + POSTHOG)
    s = s.replace('</head>', head_add + '</head>', 1)
    s = re.sub(r'<header>.*?</header>', header(lang, 'notice', *alt), s, count=1, flags=re.S)
    s = s.replace('<main>', '<main class="iv" id="main">', 1)
    s = s.replace('<body>', '<body class="iv-page">', 1)
    # <p> 안에 목록(ul)은 들어갈 수 없다 — 안내 문단을 div로 (웹표준)
    s = re.sub(r'<p class="hint">(\s*[^<]*<ul>.*?</ul>\s*)</p>', r'<div class="hint">\1</div>', s, flags=re.S)
    s = re.sub(r'<footer>.*?</footer>', footer(lang, *alt), s, count=1, flags=re.S)
    s = s.replace('</body>', f'<script src="/assets/js/store-region.js?v={ASSET_V}" defer></script>\n<script src="/assets/js/site.js?v={ASSET_V}" defer></script>\n</body>', 1)
    out = ROOT / path.strip('/') / 'index.html'
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(s, encoding='utf-8')


# ═════════════════════════════════════════════════════════ 다운로드 (스토어로 바로 보내기)
def download():
    # 공유 이미지는 리틀리 히어로를 가로로 다시 놓은 그림(12-11) — 앱 포스터·초대 공유 링크가 이 페이지라 늘 보인다. v2(12-12) = 잘린 종이비행기 고침
    og = default_og('ko')
    html = f'''<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>응가메이트 다운로드 — iOS·Android 앱 받기</title>
<meta name="description" content="응가메이트를 App Store 또는 Google Play에서 무료로 받으세요. 가족이 함께 강아지 응가·산책을 기록하는 앱이에요.">
<link rel="canonical" href="{SITE}/download/">
<meta name="robots" content="noindex, follow">
<meta name="theme-color" content="#18955A">
<link rel="icon" href="/favicon.ico" sizes="48x48">
<link rel="apple-touch-icon" sizes="180x180" href="/assets/icons/apple-touch-icon.png">
<meta property="og:type" content="website">
<meta property="og:site_name" content="응가메이트">
<meta property="og:title" content="응댕이 똥 쌌어? 이제 안 물어봐도 돼요">
<meta property="og:description" content="실외배변 강아지 보호자를 위한 기록 앱. 밖에서도 안심하세요. 무료로 시작하기.">
<meta property="og:url" content="{SITE}/download/">
<meta name="twitter:title" content="응댕이 똥 쌌어? 이제 안 물어봐도 돼요">
<meta name="twitter:description" content="실외배변 강아지 보호자를 위한 기록 앱. 밖에서도 안심하세요. 무료로 시작하기.">
<meta property="og:image" content="{SITE}{og}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:image" content="{SITE}{og}">
{PRETENDARD}
<link rel="stylesheet" href="/assets/css/site.css?v={ASSET_V}">
<script src="/assets/js/store-region.js?v={ASSET_V}"></script>
<script>
  (function () {{
    var ua = navigator.userAgent || navigator.vendor || '';
    // 어느 기기든 바로 스토어로 (12-15 결정: 데스크톱도 QR 없이 리디렉트). 애플 기기(맥 포함)는 App Store, 나머지는 Google Play
    var ios = /iPhone|iPad|iPod|Macintosh|Mac OS X/.test(ua);
    var mobile = /iPhone|iPad|iPod|Android/.test(ua) || (/Macintosh/.test(ua) && navigator.maxTouchPoints > 1);
    var en = /[?&]lang=en/.test(location.search) || (!/[?&]lang=ko/.test(location.search) && !/^ko/i.test(navigator.language || 'ko'));
    var from = (location.search.match(/[?&]from=([\\w-]+)/) || [])[1] || '';
    var apple = en ? (window.pmAppStoreUrl ? window.pmAppStoreUrl('{APPSTORE['en']}') : '{APPSTORE['en']}') : '{APPSTORE['ko']}';
    // 스토어로 몇 명이 갔는지 한 건 남긴다(페이지가 바로 바뀌어 보통 스크립트는 못 보낸다)
    window.pmBeacon = function (store) {{
      try {{
        var id = (crypto.randomUUID ? crypto.randomUUID() : String(Date.now()) + Math.random());
        navigator.sendBeacon('https://us.i.posthog.com/i/v0/e/', new Blob([JSON.stringify({{api_key: '{POSTHOG_KEY}', event: 'store_redirect', distinct_id: id, properties: {{ store: store, lang: en ? 'en' : 'ko', from: from, device: mobile ? 'mobile' : 'desktop', $current_url: location.href, $referrer: document.referrer || '$direct', $process_person_profile: false }} }})], {{ type: 'text/plain' }}));
      }} catch (e) {{}}
    }};
    window.pmBeacon(ios ? 'appstore' : 'play');
    location.replace(ios ? apple : (en ? '{PLAY['en']}' : '{PLAY['ko']}'));
  }})();
</script>
</head>
<body>
<main class="wrap" style="min-height:100vh;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;gap:20px">
<img src="/assets/brand/wordmark-ko-green.svg" alt="응가메이트" width="150" height="40">
<p class="lede">앱 스토어로 이동하고 있어요. 바로 열리지 않으면 아래에서 골라 주세요.</p>
{stores('ko')}
</main>
<script>
  document.querySelectorAll('.store').forEach(function (a) {{
    a.addEventListener('click', function () {{ window.pmBeacon && window.pmBeacon(/apple/.test(a.href) ? 'appstore' : 'play'); }});
  }});
</script>
</body>
</html>
'''
    (ROOT / 'download/index.html').write_text(html, encoding='utf-8')


# ═════════════════════════════════════════════════════════ 가족 초대 링크
# 앱의 초대 메시지에 들어가는 주소(/invite?code=XXXXXX). 앱이 깔려 있으면 앱이 이 주소를 가로채 합류 화면을 열고(앱 링크·유니버설 링크),
# 없으면 이 페이지가 코드와 스토어 버튼을 보여 준다. 코드는 주소에서 읽어 화면에만 쓴다.
INVITE = {
    'ko': {'path': '/invite/', 'title': '가족 초대 — 응가메이트', 'desc': '응가메이트 가족 초대 링크예요. 앱을 받고 초대 코드를 넣으면 같은 강아지의 응가·산책·밥을 함께 기록해요.',
           'og_h': '우리 강아지<br>보호자로 초대해요', 'h': '강아지 보호자로<br>초대받았어요', 'lede': '앱을 받고 아래 코드를 넣으면,<br>가족이 남긴 응가·산책·밥 기록을 바로 같이 봐요.',
           'code': '초대 코드', 'copy': '코드 복사', 'copied': '복사했어요', 'open': '앱에서 열기', 'none': '초대 코드가 없는 링크예요. 초대한 가족에게 메시지를 다시 받아 주세요.',
           'steps': ['앱을 받아요', '시작 화면에서 「초대코드로 입장하기」를 눌러요', '코드를 넣으면 끝이에요'], 'steps_h': '이렇게 들어와요', 'get': '앱이 아직 없다면'},
    'en': {'path': '/en/invite/', 'title': 'Family invite — POOPIEMATE', 'desc': 'A POOPIEMATE family invite link. Get the app and enter the invite code to log the same dog’s poop, walks and meals together.',
           'og_h': 'You’re invited<br>to care for our dog', 'h': 'You’re invited<br>to care for a dog', 'lede': 'Get the app and enter the code below<br>to see the family’s poop, walk and meal logs right away.',
           'code': 'Invite code', 'copy': 'Copy code', 'copied': 'Copied', 'open': 'Open in the app', 'none': 'This link has no invite code. Ask your family to send the invite again.',
           'steps': ['Get the app', 'Tap “Enter with an invite code” on the first screen', 'Enter the code and you’re in'], 'steps_h': 'How to join', 'get': 'Don’t have the app yet?'},
}


def invite(lang):
    t = INVITE[lang]
    og = og_image_for(t['path'], lang, '', f'<h1>{t["og_h"]}</h1>', 'brand')
    steps = ''.join(f'<li>{escape(x)}</li>' for x in t['steps'])
    html = f"""<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{escape(t['title'])}</title>
<meta name="description" content="{escape(t['desc'])}">
<link rel="canonical" href="{SITE}{t['path']}">
<meta name="robots" content="noindex, follow">
<meta name="theme-color" content="#18955A">
<link rel="icon" href="/favicon.ico" sizes="48x48">
<link rel="apple-touch-icon" sizes="180x180" href="/assets/icons/apple-touch-icon.png">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{'응가메이트' if lang == 'ko' else 'POOPIEMATE'}">
<meta property="og:title" content="{escape(t['title'])}">
<meta property="og:description" content="{escape(t['desc'])}">
<meta property="og:url" content="{SITE}{t['path']}">
<meta property="og:image" content="{SITE}{og}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:locale" content="{'ko_KR' if lang == 'ko' else 'en_US'}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:image" content="{SITE}{og}">
{PRETENDARD}
<link rel="stylesheet" href="/assets/css/site.css?v={ASSET_V}">
<script src="/assets/js/store-region.js?v={ASSET_V}"></script>
</head>
<body>
<main class="wrap invite">
<img src="/assets/brand/wordmark-{lang}-green.svg" alt="{'응가메이트' if lang == 'ko' else 'POOPIEMATE'}" width="150" height="40">
<img class="invite-pose" src="/assets/img/mascot/letter.webp?v={ASSET_V}" alt="" width="160" height="160">
<h1>{t['h']}</h1>
<p class="lede">{t['lede']}</p>
<div class="invite-code" data-invite hidden>
<small>{t['code']}</small>
<b data-invite-code></b>
<button type="button" class="btn" data-invite-copy data-done="{t['copied']}">{t['copy']}</button>
</div>
<p class="invite-none" data-invite-none hidden>{escape(t['none'])}</p>
<section class="invite-steps"><h2>{t['steps_h']}</h2><ol>{steps}</ol></section>
<p class="invite-get">{t['get']}</p>
{stores(lang)}
</main>
<script>
(function () {{
  var m = /[?&]code=([^&#]*)/.exec(location.search);
  var code = m ? decodeURIComponent(m[1]).replace(/[^A-Za-z0-9]/g, '').toUpperCase().slice(0, 6) : '';
  var box = document.querySelector('[data-invite]'), none = document.querySelector('[data-invite-none]');
  if (code.length === 6) {{
    document.querySelector('[data-invite-code]').textContent = code.slice(0, 3) + '-' + code.slice(3);
    box.hidden = false;
    var btn = document.querySelector('[data-invite-copy]');
    btn.addEventListener('click', function () {{
      var done = function () {{ btn.textContent = btn.getAttribute('data-done'); }};
      if (navigator.clipboard) navigator.clipboard.writeText(code).then(done, function () {{}});
    }});
  }} else {{ none.hidden = false; }}
  try {{
    var id = (crypto.randomUUID ? crypto.randomUUID() : String(Date.now()) + Math.random());
    navigator.sendBeacon('https://us.i.posthog.com/i/v0/e/', new Blob([JSON.stringify({{api_key: '{POSTHOG_KEY}', event: 'invite_page_viewed', distinct_id: id, properties: {{ lang: '{lang}', has_code: code.length === 6, $current_url: location.origin + location.pathname, $referrer: document.referrer || '$direct', $process_person_profile: false }} }})], {{ type: 'text/plain' }}));
  }} catch (e) {{}}
}})();
</script>
</body>
</html>
"""
    out = ROOT / t['path'].strip('/')
    out.mkdir(parents=True, exist_ok=True)
    (out / 'index.html').write_text(html, encoding='utf-8')


# ═════════════════════════════════════════════════════════ 친구 초대 링크
# 앱이 보여 주는 친구 QR · 친구 링크의 주소(/invite/friend/?t=XXXXXXXXXX). /invite 아래라서 앱이 깔려 있으면
# iOS 유니버설 링크(AASA "/invite/*") · Android 앱 링크(pathPrefix "/invite")가 새 빌드 없이 앱을 바로 연다.
# 앱이 없으면 이 페이지가 스토어 버튼을 보여 주고, 버튼을 누를 때 친구 주소를 클립보드에 넣어 둔다 —
# 앱을 깔고 로그인하면 앱이 클립보드의 이 주소에서 친구 코드를 꺼내 친구 맺기를 이어 간다(가족 초대처럼 주소로 코드를 읽는다).
# 토큰은 10자, 헷갈리는 I·O·0·1 없는 대문자 · 숫자(가족 초대 코드와 같은 글자). 모양이 틀려도 스토어 버튼은 보여 준다.
FRIEND_TOKEN_LENGTH = 10
INVITE_FRIEND = {
    'ko': {'path': '/invite/friend/', 'title': '친구 초대 — 응가메이트', 'desc': '응가메이트 친구 초대 링크예요. 앱을 받고 로그인하면 친구 맺기가 바로 이어져요.',
           'h': '응가메이트에서<br>친구가 기다려요', 'lede': '앱을 받고 로그인하면<br>친구 맺기가 바로 이어져요.',
           'code': '친구 코드', 'open': '앱이 있다면 앱에서 열기', 'none': '친구 코드가 없는 링크예요. 앱을 받은 뒤 친구에게 QR을 다시 보여 달라고 해 주세요.',
           'wait': '친구를 기다려요'},
    'en': {'path': '/en/invite/friend/', 'title': 'Friend invite — POOPIEMATE', 'desc': 'A POOPIEMATE friend invite link. Get the app and sign in, and you’ll be friends right away.',
           'h': 'A friend is waiting<br>on POOPIEMATE', 'lede': 'Get the app and sign in,<br>and you’ll be friends right away.',
           'code': 'Friend code', 'open': 'Have the app? Open it there', 'none': 'This link has no friend code. Once you have the app, ask your friend to show their QR again.',
           'wait': 'is waiting for you'},
}


def invite_friend(lang):
    t = INVITE_FRIEND[lang]
    og = og_image_for(t['path'], lang, '', f'<h1>{t["h"]}</h1>', 'brand')
    html = f"""<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{escape(t['title'])}</title>
<meta name="description" content="{escape(t['desc'])}">
<link rel="canonical" href="{SITE}{t['path']}">
<meta name="robots" content="noindex, follow">
<meta name="theme-color" content="#18955A">
<link rel="icon" href="/favicon.ico" sizes="48x48">
<link rel="apple-touch-icon" sizes="180x180" href="/assets/icons/apple-touch-icon.png">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{'응가메이트' if lang == 'ko' else 'POOPIEMATE'}">
<meta property="og:title" content="{escape(t['title'])}">
<meta property="og:description" content="{escape(t['desc'])}">
<meta property="og:url" content="{SITE}{t['path']}">
<meta property="og:image" content="{SITE}{og}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:locale" content="{'ko_KR' if lang == 'ko' else 'en_US'}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:image" content="{SITE}{og}">
{PRETENDARD}
<link rel="stylesheet" href="/assets/css/site.css?v={ASSET_V}">
<script src="/assets/js/store-region.js?v={ASSET_V}"></script>
</head>
<body>
<main class="wrap invite invite-friend">
<img src="/assets/brand/wordmark-{lang}-green.svg" alt="{'응가메이트' if lang == 'ko' else 'POOPIEMATE'}" width="150" height="40">
<div class="invite-hero" data-friend-hero><img class="invite-pose" src="/assets/img/mascot/hello.webp?v={ASSET_V}" alt="" width="160" height="160"></div>
<h1 data-friend-h>{t['h']}</h1>
<p class="lede">{t['lede']}</p>
{stores(lang)}
<p class="invite-friend-code" data-friend hidden><small>{t['code']}</small> <b data-friend-code></b></p>
<p class="invite-none" data-friend-none hidden>{escape(t['none'])}</p>
<a class="invite-open" data-friend-open href="#" hidden>{t['open']}</a>
</main>
<script>
(function () {{
  var m = /[?&]t=([^&#]*)/.exec(location.search), raw = '';
  try {{ raw = m ? decodeURIComponent(m[1]) : ''; }} catch (e) {{}}
  var token = raw.replace(/[^A-Za-z0-9]/g, '').toUpperCase();
  var ok = /^[A-HJ-NP-Z2-9]{{{FRIEND_TOKEN_LENGTH}}}$/.test(token);
  // 앱이 꺼내 읽는 모양 — 이 페이지 주소 그대로(언어 없는 /invite/friend/). 앱은 가족 초대처럼 주소에서 코드를 읽는다
  var link = '{SITE}/invite/friend/?t=' + token;
  var ua = navigator.userAgent || '';
  var ios = /iPhone|iPad|iPod/.test(ua) || (/Macintosh/.test(ua) && navigator.maxTouchPoints > 1);
  var android = /Android/i.test(ua);
  var stores = document.querySelectorAll('.stores .store');
  // 폰이면 그 폰의 스토어 하나만, PC면 둘 다
  if (ios || android) for (var i = 0; i < stores.length; i++) {{
    var apple = stores[i].href.indexOf('apps.apple.com') > -1;
    if (apple !== ios) stores[i].hidden = true;
  }}
  if (window.pmAppStoreUrl) for (var j = 0; j < stores.length; j++) {{
    if (stores[j].href.indexOf('apps.apple.com/app/') > -1) stores[j].href = window.pmAppStoreUrl(stores[j].href);
  }}
  if (ok) {{
    var box = document.querySelector('[data-friend]');
    document.querySelector('[data-friend-code]').textContent = token.slice(0, 5) + '-' + token.slice(5);
    box.hidden = false;
    var open = document.querySelector('[data-friend-open]');
    open.href = 'poopmate://invite/friend?t=' + token;
    open.hidden = false;
  }} else {{
    document.querySelector('[data-friend-none]').hidden = false;
  }}
  // 보낸 사람의 대표 강아지 이름 · 사진(링크가 살아 있는 24시간 동안만 서버가 알려 준다). 3초 안에 못 받거나 200이 아니면 지금 화면 그대로.
  // 글은 textContent로만 넣는다(innerHTML 쓰지 않음). 사진은 마스코트와 같은 자리 · 같은 크기라 화면이 밀리지 않는다
  function subject(name) {{
    if ('{lang}' !== 'ko') return name;
    var c = name.charCodeAt(name.length - 1);
    if (c >= 0xAC00 && c <= 0xD7A3) return name + ((c - 0xAC00) % 28 ? '이' : '가');
    return name + '(이)가';
  }}
  function showDog(dog) {{
    var name = typeof dog.dogName === 'string' ? dog.dogName.trim().slice(0, 30) : '';
    if (!name) return;
    var h = document.querySelector('[data-friend-h]');
    h.classList.add('fade');
    h.textContent = '';
    h.appendChild(document.createTextNode({'subject(name)' if lang == 'ko' else 'name'}));
    h.appendChild(document.createElement('br'));
    h.appendChild(document.createTextNode('{t['wait']}'));
    var url = typeof dog.photoUrl === 'string' ? dog.photoUrl : '';
    if (!/^https:\/\//.test(url)) return;
    var img = new Image();
    img.className = 'invite-dog';
    img.alt = name;
    img.width = 132; img.height = 132;
    img.onload = function () {{ document.querySelector('[data-friend-hero]').classList.add('has-dog'); }};
    img.src = url;
    document.querySelector('[data-friend-hero]').appendChild(img);
  }}
  if (ok && window.fetch) {{
    var ctrl = window.AbortController ? new AbortController() : null, late = false;
    var timer = setTimeout(function () {{ late = true; if (ctrl) ctrl.abort(); }}, 3000);
    fetch('https://mjdgzdurhzickxombuuh.supabase.co/functions/v1/friend-link-preview?t=' + token, ctrl ? {{ signal: ctrl.signal }} : {{}})
      .then(function (r) {{ return r.status === 200 ? r.json() : null; }})
      .then(function (dog) {{ clearTimeout(timer); if (dog && !late) showDog(dog); }}, function () {{ clearTimeout(timer); }});
  }}
  function copy(text) {{
    try {{
      var ta = document.createElement('textarea');
      ta.value = text; ta.setAttribute('readonly', ''); ta.style.position = 'fixed'; ta.style.opacity = '0';
      document.body.appendChild(ta); ta.select(); ta.setSelectionRange(0, text.length);
      document.execCommand('copy'); document.body.removeChild(ta);
    }} catch (e) {{}}
    try {{ if (navigator.clipboard) navigator.clipboard.writeText(text).catch(function () {{}}); }} catch (e) {{}}
  }}
  for (var k = 0; k < stores.length; k++) stores[k].addEventListener('click', function () {{
    // 스토어로 가기 전에 친구 주소를 넣어 둔다 — 같은 탭 안 손동작이라 브라우저가 허락한다
    if (ok) copy(link);
    var store = this.href.indexOf('apps.apple.com') > -1 ? 'appstore' : 'play';
    try {{
      var id = (crypto.randomUUID ? crypto.randomUUID() : String(Date.now()) + Math.random());
      navigator.sendBeacon('https://us.i.posthog.com/i/v0/e/', new Blob([JSON.stringify({{api_key: '{POSTHOG_KEY}', event: 'friend_invite_store_clicked', distinct_id: id, properties: {{ lang: '{lang}', store: store, has_token: ok, $current_url: location.origin + location.pathname, $process_person_profile: false }} }})], {{ type: 'text/plain' }}));
    }} catch (e) {{}}
  }});
  try {{
    var vid = (crypto.randomUUID ? crypto.randomUUID() : String(Date.now()) + Math.random());
    navigator.sendBeacon('https://us.i.posthog.com/i/v0/e/', new Blob([JSON.stringify({{api_key: '{POSTHOG_KEY}', event: 'friend_invite_page_viewed', distinct_id: vid, properties: {{ lang: '{lang}', has_token: ok, platform: ios ? 'ios' : (android ? 'android' : 'other'), $current_url: location.origin + location.pathname, $referrer: document.referrer || '$direct', $process_person_profile: false }} }})], {{ type: 'text/plain' }}));
  }} catch (e) {{}}
}})();
</script>
</body>
</html>
"""
    out = ROOT / t['path'].strip('/')
    out.mkdir(parents=True, exist_ok=True)
    (out / 'index.html').write_text(html, encoding='utf-8')


# ═════════════════════════════════════════════════════════ 나들이 링크(12-17)
# 앱의 「함께」 › 링크로 보내기 주소(/invite/trip/?t=XXXXXXXXXX). 친구가 아니어도 7일 동안 열 수 있다. 친구 초대 페이지와 같은 길:
# 앱이 있으면 앱 링크(/invite/*)가 바로 앱을 열고, 없으면 스토어 버튼을 누를 때 이 주소를 클립보드에 넣어 둔다 —
# 앱을 깔고 로그인하면 「링크로 오셨어요?」 › 붙여넣기가 나들이 시트(강아지 고르기 → 내 기록에도 남기기)를 이어 연다.
# 미리보기(누가 · 어디)는 로그인한 사람에게만 앱이 보여 준다 — 이 페이지는 아무것도 묻지 않는다(위치 · 이름 없음).
INVITE_TRIP = {
    'ko': {'path': '/invite/trip/', 'title': '나들이 초대 — 응가메이트', 'desc': '친구가 함께한 나들이를 같이 남기자고 보냈어요. 앱을 받고 로그인하면 내 기록에도 바로 남길 수 있어요.',
           'h': '함께한 나들이를<br>같이 남겨요', 'lede': '앱을 받고 로그인하면<br>내 기록에도 바로 남아요.',
           'open': '앱이 있다면 앱에서 열기', 'none': '나들이 코드가 없는 링크예요. 앱을 받은 뒤 친구에게 링크를 다시 보내 달라고 해 주세요.',
           'region': '친구 · 나들이 함께 기록은 한국에서만 쓸 수 있어요.'},
    'en': {'path': '/en/invite/trip/', 'title': 'Trip invite — POOPIEMATE', 'desc': 'A friend wants to log the outing you had together on POOPIEMATE. Get the app and sign in to save it to your records too.',
           'h': 'Log the outing<br>you had together', 'lede': 'Get the app and sign in,<br>and it’s in your records too.',
           'open': 'Have the app? Open it there', 'none': 'This link has no trip code. Once you have the app, ask your friend to send the link again.',
           'region': 'Friends and shared outings are available in Korea only.'},
}


def invite_trip(lang):
    t = INVITE_TRIP[lang]
    og = og_image_for(t['path'], lang, '', f'<h1>{t["h"]}</h1>', 'brand')
    html = f"""<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{escape(t['title'])}</title>
<meta name="description" content="{escape(t['desc'])}">
<link rel="canonical" href="{SITE}{t['path']}">
<meta name="robots" content="noindex, follow">
<meta name="theme-color" content="#18955A">
<link rel="icon" href="/favicon.ico" sizes="48x48">
<link rel="apple-touch-icon" sizes="180x180" href="/assets/icons/apple-touch-icon.png">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{'응가메이트' if lang == 'ko' else 'POOPIEMATE'}">
<meta property="og:title" content="{escape(t['title'])}">
<meta property="og:description" content="{escape(t['desc'])}">
<meta property="og:url" content="{SITE}{t['path']}">
<meta property="og:image" content="{SITE}{og}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:locale" content="{'ko_KR' if lang == 'ko' else 'en_US'}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:image" content="{SITE}{og}">
{PRETENDARD}
<link rel="stylesheet" href="/assets/css/site.css?v={ASSET_V}">
<script src="/assets/js/store-region.js?v={ASSET_V}"></script>
</head>
<body>
<main class="wrap invite invite-friend invite-trip">
<img src="/assets/brand/wordmark-{lang}-green.svg" alt="{'응가메이트' if lang == 'ko' else 'POOPIEMATE'}" width="150" height="40">
<div class="invite-hero"><img class="invite-pose" src="/assets/img/mascot/leash.webp?v={ASSET_V}" alt="" width="160" height="160"></div>
<h1>{t['h']}</h1>
<p class="lede">{t['lede']}</p>
{stores(lang)}
<p class="invite-none" data-trip-none hidden>{escape(t['none'])}</p>
<a class="invite-open" data-trip-open href="#" hidden>{t['open']}</a>
<p class="invite-friend-code">{escape(t['region'])}</p>
</main>
<script>
(function () {{
  var m = /[?&]t=([^&#]*)/.exec(location.search), raw = '';
  try {{ raw = m ? decodeURIComponent(m[1]) : ''; }} catch (e) {{}}
  var token = raw.replace(/[^A-Za-z0-9]/g, '').toUpperCase();
  var ok = /^[A-HJ-NP-Z2-9]{{{FRIEND_TOKEN_LENGTH}}}$/.test(token);
  // 앱이 꺼내 읽는 모양 — 이 페이지 주소 그대로(언어 없는 /invite/trip/)
  var link = '{SITE}/invite/trip/?t=' + token;
  var ua = navigator.userAgent || '';
  var ios = /iPhone|iPad|iPod/.test(ua) || (/Macintosh/.test(ua) && navigator.maxTouchPoints > 1);
  var android = /Android/i.test(ua);
  var stores = document.querySelectorAll('.stores .store');
  if (ios || android) for (var i = 0; i < stores.length; i++) {{
    var apple = stores[i].href.indexOf('apps.apple.com') > -1;
    if (apple !== ios) stores[i].hidden = true;
  }}
  if (window.pmAppStoreUrl) for (var j = 0; j < stores.length; j++) {{
    if (stores[j].href.indexOf('apps.apple.com/app/') > -1) stores[j].href = window.pmAppStoreUrl(stores[j].href);
  }}
  if (ok) {{
    var open = document.querySelector('[data-trip-open]');
    open.href = 'poopmate://invite/trip?t=' + token;
    open.hidden = false;
  }} else {{
    document.querySelector('[data-trip-none]').hidden = false;
  }}
  function copy(text) {{
    try {{
      var ta = document.createElement('textarea');
      ta.value = text; ta.setAttribute('readonly', ''); ta.style.position = 'fixed'; ta.style.opacity = '0';
      document.body.appendChild(ta); ta.select(); ta.setSelectionRange(0, text.length);
      document.execCommand('copy'); document.body.removeChild(ta);
    }} catch (e) {{}}
    try {{ if (navigator.clipboard) navigator.clipboard.writeText(text).catch(function () {{}}); }} catch (e) {{}}
  }}
  for (var k = 0; k < stores.length; k++) stores[k].addEventListener('click', function () {{
    // 스토어로 가기 전에 나들이 주소를 넣어 둔다 — 같은 탭 안 손동작이라 브라우저가 허락한다
    if (ok) copy(link);
    var store = this.href.indexOf('apps.apple.com') > -1 ? 'appstore' : 'play';
    try {{
      var id = (crypto.randomUUID ? crypto.randomUUID() : String(Date.now()) + Math.random());
      navigator.sendBeacon('https://us.i.posthog.com/i/v0/e/', new Blob([JSON.stringify({{api_key: '{POSTHOG_KEY}', event: 'trip_invite_store_clicked', distinct_id: id, properties: {{ lang: '{lang}', store: store, has_token: ok, $current_url: location.origin + location.pathname, $process_person_profile: false }} }})], {{ type: 'text/plain' }}));
    }} catch (e) {{}}
  }});
  try {{
    var vid = (crypto.randomUUID ? crypto.randomUUID() : String(Date.now()) + Math.random());
    navigator.sendBeacon('https://us.i.posthog.com/i/v0/e/', new Blob([JSON.stringify({{api_key: '{POSTHOG_KEY}', event: 'trip_invite_page_viewed', distinct_id: vid, properties: {{ lang: '{lang}', has_token: ok, platform: ios ? 'ios' : (android ? 'android' : 'other'), $current_url: location.origin + location.pathname, $referrer: document.referrer || '$direct', $process_person_profile: false }} }})], {{ type: 'text/plain' }}));
  }} catch (e) {{}}
}})();
</script>
</body>
</html>
"""
    out = ROOT / t['path'].strip('/')
    out.mkdir(parents=True, exist_ok=True)
    (out / 'index.html').write_text(html, encoding='utf-8')


# ═════════════════════════════════════════════════════════ 똥책지도 그림 한 장(/w/?t=…) — 카카오톡 카드에서 온 사람이 보는 페이지(12-19)
# 앱이 카카오톡 카드를 보낼 때 올린 그림(공개 버킷 walk-share, 7일 뒤 지워진다)을 크게 보여 주고 「응가메이트 받기」 하나만 둔다.
# 주소의 t(64자) = 올린 사람 폴더(32자) + 그림 토큰(32자) — 앱의 src/domains/walk/share/lib/walkShareLink.ts와 같은 모양. 강아지 이름 · 기록 · 자리는 주소에 없다.
# 지키는 것: 주소의 t를 밖으로 내보내지 않는다 — 방문 통계 스니펫을 싣지 않고(주소가 통째로 실린다), 다른 페이지로 넘어갈 때 Referer도 보내지 않는다.
WALK_SHARE_BUCKET_URL = 'https://mjdgzdurhzickxombuuh.supabase.co/storage/v1/object/public/walk-share/'
WALK_SHARE = {
    'ko': {'path': '/w/', 'title': '똥책지도 — 응가메이트', 'desc': '카카오톡으로 받은 강아지 산책 그림이에요. 응가메이트로 걸은 길과 응가·쉬 자리를 한 장에 남겨 보세요.',
           'h': '강아지와 걸은 길,<br>똥책지도', 'lead': '카카오톡으로 받은 산책 그림이에요.', 'alt': '걸은 길을 그린 산책 그림',
           'none_h': '지금은 볼 수 없는 그림이에요', 'none': '똥책지도 그림은 보낸 뒤 7일 동안만 볼 수 있어요.', 'get': '응가메이트 받기',
           'contract': {'title': '똥책 재계약서 — 응가메이트', 'h': '강아지가 써 준<br>똥책 재계약서', 'lead': '카카오톡으로 받은 똥책 재계약서예요.', 'alt': '강아지와 보호자의 똥책 재계약서',
                        'none': '똥책 재계약서 그림은 보낸 뒤 7일 동안만 볼 수 있어요.'},
           'receipt': {'title': '산책 영수증 — 응가메이트', 'h': '한 달 동안 걸은 길,<br>산책 영수증', 'lead': '카카오톡으로 받은 산책 영수증이에요.', 'alt': '한 달 산책을 달력에 적은 영수증',
                       'none': '산책 영수증 그림은 보낸 뒤 7일 동안만 볼 수 있어요.'},
           'heatmap': {'title': '응가 히트맵 — 응가메이트', 'h': '응가 히트맵이 도착했어요', 'lead': '우리 개가 싼 자리가 지도에 물들어요', 'alt': '강아지가 자주 응가한 자리가 분홍으로 물든 지도',
                       'none': '응가 히트맵 그림은 보낸 뒤 7일 동안만 볼 수 있어요.', 'get': '응가 히트맵 나도 만들기'}},
    'en': {'path': '/en/w/', 'title': 'Walk map — POOPIEMATE', 'desc': 'A dog walk picture shared from POOPIEMATE. Get the app to keep your own walks, with every poop and pee stop, on one map.',
           'h': 'A walk with the dog,<br>drawn on a map', 'lead': 'A walk picture shared on KakaoTalk.', 'alt': 'A picture of the route walked',
           'none_h': 'This picture can’t be viewed any more', 'none': 'Walk map pictures stay up for 7 days after they are sent.', 'get': 'Get POOPIEMATE',
           'contract': {'title': 'Walk contract renewal — POOPIEMATE', 'h': 'A walk contract,<br>signed by the dog', 'lead': 'A walk contract renewal shared on KakaoTalk.', 'alt': 'A walk contract between a dog and their human',
                        'none': 'Contract pictures stay up for 7 days after they are sent.'},
           'receipt': {'title': 'Walk receipt — POOPIEMATE', 'h': 'A month of walks,<br>on one receipt', 'lead': 'A walk receipt shared on KakaoTalk.', 'alt': 'A receipt with a calendar of a month of walks',
                       'none': 'Walk receipt pictures stay up for 7 days after they are sent.'},
           'heatmap': {'title': 'Poop heatmap — POOPIEMATE', 'h': 'A poop heatmap has arrived', 'lead': 'The spots a dog goes glow on the map', 'alt': 'A map glowing pink where a dog often poops',
                       'none': 'Heatmap pictures stay up for 7 days after they are sent.', 'get': 'Make your own poop heatmap'}},
}


def walk_share(lang):
    t = WALK_SHARE[lang]
    body = f"""
<section class="ws"><div class="wrap ws-in">
<h1 class="h1" data-ws-h>{t['h']}</h1>
<p class="lead" data-ws-lead>{t['lead']}</p>
<figure class="ws-frame" data-ws-frame><img data-ws-img alt="{escape(t['alt'])}" width="1080" height="1920" decoding="async" hidden></figure>
<div class="ws-none" data-ws-none hidden><img src="/assets/img/mascot/dig.webp" alt="" width="132" height="117">
<p class="ws-none-h">{t['none_h']}</p><p data-ws-none-p>{t['none']}</p></div>
<a class="btn-block ws-get" href="/download/?lang={lang}" data-ws-get>{t['get']}</a>
</div></section>
<script>
(function () {{
  // t는 소문자 16진수 64자일 때만 쓴다 — 그 밖의 글자는 그림 주소에 들어가지 않는다
  var m = /[?&]t=([0-9a-f]{{64}})(?:&|$)/.exec(location.search);
  var frame = document.querySelector('[data-ws-frame]'), img = document.querySelector('[data-ws-img]');
  var none = document.querySelector('[data-ws-none]'), lead = document.querySelector('[data-ws-lead]');
  // k=c — 똥책 재계약서(12-22) · k=m — 산책 영수증(12-23) · k=h — 응가 히트맵(12-24). 같은 페이지가 제목 · 문구만 바꿔 보여 준다(글은 여기 적어 둔 것만, 주소의 글자는 쓰지 않는다)
  var k = (/[?&]k=([cmh])(?:&|$)/.exec(location.search) || [])[1], kind = k === 'c' ? 'contract' : k === 'm' ? 'receipt' : k === 'h' ? 'heatmap' : 'walk';
  var C = {json.dumps({'c': t['contract'], 'm': t['receipt'], 'h': t['heatmap']}, ensure_ascii=False)}[k];
  if (C) {{
    document.title = C.title; img.alt = C.alt; lead.textContent = C.lead;
    document.querySelector('[data-ws-h]').innerHTML = C.h; document.querySelector('[data-ws-none-p]').textContent = C.none;
    if (C.get) document.querySelector('[data-ws-get]').textContent = C.get;
  }}
  var ua = navigator.userAgent || '', state = 'gone', sent = false;
  var platform = /iPhone|iPad|iPod/.test(ua) || (/Macintosh/.test(ua) && navigator.maxTouchPoints > 1) ? 'ios' : (/Android/i.test(ua) ? 'android' : 'other');
  function beacon(event, props) {{
    // 주소의 t는 통계에 싣지 않는다 — 경로까지만
    try {{
      props.lang = '{lang}'; props.platform = platform; props.$current_url = location.origin + location.pathname; props.$process_person_profile = false;
      var id = (window.crypto && crypto.randomUUID ? crypto.randomUUID() : String(Date.now()) + Math.random());
      navigator.sendBeacon('https://us.i.posthog.com/i/v0/e/', new Blob([JSON.stringify({{api_key: '{POSTHOG_KEY}', event: event, distinct_id: id, properties: props}})], {{ type: 'text/plain' }}));
    }} catch (e) {{}}
  }}
  function viewed(next) {{
    state = next;
    if (sent) return;
    sent = true;
    beacon('walk_share_page_viewed', {{ state: next, kind: kind }});
  }}
  function gone() {{
    frame.hidden = true; lead.hidden = true; none.hidden = false;
    viewed('gone');
  }}
  // 언어를 바꿔도 같은 그림이 보이게 — 언어 링크(머리 · 메뉴 · 바닥)에 그림의 값을 잇는다. 바닥은 이 스크립트 뒤에 있어 문서를 다 읽은 뒤에
  document.addEventListener('DOMContentLoaded', function () {{
    var langs = document.querySelectorAll('a[hreflang]');
    for (var i = 0; m && i < langs.length; i++) if (langs[i].getAttribute('href').slice(-3) === '/w/') langs[i].href = langs[i].getAttribute('href') + '?t=' + m[1] + (C ? '&k=' + k : '');
  }});
  document.querySelector('[data-ws-get]').addEventListener('click', function () {{ beacon('walk_share_page_get_clicked', {{ state: state, kind: kind }}); }});
  if (!m) return gone();
  var u = m[1].slice(0, 32), token = m[1].slice(32);
  var folder = u.slice(0, 8) + '-' + u.slice(8, 12) + '-' + u.slice(12, 16) + '-' + u.slice(16, 20) + '-' + u.slice(20);
  img.onload = function () {{ img.hidden = false; frame.classList.add('on'); viewed('picture'); }};
  img.onerror = gone;
  img.src = '{WALK_SHARE_BUCKET_URL}' + folder + '/' + token + '.jpg';
}})();
</script>
"""
    head = f'<meta name="referrer" content="no-referrer">\n<link rel="stylesheet" href="/assets/css/walk-share.css?v={ASSET_V}">\n'
    write(t['path'], page(lang, 'walk_share', t['title'], t['desc'], body, '', ko_path=WALK_SHARE['ko']['path'], en_path=WALK_SHARE['en']['path'],
                          extra_head=head, noindex=True, analytics=False))


# 앱이 초대 링크를 바로 열 수 있게 — 이 사이트가 그 앱의 것임을 알리는 파일 두 개 (GitHub Pages는 .nojekyll이 있어 .well-known을 그대로 올린다)
APP_LINK_PATHS = ('/invite', '/invite/*', '/en/invite', '/en/invite/*')


def app_links():
    wk = ROOT / '.well-known'
    wk.mkdir(exist_ok=True)
    (wk / 'assetlinks.json').write_text(json.dumps([{
        'relation': ['delegate_permission/common.handle_all_urls'],
        'target': {'namespace': 'android_app', 'package_name': 'com.pixelberry.poopiemate',
                   # Play 앱 서명 키(Play Console › 앱 서명)
                   'sha256_cert_fingerprints': ['2A:08:87:EE:B1:C5:21:E8:7A:BD:36:CB:ED:A6:97:09:64:C8:62:8A:27:4D:1A:6E:BA:FD:90:B8:D0:59:1B:F4']},
    }], indent=1) + '\n', encoding='utf-8')
    (wk / 'apple-app-site-association').write_text(json.dumps({
        'applinks': {'apps': [], 'details': [{'appID': 'DRMSV9J73G.com.pixelberry.poopiemate', 'paths': list(APP_LINK_PATHS)}]},
    }, indent=1) + '\n', encoding='utf-8')


# ═════════════════════════════════════════════════════════ 옮긴 주소 · 404 · sitemap
# 예전 주소 → 새 주소. 이미 공유된 링크가 끊기지 않게 예전 자리에 바로 넘어가는 작은 페이지를 둔다
MOVED = {'/story/why-we-built/': url('why', 'ko'), '/en/story/why-we-built/': url('why', 'en'),
         '/dog-walk-schedule-sharing/': '/dual-income-dog-walk-schedule/',  # 산책 당번 가이드는 맞벌이 산책 가이드에 합쳤다
         '/how-it-works/': '/', '/en/how-it-works/': '/en/',
         # 유저 인터뷰 설문은 12-23에 끝냈다 — 앱 · 공유 글에 남은 옛 주소는 공지사항으로
         '/interview/': '/notice/', '/en/interview/': '/en/notice/', '/notice/interview/': '/notice/', '/en/notice/interview/': '/en/notice/',
         '/story/developer-to-solo-builder/': '/story/why-i-built-poopiemate/', '/en/story/developer-to-solo-builder/': '/en/story/why-i-built-poopiemate/'}  # 이렇게 써요 페이지는 없앴다(12-15) — 홈의 3단계·기능이 대신한다


def moved():
    for old, new in MOVED.items():
        write(old, f'''<!doctype html><html lang="{'en' if old.startswith('/en/') else 'ko'}"><head><meta charset="utf-8"><title>{SITE}{new}</title>
<meta name="robots" content="noindex"><link rel="canonical" href="{SITE}{new}"><meta http-equiv="refresh" content="0; url={new}">
<script>location.replace({json.dumps(new)} + location.search + location.hash)</script></head>
<body><a href="{new}">{SITE}{new}</a></body></html>
''')


def not_found():
    # 404의 0 자리 = 응댕이가 판 구멍(12-24). 영어로 가기는 위쪽 메뉴의 EN이 한다
    body = '''
<style>.nf-404{display:flex;align-items:flex-end;justify-content:center;margin:0 0 32px;color:var(--fg);font-size:clamp(92px,13vw,140px);font-weight:900;line-height:.74;letter-spacing:-.04em}.nf .nf-404 img{width:1.28em;height:auto;max-width:none;margin:0 -.03em -.1em .05em}</style>
<section class="nf"><div class="wrap"><div class="nf-404" aria-hidden="true"><span>4</span><img src="/assets/img/mascot/dig.webp" alt="" width="560" height="498"><span>4</span></div>
<h1 class="h1">페이지를 찾지 못했어요</h1><p class="lead">주소가 바뀌었거나 없는 페이지예요. <span lang="en">Page not found.</span></p>
<div class="nf-btns"><a class="btn-block btn-dark" href="/">홈으로</a></div></div></section>
'''
    (ROOT / '404.html').write_text(page('ko', 'home', '페이지를 찾지 못했어요 | 응가메이트', '찾는 페이지가 없어요. 응가메이트 홈에서 가족이 함께 보는 강아지 응가 기록을 만나 보세요.', body, '/assets/og/poopiemate-ko.jpg', noindex=True), encoding='utf-8')


def rss(lang):
    """새 글 알림용 RSS — 이야기와 가이드. 네이버 서치어드바이저에 /rss.xml을 등록해 두면 새 글을 바로 가져간다."""
    from email.utils import format_datetime
    from datetime import datetime, timezone, timedelta
    kst = timezone(timedelta(hours=9))
    items = []
    for key, (src, date, _, _, thumb, _) in POSTS.items():
        s = src[lang]
        items.append((datetime.fromisoformat(date).replace(hour=9, tzinfo=kst), s['title'], SITE + url(key, lang), s['excerpt'], dict(T[lang]['nav'])['story']))
    for f in sorted((SRC / 'legacy/guides').glob('*.json')):
        g = guide_json(f.stem, lang)
        if not g or not live(f.stem):
            continue
        src_file = f if lang == 'ko' else SRC / f'legacy/guides/en/{f.stem}.json'
        # 가이드는 날짜가 없어서 원본 파일이 저장소에 처음 들어온 날을 쓴다
        added = subprocess.run(['git', 'log', '--diff-filter=A', '--format=%aI', '--', str(src_file)], capture_output=True, text=True, cwd=ROOT).stdout.split()
        when = datetime.fromisoformat(added[-1]) if added else datetime.now(kst)
        if f.stem in GUIDE_DATES and when.date().isoformat() < guide_date(f.stem):  # 예약 글은 공개한 날 아침 8시
            when = datetime.fromisoformat(guide_date(f.stem)).replace(hour=8, tzinfo=kst)
        h1 = html_mod.unescape(re.sub(r'<[^>]+>', '', re.search(r'<h1[^>]*>(.*?)</h1>', g['main'], re.S).group(1))).strip()
        items.append((when, h1, f'{SITE}{"" if lang == "ko" else "/en"}/{f.stem}/', g['description'], dict(T[lang]['nav'])['guide']))
    items.sort(key=lambda x: x[0], reverse=True)
    home = SITE + url('home', lang)
    title, desc = {'ko': ('응가메이트 이야기·가이드', '가족이 함께 보는 강아지 응가·산책 기록 앱, 응가메이트의 이야기와 강아지 가이드'),
                   'en': ('POOPIEMATE stories and guides', 'Stories and dog guides from POOPIEMATE, the dog potty log your whole family shares')}[lang]
    feed = url('home', lang) + 'rss.xml'
    body = ''.join(f'''
  <item>
    <title>{escape(t_)}</title>
    <link>{link}</link>
    <guid isPermaLink="true">{link}</guid>
    <description>{escape(d)}</description>
    <category>{escape(cat)}</category>
    <pubDate>{format_datetime(when)}</pubDate>
  </item>''' for when, t_, link, d, cat in items)
    xml = f'''<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">
<channel>
  <title>{title}</title>
  <link>{home}</link>
  <description>{desc}</description>
  <language>{lang}</language>
  <atom:link href="{SITE}{feed}" rel="self" type="application/rss+xml"/>
  <lastBuildDate>{format_datetime(items[0][0])}</lastBuildDate>{body}
</channel>
</rss>
'''
    (ROOT / feed.lstrip('/')).write_text(xml, encoding='utf-8')


# ═════════════════════════════════════════════════════════ AI용 안내서 (llms.txt · llms-full.txt)
LLMS_NOTE = {
    'ko': '글쓴이: Jin (메로나 보호자, 응가메이트를 만든 사람). 모든 가이드는 일반 정보이며 수의사 진단을 대신하지 않아요.',
    'en': 'Written by Jin (Melona’s owner, maker of POOPIEMATE). Every guide is general information and does not replace a vet visit.',
}


def guide_entries(lang):
    """가이드 목록(최신순) — 제목·주소·설명·올린 날·고친 날"""
    out = []
    for slug, _cat in sorted(GUIDE_CARDS.items(), key=lambda kv: guide_date(kv[0]), reverse=True):
        g = guide_json(slug, lang)
        if not g or not live(slug):
            continue
        h1 = _text(re.search(r'<h1[^>]*>(.*?)</h1>', g['main'], re.S).group(1))
        out.append({'slug': slug, 'g': g, 'h1': h1, 'url': f'{SITE}{"" if lang == "ko" else "/en"}/{slug}/',
                    'published': guide_date(slug), 'modified': guide_modified(slug, lang)})
    return out


def llms():
    """llms.txt의 가이드 칸을 지금 있는 글로 채우고, 가이드 전문을 llms-full.txt로 낸다 — AI가 글 하나하나를 출처로 집게"""
    path = ROOT / 'llms.txt'
    s = path.read_text(encoding='utf-8')
    full = ['# 응가메이트 (POOPIEMATE) — 강아지 가이드 전문 / Dog guides, full text', '', f'> {LLMS_NOTE["ko"]}', f'> {LLMS_NOTE["en"]}', '']
    for lang in ('ko', 'en'):
        items = guide_entries(lang)
        lines = [LLMS_NOTE[lang], ''] + [f'- [{e["h1"]}]({e["url"]}): {e["g"]["description"]} ({e["modified"]})' for e in items]
        lines += ['', ('가이드 전문: ' if lang == 'ko' else 'Full text of every guide: ') + f'{SITE}/llms-full.txt']
        s = re.sub(rf'<!-- guides:{lang} -->.*?<!-- /guides:{lang} -->', lambda _m: f'<!-- guides:{lang} -->\n' + '\n'.join(lines) + f'\n<!-- /guides:{lang} -->', s, flags=re.S)
        full += ['', '## ' + ('한국어 가이드' if lang == 'ko' else 'English guides'), '']
        for e in items:
            body = re.sub(r'<p class="related">.*?</p>', '', e['g']['main'], flags=re.S)
            body = re.sub(r'<div class="card">.*?</div>|<a class="cta"[^>]*>.*?</a>', '', body, flags=re.S)
            body = re.sub(r'<h1[^>]*>.*?</h1>', '', body, count=1, flags=re.S)
            body = re.sub(r'<h2[^>]*>(.*?)</h2>', lambda m: '\n#### ' + _text(m.group(1)) + '\n', body, flags=re.S)
            body = re.sub(r'<summary>(.*?)</summary>', lambda m: '\nQ. ' + _text(m.group(1)) + '\n', body, flags=re.S)
            body = re.sub(r'</(td|th)>', ' | ', body)
            body = re.sub(r'<(li)[^>]*>', '- ', body)
            body = re.sub(r'</(p|tr|li|div|table|ul|ol|details)>|<br\s*/?>', '\n', body)
            text = '\n'.join(l.strip() for l in html_mod.unescape(re.sub(r'<[^>]+>', '', body)).splitlines())
            text = re.sub(r'\n{3,}', '\n\n', text).strip()
            full += [f'### {e["h1"]}', '', f'URL: {e["url"]}', f'{"올린 날" if lang == "ko" else "Published"}: {e["published"]} · {"고친 날" if lang == "ko" else "Updated"}: {e["modified"]} · {"글쓴이" if lang == "ko" else "Author"}: Jin', '', text, '']
    # 평점(스토어에서 본 날 그대로)과 공지 목록 — 사실만, 기준일과 함께
    (ar, an), (pr, pn), day = STORE_PROOF['app'], STORE_PROOF['play'], STORE_PROOF['checked']
    blocks = {
        'ratings:ko': f'- App Store(한국): 5점 만점에 {ar} (평가 {an}개)\n- Google Play: 5점 만점에 {pr} (평가 {pn}개)\n- 기준일: {day}',
        'ratings:en': f'Ratings as of {day}: App Store (Korea) {ar} out of 5 ({an} ratings), Google Play {pr} out of 5 ({pn} ratings).',
    }
    for lang in ('ko', 'en'):
        blocks[f'notices:{lang}'] = '\n'.join(f'- [{n[lang]["title"]}]({SITE}{notice_path(n, lang)}): {notice_meta(n, lang)[0]} ({n["date"]})' for n in NOTICES if n[lang])
    for k, v in blocks.items():
        s = re.sub(rf'<!-- {k} -->.*?<!-- /{k} -->', lambda _m: f'<!-- {k} -->\n{v}\n<!-- /{k} -->', s, flags=re.S)
    path.write_text(s, encoding='utf-8')
    (ROOT / 'llms-full.txt').write_text('\n'.join(full).rstrip() + '\n', encoding='utf-8')


def page_modified(loc):
    """만들어 낸 페이지가 마지막으로 바뀐 날 — 그 HTML 파일의 git 기록(이번 빌드로 바뀌었으면 오늘)"""
    return git_date(ROOT / loc.strip('/') / 'index.html' if loc != '/' else ROOT / 'index.html')


def sitemap():
    """lastmod는 페이지마다 실제로 바뀐 날 — 전부 같은 날로 두면 검색엔진이 「최근에 고친 글」을 가려내지 못한다"""
    rows = []
    for key, (ko, en) in PATHS.items():
        if key in ('how', 'solo'):  # 없앤 페이지(12-15) — 옛 주소는 넘기는 페이지만 남는다
            continue
        pr = '1.0' if key == 'home' else '0.8'
        for loc in (ko, en):
            rows.append(f'''  <url><loc>{SITE}{loc}</loc><lastmod>{page_modified(loc)}</lastmod><priority>{pr}</priority>
    <xhtml:link rel="alternate" hreflang="ko" href="{SITE}{ko}"/><xhtml:link rel="alternate" hreflang="en" href="{SITE}{en}"/><xhtml:link rel="alternate" hreflang="x-default" href="{SITE}{ko}"/></url>''')
    for n in NOTICES:  # 공지 글
        ko, en = notice_path(n, 'ko'), notice_path(n, 'en')
        if not n['en']:
            rows.append(f'  <url><loc>{SITE}{ko}</loc><lastmod>{page_modified(ko)}</lastmod><priority>0.5</priority></url>')
            continue
        for loc in (ko, en):
            rows.append(f'''  <url><loc>{SITE}{loc}</loc><lastmod>{page_modified(loc)}</lastmod><priority>0.5</priority>
    <xhtml:link rel="alternate" hreflang="ko" href="{SITE}{ko}"/><xhtml:link rel="alternate" hreflang="en" href="{SITE}{en}"/><xhtml:link rel="alternate" hreflang="x-default" href="{SITE}{ko}"/></url>''')
    for f in sorted((SRC / 'legacy/guides').glob('*.json')):
        if not live(f.stem):
            continue
        ko, en = f'/{f.stem}/', f'/en/{f.stem}/'
        if guide_json(f.stem, 'en') is None:
            rows.append(f'  <url><loc>{SITE}{ko}</loc><lastmod>{guide_modified(f.stem, "ko")}</lastmod><priority>0.6</priority></url>')
            continue
        for loc, lang in ((ko, 'ko'), (en, 'en')):
            rows.append(f'''  <url><loc>{SITE}{loc}</loc><lastmod>{guide_modified(f.stem, lang)}</lastmod><priority>0.6</priority>
    <xhtml:link rel="alternate" hreflang="ko" href="{SITE}{ko}"/><xhtml:link rel="alternate" hreflang="en" href="{SITE}{en}"/><xhtml:link rel="alternate" hreflang="x-default" href="{SITE}{ko}"/></url>''')
    (ROOT / 'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n'
                                      + '\n'.join(rows) + '\n</urlset>\n', encoding='utf-8')


if __name__ == '__main__':
    for lang in ('ko', 'en'):
        home(lang); story_list(lang); story_post(lang, 'why'); notice_list(lang); notice_posts(lang)
        for n in ('privacy', 'terms', 'location', 'support', 'licenses'):
            legal(n, lang)
    guides()
    write('/poop-condition-guide/', tools.poop_tool(page, faq_block, faq_ld, cta_band, ASSET_V))
    write('/walk-safety-index/', tools.walk_tool(page, faq_block, faq_ld, cta_band, ASSET_V))
    guide_list('ko'); guide_list('en'); churn_survey(); download(); invite('ko'); invite('en'); invite_friend('ko'); invite_friend('en'); invite_trip('ko'); invite_trip('en'); walk_share('ko'); walk_share('en'); app_links(); moved(); not_found(); sitemap(); rss('ko'); rss('en'); llms()
    (ROOT / '.cache/og').mkdir(parents=True, exist_ok=True)
    (ROOT / '.cache/og/pages.json').write_text(json.dumps(OG_PAGES, ensure_ascii=False, indent=1), encoding='utf-8')
    print('built', len(OG_PAGES), 'og pages')
