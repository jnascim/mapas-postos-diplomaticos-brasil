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
W, M, GAP, NC, RH, TOP = 3200, 70, 44, 4, 86, 300
nr = -(-len(L)//NC); H = TOP + nr*RH + 280
img = Image.new('RGB', (W, H), 'white'); d = ImageDraw.Draw(img)
d.text((M, 55), 'Quem chefia os postos do Brasil no exterior', font=font('BarlowSemiCondensed-Bold', 108), fill=INK)
ne = sum(p['t'] == 'E' for p in L)
d.text((M, 205), f'{len(L)} postos com chefia indicada, sendo {ne} embaixadas, em ordem alfabética de país. O ano é o da aprovação do nome pelo Senado.', font=font('Plex-Regular', 34), fill=GRAY)
d.line([(M, TOP-25), (W-M, TOP-25)], fill='#4a525a', width=3)
cw = (W - 2*M - (NC-1)*GAP)/NC
for i, p in enumerate(L):
    c, r = divmod(i, nr); x = M + c*(cw+GAP); y = TOP + r*RH
    fl = flags[code(p['pais'])]; fw = 58; fh = round(fl.height*fw/fl.width)
    fl2 = fl.resize((fw, fh), Image.LANCZOS); img.paste(fl2, (int(x), y+10), fl2)
    tx = x + fw + 16; tw = cw - fw - 16
    name = p['chefe'] + (('  *' if p['data'] else '  †') if p['cz'] == 'div' else '')
    if p['g'] == 'V': name += ' (encarregado)'
    d.text((tx, y+34), name, font=fit(d, name, 'Plex-SemiBold', 30, tw), fill=INK, anchor='ls')
    yr = year(p); yf = font('Plex-SemiBold', 26); yw = d.textlength(yr, font=yf)
    d.text((x+cw, y+68), yr, font=yf, fill=BLUE if yr != '—' else MUTED, anchor='rs')
    post = p['nome'].split(', Guiana')[0]
    d.text((tx, y+68), post, font=fit(d, post, 'Plex-Regular', 25, tw-yw-20), fill=GRAY, anchor='ls')
    if r != nr-1 and i != len(L)-1: d.line([(x, y+RH-4), (x+cw, y+RH-4)], fill=LINE, width=2)
y = TOP + nr*RH + 40
for k, s in enumerate([
    '— ano não disponível. “desde”: início informado na base. * nome aprovado pelo Senado para o posto; o site ainda indica outro. † já aprovado para outro posto.',
    '(encarregado): posto sem embaixador, chefiado por encarregado de negócios.',
    'O ano de aprovação não é a data de posse, que costuma ocorrer depois. Há indicações para substituição ainda pendentes em alguns postos.',
    'Fonte: Ministério das Relações Exteriores (Itamaraty), dados de 22/12/2026, e Senado Federal.']):
    d.text((M, y+k*48), s, font=font('Plex-Regular', 28), fill=MUTED)
img.save('imagens/chefes_postos.png')
print(len(L), ne, img.size, sum(year(p) != '—' for p in L))
print([(p['nome'], p['chefe'], p['nota']) for p in L if p['g'] == 'V' or 'mais de um' in p['nota']])
