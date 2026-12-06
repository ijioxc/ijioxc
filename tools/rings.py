#!/usr/bin/env python3
"""產生個人檔案 README 的分類圈圖（assets/ring-*.svg）和更新橫幅的件數。

用法：python3 tools/rings.py <資料庫 repo 路徑>
資料來源：資料庫 repo 的 groups.json、decks.json、sites.json。
每個分類一張 880×300 的 SVG：左邊分類名稱和件數，右邊一圈 15 張封面，
這個分類的作品排在前面（亮），其他分類的放在後面（淡）。
縮圖用 macOS 內建的 sips 縮小後直接嵌進 SVG，GitHub 上不用另外載圖。
"""
import base64, json, math, os, re, subprocess, sys, tempfile

SITE = sys.argv[1] if len(sys.argv) > 1 else '../ijioxc.github.io'
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(HERE, 'assets')

# 分類名稱 → 檔名（GitHub 上的圖片網址用英文比較穩）
SLUG = {'NKUST Racing': 'racing', '電動車': 'ev', '系學會': 'association',
        '樂趣': 'fun', '課程與專題': 'course', '工具': 'tools'}
N = 15                      # 一圈幾張
CX, CY, RX, RY = 440, 138, 215, 46

load = lambda f: json.load(open(os.path.join(SITE, f), encoding='utf-8'))
groups, decks, sites = load('groups.json'), load('decks.json'), load('sites.json')

def cover(it):
    if 'slides' in it:
        k = it.get('cover', 0)
        name = it['slides'][k]
        t = os.path.join(SITE, 'decks', it['id'], re.sub(r'^s-', 't-', name))
        return t if os.path.exists(t) else os.path.join(SITE, 'decks', it['id'], name)
    return os.path.join(SITE, 'sites', it['shot'])

_cache = {}
def b64(path):
    if path not in _cache:
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, 't.jpg')
            subprocess.run(['sips', '-s', 'format', 'jpeg', '-s', 'formatOptions', '55',
                            '-z', '184', '328', path, '--out', out],
                           check=True, capture_output=True)
            _cache[path] = base64.b64encode(open(out, 'rb').read()).decode()
    return _cache[path]

items = sorted(decks + sites, key=lambda x: x.get('date', ''), reverse=True)
by = {g: [x for x in items if x.get('group') == g] for g in groups}

FONT = "-apple-system,'SF Pro Text','PingFang TC','Noto Sans TC','Microsoft JhengHei',sans-serif"
MONO = "ui-monospace,'SF Mono',Menlo,Consolas,monospace"

def ring(g):
    own = by[g][:8]
    rest = [x for x in items if x.get('group') != g][:N - len(own)]
    # 角度 0 在正前方；自己的作品放在前面，從正前方往兩邊排
    order = sorted(range(N), key=lambda i: abs(((i * 360 / N) + 180) % 360 - 180))
    slot = {}
    for k, it in enumerate(own + rest):
        slot[order[k]] = (it, k < len(own))
    cards = []
    for i, (it, mine) in slot.items():
        a = math.radians(i * 360 / N + 3)
        d = (math.cos(a) + 1) / 2                       # 1 = 最前面，0 = 最後面
        x, y = CX + RX * math.sin(a), CY + RY * math.cos(a)
        sy = 0.44 + 0.56 * d
        sx = max(0.05, sy * abs(math.cos(a)))
        sk = -17 * math.sin(a)
        op = 1 if mine else (0.45 if d > 0.5 else 0.13)
        f = ' filter="url(#s)"' if mine else ''
        g2 = '' if mine else ' filter="url(#g)"'
        cards.append((y, f'<g transform="translate({x:.1f} {y:.1f}) skewY({sk:.1f}) scale({sx:.3f} {sy:.3f})" opacity="{op}"{f}>\n'
                         f'<image href="data:image/jpeg;base64,{b64(cover(it))}" x="-82.0" y="-46.0" width="164" height="92" preserveAspectRatio="xMidYMid slice" clip-path="url(#c)"{g2}/>\n'
                         f'<rect x="-81.5" y="-45.5" width="163" height="91" rx="7" fill="none" stroke="#000" stroke-opacity=".12"/>\n</g>'))
    cards.sort(key=lambda c: c[0])
    n = len(by[g])
    # 標題太長會壓到封面：估寬度（中文 1 字寬、英數約 0.6 字寬），超過 165 px 就縮小字級
    em = sum(1 if ord(ch) > 0x2e80 else 0.6 for ch in g)
    fs = min(30, round(165 / em, 1))
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="880" height="300" viewBox="0 0 880 300" role="img" aria-label="{g}，{n:02d} 件">
<defs>
<clipPath id="r"><rect width="880" height="300" rx="18"/></clipPath>
<clipPath id="c"><rect x="-82.0" y="-46.0" width="164" height="92" rx="7"/></clipPath>
<filter id="g"><feColorMatrix type="saturate" values=".15"/></filter>
<filter id="s" x="-30%" y="-30%" width="160%" height="180%"><feDropShadow dx="0" dy="9" stdDeviation="8" flood-color="#000" flood-opacity=".25"/></filter>
</defs>
<g clip-path="url(#r)">
<rect width="880" height="300" fill="#ececec"/>
<rect x="439.25" width="1.5" height="300" fill="#6c6c73"/>
{''.join(c[1] for c in cards)}
<text x="44" y="136" font-family="{FONT}" font-size="{fs}" font-weight="650" fill="#111113" text-anchor="start">{g}</text>
<text x="44" y="164" font-family="{MONO}" font-size="14" fill="#6c6c73" text-anchor="start" letter-spacing="2">{n:02d} 件</text>
</g>
</svg>
'''

for g in groups:
    open(os.path.join(OUT, f'ring-{SLUG[g]}.svg'), 'w', encoding='utf-8').write(ring(g))
    print(f'ring-{SLUG[g]}.svg  {g}  {len(by[g])} 件')

# 橫幅：總件數（出現兩次）
h = os.path.join(OUT, 'header.svg')
s = open(h, encoding='utf-8').read()
s = re.sub(r'(letter-spacing="1">)\d+( 件</text>)', rf'\g<1>{len(items)}\2', s)
s = re.sub(r'(letter-spacing="2">)\d+(</text>)', rf'\g<1>{len(items)}\2', s)
open(h, 'w', encoding='utf-8').write(s)
print(f'header.svg  {len(items)} 件')
