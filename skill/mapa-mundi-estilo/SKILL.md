---
name: mapa-mundi-estilo
description: Gera imagem PNG 16:9 (formato de postagem no Twitter/X) com um grande mapa-múndi de pontos por categoria, países pintados e tabelas ao lado (por região e ranking de países), no estilo do mapa da rede diplomática do Brasil (fundo branco, mar cinza-azulado, azul/laranja/verde-água, Barlow Semi Condensed e IBM Plex Sans). Use sempre que o usuário pedir um mapa mundial "no mesmo estilo", "como o mapa dos postos diplomáticos/embaixadas", mapa-múndi com tabela para postar, ou presença de uma organização, empresa, programa ou rede em vários países, a partir de CSV ou JSON com coordenadas. Para mapas só do Brasil, de uma UF ou município, use mapa-pontos-estilo.
---

# Mapa-múndi com tabelas (16:9)

Saída de 3200×1800 px: título grande, subtítulo, mapa Equal Earth à esquerda com legenda em linha na base, à direita "registros por região" e "países com mais registros", fonte no rodapé.

## Passos

1. **Prepare os dados**: CSV ou JSON (lista) com uma linha por registro: `lat`, `lon`, `categoria`, `pais` (nome em português ou inglês, ou ISO3), `cidade` e, se houver, `regiao`. Sem `regiao`, o script usa a do mesmo país ou o continente. Se faltarem coordenadas, obtenha-as de fonte verificável; não invente.
2. **Escreva um `config.json`** ao lado dos dados (caminhos relativos a ele):

```json
{
  "input": "postos.csv",
  "output": "mapa.png",
  "title": "A rede diplomática e consular do Brasil no mundo",
  "subtitle": "225 postos em 195 cidades. Os países em azul têm embaixada brasileira instalada.",
  "source": "Fonte: ... Mapa: Natural Earth, projeção Equal Earth.",
  "categories": [
    {"label": "Embaixada", "short": "Emb.", "values": ["E"]},
    {"label": "Consulado", "short": "Cons.", "values": ["CG", "C", "VC"]},
    {"label": "Missão, delegação ou escritório", "short": "Outros", "values": ["M", "ESC"]}
  ],
  "paint_category": "Embaixada",
  "painted_label": "País com embaixada",
  "highlight_country": "Brasil",
  "ring_note": "Anel laranja: embaixada e consulado",
  "region_title": "Postos por região",
  "ranking_title": "Países com mais postos",
  "lon_range": [-134, 180]
}
```

   Opcionais: `columns` (mapeia nomes de colunas, ex.: `{"category": "tipo"}`), `aliases` (país → nome no Natural Earth), `lat_range`, `top_countries`, `title_size`, `color` em cada categoria, `encoding`. Sem `paint_category`, pinta todo país com algum registro. Sem `highlight_country`, não há destaque.

3. **Rode** (precisa de matplotlib, shapely, numpy e fontTools; o venv de `~/.cache/mapa-pontos/venv` já os tem):

```bash
~/.cache/mapa-pontos/venv/bin/python ~/.claude/skills/mapa-mundi-estilo/scripts/mapa_mundi.py config.json
```

   Fontes (Google Fonts) e contornos (Natural Earth) ficam em `~/.cache/mapa-pontos/mundo/`. Se não estiverem lá, o script os baixa do GitHub: avise o usuário e peça a autorização antes.

4. **Confira a imagem** (Read): título dentro da largura, legenda sem sobrepor pontos, tabelas sem estourar a base, totais iguais aos do arquivo.
5. **Entregue** e informe o que foi inferido (regiões, coordenadas), registros sem coordenada e aglomerações que o mapa não separa (em geral a Europa).

## Decisões de estilo (e o porquê)
- Um único mapa, sem recortes: a imagem é lida no celular; o detalhe vai para as tabelas.
- Até 4 categorias: mais que isso não se distingue. A 1ª é o ponto azul, a 2ª o laranja (vira anel quando coincide com a 1ª), a 3ª e a 4ª são losango e triângulo deslocados. Ordene por importância.
- O rodapé cita a fonte original dos dados, não o arquivo ou artefato intermediário de onde eles foram lidos.
