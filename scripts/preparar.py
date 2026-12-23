"""Baixa fontes (Google Fonts) e contornos (Natural Earth) para ~/.cache/mapa-pontos. Rode uma vez."""
import runpy
m = runpy.run_path('skill/mapa-mundi-estilo/scripts/mapa_mundi.py')
m['fonts'](); m['fetch'](m['NE'], 'ne_50m_admin_0_countries.geojson')
m['fetch'](m['GF'] + 'barlowsemicondensed/BarlowSemiCondensed-SemiBold.ttf', 'BarlowSemiCondensed-SemiBold.ttf')
for w in ('Bold', 'SemiBold'):  # usadas só em mapa_postos.py
    m['fetch'](m['GF'] + f'barlowcondensed/BarlowCondensed-{w}.ttf', f'../BarlowCondensed-{w}.ttf')
