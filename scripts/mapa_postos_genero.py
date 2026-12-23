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

FEM, MAS, NI = '#f07030', '#2a7de1', '#8b9198'
GC = {'F': FEM, 'M': MAS, 'V': NI, 'N': NI}
FILL = {'F': '#f7b98f', 'M': '#c5daf5', 'V': '#d6d6d0', 'N': '#d6d6d0'}
MK = {'emb': ('o', 24), 'con': ('s', 21), 'out': ('D', 22)}
chefe_emb = {ALIAS.get(p['pais'], p['pais']): p['g'] for p in P if p['t'] == 'E'}
assert len(chefe_emb) == sum(p['t'] == 'E' for p in P)
tot = {g: sum(p['g'] == g for p in P) for g in 'FMVN'}
pct = lambda f, m: f'{100*f/(f+m):.0f}%' if f+m else '—'

T(.35, .66, 'Quem chefia os postos do Brasil no exterior', 34, f=B)
T(.35, 1.03, f"Mulheres chefiam {tot['F']} dos {tot['F']+tot['M']} postos com chefia identificada ({pct(tot['F'], tot['M'])}). "
   "A cor do país indica quem chefia a embaixada.", 13, GRAY)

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
    fc = BRAZIL if nm == 'Brasil' else FILL[chefe_emb[nm]] if nm in chefe_emb else LAND
    pg, = ax.fill(r[:, 0], r[:, 1], fc=fc, ec='#9aa6b0', lw=.4, zorder=0); pg.set_clip_path(bg)
# postos na mesma cidade ficam lado a lado, para nenhum esconder o outro
cities = {}
for p in P: cities.setdefault((p['city'], p['x'], p['y']), []).append(p)
for (_, x, y), ps in cities.items():
    ps.sort(key=lambda p: ['E', 'CG', 'C', 'VC', 'M', 'ESC'].index(p['t']))
    offs = {1: [(0, 0)], 2: [(-1.9, 0), (1.9, 0)], 3: [(-1.9, 1.4), (1.9, 1.4), (0, -1.9)]}.get(len(ps))
    if offs is None:
        offs = [(3.4*np.cos(2*np.pi*i/len(ps)), 3.4*np.sin(2*np.pi*i/len(ps))) for i in range(len(ps))]
    for p, (dx, dy) in zip(ps, offs):
        m, sz = MK[CAT[p['t']]]
        ax.scatter(x+dx, y+dy, s=sz, c=GC[p['g']], marker=m, lw=.5, ec='white', zorder=4 if p['g'] == 'F' else 3)

# legenda: cor = gênero, forma = tipo de posto
ly = 8.12
fig.add_artist(FancyBboxPatch(((L+.12)/W, 1-(ly+.19)/H), (Wm-.24)/W, .38/H, boxstyle='round,pad=0,rounding_size=0.004',
                              transform=fig.transFigure, fc='white', ec='none', zorder=2))
rd = fig.canvas.get_renderer()
def text_w(x, label, f=R):
    fig.text((x)/W, 1-ly/H, label, va='center', zorder=3, color=INK, fontproperties=fm.FontProperties(fname=f'{MUNDO}/{f}.ttf', size=11))
    return fig.texts[-1].get_window_extent(rd).width/fig.dpi
x = L+.3
for label, color in [('Mulher', FEM), ('Homem', MAS), ('Sem embaixador ou não levantado', NI)]:
    fig.add_artist(plt.Rectangle(((x-.07)/W, 1-(ly+.07)/H), .15/W, .14/H, transform=fig.transFigure, fc=color, ec='none', zorder=3))
    x += .16 + text_w(x+.16, label) + .3
x += .15
for label, k in [('Embaixada', 'emb'), ('Consulado', 'con'), ('Missão ou escritório', 'out')]:
    fig.add_artist(Line2D([x/W], [1-ly/H], marker=MK[k][0], ls='', color='white', mec=INK, mew=1, ms=8, transform=fig.transFigure, zorder=3))
    x += .14 + text_w(x+.14, label) + .3
fig.add_artist(plt.Rectangle((x/W, 1-(ly+.07)/H), .15/W, .14/H, transform=fig.transFigure, fc=BRAZIL, ec='none', zorder=3))
x += .22 + text_w(x+.22, 'Brasil')
assert x < L+Wm-.12, x

# tabelas
tx0, tx1 = 12.05, 15.65
cols = [13.75, 14.35, 14.92, tx1]
def table(y, title, first, groups):
    T(tx0, y, title, 19, f=B); rule(tx0, tx1, y+.15)
    y += .43
    for x, h, c in zip(cols, ['Mulher', 'Homem', 'Outros*', '% mulher'], [FEM, MAS, NI, None]):
        T(x, y, h, 10, GRAY, PB, ha='right')
        if c: fig.add_artist(Line2D([(x-.3)/W, x/W], [1-(y+.09)/H]*2, color=c, lw=2.5, transform=fig.transFigure))
    y += .4
    for i, (name, ps) in enumerate(groups + [('Total', P)]):
        f, m = (sum(p['g'] == g for p in ps) for g in 'FM')
        total = name == 'Total'
        T(tx0, y, name, 12, f=PB if total else R)
        for x, v, ff in zip(cols, [f, m, len(ps)-f-m, pct(f, m)], [PB if total else R]*3 + [PB]):
            T(x, y, str(v), 12, f=ff, ha='right')
        if not total: rule(tx0, tx1, y+.13, '#dde1e4', .8)
        y += .35
    return y
y = table(1.55, 'Por tipo de posto', 'Tipo', [(n_, [p for p in P if CAT[p['t']] == k]) for n_, k in
          [('Embaixadas', 'emb'), ('Consulados', 'con'), ('Missões e escrit.', 'out')]])
regs = sorted({p['reg'] for p in P}, key=lambda r: -sum(p['reg'] == r for p in P))
y = table(y+.4, 'Por região', 'Região', [(r, [p for p in P if p['reg'] == r]) for r in regs])
T(tx0, y+.02, f"* Sem embaixador ({tot['V']}) ou chefia não levantada ({tot['N']}).", 9.5, MUTED)
T(tx0, y+.24, '% sobre chefias identificadas.', 9.5, MUTED)
assert y+.24 < 8.75, y

T(.35, 8.72, 'Fonte: Itamaraty e Senado Federal (aprovações de 2025 e 2026), dados de 22/12/2026. Gênero segundo o título oficial ou, na falta dele, o primeiro nome. Mapa: Natural Earth.', 10, MUTED)
fig.savefig('imagens/mapa_postos_genero.png', facecolor=BG)
print(tot)
