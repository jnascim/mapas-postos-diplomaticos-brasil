#!/usr/bin/env python3
"""Mapa-múndi de pontos + tabelas, 16:9. Uso: mapa_mundi.py config.json  (ver SKILL.md)."""
import collections, csv, difflib, json, os, sys, urllib.request
import numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.lines import Line2D
from matplotlib.patches import FancyBboxPatch
from shapely.geometry import shape

INK, GRAY, MUTED, SEA, LAND, RULE = '#16222e', '#56606a', '#7b848c', '#e2e9ed', '#f4f4f0', '#4a525a'
PAINT, HIGHLIGHT = '#bdd5f4', '#f6cf6a'
COLORS = ['#2a7de1', '#f07030', '#0fb595', '#efb21e']
CACHE = os.path.expanduser('~/.cache/mapa-pontos/mundo'); os.makedirs(CACHE, exist_ok=True)
GF = 'https://raw.githubusercontent.com/google/fonts/main/ofl/'
NE = 'https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_50m_admin_0_countries.geojson'

def fetch(url, name):
    p = os.path.join(CACHE, name)
    if not os.path.exists(p):
        print('baixando', url); urllib.request.urlretrieve(url, p + '.tmp'); os.replace(p + '.tmp', p)
    return p

def fonts():
    out = {k: fetch(f'{GF}barlowsemicondensed/BarlowSemiCondensed-{k}.ttf', f'BarlowSemiCondensed-{k}.ttf')
           for k in ('Bold',)}
    for w, n in ((400, 'Regular'), (600, 'SemiBold')):
        p = os.path.join(CACHE, f'Plex-{n}.ttf')
        if not os.path.exists(p):
            from fontTools.ttLib import TTFont
            from fontTools.varLib.instancer import instantiateVariableFont
            var = fetch(GF + 'ibmplexsans/IBMPlexSans%5Bwdth%2Cwght%5D.ttf', 'PlexVar.ttf')
            f = instantiateVariableFont(TTFont(var), {'wght': w, 'wdth': 100})
            for r in f['name'].names:
                if r.nameID in (1, 4, 16): r.string = 'Plex Local ' + n
            f['OS/2'].usWeightClass = w; f.save(p)
        out['P' + n] = p
    for p in out.values(): fm.fontManager.addfont(p)
    return out

def proj(lon, lat):  # Equal Earth
    l, p = np.radians(lon), np.radians(lat); M = np.sqrt(3) / 2
    a1, a2, a3, a4 = 1.340264, -0.081106, 0.000893, 0.003796
    t = np.arcsin(M * np.sin(p)); t2 = t * t; t6 = t2 ** 3
    return (l * np.cos(t) / (M * (a1 + 3*a2*t2 + t6*(7*a3 + 9*a4*t2))),
            t * (a1 + a2*t2 + t6*(a3 + a4*t2)))

ALIAS = {'armênia': 'arménia', 'belarus': 'bielorrússia', 'benin': 'benim', 'eslovênia': 'eslovénia',
         'estônia': 'estónia', 'irlanda': 'república da irlanda', 'irã': 'irão', 'mianmar': 'myanmar',
         'polônia': 'polónia', 'quênia': 'quénia', 'rd congo': 'república democrática do congo',
         'romênia': 'roménia', 'santa sé': 'vaticano', 'guiana francesa': 'frança', 'tchéquia': 'chéquia', 'vietnã': 'vietname'}
CONT = {'Europe': 'Europa', 'Africa': 'África', 'North America': 'Américas', 'South America': 'Américas',
        'Asia': 'Ásia', 'Oceania': 'Oceania'}

def main():
    cfg_path = os.path.abspath(sys.argv[1]); base = os.path.dirname(cfg_path)
    C = json.load(open(cfg_path, encoding='utf-8'))
    rel = lambda p: os.path.join(base, os.path.expanduser(p))
    col = {'lat': 'lat', 'lon': 'lon', 'category': 'categoria', 'country': 'pais', 'region': 'regiao', 'city': 'cidade'}
    col.update(C.get('columns', {}))
    path = rel(C['input'])
    if path.lower().endswith('.json'):
        rows = json.load(open(path, encoding='utf-8'))
    else:
        txt = open(path, encoding=C.get('encoding', 'utf-8-sig')).read()
        rows = list(csv.DictReader(txt.splitlines(), dialect=csv.Sniffer().sniff(txt[:4000], ',;\t')))
    cats = C['categories']
    if not 1 <= len(cats) <= 4: sys.exit('use de 1 a 4 categorias (agrupe as demais)')
    value2cat = {str(v): i for i, c in enumerate(cats) for v in c['values']}
    bad = {str(r.get(col['category'])) for r in rows} - set(value2cat)
    if bad: sys.exit(f'valores sem categoria no config: {sorted(bad)}')

    F = fonts()
    G = json.load(open(fetch(NE, 'ne_50m_admin_0_countries.geojson'), encoding='utf-8'))['features']
    index, continent = {}, {}
    for f in G:
        p = f['properties']; key = p['NAME_PT']; continent[key] = p['CONTINENT']
        for k in ('NAME_PT', 'NAME', 'NAME_EN', 'ADMIN', 'ADM0_A3', 'ISO_A3'):
            if p.get(k): index.setdefault(str(p[k]).lower(), key)
    def country(name):
        n = str(name or '').strip().lower()
        if not n: return None
        k = index.get(n) or index.get(ALIAS.get(n, n))
        if not k: sys.exit(f'país não reconhecido: {name!r}. Parecidos: {difflib.get_close_matches(n, index, 5)}. '
                           'Ajuste com "aliases" no config.')
        return k
    ALIAS.update({k.lower(): v.lower() for k, v in C.get('aliases', {}).items()})

    recs, skipped = [], 0
    for r in rows:
        try: lat, lon = (float(str(r[col[k]]).replace(',', '.')) for k in ('lat', 'lon'))
        except (ValueError, KeyError, TypeError): skipped += 1; lat = lon = None
        recs.append(dict(lat=lat, lon=lon, cat=value2cat[str(r[col['category']])], country=country(r.get(col['country'])),
                         cname=str(r.get(col['country']) or '').strip(), region=str(r.get(col['region']) or '').strip(),
                         city=str(r.get(col['city']) or '').strip()))
    if skipped: print(f'AVISO: {skipped} registros sem coordenada (entram nas tabelas, não no mapa)')
    reg_of = {r['cname']: r['region'] for r in recs if r['region']}
    for r in recs:
        if not r['region']: r['region'] = reg_of.get(r['cname']) or CONT.get(continent.get(r['country']), 'Outros')

    paint_cat = C.get('paint_category')
    painted = {r['country'] for r in recs if r['country'] and (paint_cat is None or cats[r['cat']]['label'] == paint_cat)}
    highlight = country(C.get('highlight_country')) if C.get('highlight_country') else None
    colors = [c.get('color', COLORS[i]) for i, c in enumerate(cats)]
    marks = ['o', 'o', 'D', '^']

    W, H = 16, 9
    fig = plt.figure(figsize=(W, H), dpi=C.get('dpi', 200), facecolor='white')
    def T(x, y, s, size, color=INK, f='PRegular', **kw):
        return fig.text(x/W, 1-y/H, s, color=color, fontproperties=fm.FontProperties(fname=F[f], size=size), **kw)
    def rule(x0, x1, y, color=RULE, lw=1):
        fig.add_artist(Line2D([x0/W, x1/W], [1-y/H]*2, color=color, lw=lw, transform=fig.transFigure))
    def panel(x, y, w, h, fc):
        fig.add_artist(FancyBboxPatch((x/W, 1-(y+h)/H), w/W, h/H, boxstyle='round,pad=0,rounding_size=0.004',
                                      transform=fig.transFigure, fc=fc, ec='none', zorder=2))
    def mark(x, y, color, m, ms, z=3):
        fig.add_artist(Line2D([x/W], [1-y/H], marker=m, ls='', color=color, ms=ms, mec=INK, mew=.5,
                              transform=fig.transFigure, zorder=z))
    T(.35, .66, C['title'], C.get('title_size', 34), f='Bold')
    T(.35, 1.03, C.get('subtitle', ''), 13, GRAY)

    # mapa (projeção centrada em Greenwich)
    L, Top, Wm, Hm = .35, 1.3, 11.35, 7.1
    ax = fig.add_axes([L/W, (H-Top-Hm)/H, Wm/W, Hm/H])
    lon0, lon1 = C.get('lon_range', [-170, 180]); latmin, latmax = C.get('lat_range', [-56, 83])
    x0, x1 = proj(lon0, 0)[0], proj(lon1, 0)[0]
    yb, yt = proj(0, latmin)[1], proj(0, latmax)[1]
    unit = max((x1-x0)/Wm, (yt-yb)/(Hm-.5))          # unidades por polegada, sem distorção
    cx, cy, legend_h = (x0+x1)/2, (yb+yt)/2, .5
    ax.set_xlim(cx - unit*Wm/2, cx + unit*Wm/2)
    ax.set_ylim(cy - unit*(Hm+legend_h)/2, cy + unit*(Hm-legend_h)/2); ax.axis('off')
    bg = FancyBboxPatch((0, 0), 1, 1, boxstyle='round,pad=0,rounding_size=0.008', transform=ax.transAxes, fc=SEA, ec='none', zorder=-1)
    ax.add_patch(bg)
    for f in G:
        name = f['properties']['NAME_PT']
        if name == 'Antártida': continue
        g = shape(f['geometry'])
        for q in (g.geoms if g.geom_type.startswith('Multi') else [g]):
            x, y = proj(*np.array(q.exterior.xy))
            fc = HIGHLIGHT if name == highlight else PAINT if name in painted else LAND
            pg, = ax.fill(x, y, fc=fc, ec='#a9b4bd', lw=.4, zorder=0); pg.set_clip_path(bg)
    places = {}
    for r in recs:
        if r['lat'] is not None: places.setdefault((round(r['lon'], 2), round(r['lat'], 2)), set()).add(r['cat'])
    for (lon, lat), cs in places.items():
        x, y = proj(lon, lat); d = 3.4*unit*Wm/1000
        if 1 in cs: ax.scatter(x, y, s=62 if 0 in cs else 26, c=colors[1], lw=.5, ec='white', zorder=3)
        if 0 in cs: ax.scatter(x, y, s=22, c=colors[0], lw=.5, ec='white', zorder=4)
        for i, sx in ((2, 1), (3, -1)):
            if i in cs:
                k = 0 if cs == {i} else d
                ax.scatter(x + sx*k, y + k, s=24, c=colors[i], marker=marks[i], lw=.5, ec=INK, zorder=5)

    # legenda em linha
    ly = 8.12
    panel(L+.12, ly-.19, Wm-.24, .38, 'white')
    items = [(c['label'], colors[i], marks[i], 9 if i < 2 else 7.5) for i, c in enumerate(cats)]
    if painted: items.append((C.get('painted_label', 'País com registros'), PAINT, 's', 11))
    if highlight: items.append((C['highlight_country'], HIGHLIGHT, 's', 11))
    x = L+.32; rd = fig.canvas.get_renderer()
    for label, color, m, ms in items:
        mark(x, ly, color, m, ms)
        t = T(x+.14, ly, label, 11, va='center', zorder=3)
        x += .14 + t.get_window_extent(rd).width/fig.dpi + .32
    if len(cats) > 1:
        note = T(L+Wm-.27, ly, C.get('ring_note', f'Anel: {cats[0]["label"].lower()} e {cats[1]["label"].lower()} no mesmo local'),
                 9.5, MUTED, va='center', ha='right', zorder=3)
        if L+Wm-.27 - note.get_window_extent(rd).width/fig.dpi < x - .15: note.remove()

    # tabela por região
    tx0, tx1 = 12.05, 15.65
    n = len(cats); cw = .58
    cols = [tx1 - cw*(n - i) for i in range(n)] + [tx1]
    T(tx0, 1.55, C.get('region_title', 'Registros por região'), 19, f='Bold'); rule(tx0, tx1, 1.7)
    for i, x in enumerate(cols):
        h = 'Total' if i == n else cats[i].get('short', cats[i]['label'][:5])
        T(x, 1.98, h, 10, GRAY, 'PSemiBold', ha='right')
        if i < n: rule(x-.2, x, 2.07, colors[i], 2.5)
    table = {}
    for r in recs: table.setdefault(r['region'], [0]*n)[r['cat']] += 1
    ordered = sorted(table.items(), key=lambda kv: -sum(kv[1]))
    if len(ordered) > 7:
        ordered = ordered[:6] + [('Demais', [sum(v[i] for _, v in ordered[6:]) for i in range(n)])]
    y = 2.4
    for name, v in ordered:
        T(tx0, y, name, 12)
        for i, (x, val) in enumerate(zip(cols, v + [sum(v)])): T(x, y, str(val), 12, f='PSemiBold' if i == n else 'PRegular', ha='right')
        rule(tx0, tx1, y+.14, '#dde1e4', .8); y += .38
    T(tx0, y, 'Total', 12, f='PSemiBold')
    tot = [sum(r['cat'] == i for r in recs) for i in range(n)] + [len(recs)]
    for x, val in zip(cols, tot): T(x, y, str(val), 12, f='PSemiBold', ha='right')

    # ranking de países
    top_n = C.get('top_countries', 8)
    count = collections.Counter(r['cname'] for r in recs if r['cname']).most_common()
    y += .65
    fit = int((8.6 - (y + .5)) / .31) + 1
    top_n = min(top_n, fit)
    if top_n > 0 and count:
        top = count[:top_n]
        if len(count) > top_n and count[top_n][1] == top[-1][1]:   # não corta empate pela metade
            top = [t for t in top if t[1] > top[-1][1]] or top
        T(tx0, y, C.get('ranking_title', 'Países com mais registros'), 19, f='Bold'); rule(tx0, tx1, y+.15); y += .5
        for name, val in top:
            T(tx0, y, name, 12); xx = 13.8
            for i in range(n):
                w = 1.45 * sum(r['cname'] == name and r['cat'] == i for r in recs) / top[0][1]
                fig.add_artist(plt.Rectangle((xx/W, 1-(y+.01)/H), w/W, .13/H, transform=fig.transFigure, fc=colors[i], ec='none'))
                xx += w
            T(tx1, y, str(val), 12, f='PSemiBold', ha='right'); y += .31

    T(.35, 8.72, C.get('source', ''), 10, MUTED)
    out = rel(C.get('output', 'mapa_mundi.png'))
    fig.savefig(out, facecolor='white')
    print(f'{len(recs)} registros; {len(places)} locais; {len(painted)} países pintados; salvo em {out}')

if __name__ == '__main__': main()
