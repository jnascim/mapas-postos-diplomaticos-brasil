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
BG, INK, GRAY, POLY, BORDER, KICK = '#f5e9d8', '#161412', '#6b6560', '#faf3e7', '#b9ab96', '#a01a2c'
PAINT, BRAZIL = '#aab3d6', '#e3b23c'
for f in ('Bold', 'SemiBold'):
    fm.fontManager.addfont(os.path.expanduser(f'~/.cache/mapa-pontos/BarlowCondensed-{f}.ttf'))
BC = 'Barlow Condensed'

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
ST = {'emb': dict(c='#2b3f8c', m='o'), 'con': dict(c='#d81e3c', m='o'), 'out': dict(c='#161412', m='D')}
cities = {}
for p in P:
    cities.setdefault((p['city'], p['x'], p['y']), set()).add(CAT[p['t']])

def draw(ax, xlim, ylim, sc):
    ax.set_facecolor(BG)
    for n, r in rings:
        fc = BRAZIL if n == 'Brasil' else PAINT if n in emb else POLY
        ax.fill(r[:, 0], r[:, 1], fc=fc, ec='#8d8170', lw=.35, zorder=0)
    # cidade com mais de uma categoria: anéis concêntricos (consulado por fora)
    for (_, x, y), cs in cities.items():
        if 'con' in cs:
            ax.scatter(x, y, s=(30 if 'emb' in cs else 15)*sc, c=ST['con']['c'], lw=.35, ec=BG, zorder=3)
        if 'emb' in cs:
            ax.scatter(x, y, s=11*sc, c=ST['emb']['c'], lw=.35, ec=BG, zorder=4)
        if 'out' in cs:
            dx = 0 if cs == {'out'} else 3.2 if sc == 1 else 1.0
            ax.scatter(x+dx, y-dx, s=12*sc, c=ST['out']['c'], marker='D', lw=.35, ec=BG, zorder=5)
    ax.set_xlim(*xlim); ax.set_ylim(ylim[1], ylim[0]); ax.set_xticks([]); ax.set_yticks([])

W, H = 16, 18.6
fig = plt.figure(figsize=(W, H), dpi=200, facecolor=BG)
def axes_at(left, top, width, xlim, ylim):  # medidas em polegadas, sem distorção
    h = width*(ylim[1]-ylim[0])/(xlim[1]-xlim[0])
    return fig.add_axes([left/W, (H-top-h)/H, width/W, h/H]), h

def T(x, y, s, size, color=INK, w='bold', fam=BC, **kw):  # x,y em polegadas a partir do topo
    fig.text(x/W, 1-y/H, s, fontsize=size, color=color, weight=w, family=fam, va=kw.pop('va', 'top'), **kw)

T(.5, .35, 'POSTOS DIPLOMÁTICOS · BRASIL NO EXTERIOR', 16, KICK)
T(.5, .65, 'EMBAIXADAS, CONSULADOS E OUTRAS REPRESENTAÇÕES', 16, GRAY)
T(.5, 1.0, 'Onde o Brasil está no mundo', 54)
T(.5, 2.0, 'Países pintados têm embaixada brasileira instalada. Os pontos marcam a cidade de cada posto.', 12.5, '#333', 'normal', 'Arial')

# mapa principal
xl = (proj(-180, 0)[0]+22, proj(180, 0)[0]-12); yl = (proj(0, 80)[1], proj(0, -56)[1])
ax, h = axes_at(.2, 2.35, 15.6, xl, yl); draw(ax, xl, yl, 1); ax.axis('off')
y0 = 2.35 + h + .15

def box(left, width, lon0, lon1, lat0, lat1, title, letter):
    xs = [proj(lo, la)[0] for lo in (lon0, lon1) for la in (lat0, lat1)]
    ys = [proj(lon0, lat0)[1], proj(lon0, lat1)[1]]
    xlim, ylim = (min(xs), max(xs)), (min(ys), max(ys))
    T(left, y0, title, 15)
    a, hh = axes_at(left, y0+.32, width, xlim, ylim); draw(a, xlim, ylim, 2.2)
    for s in a.spines.values(): s.set_edgecolor(INK); s.set_linewidth(.8)
    ax.add_patch(plt.Rectangle((xlim[0], ylim[0]), xlim[1]-xlim[0], ylim[1]-ylim[0], fill=False, ec=INK, lw=.8, zorder=6))
    return y0+.32+hh

b1 = box(.5, 7.6, -11, 36, 34, 61, 'EUROPA', 'a')
b2 = box(8.4, 7.1, -93, -54, 3, 27, 'AMÉRICA CENTRAL E CARIBE', 'b')

# legenda, abaixo do recorte do Caribe
n = {c: sum(CAT[p['t']] == c for p in P) for c in ST}
ly = b2 + .3
T(8.4, ly, f'{len(P)} POSTOS', 26, ST['emb']['c'])
T(8.4, ly+.48, f'em {len(cities)} cidades · {len(emb)} países com embaixada', 15, GRAY, 'semibold')
def key(y, label, color, m='o', ms=10):
    fig.add_artist(Line2D([8.52/W], [1-y/H], marker=m, ls='', color=color, ms=ms, mec=BG, transform=fig.transFigure))
    T(8.75, y, label, 14, INK, 'semibold', va='center')
key(ly+1.05, f'Embaixada ({n["emb"]})', ST['emb']['c'])
key(ly+1.37, f'Consulado-geral, consulado ou vice-consulado ({n["con"]})', ST['con']['c'])
key(ly+1.69, f'Missão, delegação ou escritório ({n["out"]})', ST['out']['c'], 'D', 8.5)
key(ly+2.01, 'País com embaixada brasileira', PAINT, 's', 12)
key(ly+2.33, 'Brasil', BRAZIL, 's', 12)

bottom = max(b1, ly+2.5)
T(.5, bottom+.15, 'Fonte: Itamaraty (dados de 22/12/2026). '
  'Contornos: Natural Earth. Projeção Equal Earth. Ponto azul dentro de anel vermelho: embaixada e consulado na mesma cidade.', 11, GRAY, 'semibold')
print('altura usada', round(bottom+.5, 2), 'de', H)
fig.savefig('imagens/mapa_postos_brasil.png', facecolor=BG)

# conferência: cada embaixada deve cair dentro (ou muito perto) do país pintado
from shapely.geometry import Polygon
polys = {}
for nm, r in rings: polys.setdefault(nm, []).append(Polygon(r))
for p in P:
    if p['t'] != 'E': continue
    nm = ALIAS.get(p['pais'], p['pais'])
    d = min(q.distance(Point(p['x'], p['y'])) for q in polys[nm])
    if d > 1: print('fora do país:', p['city'], nm, round(d, 2))
