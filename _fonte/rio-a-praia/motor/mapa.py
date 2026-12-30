# -*- coding: utf-8 -*-
"""mapa.py - mapas técnicos em SIRGAS 2000: PDF em escala exata, PNG, GPKG para QGIS/ArcGIS e metadados MGB 2.0.
Uso em referencias/api.md; exemplos em exemplos/."""
import functools, math, os, re, sys, warnings
from datetime import date
warnings.filterwarnings("ignore")
import geopandas as gpd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pyproj
from matplotlib import font_manager as fm, patches as mp, patheffects as pe
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import transform as shp_transform, unary_union
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import metadados

FORMATOS = {"A0": (1189, 841), "A1": (841, 594), "A2": (594, 420), "A3": (420, 297), "A4": (297, 210)}
QUADRO = {"A0": 1.0, "A1": 1.0, "A2": 0.7, "A3": 0.7, "A4": 0.7}
COLUNA = {"A0": 200, "A1": 175, "A2": 140, "A3": 104, "A4": 78}
SERIE = [1, 1.25, 1.5, 2, 2.5, 3, 4, 5, 6, 7.5, 8]
for _f in ("LiberationSans-Regular.ttf", "LiberationSans-Bold.ttf", "LiberationSans-Italic.ttf"):
    for _p in fm.findSystemFonts():
        if _p.endswith(_f): fm.fontManager.addfont(_p)
FONTE = "Liberation Sans" if any(f.name == "Liberation Sans" for f in fm.fontManager.ttflist) else "DejaVu Sans"
plt.rcParams.update({"font.family": FONTE, "pdf.fonttype": 42, "axes.unicode_minus": False, "hatch.linewidth": 0.4})
PT = 72 / 25.4
HALO = 1.5      # largura do contorno branco dos rótulos, em mm

# estilo: (contorno, espessura mm, preenchimento, tracejado, tamanho do símbolo mm, marcador)
ESTILOS = {
    "pais": ("#777777", .25, "#e6e6e3", None, 0, None), "vizinho": ("#9a9a9a", .13, "#f4f1ea", None, 0, None), "destaque": ("#1a1a1a", .5, "#fbe3b5", None, 0, None),
    "contorno": ("#1a1a1a", .5, "none", None, 0, None), "limite_municipal": ("#6b6b6b", .18, "none", (6, 2, 1, 2), 0, None),
    "limite_bairro": ("#8a8a8a", .18, "none", (5, 2), 0, None), "limite_estadual": ("#2b2b2b", .5, "none", (8, 2, 1.5, 2), 0, None),
    # base: clara e sem disputar com o tema
    "agua": ("#8bb8d4", .13, "#d3e7f3", None, 0, None), "edificacao": ("#cbc3b8", .06, "#e4dfd8", None, 0, None), "via": ("#9a9a9a", .15, "none", None, 0, None),
    "rio": ("#2f7fb5", .25, "none", None, 0, None), "rio_fino": ("#6ea6cf", .25, "none", None, 0, None),
    "rodovia": ("#c0392b", .5, "none", None, 0, None), "rodovia_simples": ("#c0392b", .25, "none", None, 0, None),
    "ferrovia": ("#1a1a1a", .35, "none", (1, 1), 0, None), "curva": ("#c9a27a", .13, "none", None, 0, None),
    "curva_mestra": ("#a8713a", .25, "none", None, 0, None), "vegetacao": ("#5c8f4a", .13, "#cfe5bf", None, 0, None),
    "urbano": ("#cbc3b8", .13, "#ece8e2", None, 0, None),
    # tema: faixas de proteção e rio
    "protegida": ("#2e7d32", .25, "#8fcf93cc", None, 0, None), "app_nascente": ("#5f9a1f", .25, "#cdea9ccc", None, 0, None),
    "galeria": ("#c9922b", .18, "#f6dc9acc", (4, 2), 0, None), "rio_aberto": ("#1c5f93", .7, "none", None, 0, None),
    "rio_galeria": ("#c0302b", .4, "none", None, 0, None), "rio_inferido": ("#c0302b", .4, "none", (2.2, 1.6), 0, None),
    "nascente": ("#1c5f93", .2, "#1c5f93", None, 2.4, "o"), "coleta": ("#5b2a86", .2, "#8e44ad", None, 2.6, "^"),
    "cidade": ("#1a1a1a", .25, "#ffffff", None, 2.0, "o"), "sede": ("#1a1a1a", .3, "#1a1a1a", None, 2.4, "s"),
    "ponto": ("#1a1a1a", .2, "#d62728", None, 1.8, "o"), "pico": ("#5b3a1a", .2, "#5b3a1a", None, 2.0, "^"),
    "texto": ("none", 0, "none", None, 0, None),
}


# Legenda padrão: primeiro as seções do tema, com título, na ordem do autor; a última é sempre "Base".
# Estes estilos vão para a Base, nesta ordem, quando a camada não diz a seção.
# Não é o catálogo da ET-RDG nem do T 34-700; veja referencias/normas.md.
BASE = ["agua", "edificacao", "urbano", "via", "rodovia", "rodovia_simples", "ferrovia", "rio", "rio_fino", "curva", "curva_mestra", "vegetacao",
        "cidade", "sede", "pico", "limite_bairro", "limite_municipal", "limite_estadual", "vizinho", "pais"]


def br(v, casas=0):
    return f"{v:,.{casas}f}".replace(",", "_").replace(".", ",").replace("_", ".")


def gms(v, eixo, seg=True):
    s = ("S" if v < 0 else "N") if eixo == "lat" else ("O" if v < 0 else "L")
    t = round(abs(v) * 3600); g, r = divmod(t, 3600); m, sg = divmod(r, 60)
    if not seg and sg == 0: return f"{g}°{m:02d}'{s}" if m else f"{g}°{s}"
    return f"{g}°{m:02d}'{sg:02d}\"{s}"


def ler(caminho, crs=None, x=None, y=None, fonte=None, **k):
    """Lê shp, zip, gpkg, geojson, kml ou csv (com colunas x e y). Sem sistema de referência no arquivo, exige crs=.
    fonte = dict(titulo, produtor, ano, escala, url)."""
    if str(caminho).lower().endswith((".csv", ".txt")):
        if not (x and y and crs): raise ValueError("CSV exige x=, y= e crs= (ex.: crs=4674 para SIRGAS 2000 em graus)")
        t = pd.read_csv(caminho, sep=k.pop("sep", None), engine="python", **k)
        for c in (x, y):
            if not pd.api.types.is_numeric_dtype(t[c]):      # 7.486.500,25 -> 7486500.25
                t[c] = t[c].astype(str).str.strip().map(lambda v: float(v.replace(".", "").replace(",", ".") if "," in v else v))
        g = gpd.GeoDataFrame(t, geometry=gpd.points_from_xy(t[x], t[y]), crs=crs)
    else:
        g = gpd.read_file(caminho, **k)
        if g.crs is None:
            if crs is None: raise ValueError(f"{caminho}: arquivo sem sistema de referência. Descubra qual é e passe crs=; não suponha.")
            g = g.set_crs(crs)
    if fonte: g.attrs["fonte"] = fonte
    return g


def quebras(v, n=5, metodo="quantis"):
    v = np.sort(np.asarray([a for a in v if a is not None and not pd.isna(a)], float))
    n = min(n, len(np.unique(v)))
    if metodo == "iguais": return np.linspace(v[0], v[-1], n + 1)
    if metodo == "jenks" and len(v) <= 3000:
        N = len(v); s1, s2 = np.r_[0, np.cumsum(v)], np.r_[0, np.cumsum(v * v)]
        custo = np.full((n + 1, N + 1), np.inf); custo[0, 0] = 0; ant = np.zeros((n + 1, N + 1), int)
        for k in range(1, n + 1):
            for j in range(k, N + 1):
                i = np.arange(k - 1, j)
                c = custo[k - 1, i] + (s2[j] - s2[i]) - (s1[j] - s1[i]) ** 2 / (j - i)
                b = int(np.argmin(c)); custo[k, j], ant[k, j] = c[b], i[b]
        q, j = [v[-1]], N
        for k in range(n, 0, -1): j = ant[k, j]; q.append(v[max(j - 1, 0)] if j else v[0])
        return np.array(q[::-1])
    return np.unique(np.quantile(v, np.linspace(0, 1, n + 1)))


@functools.lru_cache(maxsize=None)
def _largura(s, neg):
    """largura do texto para altura de 1 mm. Mede uma vez e guarda: o encaixe repete a mesma linha muitas vezes."""
    from matplotlib.textpath import TextPath
    return TextPath((0, 0), s, size=100 / .716, prop=fm.FontProperties(family=FONTE, weight="bold" if neg else "normal")).get_extents().width / 100


class Mapa:
    """area: GeoDataFrame, geometria+crs ou bbox (oeste, sul, leste, norte em graus SIRGAS 2000).
    orientacao: "auto" escolhe em pé ou deitado pela forma da área. escala: denominador; None escolhe a maior escala padrão que cabe. projecao: 'auto', 'utm', 'policonica' ou EPSG."""

    def __init__(self, area, titulo, formato="A3", orientacao="auto", escala=None, projecao="auto", subtitulo=None,
                 grade="auto", intervalo=None, folga=0.06, carimbo=None, cor_fundo="#ffffff", ordenar_legenda=True):
        if formato not in FORMATOS: raise ValueError(f"formato {formato}? use {list(FORMATOS)}")
        if orientacao not in ("auto", "paisagem", "retrato"): raise ValueError("orientacao: 'auto', 'paisagem' (deitado) ou 'retrato' (em pé)")
        self.formato, self.orientacao = formato, orientacao
        self.titulo, self.subtitulo, self.c, self.fundo = titulo, subtitulo, dict(carimbo or {}), cor_fundo
        self.avisos, self.camadas, self.leg, self.rot, self.curvas_info = [], [], [], [], None
        self.ordenar_legenda = ordenar_legenda
        if not hasattr(area, "to_crs"): area = gpd.GeoSeries([box(*area)], crs=4674)
        if area.crs is None: raise ValueError("área sem sistema de referência")
        g = area.to_crs(4674)
        self.area_geo = unary_union(list(g.geometry))
        o, s, l, n = self.area_geo.bounds
        self.lon0, self.lat0 = (o + l) / 2, (s + n) / 2
        self._projecao(projecao, o, s, l, n)
        x0, y0, x1, y1 = gpd.GeoSeries([self.area_geo], crs=4674).to_crs(self.crs).total_bounds
        self.centro = ((x0 + x1) / 2, (y0 + y1) / 2)
        self.dim = ((x1 - x0) * (1 + 2 * folga), (y1 - y0) * (1 + 2 * folga))
        self.escala_pedida, self.grade, self.intervalo = escala, grade, intervalo
        self.locais, self.extra_notas, self._medindo, self.motivo = None, [], False, ""
        self.pec = None

    # ---------- referência ----------
    def _projecao(self, p, o, s, l, n):
        fuso = int((self.lon0 + 180) // 6) + 1
        if p == "auto":
            p = "utm" if l - o <= 6.5 else "policonica"
            if p == "utm" and int((o + 180) // 6) != int((l + 180) // 6):
                self.avisos.append(f"a área passa de um fuso UTM; foi usado o fuso do centro ({fuso}). Para medir área ou distância com rigor, trate cada fuso separado")
        if p == "utm":
            sul = self.lat0 < 0
            epsg = (31977 + fuso - 17) if sul else (31972 + fuso - 18)
            if not ((sul and 17 <= fuso <= 25) or (not sul and 18 <= fuso <= 22)):
                raise ValueError(f"fuso UTM {fuso}{'S' if sul else 'N'} fora da cobertura brasileira")
        elif p == "policonica": epsg = 5880
        else: epsg = int(p)
        self.crs = pyproj.CRS.from_epsg(epsg)
        if self.crs.is_geographic: raise ValueError("use uma projeção plana (UTM ou policônica); graus não têm escala")
        if "SIRGAS 2000" not in self.crs.name:
            self.avisos.append(f"projeção {self.crs.name} não é SIRGAS 2000, único sistema oficial no Brasil desde 25/02/2015")
        self.epsg, self.utm = epsg, "UTM" in self.crs.name
        self.ida = pyproj.Transformer.from_crs(4674, self.crs, always_xy=True).transform
        self.volta = pyproj.Transformer.from_crs(self.crs, 4674, always_xy=True).transform
        self.fuso = f"{fuso}{'S' if self.lat0 < 0 else 'N'}" if self.utm else None
        if self.utm: self.fuso = re.search(r"zone (\d+[NS])", self.crs.name)[1]

    def _para(self, g):
        if g.crs is None: raise ValueError("camada sem sistema de referência; use ler(..., crs=)")
        nome = g.crs.name
        if not re.search(r"SIRGAS 2000|WGS 84", nome):
            m = f"camada em {nome}: convertida para SIRGAS 2000 pelos parâmetros do PROJ; para precisão métrica confira no ProGriD/IBGE"
            if m not in self.avisos: self.avisos.append(m)
        return g.to_crs(self.crs)

    # ---------- camadas ----------
    def camada(self, g, estilo="contorno", rotulo=None, legenda=None, secao=None, ordem=0, **k):
        """rotulo = coluna com o nome escrito no mapa; legenda = texto da legenda (None não aparece).
        secao = título do grupo na legenda (sem ela, a base cartográfica vai sozinha para "Base"); ordem = posição dentro do grupo.
        k ajusta o estilo: cor, esp (mm), preench, traco, tam (mm), marcador, h (altura do rótulo em mm)."""
        e = dict(zip(("cor", "esp", "preench", "traco", "tam", "marcador"), ESTILOS[estilo]))
        h = k.pop("h", 1.8); nome = k.pop("nome", None) or legenda or estilo
        e.update(k)
        self.camadas.append(dict(g=g, e=e, nome=nome, fonte=g.attrs.get("fonte"), sem_legenda=not legenda))
        if rotulo: self.rot.append((g, rotulo, h, e))
        if legenda: self.leg.append(("item", legenda, e, self._amostra_tipo(e, self._tipo(g)), estilo, secao, ordem))
        return self

    def nomes(self, itens, h=2.3, nome="lugares", fonte=None, crs=None):
        """nomes soltos no mapa (bairro, avenida, rio, equipamento), sem marcador.
        itens: tuplas (x, y, texto), (x, y, texto, ax, ay) ou (x, y, texto, ax, ay, fixo), nas coordenadas do mapa (ou em crs=).
        (ax, ay) é o ponto a que o nome se refere: se o nome ficar a mais de 2,5 mm dele, sai um tracinho ligando os dois.
        fixo=True escreve exatamente em (x, y), mesmo sobre linha de destaque, com halo maior: use só quando não houver lugar livre e a posição importar."""
        L = [tuple(i) + (None,) * (6 - len(i)) for i in itens]; nan = float("nan")
        g = gpd.GeoDataFrame(dict(nome=[i[2] for i in L]), geometry=[Point(i[0], i[1]) for i in L], crs=crs or self.crs)
        g["_ax"] = [nan if i[3] is None else i[3] for i in L]; g["_ay"] = [nan if i[4] is None else i[4] for i in L]; g["_fixo"] = [bool(i[5]) for i in L]
        if crs and str(crs) != str(self.crs):     # o ponto de referência acompanha a conversão
            ref = gpd.GeoSeries([Point(i[3], i[4]) if i[3] is not None else Point(i[0], i[1]) for i in L], crs=crs).to_crs(self.crs)
            g = g.to_crs(self.crs); g["_ax"] = [r.x if i[3] is not None else nan for r, i in zip(ref, L)]; g["_ay"] = [r.y if i[3] is not None else nan for r, i in zip(ref, L)]
        if fonte: g.attrs["fonte"] = fonte
        return self.camada(g, "ponto", rotulo="nome", h=h, nome=nome, tam=.1, preench="#ffffff00", cor="#ffffff00")

    def secoes(self, *nomes):
        """Ordem dos grupos da legenda, quando não for a ordem em que as camadas foram desenhadas."""
        self.ordem_secoes = list(nomes); return self

    def toponimos(self, nomes, h=2.4):
        """Nomes de lugar sem símbolo: {"Barra": (lon, lat)} em graus, ou GeoDataFrame de pontos com a coluna 'nome'."""
        if not hasattr(nomes, "geometry"):
            nomes = gpd.GeoDataFrame(dict(nome=list(nomes)), geometry=gpd.points_from_xy(*zip(*nomes.values())), crs=4674)
        return self.camada(nomes, "texto", rotulo="nome", h=h, nome="topônimos")

    def _ordena_legenda(self):
        """Monta a legenda em grupos com título: tema primeiro, "Base" por último."""
        if not self.ordenar_legenda or not self.leg: return
        # o encaixe chama isto várias vezes: parte sempre da legenda como o autor escreveu
        if getattr(self, "_leg0", None) is None: self._leg0 = list(self.leg)
        grupos, atual = {}, None
        for n, it in enumerate(self._leg0):
            if it[0] == "titulo": atual = it[1]; grupos.setdefault(atual, []); continue
            if len(it) > 4:                                   # item de camada()
                est, sec, pos = it[4:7]
                if sec is None: sec = "Base" if est in BASE else ""
                if sec == "Base" and not pos and est in BASE: pos = BASE.index(est) - len(BASE)
            else: sec, pos = atual or "", 0                   # classe do coroplético: fica sob o título dela
            grupos.setdefault(sec, []).append((pos, n, it))
        pedida = getattr(self, "ordem_secoes", [])
        tema = [k for k in grupos if k not in ("", "Base") and grupos[k]]
        if tema and grupos.get(""): grupos.setdefault("Outros elementos", []).extend(grupos.pop("")); pedida = [k for k in pedida if k != "Outros elementos"]
        chaves = list(grupos)
        chaves.sort(key=lambda k: (k == "Base", k == "Outros elementos", pedida.index(k) if k in pedida else 99))
        nova = []
        for k in chaves:
            if not grupos[k]: continue
            if k and not (k == "Base" and len(grupos) == 1): nova.append(("titulo", k, None, None))
            nova += [it for _, _, it in sorted(grupos[k], key=lambda z: z[:2])]
        self.leg = nova

    @staticmethod
    def _tipo(g):
        t = g.geom_type.dropna().iloc[0] if len(g) else "Polygon"
        return "ponto" if "Point" in t else "linha" if "Line" in t else "area"

    @staticmethod
    def _amostra_tipo(e, t):
        return "linha" if t == "area" and e["preench"] == "none" else t

    def coropletico(self, g, coluna, titulo, classes=5, metodo="quantis", limites=None, paleta="YlGnBu", casas=0, unidade="", rotulo=None, h=1.8):
        """Mapa temático por classes. Use taxa, percentual ou densidade; total absoluto engana porque área grande chama mais atenção."""
        v = pd.to_numeric(g[coluna], errors="coerce")
        q = np.asarray(limites, float) if limites is not None else quebras(v, classes, metodo)
        n = len(q) - 1
        if limites is not None and (v.min() < q[0] or v.max() > q[-1]): raise ValueError(f"limites {list(q)} não cobrem os dados ({v.min()} a {v.max()})")
        cm = plt.get_cmap(paleta)
        cores = [matplotlib.colors.to_hex(cm(.12 + .76 * i / max(n - 1, 1))) for i in range(n)]
        idx = np.clip(np.searchsorted(q, v, side="left") - 1, 0, n - 1)
        self.leg.append(("titulo", titulo + (f" ({unidade})" if unidade else ""), None, None))
        for i in range(n):
            m = (idx == i) & v.notna()
            e = dict(cor="#ffffff", esp=.13, preench=cores[i], traco=None, tam=0, marcador=None)
            self.camadas.append(dict(g=g[m.values], e=e, nome=f"{titulo}", fonte=g.attrs.get("fonte"), junto=(g, titulo)))
            a, b = br(q[i], casas), br(q[i + 1], casas)
            self.leg.append(("item", (f"{a} a {b}" if i == 0 else f"mais de {a} a {b}") + f"   ({int(m.sum())})", e, "area"))
        if v.isna().any():
            e = dict(cor="#999999", esp=.13, preench="#ffffff", traco=None, tam=0, marcador=None, hachura="/////")
            self.camadas.append(dict(g=g[v.isna().values], e=e, nome=titulo, fonte=None, junto=(g, titulo)))
            self.leg.append(("item", f"Sem dado   ({int(v.isna().sum())})", e, "area"))
        self.extra_notas.append(f"Classes de {titulo.lower()}: {dict(quantis='quantis', iguais='intervalos iguais', jenks='quebras naturais').get(metodo, metodo) if limites is None else 'limites definidos pelo autor'}; entre parênteses, quantidade de unidades.")
        if rotulo: self.rot.append((g, rotulo, h, {}))
        return self

    def curvas(self, g, coluna, equidistancia, mestra=5, datum_vertical=None):
        """Curvas de nível. A equidistância vai junto da escala (Decreto 89.817, art. 14)."""
        z = pd.to_numeric(g[coluna])
        fora = (z / equidistancia - (z / equidistancia).round()).abs() > 1e-6
        if fora.any(): self.avisos.append(f"{int(fora.sum())} curvas não são múltiplas da equidistância de {equidistancia} m")
        m = (z % (equidistancia * mestra)).abs() < 1e-6
        self.camada(g[~m.values], "curva", legenda=f"Curva de nível ({br(equidistancia)} em {br(equidistancia)} m)", nome="curvas")
        if m.any():
            gm = g[m.values].copy(); gm["_z"] = z[m.values].map(lambda a: br(a))
            self.camada(gm, "curva_mestra", rotulo="_z", legenda="Curva mestra", nome="curvas_mestras")
        if not datum_vertical: self.avisos.append("curvas sem datum vertical informado (art. 15): saiu como [PREENCHER]. Em geral é Imbituba (SC); no Amapá, Santana. Confirme na origem do dado")
        self.curvas_info = (equidistancia, datum_vertical or "[PREENCHER]")
        return self

    def raster(self, caminho, cmap="gray", alpha=1.0, legenda=None, fonte=None):
        """GeoTIFF do usuário (ortofoto, relevo) por baixo das camadas. Precisa do pacote rasterio."""
        self.camadas.insert(0, dict(raster=caminho, cmap=cmap, alpha=alpha, nome=legenda or "raster", fonte=fonte, g=None))
        return self

    def localizacao(self, *niveis):
        """Mapas de situação (art. 18): cada nível = (GeoDataFrame de fundo, máscara ou None do que destacar, título)."""
        self.locais = niveis
        return self

    def exatidao(self, classe=None, erro_padrao_m=None, metodo=None):
        """Só chame com resultado de teste de campo ou laudo. Sem isso o mapa sai como 'não verificada'."""
        if classe and not metodo: raise ValueError("para declarar classe do PEC informe metodo= (como, quando e quantos pontos foram verificados)")
        self.pec = dict(classe=classe, ep=erro_padrao_m, metodo=metodo)
        return self

    def nota(self, s): self.extra_notas.append(s); return self

    # ---------- desenho em mm ----------
    def _t(self, x, y, s, h=2.5, al="left", va="baseline", neg=False, cor="k", rot=0, ax=None, **k):
        return (ax or self.pg).text(x, y, s, fontsize=h / .716 * PT, ha=al, va=va, weight="bold" if neg else "normal", color=cor, rotation=rot, **k)

    def _larg(self, s, h, neg=False):
        return _largura(s, neg) * h if s.strip() else 0

    def _quebra(self, s, h, w, neg=False):
        L = []
        for par in str(s).split("\n"):
            c = ""
            par = re.sub(r"(\d) (m|km|ha|mm|cm|m²|km²|m³|L|mL|mg/L|µg/L|kg|t|%)(?![\w²³/])", "\\1\u00a0\\2", par)
            par = re.sub(r"\b(art\.|nº|n\.º|fuso|N|E) (\d)", "\\1\u00a0\\2", par)
            for p in (z for z in par.split(" ") if z):
                t = (c + " " + p).strip()
                if c and self._larg(t, h, neg) > w: L.append(c); c = p
                else: c = t
            L.append(c)
        return L

    def _quebra_eq(self, s, h, w, neg=False):
        """Como _quebra, com as linhas de tamanho parecido."""
        ls = self._quebra(s, h, w, neg)
        if len(ls) < 2: return ls
        for f in np.arange(.95, .45, -.05):
            t = self._quebra(s, h, w * f, neg)
            if len(t) > len(ls): break
            ls = t
        return ls

    def _ret(self, x, y, w, h, e=.25, cor="k", face="none", z=2):
        self.pg.add_patch(mp.Rectangle((x, y), w, h, fc=face, ec=cor, lw=e * PT, zorder=z, joinstyle="miter"))

    def _lin(self, xs, ys, e=.25, cor="k", z=3, **k):
        self.pg.plot(xs, ys, lw=e * PT, color=cor, zorder=z, solid_capstyle="butt", **k)

    # ---------- escala e grade ----------
    def _escolhe_escala(self, w, h):
        nec = max(self.dim[0] / (w / 1000), self.dim[1] / (h / 1000))
        if self.escala_pedida:
            real = max(self.dim[0] / 1.0 / (w / 1000), self.dim[1] / (h / 1000)) / 1.12
            if self.escala_pedida < real: self.avisos.append(f"na escala 1:{br(self.escala_pedida)} a área não cabe inteira na folha {self.formato}; caberia em 1:{br(nec)}")
            return float(self.escala_pedida)
        d = 10 ** math.floor(math.log10(nec))
        return float(next(k * d for k in SERIE + [10] if k * d >= nec))

    def _curvas_grade(self, quadro):
        """linhas da grade: [(eixo, valor, LineString no plano)]"""
        x0, y0, x1, y1 = quadro.bounds
        tipo = self.grade if self.grade != "auto" else ("utm" if self.utm and self.esc <= 1.5e6 else "geografica")
        self.tipo_grade = tipo
        out = []
        if tipo == "utm":
            if not self.utm: raise ValueError("grade 'utm' só com projeção UTM")
            alvo = min(55, self.pos[2] / 4.5) * self.esc / 1000
            d = 10 ** math.floor(math.log10(alvo)); p = self.intervalo or min((k * d for k in (1, 2, 5, 10)), key=lambda z: abs(math.log(z / alvo)))
            for v in np.arange(math.ceil(x0 / p) * p, x1, p): out.append(("x", float(v), LineString([(v, y0), (v, y1)])))
            for v in np.arange(math.ceil(y0 / p) * p, y1, p): out.append(("y", float(v), LineString([(x0, v), (x1, v)])))
        else:
            bs = [self.volta(x, y) for x, y in LineString(quadro.exterior.coords).segmentize((x1 - x0) / 40).coords]
            o, l = min(b[0] for b in bs), max(b[0] for b in bs); s, n = min(b[1] for b in bs), max(b[1] for b in bs)
            passos = [z / 3600 for z in (5, 10, 15, 30, 60, 120, 300, 600, 900, 1800, 3600, 7200, 10800, 18000, 36000)]
            alvo = min(60, self.pos[2] / 4) * self.esc / 1000 / 111000
            p = self.intervalo or min(passos, key=lambda z: abs(math.log(z / alvo)))
            for v in np.arange(math.ceil(o / p) * p, l + 1e-9, p):
                out.append(("x", float(v), LineString([self.ida(v, a) for a in np.linspace(s - p, n + p, 120)])))
            for v in np.arange(math.ceil(s / p) * p, n + 1e-9, p):
                out.append(("y", float(v), LineString([self.ida(a, v) for a in np.linspace(o - p, l + p, 120)])))
        self.passo = p
        return [(e, v, g.intersection(quadro)) for e, v, g in out if g.intersects(quadro)]

    def _grade(self, ax, quadro, mx, my, mw, mh):
        x0, y0, x1, y1 = quadro.bounds
        X = lambda x: mx + (x - x0) / (x1 - x0) * mw
        Y = lambda y: my + (y - y0) / (y1 - y0) * mh
        tol = (x1 - x0) * 1e-4
        for e, v, g in self._linhas_grade:
            for s in getattr(g, "geoms", [g]):
                if s.geom_type != "LineString": continue
                c = np.array(s.coords); pontas = n_rot = 0
                for px, py in (c[0], c[-1]):
                    if self.tipo_grade == "utm": r = br(v)
                    else: r = gms(v, "lon" if e == "x" else "lat", seg=False)
                    if e == "x" and (abs(py - y0) < tol or abs(py - y1) < tol):
                        b = abs(py - y0) < tol; a = X(px); pontas += 1
                        if not mx + 9 < a < mx + mw - 9: continue
                        self._lin([a, a], [my - 1.5, my] if b else [my + mh, my + mh + 1.5], .18); n_rot += 1
                        self._t(a, my - 2 if b else my + mh + 2, r, 1.8, "center", "top" if b else "bottom")
                    if e == "y" and (abs(px - x0) < tol or abs(px - x1) < tol):
                        b = abs(px - x0) < tol; a = Y(py); pontas += 1
                        if not my + 9 < a < my + mh - 9: continue
                        self._lin([mx - 1.5, mx] if b else [mx + mw, mx + mw + 1.5], [a, a], .18); n_rot += 1
                        self._t(mx - 2.2 if b else mx + mw + 2.2, a, r, 1.8, "right" if b else "left", "center", rot=90, rotation_mode="default")
                # linha colada no canto do quadro, onde o rótulo não cabe: fica sem linha, para não sobrar grade sem coordenada
                if pontas and not n_rot: continue
                ax.plot(c[:, 0], c[:, 1], lw=.13 * PT, color="#3c6e8f" if self.tipo_grade == "utm" else "#555555", zorder=40, alpha=.75)

    # ---------- blocos da coluna ----------
    def _bloco_titulo(self, x, y, w):
        yy = y - 2.5
        for h in (5, 3.5):
            ls = self._quebra(self.titulo.upper(), h, w - 2, True)
            if len(ls) <= 3: break
        for l in self._quebra_eq(self.titulo.upper(), h, w - 2, True): yy -= h; self._t(x + w / 2, yy, l, h, "center", neg=True); yy -= h * .55
        if self.subtitulo:
            for l in self._quebra_eq(self.subtitulo, 2.5, w - 2): yy -= 2.5; self._t(x + w / 2, yy, l, 2.5, "center"); yy -= 1.3
        return y - yy + 1

    def _cab(self, x, y, w, s):
        self._t(x + 1.5, y - 3.6, s, 1.8, neg=True); return 5.0

    def _bloco_local(self, x, y, w, alt):
        n = len(self.locais); cw = (w - 3) / n
        self._cab(x, y, w, "SITUAÇÃO")
        if self._medindo: return 5 + alt + 1.5
        for i, (g, m, t) in enumerate(self.locais):
            cx, cy = x + 1.5 + i * cw, y - 5 - alt
            a = self.fig.add_axes([cx / self.W, (cy + 3.4) / self.H, (cw - 1.5) / self.W, (alt - 3.4) / self.H]); a.axis("off")
            gg = g.to_crs(5880); tol = max(gg.total_bounds[2] - gg.total_bounds[0], 1) / 900
            gg = gg.set_geometry(gg.simplify(tol))
            gg.plot(ax=a, fc="#efece4", ec="#8a8a8a", lw=.1 * PT)
            if m is not None: gg[np.asarray(m)].plot(ax=a, fc="#c0392b", ec="#7b1f14", lw=.1 * PT)
            q = gpd.GeoSeries([self.quadro], crs=self.crs).to_crs(5880).iloc[0]; b = q.bounds
            tb = gg.total_bounds
            if (b[2] - b[0]) < .7 * (tb[2] - tb[0]):
                a.add_patch(mp.Rectangle((b[0], b[1]), b[2] - b[0], b[3] - b[1], fc="none", ec="#1f4e9c", lw=.3 * PT))
            a.set_xlim(tb[0], tb[2]); a.set_ylim(tb[1], tb[3]); a.set_aspect("equal")
            self._t(cx + (cw - 1.5) / 2, cy, t, 1.8, "center")
        return 5 + alt + 1.5

    def _amostra(self, x, y, e, tipo):
        kw = dict(lw=e["esp"] * PT, zorder=5)
        if tipo == "area":
            self.pg.add_patch(mp.Rectangle((x, y), 7, 3.4, fc=e["preench"], ec=e["cor"] if e["cor"] != "#ffffff" else "#777777", hatch=e.get("hachura"), **{**kw, "lw": min(e["esp"], .35) * PT}))
        elif tipo == "linha":
            l, = self.pg.plot([x, x + 7], [y + 1.7] * 2, color=e["cor"], **kw)
            if e["traco"]: l.set_dashes(e["traco"])
        else:
            self.pg.plot([x + 3.5], [y + 1.7], marker=e["marcador"], ms=e["tam"] * PT, mfc=e["preench"], mec=e["cor"], mew=e["esp"] * PT, ls="", zorder=5)

    LEG_2COL = 10    # com mais itens que isto, a legenda de folha deitada sai em duas colunas equilibradas

    def _bloco_legenda(self, x, y, w):
        d0 = self._cab(x, y, w, "LEGENDA")
        grupos = []
        for it in self.leg:
            if it[0] == "titulo" or not grupos: grupos.append([])
            grupos[-1].append(it)
        def alt(its, wc):
            return sum(3.4 * len(self._quebra(it[1], 1.8, wc - 4, True)) + .6 if it[0] == "titulo" else max(4.6, 2.9 * len(self._quebra(it[1], 1.8, wc - 14)) + 1.6) for it in its)
        def desenha(its, x, wc, d):
            for it in its:
                t, s, e, tipo = it[:4]
                if t == "titulo":
                    for l in self._quebra(s, 1.8, wc - 4, True): self._t(x + 2, y - d - 2.4, l, 1.8, neg=True); d += 3.4
                    d += .6; continue
                ls = self._quebra(s, 1.8, wc - 14)
                self._amostra(x + 2, y - d - 3.4, e, tipo)
                for i, l in enumerate(ls): self._t(x + 11.5, y - d - 2.6 - 2.9 * i, l, 1.8)
                d += max(4.6, 2.9 * len(ls) + 1.6)
            return d
        n = sum(1 for it in self.leg if it[0] != "titulo")
        if n > self.LEG_2COL and w >= 100 and len(grupos) >= 2 and getattr(self, "ori", None) != "retrato":
            # duas colunas: a quebra é sempre entre grupos, no ponto que deixa as alturas mais parecidas
            wc = w / 2; hs = [alt(g, wc) for g in grupos]
            k = min(range(1, len(grupos)), key=lambda i: abs(sum(hs[:i]) - sum(hs[i:])))
            d = max(desenha([i for g in grupos[:k] for i in g], x, wc, d0), desenha([i for g in grupos[k:] for i in g], x + wc, wc, d0))
        else: d = desenha(self.leg, x, w, d0)
        return d + .8

    def _bloco_escala(self, x, y, w):
        self._t(x + w / 2, y - 4.6, f"ESCALA 1:{br(self.esc)}", 2.5, "center", neg=True)
        alvo = min(w - 22, 80) * self.esc / 1000
        m = 10 ** math.floor(math.log10(alvo)); p = max(k * m for k in (1, 2, 4, 5, 8) if k * m <= alvo)
        mm = p / 4 * 1000 / self.esc; km = p >= 2000; un = "km" if km else "m"
        bx, by = x + (w - 4 * mm) / 2, y - 11.6
        for i in range(4):
            self._ret(bx + i * mm, by, mm, 1.5, .18, face="k" if i % 2 == 0 else "w", z=4)
        for i in range(5):
            v = p * i / 4 / (1000 if km else 1)
            self._t(bx + i * mm, by + 2.2, f"{v:g}".replace(".", ",") + (f" {un}" if i == 4 else ""), 1.8, "center")
        self.barra = (p, 4 * mm)
        d = 13.2
        if self.curvas_info:
            self._t(x + w / 2, y - d - 2.4, f"Equidistância das curvas de nível: {br(self.curvas_info[0])} m", 1.8, "center"); d += 4
        return d + 1

    def _orientacao(self):
        """convergência meridiana e declinação magnética no centro do mapa (art. 15)."""
        f = pyproj.Proj(self.crs).get_factors(self.lon0, self.lat0)
        conv, dec, var = f.meridian_convergence, None, None
        self.k = f.meridional_scale
        try:
            import pygeomag
            an = self.ano + .5
            gm = pygeomag.GeoMag(coefficients_file="wmm/WMM_2025.COF")
            dec = gm.calculate(glat=self.lat0, glon=self.lon0, alt=0, time=an).d
            var = gm.calculate(glat=self.lat0, glon=self.lon0, alt=0, time=an + 1).d - dec
        except Exception as e:
            self.avisos.append(f"declinação magnética não calculada ({e}); o art. 15 do Decreto 89.817 pede o valor do ano de edição")
        return conv, dec, var

    def _bloco_norte(self, x, y, w):
        conv, dec, var = self.ori
        d = self._cab(x, y, w, "ORIENTAÇÃO NO CENTRO DO MAPA")
        gm = lambda v: f"{int(abs(v) * 60 + .5) // 60}°{int(abs(v) * 60 + .5) % 60:02d}'"
        cx, cy, L = x + 13, y - d - 18.5, 14
        # diagrama esquemático: norte da quadrícula na vertical
        def seta(ang, r, nome, cheio):
            a = math.radians(90 - ang); px, py = cx + r * math.cos(a), cy + r * math.sin(a)
            self._lin([cx, px], [cy, py], .25)
            u = np.array([math.cos(a), math.sin(a)]); n = np.array([-u[1], u[0]]); p = np.array([px, py])
            if cheio: self.pg.add_patch(mp.Polygon([p, p - u * 3 + n * 1.1, p - u * 2.2, p - u * 3 - n * 1.1], fc="k", ec="k", lw=.1, zorder=5))
            else: self.pg.add_patch(mp.Polygon([p, p - u * 3 + n * 1.1, p - u * 3], fc="k", ec="k", lw=.1, zorder=5))
            self._t(px + u[0] * 2.2, py + u[1] * 2.2, nome, 1.8, "center", "center", neg=True)
        esq = lambda v, mn: math.copysign(max(abs(v), mn), v) if abs(v) > 1e-9 else 0
        # ângulos a partir do norte da quadrícula: NG = -conv; NM = dec - conv
        ng = esq(-conv, 16); seta(0, L, "NQ", True); seta(ng, L - 1, "NG", False)
        if dec is not None:
            nm = dec - conv; seta(max(min(esq(nm, 32), 48), -48) if abs(nm - (-conv)) > 1 else nm, L - 2, "NM", False)
        self._lin([cx], [cy], .25, marker="o", ms=2)
        tx, yy = x + 29, y - d - 3
        ls = [f"Convergência meridiana: {'-' if conv < 0 else '+'}{gm(conv)}"]
        if dec is not None:
            ls += [f"Declinação magnética {self.ano}: {gm(dec)} {'O' if dec < 0 else 'L'}", f"Variação anual: {abs(var) * 60:.1f}' {'O' if var < 0 else 'L'}".replace(".", ",") + " (modelo WMM2025)"]
        ls += ["NQ quadrícula, NG geográfico, NM magnético.", "Ângulos do desenho fora de escala."]
        for s in ls:
            for l in self._quebra(s, 1.8, w - 31): self._t(tx, yy, l, 1.8); yy -= 3
        return max(d + 20, y - yy) + 1

    def _bloco_ref(self, x, y, w):
        d = self._cab(x, y, w, "REFERÊNCIA CARTOGRÁFICA")
        c = {p.name: p.value for p in self.crs.coordinate_operation.params}
        g = lambda *ks: next((v for k, v in c.items() if any(z in k for z in ks)), 0)
        if self.utm:
            pr = [f"Projeção Universal Transversa de Mercator (UTM), fuso {self.fuso[:-1]} {'Sul' if self.fuso[-1] == 'S' else 'Norte'}, EPSG:{self.epsg}",
                  f"Meridiano central {abs(g('Longitude of natural')):.0f}° O; k0 = 0,9996; origem E 500.000 m, N {br(g('False northing'))} m"]
        elif self.epsg == 5880:
            pr = ["Projeção Policônica, EPSG:5880", f"Meridiano central 54° O; paralelo de origem 0°; E {br(g('False easting'))} m, N {br(g('False northing'))} m"]
        else: pr = [f"Projeção {self.crs.name}, EPSG:{self.epsg}"]
        x0, y0, x1, y1 = self.quadro.bounds
        cs = {n: self.volta(a, b) for n, a, b in (("NO", x0, y1), ("NE", x1, y1), ("SO", x0, y0), ("SE", x1, y0))}
        ls = ["Sistema geodésico: SIRGAS 2000, época 2000,4; elipsoide GRS80"] + pr
        if self.curvas_info: ls.append(f"Datum vertical: {self.curvas_info[1]}")
        ls.append(f"Grade: {'quilométrica UTM, ' + br(self.passo) + ' m' if self.tipo_grade == 'utm' else 'geográfica, ' + gms(self.passo, 'lat', False)[:-1]}")
        for s in ls:
            for l in self._quebra(s, 1.8, w - 5.5): self._t(x + 2, y - d - 2, l, 1.8); d += 2.9
            d += .4
        self._t(x + 2, y - d - 2.2, "Cantos do quadro:", 1.8, neg=True); d += 3.1
        for a, b in (("NO", "NE"), ("SO", "SE")):
            if w >= 72:
                for i, n in enumerate((a, b)): self._t(x + 2 + i * (w / 2 - 1), y - d - 2, f"{n} {gms(cs[n][1], 'lat')} {gms(cs[n][0], 'lon')}", 1.8)
                d += 2.9
            else:
                for n in (a, b): self._t(x + 2, y - d - 2, f"{n} {gms(cs[n][1], 'lat')} {gms(cs[n][0], 'lon')}", 1.8); d += 2.9
        self.cantos = cs
        return d + 1

    def _fontes(self):
        v = {}
        for c in self.camadas:
            f = c.get("fonte")
            if f: v[f["titulo"]] = f
        return list(v.values())

    def _notas_norma(self):
        N = []
        fs = self._fontes()
        N.append("Fontes: " + ("; ".join(f"{f.get('produtor', '')}, {f['titulo']}" + (f" ({f['ano']})" if f.get("ano") and str(f["ano"]) not in f["titulo"] else "") for f in fs) if fs else "[PREENCHER]") + ".")
        amp = [f"{f['titulo']}, em escala 1:{br(f['escala'])}" for f in fs if f.get("escala") and self.esc < f["escala"] * .999]
        if amp: N.append("Carta ampliada a partir de: " + "; ".join(amp) + ".")
        p = self.pec
        if p and p["classe"]: N.append(f"Classe de exatidão (PEC): {p['classe']}. {p['metodo']}.")
        elif p and p["ep"]: N.append(f"Erro-padrão verificado: {br(p['ep'], 1)} m. {p['metodo'] or ''}")
        else: N.append("Exatidão cartográfica não verificada em campo: sem classe do PEC e sem erro-padrão medido (Decreto 89.817, arts. 9º e 10).")
        return N + self.extra_notas

    def _bloco_notas(self, x, y, w, h=1.8, altura_livre=None):
        """Último quadro da folha: vai até o carimbo. Se altura_livre vier, o que passar dela sai em documento
        à parte, com a remissiva no mapa, porque mapa e nota não se leem separados."""
        passo = h * 1.56
        linhas = [(s, self._quebra(s, h, w - 5.5)) for s in self._notas_norma()]
        self.notas_fora = []
        if altura_livre is not None and 5.5 + sum(len(l) * passo + .7 for _, l in linhas) > altura_livre:
            rem = self._quebra("As demais notas e fontes saem no documento que acompanha este mapa, com o mesmo número; mapa e notas não devem ser lidos separadamente.", h, w - 5.5)
            cabe, d2 = [], 5.5 + len(rem) * passo + .7
            for s, l in linhas:
                if d2 + len(l) * passo + .7 > altura_livre: self.notas_fora.append(s); continue
                cabe.append((s, l)); d2 += len(l) * passo + .7
            linhas = cabe + [("", rem)]
        d = self._cab(x, y, w, "FONTES E NOTAS")
        for _, ls in linhas:
            for l in ls: self._t(x + 2, y - d - 2, l, h); d += passo
            d += .7
        return d + .5

    def _bloco_carimbo(self, x, y, w):
        c = self.c; v = lambda k: c.get(k) or "[PREENCHER]"
        L = [[(1, "INSTITUIÇÃO / PROPRIETÁRIO", v("empresa"), True)],
             [(.5, "ELABORAÇÃO", v("autor"), False), (.5, "RESPONSÁVEL TÉCNICO", " - ".join(z for z in (c.get("responsavel_tecnico"), c.get("registro")) if z), False)],
             [(.3, "EDIÇÃO", str(self.ano), True), (.34, "DATA", c.get("data") or date.today().strftime("%d/%m/%Y"), False), (.36, "FORMATO", self.formato, False)],
             [(.64, "NÚMERO", v("numero"), True), (.36, "FOLHA", c.get("folha") or "01/01", True)]]
        yy = y
        for ln in L:
            xx = x; self._lin([x, x + w], [yy, yy], .25)
            for i, (f, r, s, neg) in enumerate(ln):
                if i: self._lin([xx, xx], [yy, yy - 8], .13)
                self._t(xx + 1.2, yy - 2.6, r, 1.3, cor="#333333")
                h = next((h for h in (2.5, 1.8) if self._larg(s, h, neg) <= f * w - 2.4), None)
                if h is None:
                    h = 1.8; self.avisos.append(f"carimbo: '{s}' é longo para o campo {r}")
                self._t(xx + 1.2, yy - 6.6, s, h, neg=neg); xx += f * w
            yy -= 8
        return 32

    def area_base(self, sobra=.03):
        """(oeste, sul, leste, norte) em graus que cobre o mapa inteiro nas duas posições da folha. Use para baixar a base."""
        guarda = list(self.avisos), self.orientacao; bs = []
        for o in (("paisagem", "retrato") if self.orientacao == "auto" else (self.orientacao,)):
            W, H = FORMATOS[self.formato]; W, H = (W, H) if o == "paisagem" else (H, W); c = COLUNA[self.formato]
            mw, mh = (W - 30 - c - 14, H - 32) if o == "paisagem" else (W - 44, (H - 20) * .75)
            e = self._escolhe_escala(mw, mh if o == "paisagem" else mh * .8) / 1000; bs.append((mw * e / 2, mh * e / 2))
        dx, dy = max(b[0] for b in bs) * (1 + sobra), max(b[1] for b in bs) * (1 + sobra); x, y = self.centro
        self.avisos, self.orientacao = guarda
        return tuple(gpd.GeoSeries([box(x - dx, y - dy, x + dx, y + dy)], crs=self.crs).to_crs(4674).total_bounds)

    # ---------- montagem ----------
    # As duas folhas padrão. Deitado: coluna única à direita. Em pé: faixa embaixo, com os blocos sempre no mesmo lugar.
    ORDEM = ["titulo", "situacao", "legenda", "escala", "norte", "ref", "notas"]
    FAIXA = {3: [[["titulo", "situacao"], ["legenda", "escala", "norte"], ["ref", "notas"]],
                 [["titulo", "situacao", "escala"], ["legenda", "norte"], ["ref", "notas"]],
                 [["titulo", "situacao", "escala", "norte"], ["legenda"], ["ref", "notas"]]],
             2: [[["titulo", "situacao", "legenda", "escala"], ["norte", "ref", "notas"]],
                 [["titulo", "situacao", "legenda"], ["escala", "norte", "ref", "notas"]],
                 [["titulo", "legenda", "escala"], ["situacao", "norte", "ref", "notas"]]]}

    def _folha(self, orient):
        W, H = FORMATOS[self.formato]
        self.W, self.H = (W, H) if orient == "paisagem" else (H, W)
        self.x0, self.y0, self.x1, self.y1 = 20, 10, self.W - 10, self.H - 10
        plt.close("all")
        self.fig = plt.figure(figsize=(self.W / 25.4, self.H / 25.4), facecolor="white")
        self.pg = self.fig.add_axes([0, 0, 1, 1]); self.pg.set_xlim(0, self.W); self.pg.set_ylim(0, self.H); self.pg.axis("off")

    def _enquadra(self, orient, larg):
        """larg: largura da coluna (deitado) ou altura da faixa (em pé). Define escala, quadro e grade."""
        x0, y0, x1, y1 = self.x0, self.y0, self.x1, self.y1
        if orient == "paisagem": mx, my, mw, mh = x0 + 7, y0 + 6, (x1 - larg) - x0 - 14, (y1 - y0) - 12
        else: mx, my, mw, mh = x0 + 7, y0 + larg + 6, x1 - x0 - 14, (y1 - y0) - larg - 12
        self.esc = self._escolhe_escala(mw, mh)
        rw, rh = mw / 1000 * self.esc, mh / 1000 * self.esc; cx, cy = self.centro
        self.quadro = box(cx - rw / 2, cy - rh / 2, cx + rw / 2, cy + rh / 2)
        self.pos = (mx, my, mw, mh)
        self._linhas_grade = self._curvas_grade(self.quadro)

    def _bloco(self, nome, x, y, w, loc, hn, livre=None):
        if nome == "notas": return self._bloco_notas(x, y, w, hn, livre)
        if nome == "situacao": return self._bloco_local(x, y, w, loc)
        return dict(titulo=self._bloco_titulo, legenda=self._bloco_legenda, escala=self._bloco_escala, norte=self._bloco_norte, ref=self._bloco_ref)[nome](x, y, w)

    def _tem(self, n): return not (n == "situacao" and not self.locais or n == "legenda" and not self.leg)

    def _planeja(self, orient):
        """Mede os blocos sem desenhar o mapa e devolve o arranjo que cabe."""
        self._medindo = True; self._folha(orient); util = self.y1 - self.y0
        locs = [min(a, self.H * .3) for a in ((60, 48, 40, 34, 28) if self.formato != "A0" else (110, 90, 70))]
        alturas = lambda w, loc, hn: {n: self._bloco(n, 0, 0, w, loc, hn) for n in self.ORDEM if self._tem(n)}
        try:
            if orient == "paisagem":
                wc = COLUNA[self.formato]
                for w in (wc, wc * 1.12, wc * 1.25):
                    self._enquadra(orient, w)
                    for hn in (1.8, 1.65, 1.5):
                        base = alturas(w, 0, hn); fixo = sum(base.values()) + 32
                        for loc in (locs if self.locais else [0]):
                            if fixo + loc <= util: return dict(orient=orient, larg=w, cols=[[n for n in self.ORDEM if self._tem(n)]], loc=loc, hn=hn, corta=False)
                w = wc * 1.25
                if fixo - base["notas"] + locs[-1] + 25 > util: raise ValueError(f"legenda e blocos fixos pedem {fixo:.0f} mm numa folha {self.formato} de {util} mm: use folha maior ou menos itens")
                return dict(orient=orient, larg=w, cols=[[n for n in self.ORDEM if self._tem(n)]], loc=locs[-1], hn=1.4, corta=True)
            nc = 2 if self.formato == "A4" else 3; cw = (self.x1 - self.x0) / nc; teto = util * (.56 if nc == 2 else .42)
            hs, melhor = util * .3, None
            for hn in (1.8, 1.65, 1.5):
                for _ in range(4):                           # a altura da faixa muda a escala, que pode mudar as notas
                    self._enquadra(orient, hs); h0 = alturas(cw, 0, hn); melhor = None
                    for k, arr in enumerate(self.FAIXA[nc]):
                        arr = [[n for n in c if self._tem(n)] for c in arr]
                        for loc in (locs if self.locais else [0]):
                            t = [sum(h0[n] for n in c) + (loc if "situacao" in c else 0) + (32 if c is arr[-1] else 0) for c in arr]
                            custo = max(t) + k * 12 + (locs[0] - loc) * .4 if self.locais else max(t) + k * 12
                            if melhor is None or custo < melhor[0]: melhor = (custo, max(t), arr, loc)
                    novo = math.ceil(melhor[1] + 1)
                    if novo == hs: break
                    hs = novo
                if hs <= teto: return dict(orient=orient, larg=hs, cols=melhor[2], loc=melhor[3], hn=hn, corta=False)
            self._enquadra(orient, teto); h0 = alturas(cw, 0, 1.4); arr, loc = melhor[2], melhor[3]
            pior = max(sum(h0[n] for n in c if n != "notas") + (loc if "situacao" in c else 0) + (57 if c is arr[-1] else 0) for c in arr)
            if pior > teto: raise ValueError(f"legenda e blocos fixos pedem {pior:.0f} mm numa faixa de {teto:.0f} mm: use folha maior ou menos itens")
            return dict(orient=orient, larg=teto, cols=arr, loc=loc, hn=1.4, corta=True)
        finally: self._medindo = False

    def _escolhe_folha(self):
        """Em pé ou deitado: ganha a posição que mostra a área em escala maior; no empate, decide a forma da área."""
        if self.orientacao != "auto":
            self.motivo = "pedida pelo autor"; return self._planeja(self.orientacao)
        planos = {}
        for o in ("paisagem", "retrato"):
            try: p = self._planeja(o); planos[o] = (p, self.esc)
            except ValueError as e: erro = e
        if not planos: raise erro
        if len(planos) == 1: self.motivo = "única em que tudo coube"; return next(iter(planos.values()))[0]
        r = self.dim[1] / self.dim[0]; ep, er = planos["paisagem"][1], planos["retrato"][1]
        forma = f"área {'mais alta que larga' if r >= 1.15 else 'mais larga que alta' if r <= .87 else 'quase quadrada'} ({r:.2f})".replace(".", ",")
        if er < ep: o, self.motivo = "retrato", f"em pé a escala fica maior (deitada seria 1:{br(ep)}); {forma}"
        elif ep < er: o, self.motivo = "paisagem", f"deitada a escala fica maior (em pé seria 1:{br(er)}); {forma}"
        else: o, self.motivo = "retrato" if r >= 1.15 else "paisagem", f"mesma escala nas duas posições; {forma}"
        return planos[o][0]

    def _corpo(self, p):
        self.orientacao = p["orient"]; self._folha(p["orient"]); self._enquadra(p["orient"], p["larg"])
        x0, y0, x1, y1 = self.x0, self.y0, self.x1, self.y1; mx, my, mw, mh = self.pos; L = p["larg"]
        self._ret(x0, y0, x1 - x0, y1 - y0, QUADRO[self.formato], z=20)
        if p["orient"] == "paisagem":
            self._lin([x1 - L] * 2, [y0, y1], .5); cols = [(x1 - L, y1, L)]
        else:
            cw = (x1 - x0) / len(p["cols"]); cols = [(x0 + i * cw, y0 + L, cw) for i in range(len(p["cols"]))]
            self._lin([x0, x1], [y0 + L] * 2, .5)
            for c in cols[1:]: self._lin([c[0]] * 2, [y0, y0 + L], .25)
        ax = self.fig.add_axes([mx / self.W, my / self.H, mw / self.W, mh / self.H])
        ax.set_zorder(self.pg.get_zorder() - 1)        # a moldura do mapa fica por cima do desenho, inteira
        self._desenha_mapa(ax); self._grade(ax, self.quadro, mx, my, mw, mh)
        self._ret(mx, my, mw, mh, .5, z=21)
        for i, (nomes, (x, y, w)) in enumerate(zip(p["cols"], cols)):
            pe = y0 + (32 if i == len(cols) - 1 else 0)
            for k, n in enumerate(nomes):
                y -= self._bloco(n, x, y, w, p["loc"], p["hn"], y - pe if p["corta"] else None)
                if k < len(nomes) - 1: self._lin([x, x + w], [y, y], .13, "#666666")      # o último quadro vai até o pé: sem barra vazia
        self._bloco_carimbo(cols[-1][0], y0 + 32, cols[-1][2])

    def _desenha_mapa(self, ax):
        x0, y0, x1, y1 = self.quadro.bounds
        ax.set_facecolor(self.fundo)
        for z, c in enumerate(self.camadas):
            if "raster" in c: self._plota_raster(ax, c); continue
            g, e = c["g"], c["e"]
            if not len(g): continue
            if c.get("_p") is None: c["_p"] = self._para(g)
            p = c["_p"]; p = p[p.intersects(self.quadro.buffer((x1 - x0) * .02))]
            c["_n"] = len(p)
            if not len(p): continue
            if e["cor"] == "none" and e["preench"] == "none": continue          # camada só de rótulo
            t = self._tipo(p); kw = dict(ax=ax, zorder=5 + z * .1, aspect=None)
            if t == "ponto": p.plot(marker=e["marcador"] or "o", markersize=((e["tam"] or 1.8) * PT) ** 2, fc=e["preench"], ec=e["cor"], lw=e["esp"] * PT, **{**kw, "zorder": 45})
            elif t == "linha":
                ls = "-" if not e["traco"] else (0, tuple(e["traco"])); p.plot(color=e["cor"], lw=e["esp"] * PT, ls=ls, **kw)
            else:
                ls = "-" if not e["traco"] else (0, tuple(e["traco"]))
                if e["preench"] == "none":     # só o contorno, sem repetir divisa comum
                    gpd.GeoSeries([p.boundary.union_all()], crs=p.crs).plot(color=e["cor"], lw=e["esp"] * PT, ls=ls, **kw); continue
                p.plot(fc=e["preench"], ec=e["cor"], lw=e["esp"] * PT, ls=ls, hatch=e.get("hachura"), **kw)
        self._rotula(ax)
        ax.set_xlim(x0, x1); ax.set_ylim(y0, y1); ax.set_xticks([]); ax.set_yticks([]); ax.set_xlabel(""); ax.set_ylabel(""); ax.set_aspect("auto")
        for s in ax.spines.values(): s.set_visible(False)

    def _plota_raster(self, ax, c):
        import rasterio
        from rasterio.vrt import WarpedVRT
        from rasterio.transform import from_bounds as transform_from_bounds
        with rasterio.open(c["raster"]) as r:
            if r.crs is None: raise ValueError(f"{c['raster']} sem sistema de referência")
            b = self.quadro.bounds
            nx = int(self.pos[2] / 25.4 * 300); ny = int(nx * self.pos[3] / self.pos[2])
            with WarpedVRT(r, crs=self.crs.to_wkt(), transform=transform_from_bounds(*b, nx, ny), width=nx, height=ny, add_alpha=r.nodata is None,
                           resampling=rasterio.enums.Resampling.bilinear) as v:
                d = v.read(masked=True)
                if r.nodata is None:      # fora da imagem fica transparente
                    d = np.ma.array(d[:-1], mask=np.broadcast_to(d[-1].filled(0) == 0, d[:-1].shape))
        if len(d) >= 3:
            im = np.dstack([d[:3].filled(0).transpose(1, 2, 0), np.where(np.ma.getmaskarray(d)[0], 0, 255).astype("uint8")]).astype("uint8")
        else: im = d[0]
        ax.imshow(im, extent=(b[0], b[2], b[1], b[3]), cmap=c["cmap"], alpha=c["alpha"], zorder=1, interpolation="nearest")

    def _rotula(self, ax):
        """rótulos sem sobreposição; os que não cabem são contados e avisados."""
        x0, y0, x1, y1 = self.quadro.bounds; mm = self.esc / 1000
        ocup = []; self.fora = 0; self.sobre_linha = []; self.repetidos = []
        pontos = []
        # linhas de destaque (rio, rota, divisor: têm legenda e traço de 0,25 mm ou mais): nome nenhum fica em cima delas
        destaque = []
        for c in self.camadas:
            if "raster" in c or c.get("_p") is None or not len(c["g"]) or c.get("sem_legenda"): continue
            if self._tipo(c["g"]) == "linha" and c["e"]["cor"] != "none" and c["e"]["esp"] >= .25:
                u = c["_p"].geometry.intersection(self.quadro.buffer(5 * mm)).union_all()
                if not u.is_empty: destaque.append((c["g"], u.buffer((c["e"]["esp"] / 2 + .5) * mm)))
        for c in self.camadas:
            if c.get("_p") is not None and len(c["g"]) and self._tipo(c["g"]) == "ponto" and c["e"].get("marcador"):
                r = (c["e"]["tam"] or 1.8) / 2 * mm
                pontos += [box(p.x - r, p.y - r, p.x + r, p.y + r) for p in c["_p"].geometry if p.within(self.quadro)]
        dentro = self.quadro.buffer(-1.0 * mm)
        for g, col, h, e in sorted(self.rot, key=lambda r: -r[2]):
            p = self._para(g); p = p[p.intersects(self.quadro)]
            t = self._tipo(p) if len(p) else None
            if t == "area": p = p.assign(_a=p.area).sort_values("_a", ascending=False)
            vistos = {}
            for _, l in p.iterrows():
                s = l[col]
                if s is None or (isinstance(s, float) and math.isnan(s)) or not str(s).strip(): continue
                s = str(s); geo = l.geometry.intersection(self.quadro)
                fixo = bool(l["_fixo"]) if "_fixo" in p.columns and l["_fixo"] == l["_fixo"] else False
                guia = (float(l["_ax"]), float(l["_ay"])) if "_ax" in p.columns and l["_ax"] == l["_ax"] else None
                if geo.is_empty: continue
                w, a = self._larg(s, h) * mm, h * mm
                if t == "ponto" and not e.get("marcador"):
                    lado = w / mm / 2 + 2.5
                    cand = [(geo.x + dx * mm, geo.y - a / 2 + dy * mm, "center") for dx, dy in ((0, 0), (0, 3), (0, -3), (0, 6), (0, -6), (lado, 0), (-lado, 0), (lado, 4), (-lado, 4), (lado, -4), (-lado, -4), (0, 9), (0, -9))]; rot = 0
                elif t == "ponto":
                    cand = [(geo.x + dx * mm, geo.y + dy * mm, ha) for dx, dy, ha in ((1.8, -h / 2, "left"), (-1.8, -h / 2, "right"), (0, 1.8, "center"), (0, -1.8 - h, "center"),
                            (1.6, 1.2, "left"), (1.6, -h - 1.2, "left"), (-1.6, 1.2, "right"), (-1.6, -h - 1.2, "right"), (3.5, -h / 2, "left"), (-3.5, -h / 2, "right"), (0, 3.6, "center"), (0, -3.6 - h, "center"))]; rot = 0
                elif t == "linha":
                    m = max(getattr(geo, "geoms", [geo]), key=lambda q: q.length)
                    if m.length < w * 1.3 or any(LineString([o, m.centroid]).length < 60 * mm for o in vistos.get(s, [])): continue
                    cand = []
                    for f in (.5, .3, .7):
                        A, B = m.interpolate(max(f * m.length - w / 2, 0)), m.interpolate(min(f * m.length + w / 2, m.length))
                        rr = math.degrees(math.atan2(B.y - A.y, B.x - A.x)); rr = (rr + 90) % 180 - 90
                        M = m.interpolate(f * m.length); cand.append((M.x, M.y, rr))
                else:
                    q = geo.representative_point(); cc = geo.centroid
                    cand = [(z.x, z.y - a / 2 + dy * mm, "center") for z in ((cc, q) if cc.within(geo) else (q,)) for dy in (0, 1.6 * h, -1.6 * h)]
                reserva = None
                for k in cand + [None]:
                    if k is None:                           # nenhuma posição livre da linha: usa a melhor que sobrou e avisa
                        if reserva is None: self.fora += 1; break
                        k = reserva; reserva = "usada"
                    if t == "linha":
                        X, Y, rot = k; off = np.array([-math.sin(math.radians(rot)), math.cos(math.radians(rot))]) * (h * .9 * mm)
                        from shapely.affinity import rotate
                        cx = rotate(box(X + off[0] - w / 2, Y + off[1] - a / 2, X + off[0] + w / 2, Y + off[1] + a / 2), rot)
                    else:
                        X, Y, ha = k; xa = X if ha == "left" else X - w if ha == "right" else X - w / 2
                        cx = box(xa, Y, xa + w, Y + a)
                    cx = cx.buffer(.45 * mm)
                    if not fixo:
                        if not cx.within(dentro) or any(cx.intersects(o) for o in ocup): continue
                        if t != "ponto" and any(cx.intersects(o) for o in pontos): continue
                        if t == "ponto" and sum(cx.intersects(o) for o in pontos) > (0): continue
                        if reserva != "usada" and any(cx.intersects(u) for go, u in destaque if not (t == "linha" and go is g)):
                            if reserva is None: reserva = k
                            continue
                        if reserva == "usada": self.sobre_linha.append(s)
                    if guia and t == "ponto":        # tracinho do rótulo até o ponto a que ele se refere
                        from shapely.ops import nearest_points
                        A_ = Point(guia); B_ = nearest_points(cx.buffer(-.1 * mm), A_)[0]; d_ = A_.distance(B_)
                        if d_ > 2.5 * mm:
                            f_ = 1.4 * mm / d_; xs = [A_.x + (B_.x - A_.x) * f_, B_.x]; ys = [A_.y + (B_.y - A_.y) * f_, B_.y]
                            ax.plot(xs, ys, color="white", lw=.75 * PT, zorder=48, solid_capstyle="round"); ax.plot(xs, ys, color="#1a1a1a", lw=.22 * PT, zorder=49, solid_capstyle="round")
                    if t == "ponto" and e.get("marcador") and s in vistos: self.repetidos.append(s)
                    ocup.append(cx); vistos.setdefault(s, []).append(l.geometry.centroid)
                    halo = [pe.withStroke(linewidth=(HALO + .4 if (reserva == "usada" or fixo) else HALO) * PT, foreground="white")]
                    cor = {"#2f7fb5": "#1f5f8b", "#5fa3cf": "#1f5f8b", "#a8713a": "#7d4f22"}.get(e.get("cor"), "#1a1a1a")
                    if t == "linha": self._t(X + off[0], Y + off[1], s, h, "center", "center", ax=ax, zorder=50, path_effects=halo, cor=cor, rot=rot, rotation_mode="anchor", style="italic" if cor == "#1f5f8b" else "normal")
                    else: self._t(X, Y, s, h, ha, "baseline", ax=ax, zorder=50, path_effects=halo, cor=cor)
                    break

    def salvar(self, base, dpi=200, metadado=None):
        """base.pdf, base.png, base.gpkg, base_metadados.xml/.txt, base_relatorio.txt.
        metadado: dict com resumo, categoria, status, responsavel, palavras_chave, restricao_uso... (referencias/mgb.md)"""
        os.makedirs(os.path.dirname(os.path.abspath(base)), exist_ok=True)
        self.ano = int(self.c.get("edicao") or date.today().year)
        guarda = list(self.avisos)
        self._ordena_legenda(); self.ori = self._orientacao(); guarda = list(dict.fromkeys(self.avisos))
        p = self._escolhe_folha()
        self.avisos = list(guarda)
        self._corpo(p)
        fora_notas = getattr(self, "notas_fora", None)
        if fora_notas:
            n = self.c.get("numero") or os.path.basename(base)
            with open(base + "_notas.txt", "w", encoding="utf-8") as f:
                f.write(f"NOTAS E FONTES DO MAPA {n}\n{self.titulo}\n" + (self.subtitulo or "") + "\n\n")
                f.write("Este documento acompanha o mapa " + str(n) + " e com ele forma peça única: mapa e notas não devem ser lidos separadamente.\n\n")
                for i, t in enumerate(fora_notas, 1): f.write(f"{i}. {t}\n\n")
            self.avisos.append(f"{len(fora_notas)} notas não couberam na folha e saíram em {os.path.basename(base)}_notas.txt; "
                               "a remissiva entrou no quadro de fontes e notas. Entregue os dois juntos")
        if self.fora: self.avisos.append(f"{self.fora} rótulos não couberam sem sobrepor e ficaram de fora")
        if getattr(self, "sobre_linha", None):
            self.avisos.append("rótulo em cima de linha de destaque, por falta de lugar livre: " + ", ".join(dict.fromkeys(self.sobre_linha)) + ". Mude o ponto do nome ou a altura do texto e gere de novo")
        if getattr(self, "repetidos", None):
            self.avisos.append("pontos diferentes com o mesmo rótulo: " + ", ".join(dict.fromkeys(self.repetidos)) + ". Acrescente o código ou um complemento ao nome, para o leitor não achar que é repetição")
        for c in self.camadas:
            if c.get("_n") == 0 and not c.get("junto"): self.avisos.append(f"camada '{c['nome']}' não tem nada dentro do quadro")
        def _invisivel(e):      # camada só de rótulo: não desenha traço nem preenchimento
            return (e.get("cor") in (None, "none") or not e.get("esp")) and e.get("preench") in (None, "none") and not e.get("marcador")
        mudas = [c["nome"] for c in self.camadas if c.get("sem_legenda") and c.get("_n") and not c.get("junto") and not _invisivel(c["e"])]
        if mudas: self.avisos.append("camadas desenhadas sem item de legenda: " + ", ".join(dict.fromkeys(mudas)) + ". Toda convenção usada deve constar da legenda; o que ficar de fora é escolha a declarar, não esquecimento")
        if not self._fontes(): self.avisos.append("nenhuma fonte informada: citar fonte e órgão produtor é obrigatório (Decreto 89.817, art. 19)")
        sem = list(dict.fromkeys(c["nome"] for c in self.camadas if not c.get("fonte") and not (c.get("e") and _invisivel(c["e"]))))
        if sem and self._fontes(): self.avisos.append("camadas sem fonte informada: " + ", ".join(sem))
        for k, r in (("empresa", "instituição"), ("autor", "elaboração"), ("numero", "número")):
            if not self.c.get(k): self.avisos.append(f"carimbo sem {r}: saiu como [PREENCHER]")
        if not self.c.get("responsavel_tecnico"): self.avisos.append("sem responsável técnico: obrigatório quando o mapa exigir ART")
        self.fig.savefig(base + ".pdf", metadata={"Title": self.titulo, "Author": self.c.get("autor") or "", "Creator": "mapa-tecnico"})
        self.fig.savefig(base + ".png", dpi=min(dpi, int(5000 / (max(self.W, self.H) / 25.4))))
        self._gpkg(base + ".gpkg")
        md_ok = self._metadado(base, metadado or {})
        return self._relatorio(base, md_ok)

    def _gpkg(self, p):
        if os.path.exists(p): os.remove(p)
        feito = set()
        def grava(g, nome):
            n = re.sub(r"[^a-z0-9]+", "_", metadados.re.sub(r"[̀-ͯ]", "", __import__("unicodedata").normalize("NFD", nome.lower()))).strip("_")[:50] or "camada"
            k = n; i = 2
            while k in feito: k = f"{n}_{i}"; i += 1
            feito.add(k); g = g.to_crs(4674)
            q = gpd.GeoSeries([self.quadro], crs=self.crs).to_crs(4674).total_bounds
            g = g.cx[q[0]:q[2], q[1]:q[3]].copy(); g.attrs = {}
            g = g.drop(columns=[c for c in g.columns if c.lower() == "fid"])
            if len(g): g.to_file(p, layer=k, driver="GPKG")
        juntos = {}
        for c in self.camadas:
            if c["g"] is None: continue
            if c.get("junto"):
                if id(c["junto"][0]) not in juntos: juntos[id(c["junto"][0])] = 1; grava(*c["junto"])
            elif len(c["g"]): grava(c["g"], c["nome"])

    def _metadado(self, base, m):
        o, s, l, n = gpd.GeoSeries([self.quadro], crs=self.crs).to_crs(4674).total_bounds
        fs = self._fontes()
        d = dict(titulo=self.titulo + (f" - {self.subtitulo}" if self.subtitulo else ""), data=self.c.get("data") or date.today(), escala=int(self.esc),
                 representacao=["vector"] + (["grid"] if any("raster" in c for c in self.camadas) else []), bbox=(o, s, l, n), fontes=fs,
                 sistemas_referencia=[("4674", "SIRGAS 2000"), (str(self.epsg), self.crs.name)], formatos=["PDF", "GeoPackage"],
                 linhagem="Mapa elaborado por compilação das fontes citadas, projetadas em " + self.crs.name + ". " + " ".join(self._notas_norma()[1:]),
                 resumo=f"{self.titulo}. Escala 1:{br(self.esc)}, {self.crs.name}. Conteúdo: " + ", ".join(dict.fromkeys(c["nome"] for c in self.camadas)) + ".",
                 responsavel=dict(organizacao=self.c.get("empresa"), individuo=self.c.get("autor"), papel="author") if (self.c.get("empresa") or self.c.get("autor")) else None)
        d.update(m)
        try: return metadados.gerar(d, base + "_metadados")
        except ValueError as e:
            self.avisos.append(f"METADADO NÃO GERADO: {e}"); return False

    def _relatorio(self, base, md_ok):
        x0, y0, x1, y1 = self.quadro.bounds; mx, my, mw, mh = self.pos
        L = [f"CONFERÊNCIA - {os.path.basename(base)}", f"Folha {self.formato} {self.orientacao}, {self.W} x {self.H} mm; quadro do mapa {mw:.1f} x {mh:.1f} mm",
             f"Posição da folha: {'deitada' if self.orientacao == 'paisagem' else 'em pé'}, {self.motivo}",
             f"Escala 1:{br(self.esc)}: {br(x1 - x0)} m no terreno / {mw:.1f} mm no papel = 1:{br((x1 - x0) / mw * 1000)}",
             f"Barra de escala: {br(self.barra[0])} m = {self.barra[1]:.2f} mm (esperado {self.barra[0] / self.esc * 1000:.2f})",
             f"Sistema {self.crs.name} (EPSG:{self.epsg}); fator de escala no centro {self.k:.6f}".replace("0.", "0,").replace("1.0", "1,0"),
             f"PEC de referência nesta escala (classe A): {br(.5 * self.esc / 1000, 1)} m; é a meta, não o resultado"]
        L += [f"Camada {c['nome']}: {c['_n']} feições no quadro" for c in self.camadas if "_n" in c]
        L.append("Metadado MGB 2.0: " + ("completo" if md_ok else "INCOMPLETO"))
        L += ["AVISO: " + a for a in dict.fromkeys(self.avisos)]
        s = "\n".join(L); open(base + "_relatorio.txt", "w", encoding="utf-8").write(s + "\n"); print(s)
        plt.close("all")
        return md_ok
