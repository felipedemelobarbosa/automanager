"""Carros de cada equipe: preços de chassis/motor e patrocínios por carro.

Na database os preços são POR CARRO (marcado com regras.precos_por_carro = true):
  chassis/motores   contrato.valor_por_corrida = preço de um carro numa corrida
  equipes           contrato do chassis/motor (atual e futuro), idem
  patrocinadores    valor_base e contrato.valor = valor de um carro
Um arquivo (ou save) antigo, sem a marca, tinha os preços da equipe inteira: ao ser carregado, os valores são
divididos pelo máximo de carros por equipe (regras.pilotos_principais_por_equipe) e a marca é gravada.

regras.cobranca_partes      "por_carro" (padrão): a equipe paga preço × carros que largaram (no mínimo 1);
                            "por_equipe": paga preço × máximo de carros por equipe, larguem quantos largarem.
                            O fornecedor recebe o mesmo valor.
regras.patrocinio_por       "equipe" (padrão, modo A): o patrocínio vale por carro e paga × carros que largaram
                            (no mínimo 1); "carro" (modo B): cada contrato é de um carro (contrato.carro = 1, 2...),
                            vale pelo carro e pelo piloto dele e só paga nas corridas em que esse carro larga.
regras.patrocinadores_por_carro   modo B: quantos patrocinadores cada carro pode ter (3).

Numeração dos carros: os pilotos titulares na ordem dos contratos (o mais antigo primeiro, a mesma ordem que decide
quem corre quando há mais titulares que carros). O patrocinador fica com o número do carro se o piloto sair.
"""

PATROCINADORES_POR_CARRO = 3


def maximo(categoria):
    """Máximo de carros por equipe (regras.pilotos_principais_por_equipe)."""
    try:
        return max(1, int((categoria.get("regras") or {}).get("pilotos_principais_por_equipe") or 2))
    except (TypeError, ValueError):
        return 2


def cobranca_por_carro(categoria):
    return ((categoria.get("regras") or {}).get("cobranca_partes") or "por_carro") != "por_equipe"


def patrocinio_por_carro(categoria):
    """Modo B: cada patrocinador é de um carro."""
    return ((categoria.get("regras") or {}).get("patrocinio_por") or "equipe") == "carro"


def limite_por_carro(categoria):
    try:
        return max(1, int((categoria.get("regras") or {}).get("patrocinadores_por_carro") or PATROCINADORES_POR_CARRO))
    except (TypeError, ValueError):
        return PATROCINADORES_POR_CARRO


# ---------------------------------------------------------------- carros da equipe
def pilotos_dos_carros(st, cid, eq):
    """Pilotos titulares na ordem dos carros (carro 1 = contrato mais antigo), até o máximo de carros."""
    from .state import pilotos_da_equipe
    pil = [p for p in pilotos_da_equipe(st, cid, eq["id"]) if p["contrato"].get("situacao") == "principal"]
    pil.sort(key=lambda p: p["contrato"].get("inicio_ano") or 0)
    return pil[:maximo(st["categorias"][cid]["categoria"])]


def piloto_do_carro(st, cid, eq, carro):
    pil = pilotos_dos_carros(st, cid, eq)
    return pil[carro - 1] if 1 <= carro <= len(pil) else None


def carros_previstos(st, cid, eq):
    """Carros que a equipe deve alinhar (titulares contratados, até o máximo; no mínimo 1)."""
    return max(1, len(pilotos_dos_carros(st, cid, eq)))


def carros_que_largaram(reg, eid):
    """Carros da equipe que largaram na corrida (abandonos contam; 'Não largou' não). None sem resultado."""
    if not reg or reg.get("resultado") is None:
        return None
    return sum(1 for l in reg["resultado"] if l.get("equipe") == eid
               and not str(l.get("status") or "").startswith("Não largou"))


def carros_na_corrida(st, cid, eq, reg=None):
    """Carros que contam numa corrida: os que largaram (sem resultado: os previstos), no mínimo 1."""
    n = carros_que_largaram(reg, eq["id"])
    return max(1, carros_previstos(st, cid, eq) if n is None else n)


def carros_cobrados(st, cid, eq, reg=None):
    """Por quantos carros a equipe paga chassis/motor: os da corrida (cobrança por carro) ou o máximo (por equipe).
    Sem `reg` (previsões, multas), os carros previstos."""
    cat = st["categorias"][cid]["categoria"]
    return carros_na_corrida(st, cid, eq, reg) if cobranca_por_carro(cat) else maximo(cat)


def lista_de_carros(st, cid, eq):
    """Modo B: números dos carros que podem ter patrocinador (1..carros previstos)."""
    return list(range(1, carros_previstos(st, cid, eq) + 1))


# ---------------------------------------------------------------- conversão de arquivos e saves antigos
def _dividir(d, chave, m, casas=-2):
    if isinstance(d, dict) and isinstance(d.get(chave), (int, float)) and d[chave]:
        v = round(d[chave] / m, casas)
        d[chave] = int(v) if float(v).is_integer() else v


def _partes_da_equipe(e, m):
    for parte in ("chassis", "motor", "chassis_futuro", "motor_futuro"):
        _dividir((e.get(parte) or {}).get("contrato"), "valor_por_corrida", m)


def _patrocinador(p, m):
    _dividir(p, "valor_base", m)
    _dividir(p.get("contrato"), "valor", m)


def converter_dados(d):
    """Arquivo da database sem regras.precos_por_carro: divide os preços pelo máximo de carros e marca o arquivo.
    Retorna o máximo de carros usado (0 se o arquivo já era por carro ou não tem categoria)."""
    cat = d.get("categoria")
    if not isinstance(cat, dict):
        return 0
    regras = cat.setdefault("regras", {})
    if regras.get("precos_por_carro"):
        return 0
    m = maximo(cat)
    if m > 1:
        for ent in (d.get("chassis") or []) + (d.get("motores") or []):
            _dividir(ent.get("contrato"), "valor_por_corrida", m)
        for e in d.get("equipes") or []:
            _partes_da_equipe(e, m)
        for p in d.get("patrocinadores") or []:
            _patrocinador(p, m)
    regras["precos_por_carro"] = True
    return m


def converter_estado(st):
    """Save antigo (preços por equipe): mesma conversão, categoria por categoria, incluindo ofertas pendentes.
    Retorna as categorias convertidas."""
    feitas = []
    for cid, c in st.get("categorias", {}).items():
        regras = c["categoria"].setdefault("regras", {})
        if regras.get("precos_por_carro"):
            continue
        m = maximo(c["categoria"])
        if m > 1:
            for ent in list(c.get("chassis", {}).values()) + list(c.get("motores", {}).values()):
                _dividir(ent.get("contrato"), "valor_por_corrida", m)
            for e in c.get("equipes", {}).values():
                _partes_da_equipe(e, m)
            for p in c.get("patrocinadores", {}).values():
                _patrocinador(p, m)
            for o in st.get("ofertas_patrocinio") or []:
                if o.get("categoria") == cid:
                    _dividir(o, "valor", m)
            for pr in (st.get("propostas_partes") or {}).values():
                if pr.get("categoria") == cid:
                    _dividir(pr, "valor_por_corrida", m)
        regras["precos_por_carro"] = True
        feitas.append(cid)
    return feitas


def distribuir_patrocinios(st, cid):
    """Modo B: contratos de patrocínio sem carro (database antiga ou troca de modo) vão para o carro da equipe com
    menos patrocinadores."""
    c = st["categorias"][cid]
    if not patrocinio_por_carro(c["categoria"]):
        return
    for pat in c["patrocinadores"].values():
        ct = pat.get("contrato")
        if not ct or ct.get("carro") or ct.get("equipe") not in c["equipes"]:
            continue
        eq = c["equipes"][ct["equipe"]]
        qtd = contar_por_carro(st, cid, eq)
        ct["carro"] = min(qtd, key=lambda k: (qtd[k], k))


def contar_por_carro(st, cid, eq, ofertas=True):
    """Modo B: {carro: patrocinadores (com contrato ou oferta pendente)} da equipe."""
    c = st["categorias"][cid]
    qtd = {k: 0 for k in lista_de_carros(st, cid, eq)}
    for pat in c["patrocinadores"].values():
        ct = pat.get("contrato")
        if ct and ct.get("equipe") == eq["id"] and ct.get("carro"):
            qtd[ct["carro"]] = qtd.get(ct["carro"], 0) + 1
    if ofertas:
        for o in st.get("ofertas_patrocinio") or []:
            if o.get("categoria") == cid and o.get("equipe") == eq["id"] and o.get("carro"):
                qtd[o["carro"]] = qtd.get(o["carro"], 0) + 1
    return qtd
