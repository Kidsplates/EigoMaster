# -*- coding: utf-8 -*-
"""えいごマスターの index.html を作る。

tools/app_template.html に、tools/words.json（ことば）と tools/icons_tabemono.js・tools/icons.js（絵）を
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
        'school', 'clothes', 'thing', 'day', 'place'}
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
        for k in ('en', 'ja', 'c', 'lv'):
            if not w.get(k):
                errs.append(f'{i}: {k} がない')
        if w.get('c') not in CATS:
            errs.append(f'{i}: なかま（c）がおかしい')
        if w.get('lv') not in (3, 4):
            errs.append(f'{i}: 学年（lv）が 3 か 4 でない')
        for k in ('nx', 'tw'):
            for o in w.get(k, []):
                if o not in idset:
                    errs.append(f'{i}: {k} の {o} がない')
        if not re.fullmatch(r"[A-Za-z ']+", w.get('en', '')):
            errs.append(f'{i}: 英語に使えない文字がある')
        if re.search(r'\{[^|}]*\}|\{[^}]*$', w.get('ja', '') + w.get('x', '')):
            errs.append(f'{i}: ふりがなの書き方 {{漢字|よみ}} がこわれている')
        if not w.get('np') and w.get('c') not in GENERATED and w.get('ic', i) not in icon_keys:
            errs.append(f'{i}: 絵（{w.get("ic", i)}）がない')
    # 選択肢を3つ作れるか（同じなかまで、並べてよいものが3つ以上）
    for w in words:
        same = [o for o in words if o['c'] == w['c'] and o['id'] != w['id'] and o['id'] not in w.get('nx', []) and w['id'] not in o.get('nx', [])]
        if len(same) < 3:
            errs.append(f'{w["id"]}: 同じなかまで選択肢にできることばが {len(same)} こしかない')
    return errs


def main():
    words = json.loads(read('words.json'))['words']
    tb = read('icons_tabemono.js')
    eg = read('icons.js')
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
