# Postos do Brasil no exterior: mapas e painéis

Mapas e imagens sobre a rede diplomática e consular do Brasil (dados de 22/12/2026).

## Conteúdo
| Pasta | O que há |
|---|---|
| `dados/` | `postos.json` (base completa), `postos.csv` (coordenadas) e `config.json` (exemplo da skill) |
| `scripts/` | um script por peça |
| `imagens/` | PNGs gerados |
| `skill/` | skill `mapa-mundi-estilo` para Claude Code |

| Script | Imagem |
|---|---|
| `mapa_postos.py` | mapa vertical, primeira versão |
| `mapa_postos_twitter.py` | mapa 16:9 com tabelas |
| `mapa_postos_classe.py` | países por classe da embaixada |
| `mapa_postos_genero.py` | chefias por gênero |
| `mapa_postos_densidade.py` | recortes das áreas mais densas |
| `chefes_postos.py` | lista única dos chefes |
| `chefes_stories.py` | lista em 4 stories |
| `chefes_stories10.py` | lista em 10 stories |

## Como rodar
Na raiz do repositório. Os painéis de chefes usam `swift` e a fonte de emoji do macOS.

```bash
pip install -r requirements.txt
python scripts/preparar.py
python scripts/mapa_postos_twitter.py
```

## Fontes e ressalvas
- Ministério das Relações Exteriores (Itamaraty) e Senado Federal. Contornos: Natural Earth.
- 224 postos vêm de planilha extraída do site do Itamaraty; o Escritório Financeiro em Nova York foi acrescentado.
- Classes de posto: parte vem de um resumo de terceiros da Portaria 435/2023; confira no texto oficial.
- O ano nas listas de chefes é o da aprovação no Senado, não o da posse.
- Gênero segue o título oficial ou, na falta dele, o primeiro nome.
- Coordenadas recalculadas a partir de coordenadas de tela: são aproximadas.
