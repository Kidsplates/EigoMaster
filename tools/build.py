# -*- coding: utf-8 -*-
"""えいごマスターの index.html を作る。

tools/app_template.html に、tools/words.json（ことば）と tools/icons_tabemono.js・tools/icons.js・tools/icons2.js（絵）を
埋め込んで、リポジトリ直下の index.html に書き出す。index.html は直接編集しない。

使い方（リポジトリ直下で）:
    python tools/build.py

データを確かめて、おかしいところがあれば書き出さずに止まる。
"""
import json
import re
import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent

CATS = {'color', 'num', 'shape', 'weather', 'fruit', 'food', 'animal', 'sport', 'body', 'feel',
        'school', 'clothes', 'thing', 'day', 'place', 'nature', 'town', 'job', 'family', 'time',
        'subject', 'adj', 'world'}
CEFR = {'A1', 'A2', 'B1', 'B2', '-'}
GENERATED = {'color', 'num', 'shape'}   # 絵はテンプレートの中で作る


def read(name):
    return (TOOLS / name).read_text(encoding='utf-8')


def check(words, icon_keys):
    errs = []
    ids = [w['id'] for w in words]
    dup = sorted({i for i in ids if ids.count(i) > 1})
    if dup:
        errs.append(f'id が重なっている: {dup}')
    ens = [w['en'].lower() for w in words]
    dup = sorted({e for e in ens if ens.count(e) > 1})
    if dup:
        errs.append(f'英語が重なっている: {dup}')
    idset = set(ids)
    for w in words:
        i = w['id']
        for k in ('en', 'ja', 'c', 'd', 'cj'):
            if not w.get(k):
                errs.append(f'{i}: {k} がない')
        if w.get('c') not in CATS:
            errs.append(f'{i}: なかま（c）がおかしい')
        if 'lv' in w and w['lv'] not in (3, 4):
            errs.append(f'{i}: 学年（lv）が 3 か 4 でない')
        if w.get('cj') not in CEFR:
            errs.append(f'{i}: CEFR-J の段階（cj）がおかしい')
        # むずかしさ（d）の決まり
        #   小学校のことば（lv あり）: 1語で5文字まで・CEFR-J A1（数は段階なしでもよい）のものは 1、ほかは 2
        #   足したことば（lv なし）: CEFR-J A1・A2 は 2、B1・B2 は 3、CEFR-J に載っていないものは 4
        d, cj, en = w.get('d'), w.get('cj'), w.get('en', '')
        if 'lv' in w:
            want = 1 if (w['lv'] == 3 and ' ' not in en and len(en) <= 5 and (cj == 'A1' or w['c'] == 'num')) else 2
        else:
            want = {'A1': 2, 'A2': 2, 'B1': 3, 'B2': 3, '-': 4}.get(cj)
        if d != want:
            errs.append(f'{i}: むずかしさ（d）が {d} だが、決まりでは {want}')
        for k in ('nx', 'tw'):
            for o in w.get(k, []):
                if o not in idset:
                    errs.append(f'{i}: {k} の {o} がない')
        if not re.fullmatch(r"[A-Za-z ]+", w.get('en', '')):
            errs.append(f'{i}: 英語に使えない文字がある')
        txt = w.get('ja', '') + '\n' + w.get('x', '') + '\n' + w.get('t', '')
        if re.search(r'\{[^|}]*\}|\{[^}\n]*$', txt, re.M):
            errs.append(f'{i}: ふりがなの書き方 {{漢字|よみ}} がこわれている')
        if re.search(r'[一-龥々]', re.sub(r'\{[^|}]*\|[^}]*\}', '', txt)):
            errs.append(f'{i}: ふりがなの無い漢字がある')
        if not w.get('np') and w.get('c') not in GENERATED and w.get('ic', i) not in icon_keys:
            errs.append(f'{i}: 絵（{w.get("ic", i)}）がない')
    # 選択肢を3つ作れるか（同じなかまで、並べてよいものが3つ以上）
    for w in words:
        same = [o for o in words if o['c'] == w['c'] and o['id'] != w['id'] and o['id'] not in w.get('nx', []) and w['id'] not in o.get('nx', [])]
        if len(same) < 3:
            errs.append(f'{w["id"]}: 同じなかまで選択肢にできることばが {len(same)} こしかない')
    # むずかしさごとに、10問を出せるだけのことばがあるか（ABCあわせは別）
    for dn, name in ((1, 'かんたん'), (2, 'ふつう'), (3, 'むずかしい'), (4, 'げきむず')):
        L = [w for w in words if w.get('d') == dn]
        pic = [w for w in L if not w.get('np')]
        sp = [w for w in L if all(len(x) <= 12 for x in w['en'].split(' '))]
        em = [w for w in L if not (dn >= 3 and w.get('kt'))]
        for label, n in (('絵のあることば', len(pic)), ('いみはどれ？のことば', len(em)), ('つづりパズルのことば', len(sp))):
            if n < 10:
                errs.append(f'{name}の{label}が {n} こしかない（10こ以上いる）')
    return errs


def main():
    words = json.loads(read('words.json'))['words']
    tb = read('icons_tabemono.js')
    eg = read('icons.js') + '\n' + read('icons2.js')
    icon_keys = set(re.findall(r'^  ([a-z_0-9]+): \{', tb + eg, re.M))
    errs = check(words, icon_keys)
    if errs:
        print('データにおかしいところがあります:')
        for e in errs:
            print('  -', e)
        sys.exit(1)
    data = '{"words":[\n' + ',\n'.join(json.dumps(w, ensure_ascii=False, separators=(',', ':')) for w in words) + '\n]}'
    t = read('app_template.html')
    assert t.count('/*__WORDS__*/') == 1 and t.count('/*__ICONS__*/') == 1
    t = t.replace('/*__WORDS__*/', data).replace('/*__ICONS__*/', tb + '\n' + eg)
    (ROOT / 'index.html').write_text(t, encoding='utf-8')
    print(f'index.html を書き出しました（ことば {len(words)}、絵 {len(icon_keys)}）')


if __name__ == '__main__':
    main()
