"""앱 공지·업데이트 소식(public.notices)을 홈페이지 공지사항으로 가져온다 → src/notices.json

앱에 소식을 올리거나 고친 날, 홈페이지에도 같은 글이 올라가야 한다(12-15 결정).
    python3 src/notices_sync.py    # 앱 DB에서 읽기만 한다 (SELECT)
    python3 src/build.py           # /notice/ 목록과 글 페이지를 다시 만든다
그다음 커밋·푸시하면 GitHub Pages에 올라간다.

- 앱 저장소(../poopiemate)의 Supabase CLI 연결(--linked)로 읽는다. 쓰기는 하지 않는다.
- 게시된 글만 가져온다(published_at이 지난 것). 출시일까지 묶어 둔 글(2999년)은 나오지 않는다.
- 글 주소(slug)는 한 번 정하면 바뀌지 않는다(앱 글 id로 기억). 업데이트 소식은 제목의 버전으로 update-2-4-2, 버전이 없으면 update-올린 날, 다른 공지는 notice-올린 날.
- 설문 공지는 예전 주소 /notice/interview/를 그대로 쓴다.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
APP = ROOT.parent / 'poopiemate'
OUT = ROOT / 'src/notices.json'

SQL = """
select id, kind, title_ko, body_ko, title_en, body_en, cta_label_ko, cta_label_en, cta_url, pinned, image_url, image_url_en,
       to_char(published_at at time zone 'Asia/Seoul', 'YYYY-MM-DD') as date,
       to_char(expires_at at time zone 'Asia/Seoul', 'YYYY-MM-DD') as expires
from public.notices
where published_at <= now()
order by published_at desc
"""


def slug_for(row, taken):
    if row['cta_url'] and '/interview' in row['cta_url']:
        base = 'interview'
    else:
        m = re.search(r'(\d+\.\d+(?:\.\d+)?)', row['title_ko'] or '')
        kind = 'update' if row['kind'] == 'newsletter' else 'notice'
        base = f'{kind}-{m.group(1).replace(".", "-")}' if m and kind == 'update' else f'{kind}-{row["date"]}'
    s, i = base, 2
    while s in taken:
        s, i = f'{base}-{i}', i + 1
    return s


def images(slug, row):
    """앱 공지에 올린 그림(image_url·image_url_en)을 그대로 내려받아 assets/img/notice/에 둔다 — 홈페이지 글도 앱과 같은 그림을 쓴다(12-22).
    그림이 없는 글은 앱처럼 초록 무대(notice-hero.webp)를 쓴다. 돌려주는 값: {'ko': 경로|None, 'en': 경로|None}"""
    import io
    import urllib.request
    from PIL import Image
    out = {}
    d = ROOT / 'assets/img/notice'
    for lang, u in (('ko', row.get('image_url')), ('en', row.get('image_url_en') or row.get('image_url'))):
        if not u:
            out[lang] = None
            continue
        same = lang == 'en' and u == row.get('image_url')
        name = f'{slug}{"" if lang == "ko" or same else "-en"}.webp'
        if not same or not (d / name).exists() or lang == 'ko':
            d.mkdir(parents=True, exist_ok=True)
            data = urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'}), timeout=60).read()
            im = Image.open(io.BytesIO(data)).convert('RGB')
            im.save(d / name, quality=90, method=6)
        out[lang] = f'/assets/img/notice/{name}'
    return out


def main():
    if not APP.exists():
        sys.exit(f'앱 저장소가 없어요: {APP}')
    r = subprocess.run(['npx', 'supabase', 'db', 'query', '--linked', '-o', 'json', SQL], cwd=APP, capture_output=True, text=True, timeout=180)
    if r.returncode != 0:
        sys.exit(r.stderr.strip() or 'supabase db query 실패')
    rows = json.loads(r.stdout)['rows']
    old = {n['id']: n for n in json.loads(OUT.read_text(encoding='utf-8'))} if OUT.exists() else {}
    taken = {n['slug'] for n in old.values()}
    out = []
    for row in rows:
        slug = old[row['id']]['slug'] if row['id'] in old else slug_for(row, taken)
        taken.add(slug)
        out.append({'id': row['id'], 'slug': slug, 'kind': row['kind'], 'date': row['date'], 'expires': row['expires'], 'pinned': row['pinned'],
                    'cta_url': row['cta_url'],
                    'image': images(slug, row),
                    'ko': {'title': row['title_ko'], 'body': row['body_ko'], 'cta': row['cta_label_ko']},
                    'en': {'title': row['title_en'], 'body': row['body_en'], 'cta': row['cta_label_en']} if row['title_en'] else None})
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    gone = [old[i]['slug'] for i in old if i not in {n['id'] for n in out}]
    print(f'{len(out)}건 → {OUT.relative_to(ROOT)}' + (f' (앱에서 내려간 글: {", ".join(gone)} — 페이지 폴더를 지워 주세요)' if gone else ''))


if __name__ == '__main__':
    main()
