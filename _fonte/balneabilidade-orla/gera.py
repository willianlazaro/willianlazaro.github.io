"""Refaz o mapa "Onde dá para tomar banho de mar" (balneabilidade da orla de Salvador) a partir de dados.json e camadas.gpkg.
Uso: python3 gera.py   (na pasta _fonte/balneabilidade-orla; grava na raiz do site o PDF e os dois recortes do mapa)
Usa a cópia do motor de mapas em ../rio-a-praia/motor. Precisa de geopandas, matplotlib, pypdf, reportlab, pillow e do pdftoppm."""
import sys, os, io, json, subprocess, datetime
AQUI = os.path.dirname(os.path.abspath(__file__)); FONTE = os.path.dirname(AQUI); RAIZ = os.path.dirname(FONTE)
sys.path.insert(0, os.environ.get("MAPA_TECNICO") or os.path.join(FONTE, "rio-a-praia", "motor"))
import geopandas as gpd, numpy as np
import mapa as _m
from mapa import Mapa
from shapely.geometry import Point, box
from shapely.ops import unary_union
import matplotlib.backend_bases as _b; _b.FigureCanvasBase.draw_idle = lambda s, *a, **k: None
_m.COLUNA["A3"] = 128

D = json.load(open(os.path.join(AQUI, "dados.json"), encoding="utf-8")); bol, praias = D["boletim"], D["praias"]
assert len({p["codigo"] for p in praias}) == len(praias), "código de praia repetido em dados.json"
assert all(isinstance(p["propria"], bool) for p in praias), "o campo propria deve ser true ou false"
C = lambda n: gpd.read_file(os.path.join(AQUI, "camadas.gpkg"), layer=n).to_crs(31984)
FM = dict(titulo="malha municipal e bairros do Censo 2022", produtor="IBGE", ano="2022")
FO = dict(titulo="vias, água e uso do solo (OpenStreetMap, ODbL)", produtor="Overture Maps", ano="2026")
FC = dict(titulo="cálculos deste mapa", produtor="elaboração própria", ano=str(datetime.date.today().year))
FI = dict(titulo=f"Boletim de Balneabilidade {bol['numero']}, Litoral de Salvador, de {bol['data']}", produtor="INEMA", ano=bol["data"][-4:], url=bol["url"])
def A(g, f): g = g.copy(); g.attrs["fonte"] = f; return g
def G(geos, f, **c): g = gpd.GeoDataFrame(c, geometry=list(geos), crs=31984); g.attrs["fonte"] = f; return g

cx, cy, esc = 561000, 8578000, 150000
q = box(cx - .16 * esc, cy - .17 * esc, cx + .16 * esc, cy + .17 * esc)
terra = unary_union(C("terra").geometry).buffer(0); mun = C("municipios").dissolve("NM_MUN", as_index=False); mun["ssa"] = mun.CD_MUN.astype(str) == "2927408"
m = Mapa(G([box(cx - .12 * esc, cy - .13 * esc, cx + .12 * esc, cy + .13 * esc)], FC, id=[0]), "ONDE DÁ PARA TOMAR BANHO DE MAR", "A3",
         subtitulo="Balneabilidade da orla de Salvador, BA, " + (bol.get("periodo") or f"boletim de {bol['data']}"), escala=esc, folga=0,
         carimbo=dict(empresa="AMOSTRA DE PORTFÓLIO", autor="WILLIAN LÁZARO", numero="PORT-07"))
m.camada(G([q.difference(terra)], FM, nome=["Mar"]), "agua", legenda="Mar, lagoa e represa", nome="mar", preench="#d3e7f3", cor="#8fb9d3", esp=.12)
m.camada(A(mun[~mun.ssa], FM), "vizinho", legenda="Município vizinho", nome="vizinhos", preench="#eceae4", cor="#8a8a8a", esp=.2, traco=(6, 2, 1, 2))
m.camada(A(mun[mun.ssa], FM), "contorno", nome="salvador", preench="#fbfaf7", cor="#00000000", esp=0)
m.camada(G([unary_union(C("lagoas").geometry)], FO, nome=["água"]), "agua", nome="lagoas", preench="#d3e7f3", cor="#8fb9d3", esp=.1)
m.camada(A(C("rios"), FO), "rio_fino", legenda="Rio e riacho", nome="rios", cor="#7fb2d6", esp=.18)
m.camada(A(C("vias"), FO), "via", legenda="Via principal", nome="vias", cor="#b3b3b3", esp=.22)
m.camada(A(C("bairros"), FM), "limite_bairro", legenda="Limite de bairro", nome="bairros", cor="#8a8a8a", esp=.2, traco=(4, 1.5))
m.camada(A(mun[mun.ssa], FM), "contorno", legenda="Limite de Salvador", nome="limite_salvador", cor="#1a1a1a", esp=.45)

P = gpd.GeoDataFrame(praias, geometry=gpd.points_from_xy([p["lon"] for p in praias], [p["lat"] for p in praias]), crs=4674).to_crs(31984); grupos = []
for sim, nome, cor in ((True, "Própria", "#1d9a5b"), (False, "Imprópria", "#d62828")):
    z = P[P.propria == sim]
    if len(z): m.camada(A(z[["codigo", "nome", "geometry"]], FI), "ponto", legenda=f"{nome} ({len(z)} ponto{'s' if len(z) > 1 else ''})", nome="pontos_" + nome.lower(), preench=cor, cor="#ffffff", tam=3.0, esp=.35); grupos.append(nome + " (")
# um nome por praia; estes três têm vizinhos muito perto e ficam no mar, ligados por um tracinho
FIXO = {"Ondina": (552900, 8560750), "Rio Vermelho": (553350, 8559850), "Amaralina": (557050, 8559800)}
it = []
for n, g in P.groupby("nome", sort=False):
    x, y = g.geometry.x.mean(), g.geometry.y.mean(); it.append((*FIXO[n], n, x, y, True) if n in FIXO else (x, y, n, x, y))
m.nomes(it, 2.1, "nome_praia")
m.nomes([(545500, 8574500, "BAÍA DE TODOS OS SANTOS"), (568500, 8563000, "OCEANO ATLÂNTICO")], 3.0, "nome_mar")
q0 = box(cx - .12 * esc, cy - .124 * esc, cx + .12 * esc, cy + .124 * esc).buffer(-1500); viz = []
for r in mun[~mun.ssa].itertuples():
    g = r.geometry.intersection(q0)
    if g.area > 6e6: c = g.representative_point(); viz.append((c.x, c.y, r.NM_MUN.upper()))
m.nomes(viz, 2.4, "nome_municipio")
m.ordenar_legenda = False; I = {x[1]: x for x in m.leg}; T = lambda s: ("titulo", s, None, None); L = lambda s: next(v for k, v in I.items() if k.startswith(s))
m.leg = [T("Categoria no boletim do INEMA")] + [L(g) for g in grupos] + [T("Base")] + [L(s) for s in ("Limite de Salvador", "Limite de bairro", "Via", "Rio", "Mar", "Município")]
ni = int((~P.propria).sum())
m.nota(f"Dos {len(P)} pontos do boletim, {ni} estavam impróprios e {len(P) - ni} próprios. É o retrato de uma semana: a categoria muda a cada boletim, e chuva piora o resultado.")
m.nota("Critério: CONAMA 274/2000. Imprópria quando mais de 20% das cinco últimas amostras passam de 800 E. coli por 100 mL, ou a última passa de 2.000.")
m.nota("Posição dos pontos aproximada: o boletim descreve o local de coleta, sem coordenada. Cada ponto foi levado à praia de mesmo nome e ajustado à linha de costa.")
for o in D.get("observacoes", []): m.nota(o)
loc = lambda n: gpd.read_file(os.path.join(FONTE, "rio-a-praia", "camadas.gpkg"), layer=n).to_crs(4674)
u, b = loc("uf"), loc("municipios_ba"); m.localizacao((u, u.SIGLA_UF == "BA", "Brasil"), (b, b.CD_MUN.astype(str) == "2927408", "Bahia"))
tmp = os.path.join(AQUI, "saida"); os.makedirs(tmp, exist_ok=True); base = os.path.join(tmp, "mapa-balneabilidade-orla")
m.salvar(base, metadado=dict(categoria=["Águas interiores", "Oceanos", "Saúde"], palavras_chave=["balneabilidade", "praia", "Salvador", "INEMA"], status="Concluído", proposito="Amostra de portfólio", restricao_uso="Outras restrições", restricao_texto="Citar as fontes. Dados do OpenStreetMap e do Overture Maps sob licença ODbL."))
print(open(base + "_relatorio.txt", encoding="utf-8").read())

# marca do portfólio: "WILLIAN LÁZARO  |  PORTFÓLIO" em três linhas a 20 graus. Nada vai ao site sem ela.
from pypdf import PdfReader, PdfWriter
from reportlab.pdfgen import canvas
from reportlab.lib.colors import Color
from PIL import Image
p = PdfReader(base + ".pdf").pages[0]; W, H = float(p.mediabox.width), float(p.mediabox.height); k = W / 1190.5512
bf = io.BytesIO(); c = canvas.Canvas(bf, pagesize=(W, H)); c.setFillColor(Color(.35, .42, .5, alpha=.13)); c.setFont("Helvetica-Bold", 45.945245 * k)
for y in (623.7554, 362.76957, 101.78373):
    c.saveState(); c.translate(500 * k, (y + 16.1) * k); c.rotate(20); c.drawString((136.29456 - 500) * k, -16.1 * k, "WILLIAN LÁZARO  |  PORTFÓLIO"); c.restoreState()
c.save(); p.merge_page(PdfReader(io.BytesIO(bf.getvalue())).pages[0]); w = PdfWriter(); w.add_page(p); w.pages[0].compress_content_streams()
w.add_metadata({"/Title": "Onde dá para tomar banho de mar", "/Author": "Willian Lázaro"}); dest = os.path.join(RAIZ, "mapa-balneabilidade-orla"); w.write(dest + ".pdf")

# recorte só da área do mapa, para a grade do site: o quadro é achado pelas linhas longas da folha
subprocess.run(["pdftoppm", "-r", "200", "-png", "-singlefile", dest + ".pdf", os.path.join(tmp, "folha")], check=True)
folha = Image.open(os.path.join(tmp, "folha.png")).convert("RGB"); e = np.asarray(folha.convert("L")) < 90
def grupos_de(v):
    g = []
    for i in v:
        if g and i - g[-1][-1] <= 3: g[-1].append(int(i))
        else: g.append([int(i)])
    return g
gc = grupos_de(np.where(e.sum(0) > e.shape[0] * .85)[0]); gr = grupos_de(np.where(e.sum(1) > e.shape[1] * .55)[0])
if len(gc) != 5 or len(gr) != 4: sys.exit("Não achei o quadro do mapa na folha: confira o recorte antes de publicar.")
rec = folha.crop((gc[1][-1] + 1, gr[1][-1] + 1, gc[2][0], gr[2][0]))
for wd in (640, 1280): rec.resize((wd, round(wd * rec.height / rec.width)), Image.LANCZOS).save(f"{dest}-recorte-{wd}.webp", quality=82, method=6)
print("Pronto:", dest + ".pdf", rec.size)
