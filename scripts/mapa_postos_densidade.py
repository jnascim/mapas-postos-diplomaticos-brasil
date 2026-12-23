"""Quatro recortes das áreas mais densas em postos do Brasil."""
import json, os
import numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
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

from matplotlib.patches import FancyBboxPatch, Rectangle
from matplotlib.transforms import Bbox

def inverse(x, y):
    M = np.sqrt(3)/2; a1, a2, a3, a4 = 1.340264, -0.081106, 0.000893, 0.003796
    X, Y = (x-tx)/k, (ty-y)/k; t = Y/a1
    for _ in range(12):
        t2 = t*t; t -= (t*(a1+a2*t2+t2**3*(a3+a4*t2))-Y)/(a1+3*a2*t2+t2**3*(7*a3+9*a4*t2))
    t2 = t*t
    return np.degrees(M*X*(a1+3*a2*t2+t2**3*(7*a3+9*a4*t2))/np.cos(t)), np.degrees(np.arcsin(np.sin(t)/M))

cities = {}
for p in P: cities.setdefault((p['city'], p['pais']), []).append(p)
pts = []
for (c, pais), l in cities.items():
    lo, la = inverse(np.mean([p['x'] for p in l]), np.mean([p['y'] for p in l]))
    kinds = sorted((CAT[p['t']] for p in l), key=list(COL).index)
    pts.append((c, lo, la, kinds))

polys = []
for f in G:
    n = f['properties']['NAME_PT']
    g = shape(f['geometry'])
    for q in (g.geoms if g.geom_type.startswith('Multi') else [g]):
        polys.append((n, np.array(q.exterior.coords)))

W, H = 16, 16
fig = plt.figure(figsize=(W, H), dpi=200, facecolor=BG)
B, SB, R, PB = 'BarlowSemiCondensed-Bold', 'BarlowSemiCondensed-SemiBold', 'Plex-Regular', 'Plex-SemiBold'
def fp(f, size): return fm.FontProperties(fname=f'{MUNDO}/{f}.ttf', size=size)
def T(x, y, s, size, color=INK, f=R, **kw):
    fig.text(x/W, 1-y/H, s, color=color, fontproperties=fp(f, size), va=kw.pop('va', 'baseline'), **kw)

T(.35, .7, 'Onde os postos do Brasil se concentram', 36, f=B)
T(.35, 1.12, 'Quatro áreas com alta densidade de embaixadas, consulados e outros postos. Cada símbolo é um posto.', 14, GRAY)
x = .48
for label, color, m, ms, adv in [('Embaixada', BLUE, 'o', 10, 1.55), ('Consulado', ORANGE, 's', 9.5, 1.55),
        ('Missão, delegação ou escritório', TEAL, 'D', 9, 3.35), ('País com embaixada', PAINT, 's', 13, 2.35), ('Brasil', BRAZIL, 's', 13, 1)]:
    fig.add_artist(Line2D([x/W], [1-1.55/H], marker=m, ls='', color=color, ms=ms, mec=INK, mew=.5, transform=fig.transFigure))
    T(x+.17, 1.55, label, 12, va='center'); x += adv

PW, PH, HEADH = 7.55, 6.15, .55
panels = [('Europa', (-10.5, 38.5, 34.3, 61), .35, 1.9),
          ('Cone Sul e fronteiras sul-americanas', (-79, -48, -36, -9), 8.1, 1.9),
          ('América Central e Caribe', (-101, -56, 6, 27), .35, 8.85),
          ('África Ocidental e Central', (-25, 17, -1, 19), 8.1, 8.85)]
MARK = {'emb': ('o', 52), 'con': ('s', 44), 'out': ('D', 40)}
total_in = []
for title, (lo0, lo1, la0, la1), L, Top in panels:
    c = np.cos(np.radians((la0+la1)/2))
    w, h = (lo1-lo0)*c, la1-la0
    if w/h < PW/PH:
        d = (h*PW/PH - w)/c/2; lo0 -= d; lo1 += d
    else:
        d = (w*PH/PW - h)/2; la0 -= d; la1 += d
    ax = fig.add_axes([L/W, (H-Top-HEADH-PH)/H, PW/W, PH/H])
    ax.set_xlim(lo0*c, lo1*c); ax.set_ylim(la0, la1); ax.axis('off')
    ax.add_patch(Rectangle((0, 0), 1, 1, transform=ax.transAxes, fc=SEA, ec='none', zorder=-1))
    for nm, r in polys:
        fc = BRAZIL if nm == 'Brasil' else PAINT if nm in emb else LAND
        ax.fill(r[:, 0]*c, r[:, 1], fc=fc, ec='#8f9ca6', lw=.5, zorder=0, clip_on=True)
    inside = [q for q in pts if lo0+.3 < q[1] < lo1-.3 and la0+.3 < q[2] < la1-.3]
    np_, nc = sum(len(q[3]) for q in inside), len(inside)
    total_in.append((title, np_, nc))
    T(L, Top+.3, title, 21, f=B)
    T(L+PW, Top+.3, f'{np_} postos em {nc} cidades', 12, GRAY, ha='right')

    fig.canvas.draw()
    rend = fig.canvas.get_renderer()
    pxin = fig.dpi
    axbb = ax.get_window_extent(rend)
    step = .085*pxin
    marks, anchors = [], {}
    pos = np.array([ax.transData.transform((q[1]*c, q[2])) for q in inside])
    half_w = np.array([min(len(q[3]), 3)*step/2 for q in inside])
    for _ in range(60):  # afasta símbolos de cidades vizinhas que se sobrepõem
        for i in range(len(pos)):
            for j in range(i+1, len(pos)):
                d_ = pos[j]-pos[i]
                ox = half_w[i]+half_w[j]-abs(d_[0]); oy = step-abs(d_[1])
                if ox > 0 and oy > 0:
                    u = d_/(np.linalg.norm(d_) or 1) * min(ox, oy, 3)/2
                    pos[i] -= u; pos[j] += u
    for (name, lo, la, kinds), (X, Y) in zip(inside, pos):
        n_ = len(kinds); cols_ = min(n_, 3)
        for i, kd in enumerate(kinds):
            dx = (i % cols_ - (cols_-1)/2)*step
            dy = -(i//cols_)*step
            d_ = ax.transData.inverted().transform((X+dx, Y+dy))
            m, s = MARK[kd]
            ax.scatter(*d_, marker=m, s=s, c=COL[kd], ec='white', lw=.6, zorder=4)
            marks.append(Bbox.from_bounds(X+dx-step/2, Y+dy-step/2, step, step))
        anchors[name] = (X, Y, cols_*step/2)
    # rótulos: cidades em áreas mais cheias primeiro
    def crowd(q):
        X, Y, _ = anchors[q[0]]
        return sum(np.hypot(X-a, Y-b) < .7*pxin for a, b, _ in anchors.values())
    placed, lines = [], []
    probe = ax.text(0, 0, '', fontproperties=fp(PB, 9.5))
    for q in sorted(inside, key=crowd, reverse=True):
        name = q[0]; X, Y, half = anchors[name]
        probe.set_text(name); e = probe.get_window_extent(rend)
        tw, th = e.width, .125*pxin
        best = None
        for rad in np.arange(.02, 1.5, .04)*pxin:
            for ang in (0, 180, 90, 270, 30, 150, 330, 210, 60, 120, 300, 240, 15, 165, 345, 195, 75, 105, 285, 255):
                ca, sa = np.cos(np.radians(ang)), np.sin(np.radians(ang))
                px, py = X+ca*(half+rad), Y+sa*(step/2+rad)
                bx = px-tw*(1-ca)/2 if abs(ca) > .3 else px-tw/2
                by = py-th/2 if abs(sa) < .6 else (py if sa > 0 else py-th)
                bb = Bbox.from_bounds(bx, by, tw, th)
                if bb.x0 < axbb.x0+4 or bb.x1 > axbb.x1-4 or bb.y0 < axbb.y0+4 or bb.y1 > axbb.y1-4: continue
                if any(bb.overlaps(o) for o in placed) or any(bb.overlaps(o) for o in marks): continue
                end = (min(max(X, bb.x0), bb.x1), min(max(Y, bb.y0), bb.y1))
                seg = [(X+(end[0]-X)*t, Y+(end[1]-Y)*t) for t in np.linspace(.15, 1, 24)]
                long_ = rad > .09*pxin
                if long_ and any(o.contains(*s) for o in placed for s in seg): continue
                if any(bb.contains(*s) for ln in lines for s in ln): continue
                best = (bb, seg, end, long_); break
            if best: break
        assert best, ('sem espaço para rótulo', title, name)
        bb, seg, end, long_ = best
        placed.append(bb)
        inv = ax.transData.inverted()
        if long_:
            lines.append(seg)
            (ax0, ay0), (ax1, ay1) = inv.transform((X, Y)), inv.transform(end)
            ax.plot([ax0, ax1], [ay0, ay1], color='#56606a', lw=.6, zorder=2)
        tx_, ty_ = inv.transform((bb.x0, bb.y0 + .02*pxin))
        ax.text(tx_, ty_, name, fontproperties=fp(PB, 9.5), color=INK, va='baseline', zorder=6,
                path_effects=[pe.withStroke(linewidth=2.4, foreground='white')])
    probe.remove()
    ax.set_xlim(lo0*c, lo1*c); ax.set_ylim(la0, la1)

T(.35, 15.8, 'Fonte: Ministério das Relações Exteriores (Itamaraty), dados de 22/12/2026. Mapa: Natural Earth.', 11, MUTED)
fig.savefig('imagens/mapa_postos_densidade.png', facecolor=BG)
print(total_in)
