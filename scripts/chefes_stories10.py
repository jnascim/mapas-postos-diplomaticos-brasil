"""Painel com os chefes dos postos do Brasil no exterior (bandeira, nome, posto, ano)."""
import json, os, re, subprocess, unicodedata, runpy
from PIL import Image, ImageDraw, ImageFont
S = 'dados'
MUNDO = os.path.expanduser('~/.cache/mapa-pontos/mundo')
SC = '.cache'
CACHE = os.path.expanduser('~/.cache/mapa-pontos/mundo')
m = runpy.run_path('skill/mapa-mundi-estilo/scripts/mapa_mundi.py')
P = json.load(open(f'{S}/postos.json'))
L = [p for p in P if p['chefe']]
G = json.load(open(f'{CACHE}/ne_50m_admin_0_countries.geojson'))['features']
iso = {f['properties']['NAME_PT'].lower(): f['properties']['ISO_A2_EH'] for f in G}
EXTRA = {'santa sé': 'VA', 'guiana francesa': 'GF'}
def code(pais):
    n = pais.lower()
    c = EXTRA.get(n) or iso.get(m['ALIAS'].get(n, n))
    assert c and len(c) == 2, (pais, c)
    return c
codes = sorted({code(p['pais']) for p in L})
os.makedirs(f'{SC}/flags', exist_ok=True)
subprocess.run(['swift', 'scripts/flag.swift', f'{SC}/flags', *codes], check=True)
flags = {}
for c in codes:
    im = Image.open(f'{SC}/flags/{c}.png').convert('RGBA'); flags[c] = im.crop(im.getbbox())

def strip(s): return unicodedata.normalize('NFD', s).encode('ascii', 'ignore').decode().lower()
ORDER = {'E': 0, 'M': 1, 'CG': 2, 'C': 3, 'VC': 4, 'ESC': 5}
L.sort(key=lambda p: (strip(p['pais']), ORDER[p['t']], strip(p['city'])))

def year(p):
    if p['data'] and p['sen'] == p['chefe']: return p['data'][-4:]
    k = re.search(r'(desde|assumiu|designad[oa])\D*?(?:\d\d/\d\d/|[a-z]{3}/)(20\d\d)', p['nota'])
    return f'desde {k.group(2)}' if k else '—'

def font(n, s): return ImageFont.truetype(f'{CACHE}/{n}.ttf', s)
def fit(d, s, name, size, width):
    f = font(name, size)
    while d.textlength(s, font=f) > width: size -= 1; f = font(name, size)
    return f

INK, GRAY, MUTED, LINE, BLUE = '#16222e', '#56606a', '#7b848c', '#dde1e4', '#2a7de1'
SHADE = '#f3dcec'
W, H, M, GAP, TOP = 2160, 3840, 64, 36, 600
N = 10
women = sum(p['g'] == 'F' for p in L)
print('gênero:', {g: sum(p['g'] == g for p in L) for g in 'FMVN'})
ne = sum(p['t'] == 'E' for p in L)
sizes = [len(L)//N + (i < len(L) % N) for i in range(N)]
nr = max(sizes); RH = 132
cw = W - 2*M
for part in range(N):
    start = sum(sizes[:part]); chunk = L[start:start+sizes[part]]
    img = Image.new('RGB', (W, H), 'white'); d = ImageDraw.Draw(img)
    d.text((M, 180), 'Quem chefia os postos', font=font('BarlowSemiCondensed-Bold', 132), fill=INK)
    d.text((M, 312), 'do Brasil no exterior', font=font('BarlowSemiCondensed-Bold', 132), fill=INK)
    rng = f'{part+1}/{N} · {chunk[0]["pais"]} a {chunk[-1]["pais"]}'
    d.text((M, 525), rng, font=font('Plex-SemiBold', 40), fill=BLUE, anchor='ls')
    lab = f'Chefiado por mulher ({women} de {len(L)})'; lf = font('Plex-Regular', 34)
    lx = W - M - d.textlength(lab, font=lf)
    d.text((lx, 525), lab, font=lf, fill=INK, anchor='ls')
    d.rounded_rectangle([lx-62, 490, lx-16, 532], 8, fill=SHADE, outline='#b2378f', width=2)
    d.line([(M, TOP-42), (W-M, TOP-42)], fill='#4a525a', width=3)
    for i, p in enumerate(chunk):
        r = i; x = M; y = TOP - 22 + r*RH
        if p['g'] == 'F': d.rounded_rectangle([x-10, y+2, x+cw+8, y+RH-6], 12, fill=SHADE)
        elif r != len(chunk)-1: d.line([(x, y+RH-3), (x+cw, y+RH-3)], fill=LINE, width=2)
        fl = flags[code(p['pais'])]; fw = 104; fh = round(fl.height*fw/fl.width)
        fl2 = fl.resize((fw, fh), Image.LANCZOS); img.paste(fl2, (int(x), y+28), fl2)
        tx = x + fw + 30; tw = cw - fw - 30
        name = p['chefe'] + (('  *' if p['data'] else '  †') if p['cz'] == 'div' else '')
        if p['g'] == 'V': name += ' (encarregado)'
        d.text((tx, y+60), name, font=fit(d, name, 'Plex-SemiBold', 62, tw), fill=INK, anchor='ls')
        yr = year(p); yf = font('Plex-SemiBold', 50); yw = d.textlength(yr, font=yf)
        d.text((x+cw-10, y+115), yr, font=yf, fill=BLUE if yr != '—' else MUTED, anchor='rs')
        post = p['nome'].split(', Guiana')[0]
        d.text((tx, y+115), post, font=fit(d, post, 'Plex-Regular', 48, tw-yw-36), fill=GRAY, anchor='ls')
    y = TOP - 22 + nr*RH + 36
    for k, t in enumerate([
        'Ano: aprovação do nome pelo Senado (a posse costuma ser depois).',
        '“desde”: início informado na base. — : ano não disponível.',
        '* aprovado para o posto; o site do Itamaraty ainda indica outro nome.',
        '† nome do site, já aprovado pelo Senado para outro posto.',
        '(encarregado): posto sem embaixador, com encarregado de negócios.',
        'Fonte: Itamaraty (dados de 22/12/2026) e Senado Federal.']):
        d.text((M, y+k*48), t, font=font('Plex-Regular', 38), fill=MUTED)
    img.save(f'imagens/chefes_story10_{part+1:02d}.png')
    print(part+1, len(chunk), sum(p['g'] == 'F' for p in chunk), int(y+6*52), rng)
