"""Estrutura (instalações) das equipes: o campo `recursos` (0-100) da database passa a evoluir.

Vale nos jogos criados a partir desta versão (st["estrutura_evolui"]); configuração em
categoria["estrutura"] (todos opcionais, padrões entre parênteses):
  ativa                  liga/desliga a evolução na categoria (true)
  custo_ponto            custo de +1 ponto até o nível 50, em fração do orçamento médio (0.015); acima de 50 o
                         ponto fica mais caro: × (1 + ((nível - 50) / 25)²) – ~3,7% no nível 80
  max_por_temporada      pontos que se podem construir numa temporada (8)
  manutencao             custo anual da manutenção por ponto de estrutura, em fração do orçamento médio (0.0006:
                         nível 50 = 3% do orçamento por temporada, nível 90 = 5,4%)
  desgaste_min / desgaste_max   pontos perdidos na virada sem manutenção: do mínimo (nível até 50) ao máximo (nível
                         90 ou mais), proporcional às semanas sem manutenção (1 / 3)
  nivel_equipe_nova      estrutura das equipes criadas durante o jogo (35)

- Obra: o jogador (ou a IA) encomenda pontos; o custo é pago em parcelas semanais até o fim da temporada e os pontos
  ficam prontos na virada.
- Manutenção: paga toda semana (ligada por padrão); sem ela, a estrutura se desgasta na virada.
- IA: mira o nível que corresponde à sua posição no orçamento da categoria, usando os próprios níveis da database
  (a equipe mais rica mira o maior nível da database, e assim por diante) – a média da categoria fica perto da
  database. Abaixo da meta, constrói metade da distância por temporada (até 12% da sobra prevista + 20% do caixa
  acima da reserva); acima da meta, deixa de pagar a manutenção e desce aos poucos.
- Efeitos no desenvolvimento (desenvolvimento.py), centrados na média da database da categoria (m): perda da
  manutenção do carro × (1,3 − 0,6 × (estrutura − m + 50)/100) e projeto novo com (estrutura − m) / 10 pontos a
  mais em cada atributo. Assim a categoria como um todo fica no nível de carro da database (calibração).
"""
from .state import noticia

PADRAO = {"ativa": True, "custo_ponto": 0.015, "max_por_temporada": 8, "manutencao": 0.0006,
          "desgaste_min": 1, "desgaste_max": 3, "nivel_equipe_nova": 35}
SEMANAS = 52


def cfg(categoria):
    return dict(PADRAO, **(categoria.get("estrutura") or {}))


def ativa(st, cid):
    return bool(st.get("estrutura_evolui")) and bool(cfg(st["categorias"][cid]["categoria"])["ativa"])


def nivel(eq):
    return int(eq.get("recursos", 50))


def media_base(st, cid):
    """Média da estrutura das equipes na database (o ponto neutro dos efeitos na categoria)."""
    base = st["categorias"][cid].get("estrutura_niveis")
    return sum(base) / len(base) if base else 50.0


def fator(st, cid, eq):
    """Nível usado nos efeitos, centrado na média da database da categoria (que vale como 50): equipes acima da
    média ganham, abaixo perdem, e a categoria como um todo fica no nível da database. 50 = neutro quando a
    evolução está desligada."""
    if not eq or not ativa(st, cid):
        return 50
    return max(0.0, min(100.0, nivel(eq) - media_base(st, cid) + 50))


def dados(eq):
    return eq.setdefault("estrutura", {"manutencao": True, "semanas_pagas": 0, "obra": None, "hist": {}})


def _orc(st, cid):
    return st["categorias"][cid]["categoria"]["regras"]["orcamento_medio"]


# ---------------------------------------------------------------- custos
def custo_ponto(st, cid, n):
    """Custo para ir do nível n para n + 1."""
    c = cfg(st["categorias"][cid]["categoria"])
    acima = max(0, n + 1 - 50)
    return _orc(st, cid) * c["custo_ponto"] * (1 + (acima / 25) ** 2)


def custo_obra(st, cid, de, pontos):
    return sum(custo_ponto(st, cid, n) for n in range(int(de), int(de) + int(pontos)))


def manutencao_anual(st, cid, eq):
    return _orc(st, cid) * cfg(st["categorias"][cid]["categoria"])["manutencao"] * nivel(eq)


def desgaste(st, cid, n):
    c = cfg(st["categorias"][cid]["categoria"])
    frac = min(1.0, max(0.0, (n - 50) / 40))
    return c["desgaste_min"] + (c["desgaste_max"] - c["desgaste_min"]) * frac


def obra(st, eq):
    o = dados(eq).get("obra")
    return o if o and o.get("ano") == st["ano"] else None


def pontos_disponiveis(st, cid, eq):
    o = obra(st, eq)
    feitos = o["pontos"] if o else 0
    return max(0, min(cfg(st["categorias"][cid]["categoria"])["max_por_temporada"] - feitos, 100 - nivel(eq) - feitos))


# ---------------------------------------------------------------- decisões
def encomendar(st, cid, eq, pontos):
    """Encomenda `pontos` de estrutura (prontos na virada; pagos em parcelas até o fim da temporada)."""
    if not ativa(st, cid):
        return "A evolução da estrutura está desligada nesta categoria."
    pontos = int(pontos)
    if pontos <= 0:
        return "Escolha quantos pontos construir."
    if pontos > pontos_disponiveis(st, cid, eq):
        return f"No máximo {pontos_disponiveis(st, cid, eq)} ponto(s) a mais nesta temporada."
    o = obra(st, eq)
    de = nivel(eq) + (o["pontos"] if o else 0)
    custo = custo_obra(st, cid, de, pontos)
    if o:
        o["pontos"] += pontos
        o["custo"] += custo
    else:
        dados(eq)["obra"] = {"ano": st["ano"], "pontos": pontos, "custo": custo, "pago": 0.0}
    return None


def definir_manutencao(st, cid, eq, pagar):
    if not ativa(st, cid):
        return "A evolução da estrutura está desligada nesta categoria."
    dados(eq)["manutencao"] = bool(pagar)
    return None


# ---------------------------------------------------------------- IA
def iniciar(st):
    """Novo jogo: guarda os níveis da database de cada categoria (do maior para o menor) – as metas da IA."""
    st["estrutura_evolui"] = True
    for c in st["categorias"].values():
        c["estrutura_niveis"] = sorted((nivel(e) for e in c["equipes"].values() if e.get("ativa")), reverse=True)


def meta(st, cid, eq):
    """Nível que a equipe da IA busca: o da database na posição do orçamento dela."""
    from . import economia
    c = st["categorias"][cid]
    base = c.get("estrutura_niveis") or sorted((nivel(e) for e in c["equipes"].values() if e.get("ativa")),
                                                reverse=True)
    eqs = [e for e in c["equipes"].values() if e.get("ativa")]
    forca = {e["id"]: economia.receita_prevista(st, cid, e) - economia.despesas_fixas_previstas(st, cid, e)
             + 0.5 * e["financas"]["caixa"] for e in eqs}
    rank = sorted(forca, key=lambda k: -forca[k]).index(eq["id"]) if eq["id"] in forca else len(base) - 1
    return base[min(rank, len(base) - 1)] if base else 50


def _decidir_ia(st, cid, eq):
    from . import economia
    alvo = meta(st, cid, eq)
    n = nivel(eq)
    ec = economia.cfg(st, cid)
    reserva = _orc(st, cid) * ec["reserva_minima"]
    caixa = eq["financas"]["caixa"]
    dados(eq)["manutencao"] = n <= alvo and caixa > 0          # acima da meta: deixa desgastar
    if n >= alvo or caixa <= reserva:
        return
    sobra = max(0.0, economia.receita_prevista(st, cid, eq) - economia.despesas_fixas_previstas(st, cid, eq))
    verba = 0.12 * sobra + 0.2 * max(0.0, caixa - reserva)
    pontos = min(-(-(alvo - n) // 2), pontos_disponiveis(st, cid, eq))   # metade da distância por temporada
    while pontos > 0 and custo_obra(st, cid, n, pontos) > verba:
        pontos -= 1
    if pontos > 0:
        encomendar(st, cid, eq, pontos)


# ---------------------------------------------------------------- semana e virada
def semanal(st):
    """Toda semana: decisões da IA (semana 1), manutenção e parcelas das obras."""
    from . import state
    humanas = state.humanas(st)
    for cid, c in st["categorias"].items():
        if not ativa(st, cid):
            continue
        for eq in c["equipes"].values():
            if not eq.get("ativa"):
                continue
            d = dados(eq)
            if (cid, eq["id"]) not in humanas and d.get("decidido") != st["ano"]:
                _decidir_ia(st, cid, eq)
                d["decidido"] = st["ano"]
            pagar = 0.0
            if d.get("manutencao", True):
                pagar += manutencao_anual(st, cid, eq) / SEMANAS
                d["semanas_pagas"] = d.get("semanas_pagas", 0) + 1
            o = obra(st, eq)
            if o and o["pago"] < o["custo"]:
                parcela = (o["custo"] - o["pago"]) / max(1, SEMANAS + 1 - st["semana"])
                o["pago"] += parcela
                pagar += parcela
            if pagar:
                eq["financas"]["caixa"] -= pagar
                desp = eq["financas"]["ano"]["despesas"]
                desp["estrutura"] = desp.get("estrutura", 0.0) + pagar


def virada(st, ano_ant):
    """Virada da temporada: desgaste (semanas sem manutenção), obras prontas, histórico e notícias."""
    for cid, c in st["categorias"].items():
        if not ativa(st, cid):
            continue
        for eq in c["equipes"].values():
            d = dados(eq)
            n0 = nivel(eq)
            sem_manut = max(0, SEMANAS - d.get("semanas_pagas", 0)) / SEMANAS
            perda = round(desgaste(st, cid, n0) * sem_manut) if eq.get("ativa") else 0
            o = d.get("obra")
            ganho = o["pontos"] if o and o.get("ano") == ano_ant else 0
            if o and o.get("ano") == ano_ant and o["pago"] < o["custo"]:      # o que faltou pagar vence agora
                eq["financas"]["caixa"] -= o["custo"] - o["pago"]
            n1 = max(0, min(100, n0 - perda + ganho))
            eq["recursos"] = n1
            d["hist"][str(ano_ant)] = n0
            d["obra"] = None
            d["semanas_pagas"] = 0
            if not eq.get("ativa") or n1 == n0:
                continue
            if ganho and n1 > n0:
                noticia(st, f"{eq['nome']} inaugura obras nas instalações: estrutura {n0} → {n1}.", cid, "equipe")
            elif n1 < n0:
                noticia(st, f"{eq['nome']}: sem manutenção, a estrutura cai de {n0} para {n1}.", cid, "equipe")
