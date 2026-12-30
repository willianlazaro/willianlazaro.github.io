"""Refaz o mapa "Rio dos Seixos e praia da Barra" a partir de dados.json e camadas.gpkg.
Uso: python3 gera.py   (na pasta _fonte/rio-a-praia; grava o PDF, as imagens da folha e o recorte do mapa na raiz do site)
Usa a cópia do motor de mapas em ./motor. Precisa de geopandas, matplotlib, pypdf, reportlab, pillow e do pdftoppm."""
import sys, os, io, json, subprocess, datetime
AQUI = os.path.dirname(os.path.abspath(__file__)); RAIZ = os.path.dirname(os.path.dirname(AQUI))
# motor: cópia fixada em ./motor (mapa.py e metadados.py da skill mapa-tecnico, versão de 28/12/2026, com rótulos fora das linhas de destaque); MAPA_TECNICO aponta para outra
sys.path.insert(0, os.environ.get("MAPA_TECNICO") or os.path.join(AQUI, "motor"))
import geopandas as gpd, matplotlib
import mapa as _m
from mapa import Mapa
from shapely.geometry import Point, box
import matplotlib.backend_bases as _b; _b.FigureCanvasBase.draw_idle = lambda s, *a, **k: None

D = json.load(open(os.path.join(AQUI, "dados.json"), encoding="utf-8")); bol, rio = D["boletim"], D["rio"]
assert len(rio["anos"]) == len(rio["iqa_sei01"]) == len(rio["iqa_sei02"]), "séries do IQA com tamanhos diferentes"
C = lambda n: gpd.read_file(os.path.join(AQUI, "camadas.gpkg"), layer=n).to_crs(31984)
hoje = datetime.date.today(); ano = str(hoje.year)
FS = dict(titulo="cartografia de referência da Bahia", produtor="SEI e DSG", ano="2020", escala=25000, url="https://map.geo.sei.ba.gov.br/")
FO = dict(titulo="ruas e cursos d'água, © colaboradores (ODbL)", produtor="OpenStreetMap", ano="2026")
FE = dict(titulo="edificações (OpenStreetMap, Google e Microsoft)", produtor="Overture Maps", ano="2026")
FC = dict(titulo="cálculos deste mapa", produtor="elaboração própria", ano=ano)
FI = dict(titulo=rio["relatorio"], produtor="INEMA", ano=str(rio["ano_relatorio"]), url="https://www.ba.gov.br/inema/")
FB = dict(titulo=f"Boletim de Balneabilidade nº {bol['numero']}, de {bol['data']}", produtor="INEMA", ano=bol["data"][-4:], url=bol["url"])
def A(g, f): g = g.copy(); g.attrs["fonte"] = f; return g
def G(geos, f, **c): g = gpd.GeoDataFrame(c, geometry=list(geos), crs=31984); g.attrs["fonte"] = f; return g
def nomes(m, L, h, nome):
    """nomes soltos: (x, y, texto) ou (x, y, texto, ax, ay), em que (ax, ay) é o ponto a que o nome se refere: se ficar longe, o motor liga os dois com um tracinho."""
    L = [tuple(l) + (None,) * (5 - len(l)) for l in L]; nan = float("nan")
    g = G([Point(l[0], l[1]) for l in L], FC, nome=[l[2] for l in L]); g["_ax"] = [nan if l[3] is None else l[3] for l in L]; g["_ay"] = [nan if l[4] is None else l[4] for l in L]
    m.camada(g, "ponto", rotulo="nome", h=h, nome=nome, tam=.1, preench="#ffffff00", cor="#ffffff00")

_c = Mapa._corpo
def _t(s, p):
    r = _c(s, p); serie(s); return r
Mapa._corpo = _t

def serie(s):
    an, A1, A2 = rio["anos"], rio["iqa_sei01"], rio["iqa_sei02"]
    X, Y, Wd, Hh = s.pos[0] + 5, s.pos[1] + 5, 150, 52
    q = s.fig.add_axes([X / s.W, Y / s.H, Wd / s.W, Hh / s.H], zorder=60); q.set_facecolor("white"); q.set_xticks([]); q.set_yticks([]); q.set_xlim(0, Wd); q.set_ylim(0, Hh)
    q.text(3, Hh - 5.5, f"Qualidade da água do Rio dos Seixos, {an[0]} a {an[-1]}", fontsize=8.6, weight="bold", color="#111")
    q.text(3, Hh - 9.3, "Índice IQA, de 0 a 100, uma campanha por ano (INEMA)", fontsize=6.6, color="#444")
    a = s.fig.add_axes([(X + 9) / s.W, (Y + 8) / s.H, (Wd - 39) / s.W, (Hh - 20) / s.H], zorder=63); a.set_facecolor("white")
    for y0, y1, t, c in ((0, 19, "Péssima", "#ececec"), (19, 36, "Ruim", "#f5f5f5"), (36, 51, "Regular", "#fcfcfc"), (51, 79, "Boa", "#f5f5f5")):
        a.axhspan(y0, min(y1, 65), fc=c, ec="none", zorder=0); a.text(an[0] - .25, (y0 + min(y1, 65)) / 2, t, fontsize=6.2, color="#666", va="center", zorder=1)
    d = 3 if abs(A1[-1] - A2[-1]) < 6 else 0; s1 = -1 if A1[-1] <= A2[-1] else 1
    for v, c, n, dy in ((A1, "#2563eb", "SEI 01, Canela", s1 * d), (A2, "#c2410c", "SEI 02, Barra", -s1 * d)):
        a.plot(an, v, color=c, lw=1.5, marker="o", ms=3.6, mec="white", mew=.6, zorder=4, clip_on=False)
        a.plot([an[-1] + .45], [v[-1] + dy], marker="o", ms=4, color=c, clip_on=False); a.text(an[-1] + .7, v[-1] + dy, f"{n}: {v[-1]}", fontsize=6.8, va="center", color="#222", clip_on=False)
    a.set_xlim(an[0] - .4, an[-1] + .2); a.set_ylim(0, 65); a.set_xticks(an[1::2]); a.set_yticks([0, 20, 40, 60]); a.tick_params(labelsize=6.2, length=0, colors="#444", pad=2)
    for k in a.spines.values(): k.set_visible(False)

cx, cy, esc = 551810, 8562330, 12500
m = Mapa(G([box(cx - .12 * esc, cy - .13 * esc, cx + .12 * esc, cy + .13 * esc)], FC, id=[0]), "RIO DOS SEIXOS E PRAIA DA BARRA", "A3", subtitulo="Qualidade da água do rio e balneabilidade, Salvador, BA", escala=esc, folga=0, carimbo=dict(empresa="AMOSTRA DE PORTFÓLIO", autor="WILLIAN LÁZARO", numero="PORT-02"))
m.camada(A(C("mar"), FS), "agua", legenda="Mar e lagoa", nome="mar", preench="#d3e7f3", cor="#8fb9d3", esp=.12)
m.camada(A(C("edificacoes"), FE), "contorno", legenda="Edificação", nome="edificacoes", preench="#e6e3dd", cor="#c9c3b8", esp=.05)
m.camada(A(C("vias"), FS), "rio_fino", legenda="Via", nome="vias", cor="#a9a9a9", esp=.15)
FBR = dict(titulo="bairros do Censo 2022", produtor="IBGE", ano="2022", escala=250000)
m.camada(A(C("bairros"), FBR), "contorno", legenda="Limite de bairro", nome="bairros", cor="#2b2b2b", esp=.4, traco=(5, 1.6))
m.camada(A(C("rio_galeria"), FO), "rio", legenda="Rio em galeria", nome="rio_galeria", cor="#1e3a8a", esp=.6, traco=(3, 1.2))
m.camada(A(C("rio_aberto"), FO), "rio", legenda="Rio a céu aberto", nome="rio_aberto", cor="#0369a1", esp=.9)
P = gpd.GeoDataFrame(D["praias"], geometry=gpd.points_from_xy([p["lon"] for p in D["praias"]], [p["lat"] for p in D["praias"]]), crs=4674).to_crs(31984)
# dois pontos com o mesmo nome (Farol da Barra) levam o código da estação do boletim, para não parecer repetição
P["rotulo"] = [n if (P.nome == n).sum() == 1 else f"{n} ({c.replace('SSA ', '')})" for n, c in zip(P.nome, P.codigo)]
# o ponto FB 200 fica colado na saída da galeria: o nome dele é posto à mão, acima e à esquerda, para não cruzar o tracejado
fb200 = P[P.codigo == "SSA FB 200"]; rot200 = fb200.rotulo.iloc[0] if len(fb200) else None; P.loc[P.codigo == "SSA FB 200", "rotulo"] = ""
im, pr = P[~P.propria], P[P.propria]; grupos = []
if len(im): m.camada(A(im[["nome", "codigo", "rotulo", "geometry"]], FB), "ponto", legenda="Praia imprópria para banho", rotulo="rotulo", h=2.6, nome="praia_impropria", preench="#c81e1e", cor="#ffffff", tam=2.6, esp=.4, marcador="X"); grupos.append("Praia imprópria")
if len(pr): m.camada(A(pr[["nome", "codigo", "rotulo", "geometry"]], FB), "ponto", legenda="Praia própria para banho", rotulo="rotulo", h=2.6, nome="praia_propria", preench="#15803d", cor="#ffffff", tam=2.6, esp=.4, marcador="o"); grupos.append("Praia própria")
p1, p2 = gpd.GeoSeries.from_xy([-38.524858, -38.524422], [-12.993247, -13.010175], crs=4674).to_crs(31984)
m.camada(G([p1, p2], FI, nome=["SEI 01", "SEI 02"]), "pico", legenda="Ponto de coleta no rio (INEMA)", nome="coleta_rio", preench="#6d28d9", cor="#ffffff", tam=3)
nomes(m, [(p1.x - 40, p1.y + 75, "SEI 01"), (p1.x - 40, p1.y + 18, f"{rio['coliformes_sei01']} coliformes/100 mL"), (551850, 8561830, "SEI 02 e elevatória", p2.x, p2.y), (551965, 8561774, f"{rio['coliformes_sei02']} coliformes/100 mL")], 2.5, "rotulo_rio")
if rot200: nomes(m, [(fb200.geometry.iloc[0].x - 400, fb200.geometry.iloc[0].y + 48, rot200, fb200.geometry.iloc[0].x, fb200.geometry.iloc[0].y)], 2.6, "rotulo_fb200")
nomes(m, [(552110, 8563290, "Rio dos Seixos"), (552000, 8562560, "Av. Centenário"), (551120, 8562330, "Barra"), (551900, 8562980, "Graça"), (552590, 8562480, "Calabar"), (551960, 8563720, "Canela")], 2.3, "lugares")
m.ordenar_legenda = False; I = {x[1]: x for x in m.leg}; T = lambda s: ("titulo", s, None, None); L = lambda s: next(v for k, v in I.items() if k.startswith(s))
m.leg = [T(f"Balneabilidade em {bol['data']}")] + [L(g) for g in grupos] + [T("Rio dos Seixos"), L("Rio a céu"), L("Rio em galeria"), L("Ponto de coleta"), T("Base"), L("Limite de bairro"), L("Edifica"), L("Via"), L("Mar")]
m.nota("Em tempo seco, o rio é desviado para o esgoto numa elevatória no Morro do Cristo. Em chuva forte, a água passa da barreira e chega ao mar (INEMA, 2024; UNEB, 2022).")
m.nota(f"Coliformes termotolerantes no rio, campanha de {rio['campanha']}. O INEMA considera elevado acima de 1.000 por 100 mL.")
m.nota("Praia classificada pela Resolução CONAMA 274/2000. Posição dos pontos de praia aproximada, pela descrição do boletim. O mapa mostra vizinhança entre rio e praia: não prova que o rio seja a única causa.")
u, b = C("uf").to_crs(4674), C("municipios_ba").to_crs(4674)
m.localizacao((u, u.SIGLA_UF == "BA", "Brasil"), (b, b.CD_MUN.astype(str) == "2927408", "Bahia"))
tmp = os.path.join(AQUI, "saida"); os.makedirs(tmp, exist_ok=True); base = os.path.join(tmp, "mapa-do-rio-a-praia")
m.salvar(base, metadado=dict(categoria=["Meio ambiente", "Águas interiores", "Oceanos"], palavras_chave=["balneabilidade", "Rio dos Seixos", "Barra", "Salvador", "qualidade da água"], status="Concluído", proposito="Amostra de portfólio", restricao_uso="Outras restrições", restricao_texto="Citar as fontes. Dados do OpenStreetMap e do Overture Maps sob licença ODbL."))
print(open(base + "_relatorio.txt", encoding="utf-8").read())

# marca d'água, PDF final e imagens do site
from pypdf import PdfReader, PdfWriter
from reportlab.pdfgen import canvas
from reportlab.lib.colors import Color
from PIL import Image
mm = 72 / 25.4; r = PdfReader(base + ".pdf"); p = r.pages[0]; W, H = float(p.mediabox.width), float(p.mediabox.height)
bf = io.BytesIO(); c = canvas.Canvas(bf, pagesize=(W, H)); c.setFillColor(Color(.05, .11, .16, alpha=.11)); c.translate(152 * mm, H - 150 * mm); c.rotate(28)
c.setFont("Helvetica-Bold", 40); c.drawCentredString(0, 8, "AMOSTRA DE PORTFÓLIO"); c.setFont("Helvetica", 26); c.drawCentredString(0, -24, "Willian Lázaro"); c.save()
# marca do portfólio: "WILLIAN LÁZARO  |  PORTFÓLIO" em três linhas a 20 graus, igual à das pranchas. Nada vai ao site sem ela.
k = W / 1190.5512; b2 = io.BytesIO(); c2 = canvas.Canvas(b2, pagesize=(W, H)); c2.setFillColor(Color(.35, .42, .5, alpha=.13)); c2.setFont("Helvetica-Bold", 45.945245 * k)
for y in (623.7554, 362.76957, 101.78373):
    c2.saveState(); c2.translate(500 * k, (y + 16.1) * k); c2.rotate(20); c2.drawString((136.29456 - 500) * k, -16.1 * k, "WILLIAN LÁZARO  |  PORTFÓLIO"); c2.restoreState()
c2.save(); p.merge_page(PdfReader(io.BytesIO(b2.getvalue())).pages[0])
p.merge_page(PdfReader(io.BytesIO(bf.getvalue())).pages[0]); w = PdfWriter(); w.add_page(p); w.pages[0].compress_content_streams(); w.add_metadata({"/Title": "Rio dos Seixos e praia da Barra", "/Author": "Willian Lázaro"})
dest = os.path.join(RAIZ, "mapa-do-rio-a-praia"); w.write(dest + ".pdf")
subprocess.run(["pdftoppm", "-r", "200", "-png", "-singlefile", dest + ".pdf", os.path.join(tmp, "folha")], check=True)
q = 200 / 25.4; im = Image.open(os.path.join(tmp, "folha.png")).convert("RGB").crop([round(v * q) for v in (19, 9, 411, 288)])
for wd in (1000, 2000): im.resize((wd, round(wd * im.height / im.width)), Image.LANCZOS).save(f"{dest}-{wd}.webp", quality=82, method=6)

# recorte só da área do mapa, sem a lateral da folha, para a grade do site.
# O quadro é achado pelas linhas longas da folha: borda, quadro (esquerda e direita), divisor da lateral, borda.
import numpy as np
folha = Image.open(os.path.join(tmp, "folha.png")).convert("RGB"); esc = np.asarray(folha.convert("L")) < 90
def _grupos(v):
    g = []
    for i in v:
        if g and i - g[-1][-1] <= 3: g[-1].append(int(i))
        else: g.append([int(i)])
    return g
gc = _grupos(np.where(esc.sum(0) > esc.shape[0] * .85)[0]); gr = _grupos(np.where(esc.sum(1) > esc.shape[1] * .55)[0])
if len(gc) != 5 or len(gr) != 4: sys.exit("Não achei o quadro do mapa na folha: confira o recorte antes de publicar.")
# 3 px para dentro da linha do quadro; 25 px à esquerda e 65 px à direita a menos, sem cortar o gráfico nem o ponto de Ondina
rec = folha.crop((gc[1][-1] + 1 + 3 + 25, gr[1][-1] + 1 + 3, gc[2][0] - 3 - 65, gr[2][0] - 3))
for wd in (640, 1280): rec.resize((wd, round(wd * rec.height / rec.width)), Image.LANCZOS).save(f"{dest}-recorte-{wd}.webp", quality=82, method=6)
print("Pronto:", dest + ".pdf")
