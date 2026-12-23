"""Mapa-múndi dos postos do Brasil no exterior, no padrão visual 'Eleições 2026'."""
import json, os
import numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.lines import Line2D
from shapely.geometry import shape, Point

S = 'dados'
MUNDO = os.path.expanduser('~/.cache/mapa-pontos/mundo')
BG, INK, GRAY, MUTED = '#ffffff', '#16222e', '#56606a', '#7b848c'
SEA, LAND, BORDER, RULE = '#e2e9ed', '#f4f4f0', '#c9ccce', '#4a525a'
BLUE, ORANGE, TEAL = '#2a7de1', '#f07030', '#0fb595'
PAINT, BRAZIL = '#bdd5f4', '#f6cf6a'
for f in ('BarlowSemiCondensed-Bold', 'BarlowSemiCondensed-SemiBold', 'Plex-Regular', 'Plex-SemiBold'):
    fm.fontManager.addfont(f'{MUNDO}/{f}.ttf')
HEAD = 'Barlow Semi Condensed'
def font(name): return fm.FontProperties(fname=f'{MUNDO}/{name}.ttf')

# Projeção Equal Earth (a mesma das coordenadas de tela da base)
def ne_raw(lon, lat):
    l, p = np.radians(lon), np.radians(lat); M = np.sqrt(3)/2
    a1, a2, a3, a4 = 1.340264, -0.081106, 0.000893, 0.003796
    t = np.arcsin(M*np.sin(p)); t2 = t*t; t6 = t2**3
    x = l*np.cos(t)/(M*(a1 + 3*a2*t2 + t6*(7*a3 + 9*a4*t2)))
    y = t*(a1 + a2*t2 + t6*(a3 + a4*t2))
    return x, y

P = json.load(open(f'{S}/postos.json'))
# calibra escala/deslocamento da base com cidades de coordenada conhecida
REF = {'Pretória': (28.19, -25.75), 'Tóquio': (139.75, 35.68), 'Ottawa': (-75.70, 45.42),
       'Wellington': (174.78, -41.29), 'Londres': (-0.13, 51.51), 'Quito': (-78.48, -0.18)}
A, b = [], []
for c, (lo, la) in REF.items():
    p = next(p for p in P if p['city'] == c); X, Y = ne_raw(lo, la)
    A += [[X, 1, 0], [-Y, 0, 1]]; b += [p['x'], p['y']]
k, tx, ty = np.linalg.lstsq(np.array(A), np.array(b), rcond=None)[0]
res = np.abs(np.array(A) @ [k, tx, ty] - b).max()
print(f'calibração: erro máx {res:.2f} px em 1000'); assert res < 1.5
proj = lambda lo, la: (tx + k*ne_raw(lo, la)[0], ty - k*ne_raw(lo, la)[1])

G = json.load(open(f'{MUNDO}/ne_50m_admin_0_countries.geojson'))['features']
ALIAS = {'Armênia': 'Arménia', 'Belarus': 'Bielorrússia', 'Benin': 'Benim', 'Eslovênia': 'Eslovénia',
         'Estônia': 'Estónia', 'Irlanda': 'República da Irlanda', 'Irã': 'Irão', 'Mianmar': 'Myanmar',
         'Polônia': 'Polónia', 'Quênia': 'Quénia', 'RD Congo': 'República Democrática do Congo',
         'Romênia': 'Roménia', 'Santa Sé': 'Vaticano', 'Tchéquia': 'Chéquia', 'Vietnã': 'Vietname'}
emb = {ALIAS.get(p['pais'], p['pais']) for p in P if p['t'] == 'E'}
missing = emb - {f['properties']['NAME_PT'] for f in G}; assert not missing, missing

rings = []  # (nome, anel projetado Nx2)
for f in G:
    n = f['properties']['NAME_PT']
    if n == 'Antártida': continue
    g = shape(f['geometry'])
    for q in (g.geoms if g.geom_type.startswith('Multi') else [g]):
        lo, la = np.array(q.exterior.xy)
        rings.append((n, np.column_stack(proj(lo, la))))

CAT = {'E': 'emb', 'CG': 'con', 'C': 'con', 'VC': 'con', 'M': 'out', 'ESC': 'out'}
COL = {'emb': BLUE, 'con': ORANGE, 'out': TEAL}
cities = {}
for p in P: cities.setdefault((p['city'], p['x'], p['y']), set()).add(CAT[p['t']])

# região: completa os postos sem região pelo país
reg = {p['pais']: p['reg'] for p in P if p['reg']}
cont = {f['properties']['NAME_PT']: f['properties']['CONTINENT'] for f in G}
PT = {'Europe': 'Europa', 'Africa': 'África', 'North America': 'Américas', 'South America': 'Américas',
      'Asia': 'Ásia e Oceania', 'Oceania': 'Ásia e Oceania'}
for p in P:
    if not p['reg']:
        p['reg'] = reg.get(p['pais']) or PT[cont[ALIAS.get(p['pais'], p['pais'])]]
        print('região atribuída:', p['nome'], '->', p['reg'])

W, H = 16, 9
fig = plt.figure(figsize=(W, H), dpi=200, facecolor=BG)
def T(x, y, s, size, color=INK, f='Plex-Regular', **kw):
    fig.text(x/W, 1-y/H, s, color=color, fontproperties=fm.FontProperties(fname=f'{MUNDO}/{f}.ttf', size=size),
             va=kw.pop('va', 'baseline'), **kw)
B, SB, R, PB = 'BarlowSemiCondensed-Bold', 'BarlowSemiCondensed-SemiBold', 'Plex-Regular', 'Plex-SemiBold'
def rule(x0, x1, y, color=RULE, lw=1):
    fig.add_artist(Line2D([x0/W, x1/W], [1-y/H]*2, color=color, lw=lw, transform=fig.transFigure))

n = {c: sum(CAT[p['t']] == c for p in P) for c in COL}
T(.35, .66, 'A rede diplomática e consular do Brasil no mundo', 34, f=B)
T(.35, 1.03, f'{len(P)} postos em {len(cities)} cidades. Os países em azul têm embaixada brasileira instalada ({len(emb)} no total).', 13, GRAY)

# mapa
L, Top, Wm, Hm = .35, 1.3, 11.35, 7.1
ax = fig.add_axes([L/W, (H-Top-Hm)/H, Wm/W, Hm/H])
x0, x1 = proj(-134, 0)[0], proj(180, 0)[0]-8
span = (x1-x0)*Hm/Wm
ytop = proj(0, 84)[1] - 6 - span*.55/Hm
ax.set_xlim(x0, x1); ax.set_ylim(ytop+span, ytop); ax.set_aspect('auto'); ax.axis('off')
from matplotlib.patches import FancyBboxPatch
bg = FancyBboxPatch((0, 0), 1, 1, boxstyle='round,pad=0,rounding_size=0.008', transform=ax.transAxes, fc=SEA, ec='none', zorder=-1)
ax.add_patch(bg)
for nm, r in rings:
    fc = BRAZIL if nm == 'Brasil' else PAINT if nm in emb else LAND
    pg, = ax.fill(r[:, 0], r[:, 1], fc=fc, ec='#a9b4bd', lw=.4, zorder=0); pg.set_clip_path(bg)
for (_, x, y), cs in cities.items():
    if 'con' in cs: ax.scatter(x, y, s=62 if 'emb' in cs else 26, c=ORANGE, lw=.5, ec='white', zorder=3)
    if 'emb' in cs: ax.scatter(x, y, s=22, c=BLUE, lw=.5, ec='white', zorder=4)
    if 'out' in cs:
        d = 0 if cs == {'out'} else 3.4
        ax.scatter(x+d, y-d, s=24, c=TEAL, marker='D', lw=.5, ec=INK, zorder=5)

# legenda em linha na base do mapa
ly = 8.12
fig.add_artist(FancyBboxPatch(((L+.12)/W, 1-(ly+.19)/H), (Wm-.24)/W, .38/H, boxstyle='round,pad=0,rounding_size=0.004',
                              transform=fig.transFigure, fc='white', ec='none', zorder=2))
x = L+.32
for label, color, m, ms, adv in [('Embaixada', BLUE, 'o', 9, 1.3), ('Consulado', ORANGE, 'o', 9, 1.3),
        ('Missão, delegação ou escritório', TEAL, 'D', 7.5, 2.75), ('País com embaixada', PAINT, 's', 11, 1.95), ('Brasil', BRAZIL, 's', 11, .95)]:
    fig.add_artist(Line2D([x/W], [1-ly/H], marker=m, ls='', color=color, ms=ms, mec=INK, mew=.5, transform=fig.transFigure, zorder=3))
    T(x+.14, ly, label, 11, va='center', zorder=3); x += adv
T(L+Wm-.27, ly, 'Anel laranja: embaixada e consulado', 9.5, MUTED, va='center', ha='right', zorder=3)

# tabelas
tx0, tx1 = 12.05, 15.65
cols = [14.0, 14.6, 15.15, tx1]
T(tx0, 1.55, 'Postos por região', 19, f=B); rule(tx0, tx1, 1.7)
y = 1.98
for x, h, c in zip(cols, ['Emb.', 'Cons.', 'Outros', 'Total'], [BLUE, ORANGE, TEAL, INK]):
    T(x, y, h, 10, GRAY, PB, ha='right')
    if h != 'Total': fig.add_artist(Line2D([(x-.2)/W, x/W], [1-(y+.09)/H]*2, color=c, lw=2.5, transform=fig.transFigure))
rows = []
for r_ in sorted({p['reg'] for p in P}):
    v = [sum(p['reg'] == r_ and CAT[p['t']] == c for p in P) for c in COL]
    rows.append((r_, v + [sum(v)]))
rows.sort(key=lambda r: -r[1][3])
y = 2.4
for name, v in rows:
    T(tx0, y, name, 12)
    for x, val, f in zip(cols, v, [R, R, R, PB]): T(x, y, str(val), 12, f=f, ha='right')
    rule(tx0, tx1, y+.14, '#dde1e4', .8); y += .38
T(tx0, y, 'Total', 12, f=PB)
for x, val in zip(cols, [n['emb'], n['con'], n['out'], len(P)]): T(x, y, str(val), 12, f=PB, ha='right')

y += .65
T(tx0, y, 'Países com mais postos', 19, f=B); rule(tx0, tx1, y+.15)
y += .5
import collections
top = collections.Counter(p['pais'] for p in P).most_common()
cut = top[7][1]
if len(top) > 8 and top[8][1] == cut: top = [t for t in top if t[1] > cut]
else: top = top[:8]
print('ranking:', top)
for name, val in top:
    T(tx0, y, name, 12)
    bx = 13.8; xx = bx
    for c in COL:
        k_ = sum(p['pais'] == name and CAT[p['t']] == c for p in P); w_ = 1.45*k_/top[0][1]
        fig.add_artist(plt.Rectangle((xx/W, 1-(y+.01)/H), w_/W, .13/H, transform=fig.transFigure, fc=COL[c], ec='none'))
        xx += w_
    T(tx1, y, str(val), 12, f=PB, ha='right'); y += .31
print('fim tabela', y)

T(.35, 8.72, 'Fonte: Ministério das Relações Exteriores (Itamaraty), dados de 22/12/2026. Mapa: Natural Earth, projeção Equal Earth.', 10, MUTED)
fig.savefig('imagens/mapa_postos_twitter.png', facecolor=BG)
