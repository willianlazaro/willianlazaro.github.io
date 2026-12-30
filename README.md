# Willian Lázaro, mapas e geoprocessamento ambiental

Site com mapas, projetos, skills, publicações e experiência. HTML e CSS puros, sem etapa de montagem.

- `index.html` e `site.css`: a página e o estilo
- `mapa-*.pdf`: folhas A3 em escala exata, com as marcas "Amostra de portfólio" e "Willian Lázaro | Portfólio"
- `mapa-*-recorte-*.webp`: só a área de cada mapa, usada na grade da página
- `mapa-*-1000.webp`, `mapa-*-2000.webp` e `detalhe-*.webp`: as folhas inteiras e os detalhes em imagem
- `abertura-linhas.webp`: imagem da abertura. Fontes: linhas e frequência, Cittamobi via GeoReDUS; bairros e limite, IBGE 2022; costa e lagoas, Overture Maps (OpenStreetMap, ODbL)

- `site.js`: menu, destaque da seção, botão "Ver mais" e referência pronta (ABNT, APA e Chicago)
- `medicao.js`: aviso de cookies e eventos do Google Analytics; nada é carregado antes do aceite
- `privacidade.html`: Política de Privacidade
- `google8c372fffebed3223.html`: verificação do Search Console, não apagar
- `pranchas-*.pdf`: pranchas A1 da ETA, da ETE e do aterro sanitário
- `projeto-*-vista-*.webp`: uma vista de cada conjunto de pranchas, usada na seção Projetos
- `_fonte/rio-a-praia/`: dados e script que refazem o mapa "Rio dos Seixos e praia da Barra" (o Pages não publica pastas que começam com `_`)
- `_fonte/balneabilidade-orla/`: o mesmo para o mapa "Balneabilidade das praias"; usa o motor de `_fonte/rio-a-praia/motor/`

Letras: Inter e Outfit, licença SIL OFL 1.1.

## Fontes dos dados

SEI e DSG: cartografia de referência da Bahia, 1:25.000.
IBGE: Censo 2022 (domicílios, favelas e comunidades urbanas, bairros, setores, faces de logradouro e entorno dos domicílios) e Malha Municipal.
MapBiomas: cobertura e uso da terra 2023, via GeoReDUS; Coleção 11 (períodos de urbanização, 1985 a 2025) e Coleção 4 de 10 m (2025), pela plataforma. MMA: unidades de conservação (CNUC), via GeoReDUS.
ESA/Copernicus: modelo de superfície GLO-30.
INEMA: Rios de Salvador (campanha de 2024) e Boletim de Balneabilidade nº 44/2026.
CEM/USP, via GeoReDUS: temperatura de superfície, 2021 a 2025, e estações do metrô (GTFS do Cittamobi). CNES: unidades de saúde.
OpenStreetMap e Overture Maps: cursos d'água, vias e edificações, licença ODbL.
Tela do Relaxe na Bica: © colaboradores do OpenStreetMap, licença ODbL.

Os mapas, os projetos e as skills são materiais de apoio, que não substituem o levantamento de campo, o engenheiro sanitarista e ambiental, a consulta às normas e às demais fontes pertinentes, nem o responsável técnico.

## Atualizar os mapas de balneabilidade

Os mapas "Rio dos Seixos e praia da Barra" e "Balneabilidade das praias" usam o mesmo boletim do INEMA e são atualizados juntos.

1. Edite `_fonte/rio-a-praia/dados.json` e `_fonte/balneabilidade-orla/dados.json` com o boletim mais recente e, se houver, a nova campanha do relatório Rios de Salvador (só no primeiro). No segundo, apague o campo `periodo` ou escreva o período novo.
2. Rode `python3 _fonte/rio-a-praia/gera.py` e `python3 _fonte/balneabilidade-orla/gera.py`. Eles gravam na raiz os PDFs e as imagens.
3. No `index.html`, troque a data em `<span data-boletim>` no rodapé e o ano em `data-ano` nas duas opções do seletor de citação.
