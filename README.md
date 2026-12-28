# Willian Lázaro, mapas e geoprocessamento ambiental

Site com amostras de mapas, serviços e experiência. HTML e CSS puros, sem etapa de montagem.

- `index.html` e `site.css`: a página e o estilo
- `mapa-*.pdf`: folhas A3 em escala exata
- `mapa-*.webp` e `detalhe-*.webp`: as folhas e os recortes em imagem

- `site.js`: galeria, menu e destaque da seção
- `pranchas-*.pdf`: pranchas A1 de projetos acadêmicos
- `_fonte/rio-a-praia/`: dados e script que refazem o mapa "Do rio à praia" (o Pages não publica pastas que começam com `_`)

Letras: Inter e Outfit, licença SIL OFL 1.1.

## Fontes dos dados

SEI e DSG: cartografia de referência da Bahia, 1:25.000.
IBGE: Censo 2022 (bairros, setores, faces de logradouro e entorno dos domicílios) e Malha Municipal.
INEMA: Rios de Salvador (campanha de 2024) e Boletim de Balneabilidade nº 44/2026.
CEM/USP, via GeoReDUS: temperatura de superfície, média de 2021 a 2025. CNES: unidades de saúde.
OpenStreetMap e Overture Maps: cursos d'água, vias e edificações, licença ODbL.
Tela do Relaxe na Bica: © colaboradores do OpenStreetMap, licença ODbL.

As amostras não substituem levantamento de campo nem peça com responsável técnico.

## Atualizar o mapa "Do rio à praia"

1. Edite `_fonte/rio-a-praia/dados.json` com o boletim de balneabilidade mais recente do INEMA e, se houver, a nova campanha do relatório Rios de Salvador.
2. Rode `python3 _fonte/rio-a-praia/gera.py`. Ele grava o PDF e as imagens na raiz.
3. Troque a data em `<span data-boletim>` no `index.html`.
