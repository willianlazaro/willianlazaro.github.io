# -*- coding: utf-8 -*-
"""metadados.py - metadados no Perfil MGB 2.0 (IBGE/DSG, 2021), codificados em XML ISO 19115-3.

    from metadados import gerar, conferir
    gerar(dados, "saida/mapa_metadados")        # .xml + .txt legível
    conferir("saida/mapa_metadados.xml")        # confere os elementos obrigatórios do Apêndice 1
Pela linha de comando: python metadados.py arquivo.xml [scn]
"""
import re, sys, uuid
from datetime import date, datetime
from lxml import etree

B = "http://standards.iso.org/iso/19115/-3/"
NS = {"mdb": B + "mdb/2.0", "cit": B + "cit/2.0", "mri": B + "mri/1.0", "mrs": B + "mrs/1.0", "mcc": B + "mcc/1.0",
      "gex": B + "gex/1.0", "lan": B + "lan/1.0", "gco": B + "gco/1.0", "mrl": B + "mrl/2.0", "mrd": B + "mrd/1.0",
      "mco": B + "mco/1.0", "mmi": B + "mmi/1.0", "gml": "http://www.opengis.net/gml/3.2",
      "xsi": "http://www.w3.org/2001/XMLSchema-instance"}
CAT = "http://standards.iso.org/iso/19115/resources/Codelists/cat/codelists.xml"
PERFIL = "Perfil MGB 2.0"

# Listas controladas do Perfil MGB 2.0: código -> termo em português
CATEGORIA = dict(farming="Agricultura e pecuária", biota="Biota", boundaries="Limites territoriais",
    climatologyMeteorologyAtmosphere="Climatologia e atmosfera", economy="Economia", elevation="Altimetria e batimetria",
    environment="Meio ambiente", geoscientificInformation="Informação geocientífica", health="Saúde",
    imageryBaseMapsEarthCover="Cartografia de referência e imageamento", intelligenceMilitary="Inteligência militar",
    inlandWaters="Águas interiores", location="Localização", oceans="Oceanos", planningCadastre="Planejamento e cadastro",
    society="Sociedade", structure="Edificação", transportation="Transportes", utilitiesCommunication="Serviços públicos e comunicação",
    extraTerrestrial="Extraterrestre", disaster="Desastres")
STATUS = dict(completed="Concluído", historicalArchive="Arquivo histórico", obsolete="Obsoleto", onGoing="Em andamento",
    planned="Planejado", required="Requerido", underDevelopment="Em desenvolvimento", superseded="Substituído")
REPRESENTACAO = dict(vector="Vetorial", grid="Matricial", textTable="Texto ou tabela", tin="Rede triangular irregular",
    stereoModel="Modelo estereoscópico", video="Vídeo")
PAPEL = dict(resourceProvider="Provedor", custodian="Detentor", owner="Proprietário", distributor="Distribuidor", originator="Criador",
    pointOfContact="Contato", processor="Processador", publisher="Editor", author="Autor", sponsor="Patrocinador", coAuthor="Coautor",
    collaborator="Colaborador", editor="Revisor", rightsHolder="Detentor dos direitos", contributor="Contribuidor", funder="Financiador")
TIPO_DATA = dict(creation="Criação", publication="Publicação", revision="Revisão", expiry="Expiração", nextUpdate="Próxima atualização",
    unavailable="Não disponível", deprecated="Descontinuado", distribution="Distribuição")
RESTRICAO = dict(copyright="Direitos autorais", patent="Patente", patentPending="Aguardando patente", trademark="Marca registrada",
    licence="Licença", intellectualPropertyRights="Direitos de propriedade intelectual", restricted="Restrito",
    otherRestrictions="Outras restrições", unrestricted="Sem restrições", licenceUnrestricted="Licença não restringida",
    licenceEndUser="Licença de usuário final", licenceDistributor="Licença de distribuição", private="Privado", confidential="Confidencial")
MANUTENCAO = dict(continual="Contínuo", daily="Diária", weekly="Semanal", fortnightly="Quinzenal", monthly="Mensal", quarterly="Trimestral",
    biannually="Bianual", annually="Anual", asNeeded="Conforme necessidade", irregular="Irregular", periodic="Periódica",
    biennially="Bienal", quinquenal="Quinquenal", bimestral="Bimestral")
ESCOPO = dict(dataset="Conjunto de dados", series="Série", document="Documento", nonGeographicDataset="Conjunto de dados não geográfico")


def _cod(lista, v, campo):
    if v in lista: return v
    for k, t in lista.items():
        if t.lower() == str(v).lower(): return k
    raise ValueError(f"{campo}: '{v}' não está na lista do Perfil MGB 2.0. Valores: " + ", ".join(f"{t} ({k})" for k, t in lista.items()))


def _iso(d):
    """aceita 2026-12-27, 27/12/2026, date"""
    if isinstance(d, (date, datetime)): return d.isoformat()[:10]
    m = re.fullmatch(r"(\d{2})/(\d{2})/(\d{4})", str(d).strip())
    s = f"{m[3]}-{m[2]}-{m[1]}" if m else str(d).strip()
    if re.fullmatch(r"\d{4}(-\d{2})?", s): return s
    date.fromisoformat(s)
    return s


class _X:
    def __init__(self, el): self.el = el
    def __call__(self, nome, texto=None, **at):
        p, n = nome.split(":")
        e = etree.SubElement(self.el, f"{{{NS[p]}}}{n}", at)
        if texto is not None: e.text = str(texto)
        return _X(e)
    def txt(self, nome, v): return self(nome)("gco:CharacterString", v)
    def lista(self, nome, tipo, cod, termo=None):
        n = tipo.split(":")[1]
        return self(nome)(tipo, termo or cod, codeList=f"{CAT}#{n}", codeListValue=cod)


def _citacao(x, titulo, datas=(), edicao=None, produtor=None, link=None):
    c = x("cit:CI_Citation")
    c.txt("cit:title", titulo)
    for d, t in datas: _data(c("cit:date"), d, t)
    if edicao: c.txt("cit:edition", edicao)
    if produtor: _resp(c("cit:citedResponsibleParty"), dict(organizacao=produtor, papel="originator"))
    if link: c("cit:onlineResource")("cit:CI_OnlineResource").txt("cit:linkage", link)
    return c


def _data(x, d, t):
    dd = x("cit:CI_Date"); v = _iso(d)
    dd("cit:date")("gco:Date", v)
    dd.lista("cit:dateType", "cit:CI_DateTypeCode", _cod(TIPO_DATA, t, "tipo da data"), TIPO_DATA[_cod(TIPO_DATA, t, "")])


def _resp(x, r):
    papel = _cod(PAPEL, r.get("papel", "pointOfContact"), "papel")
    c = x("cit:CI_Responsibility")
    c.lista("cit:role", "cit:CI_RoleCode", papel, PAPEL[papel])
    def contato(p):
        if r.get("email") or r.get("site"):
            k = p("cit:contactInfo")("cit:CI_Contact")
            if r.get("email"): k("cit:address")("cit:CI_Address").txt("cit:electronicMailAddress", r["email"])
            if r.get("site"): k("cit:onlineResource")("cit:CI_OnlineResource").txt("cit:linkage", r["site"])
    if r.get("organizacao"):
        o = c("cit:party")("cit:CI_Organisation"); o.txt("cit:name", r["organizacao"]); contato(o)
        if r.get("individuo"): o("cit:individual")("cit:CI_Individual").txt("cit:name", r["individuo"])
    else:
        o = c("cit:party")("cit:CI_Individual"); o.txt("cit:name", r["individuo"]); contato(o)


def _locale(x, idioma="por", pais="BRA"):
    l = x("lan:PT_Locale")
    l.lista("lan:language", "lan:LanguageCode", idioma, "Português" if idioma == "por" else idioma)
    l.lista("lan:country", "lan:CountryCode", pais, "Brasil" if pais == "BRA" else pais)
    l.lista("lan:characterEncoding", "lan:MD_CharacterSetCode", "utf8", "UTF-8")


def gerar(d, base):
    """d: dicionário (ver referencias/mgb.md). Campo obrigatório ausente interrompe com a lista do que falta."""
    d = dict(d)
    escopo = _cod(ESCOPO, d.get("escopo", "dataset"), "escopo")
    geo = escopo in ("dataset", "series")
    falta = [n for k, n in (("titulo", "título"), ("data", "data do recurso"), ("resumo", "resumo"), ("status", "status"),
             ("responsavel", "responsável pelo recurso")) if not d.get(k)]
    r = d.get("responsavel") or {}
    if d.get("responsavel") and not (r.get("organizacao") or r.get("individuo")): falta.append("nome do responsável")
    if geo: falta += [n for k, n in (("representacao", "tipo de representação espacial"), ("categoria", "categoria temática"), ("bbox", "extensão (bbox)")) if not d.get(k)]
    if d.get("scn") and not (d.get("escala") or d.get("resolucao_m")): falta.append("resolução espacial (obrigatória para o SCN)")
    if falta: raise ValueError("metadados MGB 2.0 incompletos, faltam: " + ", ".join(falta))
    lst = lambda v: v if isinstance(v, (list, tuple)) else [v]
    raiz = etree.Element(f"{{{NS['mdb']}}}MD_Metadata", nsmap=NS)
    raiz.set(f"{{{NS['xsi']}}}schemaLocation", f"{NS['mdb']} https://schemas.isotc211.org/19115/-3/mdb/2.0/mdb.xsd")
    x = _X(raiz)
    ident = d.get("identificador") or str(uuid.uuid4())
    x("mdb:metadataIdentifier")("mcc:MD_Identifier").txt("mcc:code", ident)
    _locale(x("mdb:defaultLocale"))
    e = x("mdb:metadataScope")("mdb:MD_MetadataScope"); e.lista("mdb:resourceScope", "mcc:MD_ScopeCode", escopo, ESCOPO[escopo])
    if escopo not in ("dataset",): e.txt("mdb:name", ESCOPO[escopo])
    _resp(x("mdb:contact"), {**(d.get("responsavel_metadado") or r), "papel": (d.get("responsavel_metadado") or {}).get("papel", "pointOfContact")})
    _data(x("mdb:dateInfo"), d.get("data_metadado") or date.today(), "creation")
    _citacao(x("mdb:metadataStandard"), "ISO 19115-1:2014")
    _citacao(x("mdb:metadataProfile"), PERFIL)
    for epsg, nome in d.get("sistemas_referencia") or [("4674", "SIRGAS 2000")]:
        i = x("mdb:referenceSystemInfo")("mrs:MD_ReferenceSystem")("mrs:referenceSystemIdentifier")("mcc:MD_Identifier")
        i.txt("mcc:code", str(epsg)); i.txt("mcc:codeSpace", "EPSG"); i.txt("mcc:description", nome)
    q = x("mdb:identificationInfo")("mri:MD_DataIdentification")
    _citacao(q("mri:citation"), d["titulo"], [(d["data"], d.get("tipo_data", "creation"))], d.get("edicao"))
    q.txt("mri:abstract", d["resumo"])
    if d.get("proposito"): q.txt("mri:purpose", d["proposito"])
    st = _cod(STATUS, d["status"], "status"); q.lista("mri:status", "mcc:MD_ProgressCode", st, STATUS[st])
    _resp(q("mri:pointOfContact"), {"papel": "author", **r})
    for v in lst(d.get("representacao") or []):
        c = _cod(REPRESENTACAO, v, "representação espacial"); q.lista("mri:spatialRepresentationType", "mcc:MD_SpatialRepresentationTypeCode", c, REPRESENTACAO[c])
    if d.get("escala"):
        q("mri:spatialResolution")("mri:MD_Resolution")("mri:equivalentScale")("mri:MD_RepresentativeFraction")("mri:denominator")("gco:Integer", int(d["escala"]))
    elif d.get("resolucao_m"):
        q("mri:spatialResolution")("mri:MD_Resolution")("mri:distance")("gco:Distance", d["resolucao_m"], uom="m")
    for v in lst(d.get("categoria") or []):
        q("mri:topicCategory")("mri:MD_TopicCategoryCode", _cod(CATEGORIA, v, "categoria temática"))
    if d.get("bbox"):
        o, s, l, n = [float(v) for v in d["bbox"]]
        if not (-180 <= o <= l <= 180 and -90 <= s <= n <= 90): raise ValueError(f"bbox inválido {d['bbox']}: use (oeste, sul, leste, norte) em graus")
        ex = q("mri:extent")("gex:EX_Extent")
        if d.get("area_descricao"): ex.txt("gex:description", d["area_descricao"])
        b = ex("gex:geographicElement")("gex:EX_GeographicBoundingBox")
        for t, v in (("westBoundLongitude", o), ("eastBoundLongitude", l), ("southBoundLatitude", s), ("northBoundLatitude", n)):
            b(f"gex:{t}")("gco:Decimal", f"{v:.6f}")
    if d.get("manutencao"):
        c = _cod(MANUTENCAO, d["manutencao"], "manutenção")
        q("mri:resourceMaintenance")("mmi:MD_MaintenanceInformation").lista("mmi:maintenanceAndUpdateFrequency", "mmi:MD_MaintenanceFrequencyCode", c, MANUTENCAO[c])
    if d.get("palavras_chave"):
        k = q("mri:descriptiveKeywords")("mri:MD_Keywords")
        for p in d["palavras_chave"]: k.txt("mri:keyword", p)
    if d.get("restricao_uso"):
        c = _cod(RESTRICAO, d["restricao_uso"], "restrição de uso")
        k = q("mri:resourceConstraints")("mco:MD_LegalConstraints")
        k.lista("mco:useConstraints", "mco:MD_RestrictionCode", c, RESTRICAO[c])
        if d.get("restricao_texto"): k.txt("mco:otherConstraints", d["restricao_texto"])
    _locale(q("mri:defaultLocale"))
    if d.get("informacao_suplementar"): q.txt("mri:supplementalInformation", d["informacao_suplementar"])
    if d.get("formatos"):
        k = x("mdb:distributionInfo")("mrd:MD_Distribution")
        for f in d["formatos"]:
            _citacao(k("mrd:distributionFormat")("mrd:MD_Format")("mrd:formatSpecificationCitation"), f)
        if d.get("link"):
            k("mrd:transferOptions")("mrd:MD_DigitalTransferOptions")("mrd:onLine")("cit:CI_OnlineResource").txt("cit:linkage", d["link"])
    if d.get("linhagem") or d.get("fontes"):
        k = x("mdb:resourceLineage")("mrl:LI_Lineage")
        if d.get("linhagem"): k.txt("mrl:statement", d["linhagem"])
        for f in d.get("fontes") or []:
            s = k("mrl:source")("mrl:LI_Source")
            if f.get("escala"):
                s("mrl:sourceSpatialResolution")("mri:MD_Resolution")("mri:equivalentScale")("mri:MD_RepresentativeFraction")("mri:denominator")("gco:Integer", int(f["escala"]))
            _citacao(s("mrl:sourceCitation"), f["titulo"], [(f["ano"], "publication")] if f.get("ano") else (), None, f.get("produtor"), f.get("url"))
    etree.indent(raiz)
    etree.ElementTree(raiz).write(base + ".xml", encoding="UTF-8", xml_declaration=True)
    ls = conferir(base + ".xml", scn=bool(d.get("scn")), mostrar=False)
    with open(base + ".txt", "w", encoding="utf-8") as f: f.write("\n".join(ls[1]) + "\n")
    return ls[0]


# Apêndice 1 do Perfil MGB 2.0 (Quadros 84, 85 e 86). "." = irmão na mesma estrutura
_R, _I = "/mdb:MD_Metadata/", "/mdb:MD_Metadata/mdb:identificationInfo/*/"
QUADRO84 = [("Identificador do metadado", _R + "mdb:metadataIdentifier/*/mcc:code"), ("Idioma do metadado", _R + "mdb:defaultLocale/*/lan:language/*/@codeListValue"),
    ("Código de caracteres do metadado", _R + "mdb:defaultLocale/*/lan:characterEncoding/*/@codeListValue"), ("Escopo do recurso", _R + "mdb:metadataScope/*/mdb:resourceScope/*/@codeListValue"),
    ("Papel do responsável pelo metadado", _R + "mdb:contact/*/cit:role/*/@codeListValue"), ("Nome do responsável pelo metadado", _R + "mdb:contact/*/cit:party/*/cit:name"),
    ("Data do metadado", _R + "mdb:dateInfo/*/cit:date"), ("Tipo da data do metadado", _R + "mdb:dateInfo/*/cit:dateType/*/@codeListValue"),
    ("Perfil de metadados", _R + "mdb:metadataProfile/*/cit:title"), ("Título do recurso", _I + "mri:citation/*/cit:title"),
    ("Data do recurso", _I + "mri:citation/*/cit:date/*/cit:date"), ("Tipo da data do recurso", _I + "mri:citation/*/cit:date/*/cit:dateType/*/@codeListValue"),
    ("Resumo", _I + "mri:abstract"), ("Status", _I + "mri:status/*/@codeListValue"), ("Nome do responsável pelo recurso", _I + "mri:pointOfContact/*/cit:party/*/cit:name")]
QUADRO85 = [("Tipo de representação espacial", _I + "mri:spatialRepresentationType/*/@codeListValue"), ("Categoria temática", _I + "mri:topicCategory/*"),
    ("Extensão", _I + "mri:extent/*/*[self::gex:geographicElement or self::gex:description or self::gex:temporalElement or self::gex:verticalElement]"),
    ("Idioma do recurso", _I + "mri:defaultLocale/*/lan:language/*/@codeListValue"), ("Código de caracteres do recurso", _I + "mri:defaultLocale/*/lan:characterEncoding/*/@codeListValue")]
QUADRO86 = [("Resolução espacial", _I + "mri:spatialResolution/*")]


def conferir(xml, scn=False, mostrar=True):
    """Confere, no XML pronto, cada elemento obrigatório. Devolve (ok, linhas)."""
    t = etree.parse(xml)
    v = lambda p: [(" ".join("".join(a.itertext()).split()) if hasattr(a, "itertext") else str(a)).strip() for a in t.xpath(p, namespaces=NS)]
    escopo = (v(QUADRO84[3][1]) or [""])[0]
    geo = escopo in ("dataset", "series")
    L, ok = [f"METADADOS - {PERFIL} (IBGE/DSG, 2021; ISO 19115-1:2014)", "", "ELEMENTOS OBRIGATÓRIOS"], True
    regras = QUADRO84 + (QUADRO85 if geo else []) + (QUADRO86 if scn else [])
    termos = {}
    for l in (CATEGORIA, STATUS, REPRESENTACAO, PAPEL, TIPO_DATA, ESCOPO): termos.update(l)
    for n, p in regras:
        q = [a for a in v(p) if a]
        ok &= bool(q)
        val = "; ".join(f"{termos[a]} ({a})" if a in termos and n not in ("Título do recurso",) else a for a in dict.fromkeys(q))
        L.append(f"[{'ok' if q else 'FALTA'}] {n}: {val}")
    if (v(QUADRO84[8][1]) or [""])[0] != PERFIL:
        ok = False; L.append(f"[FALTA] o perfil deve ser exatamente '{PERFIL}'")
    extra = [("Sistema de referência", _R + "mdb:referenceSystemInfo//mcc:MD_Identifier"), ("Escala (denominador)", _I + "mri:spatialResolution//mri:denominator"),
             ("Extensão O, L, S, N", _I + "mri:extent//gex:EX_GeographicBoundingBox/*"), ("Palavras-chave", _I + "mri:descriptiveKeywords//mri:keyword"),
             ("Restrição de uso", _I + "mri:resourceConstraints//mco:useConstraints"), ("Linhagem", _R + "mdb:resourceLineage/*/mrl:statement"),
             ("Fontes", _R + "mdb:resourceLineage//mrl:sourceCitation/*/cit:title"), ("Informação suplementar", _I + "mri:supplementalInformation")]
    L += ["", "DEMAIS ELEMENTOS"] + [f"{n}: {'; '.join(v(p))}" for n, p in extra if v(p)]
    L += ["", f"Resultado: {'todos os ' + str(len(regras)) + ' elementos obrigatórios presentes' if ok else 'INCOMPLETO'}"
          + f" (Apêndice 1, Quadro {'86' if scn else '85' if geo else '84'})"]
    if mostrar: print("\n".join(L))
    return ok, L


if __name__ == "__main__":
    sys.exit(0 if conferir(sys.argv[1], scn=len(sys.argv) > 2 and sys.argv[2].lower() == "scn")[0] else 1)
