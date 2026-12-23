"""Variação do mapa: países coloridos pela classe da embaixada. Reaproveita a skill mapa-mundi-estilo."""
import json, os, runpy, collections
import numpy as np
m = runpy.run_path('skill/mapa-mundi-estilo/scripts/mapa_mundi.py')
plt, fm, Line2D, Patch, shape, proj = (m[k] for k in ('plt', 'fm', 'Line2D', 'FancyBboxPatch', 'shape', 'proj'))
INK, GRAY, MUTED, SEA, LAND, RULE = (m[k] for k in ('INK', 'GRAY', 'MUTED', 'SEA', 'LAND', 'RULE'))
ORANGE, TEAL, YELLOW = m['COLORS'][1], m['COLORS'][2], m['HIGHLIGHT']
FILL = {'A': '#1d4f91', 'B': '#4f8bd6', 'C': '#93bdec', 'D': '#d0e2f8', '': '#c6bfae'}
ALIAS = dict(m['ALIAS'])

P = json.load(open('dados/postos.json'))
pos = {}  # coordenadas já recuperadas em postos.csv
import csv
for r in csv.DictReader(open('dados/postos.csv')): pos[r['nome']] = (float(r['lon']), float(r['lat']))
reg = {p['pais']: p['reg'] for p in P if p['reg']}

F = m['fonts']()
G = json.load(open(m['fetch'](m['NE'], 'ne_50m_admin_0_countries.geojson')))['features']
index = {str(f['properties'][k]).lower(): f['properties']['NAME_PT'] for f in G for k in ('NAME', 'NAME_PT')}
country = lambda n: index[ALIAS.get(n.lower(), n.lower())]
emb = [p for p in P if p['t'] == 'E']
klass = {country(p['pais']): p['cl'] for p in emb}

W, H = 16, 9
fig = plt.figure(figsize=(W, H), dpi=200, facecolor='white')
def T(x, y, s, size, color=INK, f='PRegular', **kw):
    return fig.text(x/W, 1-y/H, s, color=color, fontproperties=fm.FontProperties(fname=F[f], size=size), **kw)
def rule(x0, x1, y, color=RULE, lw=1):
    fig.add_artist(Line2D([x0/W, x1/W], [1-y/H]*2, color=color, lw=lw, transform=fig.transFigure))
def mark(x, y, color, mk, ms):
    fig.add_artist(Line2D([x/W], [1-y/H], marker=mk, ls='', color=color, ms=ms, mec=INK, mew=.7, transform=fig.transFigure, zorder=3))

T(.35, .66, 'As embaixadas do Brasil por classe do posto', 34, f='Bold')
T(.35, 1.03, f'A cor de cada país indica a classe (A a D) da embaixada brasileira ali instalada. {len(emb)} embaixadas, {sum(bool(p["cl"]) for p in emb)} com classe identificada.', 13, GRAY)

L, Top, Wm, Hm = .35, 1.3, 11.35, 7.1
ax = fig.add_axes([L/W, (H-Top-Hm)/H, Wm/W, Hm/H])
x0, x1 = proj(-134, 0)[0], proj(180, 0)[0]; yb, yt = proj(0, -56)[1], proj(0, 83)[1]
u = max((x1-x0)/Wm, (yt-yb)/(Hm-.5)); cx, cy = (x0+x1)/2, (yb+yt)/2
ax.set_xlim(cx-u*Wm/2, cx+u*Wm/2); ax.set_ylim(cy-u*(Hm+.5)/2, cy+u*(Hm-.5)/2); ax.axis('off')
bg = Patch((0, 0), 1, 1, boxstyle='round,pad=0,rounding_size=0.008', transform=ax.transAxes, fc=SEA, ec='none', zorder=-1)
ax.add_patch(bg)
for f in G:
    n = f['properties']['NAME_PT']
    if n == 'Antártida': continue
    g = shape(f['geometry'])
    for q in (g.geoms if g.geom_type.startswith('Multi') else [g]):
        x, y = proj(*np.array(q.exterior.xy))
        fc = YELLOW if n == 'Brasil' else FILL[klass[n]] if n in klass else LAND
        pg, = ax.fill(x, y, fc=fc, ec='#8c9aa6', lw=.4, zorder=0); pg.set_clip_path(bg)
cities = {}
for p in P:
    cat = 'E' if p['t'] == 'E' else 'C' if p['t'] in ('CG', 'C', 'VC') else 'O'
    cities.setdefault(pos[p['nome']], set()).add(cat)
for (lo, la), cs in cities.items():
    x, y = proj(lo, la)
    if 'C' in cs: ax.scatter(x, y, s=62 if 'E' in cs else 28, c=ORANGE, lw=.5, ec=INK, zorder=3)
    if 'E' in cs: ax.scatter(x, y, s=19, c='white', lw=.8, ec=INK, zorder=4)
    if 'O' in cs:
        d = 0 if cs == {'O'} else 3.4*u*Wm/1000
        ax.scatter(x+d, y+d, s=24, c=TEAL, marker='D', lw=.5, ec=INK, zorder=5)

# legendas em duas linhas
fig.add_artist(Patch(((L+.12)/W, 1-(8.31)/H), (Wm-.24)/W, .66/H, boxstyle='round,pad=0,rounding_size=0.004',
                     transform=fig.transFigure, fc='white', ec='none', zorder=2))
fig.canvas.draw(); rd = fig.canvas.get_renderer()
def legend(y, title, items):
    T(L+.27, y, title, 11, f='PSemiBold', va='center', zorder=3); x = L+2.0
    for label, color, mk, ms in items:
        mark(x, y, color, mk, ms)
        if ms == 12: mark(x, y, 'white', 'o', 6)
        t = T(x+.14, y, label, 11, va='center', zorder=3)
        x += .14 + t.get_window_extent(rd).width/fig.dpi + .34
legend(7.83, 'Classe da embaixada', [(k, FILL[k], 's', 11) for k in 'ABCD'] + [('Sem dado', FILL[''], 's', 11), ('Sem embaixada', LAND, 's', 11), ('Brasil', YELLOW, 's', 11)])
legend(8.13, 'Postos', [('Embaixada', 'white', 'o', 8), ('Consulado', ORANGE, 'o', 9), ('Missão, delegação ou escritório', TEAL, 'D', 7.5), ('Anel laranja: embaixada e consulado', ORANGE, 'o', 12)])

# tabela: classe por região
tx0, tx1 = 12.05, 15.65
T(tx0, 1.55, 'Embaixadas por classe', 19, f='Bold'); rule(tx0, tx1, 1.7)
keys = ['A', 'B', 'C', 'D', '']; cols = [13.55, 13.95, 14.35, 14.75, 15.2, tx1]
for x, h, k in zip(cols, ['A', 'B', 'C', 'D', 'S/d', 'Total'], keys + [None]):
    T(x, 1.98, h, 10, GRAY, 'PSemiBold', ha='right')
    if k is not None: rule(x-.26, x, 2.08, FILL[k], 5)
rows = collections.defaultdict(collections.Counter)
for p in emb: rows[p['reg'] or reg[p['pais']]][p['cl']] += 1
y = 2.4
for name, c in sorted(rows.items(), key=lambda kv: -sum(kv[1].values())):
    T(tx0, y, name, 12)
    for x, v, f in zip(cols, [c[k] for k in keys] + [sum(c.values())], ['PRegular']*5 + ['PSemiBold']): T(x, y, str(v), 12, f=f, ha='right')
    rule(tx0, tx1, y+.14, '#dde1e4', .8); y += .38
tot = collections.Counter(p['cl'] for p in emb)
T(tx0, y, 'Total', 12, f='PSemiBold')
for x, v in zip(cols, [tot[k] for k in keys] + [len(emb)]): T(x, y, str(v), 12, f='PSemiBold', ha='right')

y += .65
T(tx0, y, 'Embaixadas de classe A', 19, f='Bold'); rule(tx0, tx1, y+.15); y += .48
A = sorted((p['pais'] for p in emb if p['cl'] == 'A'), key=lambda s: s.replace('Á', 'A'))
half = (len(A)+1)//2
for i, n in enumerate(A):
    T(tx0 + (i//half)*1.9, y + (i % half)*.29, n, 12)

T(.35, 8.72, 'Fonte: Itamaraty (postos, 22/12/2026); classes conforme Portaria 547/2024 e Portaria 435/2023 (esta via resumo de terceiros). Mapa: Natural Earth, projeção Equal Earth.', 10, MUTED)
fig.savefig('imagens/mapa_postos_classe.png', facecolor='white')
print(dict(tot), len(cities))
