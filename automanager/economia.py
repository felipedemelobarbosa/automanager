"""Economia das equipes: orçamento planejado do PC, empréstimos com juros e falência.

Configuração em categoria["financas"] (valores padrão entre parênteses):
  reserva_minima          fração do orçamento médio que o PC tenta manter em caixa (0.15)
  uso_do_excedente        fração do caixa acima da reserva que o PC investe por temporada (0.33 ≈ o excedente
                          gasto ao longo de umas 3 temporadas)
  juros_anual             juros dos empréstimos (0.08)
  limite_emprestimo       teto da dívida = fator × orçamento médio × (0.5 + recursos/100) (0.5)
  prazo_temporadas        prazo padrão dos empréstimos, em temporadas (3)
  semanas_para_falencia   semanas seguidas com caixa negativo e sem crédito até a falência (8)
"""
from . import campeonato
from .state import noticia, lancar, pilotos_da_equipe, eh_humana, quem
from .util import dinheiro

PADRAO = {"reserva_minima": 0.15, "uso_do_excedente": 0.33, "juros_anual": 0.08, "limite_emprestimo": 0.5,
          "prazo_temporadas": 3, "semanas_para_falencia": 8}


def cfg(st, cid):
    return dict(PADRAO, **(st["categorias"][cid]["categoria"].get("financas") or {}))


def corridas(st, cid):
    c = st["categorias"][cid]
    return max(1, sum(1 for e in c["calendario"] if e.get("ativo") and e["especie"] == "corrida"))


# ---------------------------------------------------------------- previsão
def tv_ativa(st, categoria):
    """Há renda de TV nesta temporada? (regras.renda_tv.ativa e, se houver, a partir de ano_inicio)."""
    tv = categoria["regras"].get("renda_tv") or {}
    return bool(tv.get("ativa")) and st["ano"] >= int(tv.get("ano_inicio") or 0)


def fator_tv(st, cid, eid):
    """Fator da renda de TV pela classificação FINAL de equipes da temporada anterior (como a divisão de prêmios
    da F1). Sem temporada anterior (1º ano do jogo): 1,0 para todas. Equipe que não estava na classificação
    (equipe nova): o fator do último lugar."""
    tv = st["categorias"][cid]["categoria"]["regras"].get("renda_tv") or {}
    fatores = tv.get("fator_por_posicao_campeonato") or []
    ant = (st.get("temporadas", {}).get(str(st["ano"] - 1), {}).get(cid, {}).get("final") or {}).get("equipes")
    if not fatores or not ant:
        return 1.0
    pos = next((i for i, e in enumerate(ant, 1) if e["id"] == eid), None)
    return fatores[min(pos, len(fatores)) - 1] if pos else fatores[-1]


def premios_corrida(categoria):
    """regras.premios_corrida: {ativa, vitoria, podio, por_ponto} (valores por corrida) ou None."""
    p = categoria["regras"].get("premios_corrida") or {}
    return p if p.get("ativa") else None


def premio_total_por_corrida(categoria):
    """Quanto a categoria paga, somando todas as equipes, numa corrida (para as previsões)."""
    p = premios_corrida(categoria)
    if not p:
        return 0.0
    pts = categoria["pontuacao"]
    total_pts = sum(pts.get("posicoes") or []) + (pts.get("volta_mais_rapida") or 0) + (pts.get("pole") or 0)
    return (p.get("vitoria") or 0) + 3 * (p.get("podio") or 0) + total_pts * (p.get("por_ponto") or 0)


def pagar_premios(st, cid, reg):
    """Prêmios de uma corrida para as equipes: vitória (1º), pódio (1º a 3º, cada carro) e por ponto marcado."""
    c = st["categorias"][cid]
    p = premios_corrida(c["categoria"])
    if not p or not reg or reg.get("cancelada"):
        return
    for l in reg.get("resultado") or []:
        eq = c["equipes"].get(l.get("equipe"))
        if not eq:
            continue
        valor = (l.get("pontos") or 0) * (p.get("por_ponto") or 0)
        if l.get("pos") == 1:
            valor += p.get("vitoria") or 0
        if l.get("pos") and l["pos"] <= 3:
            valor += p.get("podio") or 0
        if valor:
            lancar(eq, "receitas", "premios", valor)


def premio_por_carro(st, cid):
    """Prêmio médio de um carro numa corrida: o total que a categoria paga por corrida ÷ carros previstos de todas
    as equipes ativas."""
    from . import carros
    c = st["categorias"][cid]
    total_carros = sum(carros.carros_previstos(st, cid, e) for e in c["equipes"].values() if e.get("ativa")) or 1
    return premio_total_por_corrida(c["categoria"]) / total_carros


def receita_prevista(st, cid, eq):
    """Receita esperada na temporada: TV (pela classificação final do ano anterior) + prêmios de corrida (a média
    por carro × carros previstos da equipe) + venda de chassis/motor a clientes + patrocínios."""
    from . import carros
    c = st["categorias"][cid]
    regras = c["categoria"]["regras"]
    n = corridas(st, cid)
    total = 0.0
    tv = regras.get("renda_tv") or {}
    if tv_ativa(st, c["categoria"]):
        total += tv.get("valor_medio_por_equipe", 0) * fator_tv(st, cid, eq["id"])
    meus = carros.carros_previstos(st, cid, eq)
    total += premio_por_carro(st, cid) * meus * n
    from .state import dono_da_parte
    for outra in c["equipes"].values():                   # venda de chassis/motor a clientes (por carro deles)
        if outra.get("ativa") and outra["id"] != eq["id"]:
            for parte in ("chassis", "motor"):
                d = dono_da_parte(st, cid, outra, parte)
                if d and d["id"] == eq["id"]:
                    total += ((outra.get(parte) or {}).get("contrato") or {}).get("valor_por_corrida", 0) * n \
                        * carros.carros_cobrados(st, cid, outra)
    por_carro = carros.patrocinio_por_carro(c["categoria"])
    for pat in c["patrocinadores"].values():
        ct = pat.get("contrato")
        if pat.get("ativo") and ct and ct.get("equipe") == eq["id"]:
            if por_carro:
                if (ct.get("carro") or 1) > meus:
                    continue                              # modo B: carro que a equipe não deve alinhar
                mult = 1
            else:
                mult = meus                               # modo A: valor por carro × carros
            if ct.get("pagamento") == "por_corrida":
                total += ct["valor"] * (min(n, ct["duracao"]) if ct.get("unidade") == "corridas" else n) * mult
            else:
                total += ct["valor"] * mult
    return total


def despesas_fixas_previstas(st, cid, eq):
    from . import carros
    n = corridas(st, cid)
    total = sum(p["contrato"].get("valor_por_corrida", 0) for p in pilotos_da_equipe(st, cid, eq["id"])) * n
    cobrados = carros.carros_cobrados(st, cid, eq)
    for parte in ("chassis", "motor"):
        info = eq.get(parte) or {}
        if info.get("origem") not in (None, "proprio") and info.get("contrato"):
            total += info["contrato"].get("valor_por_corrida", 0) * n * cobrados
    total += sum(e["parcela"] for e in eq.get("emprestimos", [])) * n
    from . import estrutura
    if estrutura.ativa(st, cid) and (eq.get("estrutura") or {}).get("manutencao", True):
        total += estrutura.manutencao_anual(st, cid, eq)      # manutenção da estrutura (instalações)
    return total


def excedente_por_temporada(st, cid, eq):
    """Quanto do caixa acima da reserva o PC investe numa temporada inteira (0 sem excedente)."""
    c = cfg(st, cid)
    orc = st["categorias"][cid]["categoria"]["regras"]["orcamento_medio"]
    return max(0.0, eq["financas"]["caixa"] - orc * c["reserva_minima"]) * c["uso_do_excedente"]


def receita_para_planejar(st, cid, eq):
    """Receita com que o PC planeja o desenvolvimento: a maior entre a prevista pelos contratos e a real da
    temporada passada. No começo da temporada os patrocínios que acabaram ainda não foram renovados e a previsão
    cai (~25%), o que cortava o desenvolvimento só naquele ano."""
    prev = receita_prevista(st, cid, eq)
    ant = st["categorias"][cid].get("historico_financas", {}).get(eq["id"], {}).get(str(st["ano"] - 1))
    return max(prev, sum(ant["receitas"].values())) if ant else prev


def planejar_temporada(st, cid, eq):
    """Verba semanal de desenvolvimento do PC até o fim da temporada (recalculada a cada 13 semanas):
    (receita - despesas fixas) do que ainda falta da temporada + ajuste pelo caixa acima/abaixo da reserva."""
    from . import contratos
    c = cfg(st, cid)
    orc = st["categorias"][cid]["categoria"]["regras"]["orcamento_medio"]
    frac = contratos.corridas_restantes(st, cid) / corridas(st, cid)
    sobra = (receita_para_planejar(st, cid, eq) - despesas_fixas_previstas(st, cid, eq)) * frac
    excesso = eq["financas"]["caixa"] - orc * c["reserva_minima"]
    # acima da reserva: investe `uso_do_excedente` do excedente por temporada (proporcional ao que falta dela – o
    # plano é refeito a cada 13 semanas); abaixo: corta o que falta para voltar à reserva
    ajuste = excesso * c["uso_do_excedente"] * frac if excesso > 0 else excesso
    semanas = max(1, 53 - st["semana"])
    eq["verba_semanal_dev"] = max(0.0, sobra + ajuste) / semanas


# ---------------------------------------------------------------- empréstimos
def divida(eq):
    return sum(e["saldo"] for e in eq.get("emprestimos", []))


def limite_credito(st, cid, eq):
    c = cfg(st, cid)
    orc = st["categorias"][cid]["categoria"]["regras"]["orcamento_medio"]
    return max(0.0, orc * c["limite_emprestimo"] * (0.5 + eq.get("recursos", 50) / 100) - divida(eq))


def simular_emprestimo(st, cid, valor, prazo_temporadas=None):
    c = cfg(st, cid)
    prazo = int(prazo_temporadas or c["prazo_temporadas"])
    n = max(1, prazo * corridas(st, cid))
    taxa = (1 + c["juros_anual"]) ** (1 / corridas(st, cid)) - 1      # juros por corrida
    parcela = valor * taxa / (1 - (1 + taxa) ** -n) if taxa > 0 else valor / n
    return {"valor": valor, "saldo": valor, "juros_anual": c["juros_anual"], "taxa_corrida": taxa,
            "parcelas_restantes": n, "parcela": parcela, "ano": st["ano"], "semana": st["semana"]}


def tomar_emprestimo(st, cid, eq, valor, prazo_temporadas=None):
    """Retorna None ou mensagem de erro."""
    if valor <= 0:
        return "Valor inválido."
    if valor > limite_credito(st, cid, eq) + 1:
        return f"Valor acima do crédito disponível ({dinheiro(limite_credito(st, cid, eq))})."
    emp = simular_emprestimo(st, cid, valor, prazo_temporadas)
    eq.setdefault("emprestimos", []).append(emp)
    lancar(eq, "receitas", "emprestimos", valor)
    noticia(st, f"{quem(st, cid, eq['id'])} toma empréstimo de {dinheiro(valor)} ({emp['parcelas_restantes']} parcelas de "
                f"{dinheiro(emp['parcela'])}, juros de {emp['juros_anual'] * 100:.1f}% ao ano).", cid,
            "usuario" if _usuario(st, cid, eq) else "economia", equipe=eq["id"])
    return None


def quitar_emprestimo(st, cid, eq, indice):
    emp = eq.get("emprestimos", [])[indice]
    if emp["saldo"] > eq["financas"]["caixa"]:
        return "Caixa insuficiente para quitar."
    lancar(eq, "despesas", "emprestimos", emp["saldo"])
    eq["emprestimos"].pop(indice)
    noticia(st, f"Empréstimo quitado ({dinheiro(emp['saldo'])}).", cid, "usuario" if _usuario(st, cid, eq) else "economia")
    return None


def pagar_parcelas(st, cid, eq):
    """Chamado a cada corrida."""
    for emp in list(eq.get("emprestimos", [])):
        juros = emp["saldo"] * emp["taxa_corrida"]
        lancar(eq, "despesas", "emprestimos", emp["parcela"])
        emp["saldo"] = max(0.0, emp["saldo"] + juros - emp["parcela"])
        emp["parcelas_restantes"] -= 1
        if emp["parcelas_restantes"] <= 0 or emp["saldo"] <= 1:
            eq["emprestimos"].remove(emp)


def _usuario(st, cid, eq):
    return eh_humana(st, cid, eq["id"])


# ---------------------------------------------------------------- rotina semanal
def rotina(st):
    """PC planeja verba, recorre a empréstimo quando o caixa fica negativo; falência de quem não consegue."""
    falidas = []
    for cid, c in st["categorias"].items():
        conf = cfg(st, cid)
        for eq in c["equipes"].values():
            if not eq.get("ativa"):
                continue
            usuario = _usuario(st, cid, eq)
            if not usuario and (st["semana"] % 13 == 1 or "verba_semanal_dev" not in eq):
                planejar_temporada(st, cid, eq)
            caixa = eq["financas"]["caixa"]
            if caixa < 0 and not usuario:
                credito = limite_credito(st, cid, eq)
                if credito > 0:
                    tomar_emprestimo(st, cid, eq, min(credito, -caixa + c["categoria"]["regras"]["orcamento_medio"] * 0.05))
                    caixa = eq["financas"]["caixa"]
            if caixa < 0 and limite_credito(st, cid, eq) <= 0:
                eq["semanas_negativo"] = eq.get("semanas_negativo", 0) + 1
                if eq["semanas_negativo"] == max(1, conf["semanas_para_falencia"] // 2) and usuario:
                    noticia(st, f"ALERTA: caixa negativo e sem crédito ({eq['nome']}). Se continuar assim a equipe vai "
                                f"à falência.", cid, "usuario", equipe=eq["id"])
                if eq["semanas_negativo"] >= conf["semanas_para_falencia"]:
                    falidas.append((cid, eq))
            else:
                eq["semanas_negativo"] = 0
    for cid, eq in falidas:
        falir(st, cid, eq)
    return falidas


def falir(st, cid, eq):
    """Falência: a equipe deixa a categoria; pilotos e patrocinadores ficam livres."""
    c = st["categorias"][cid]
    eq["ativa"] = False
    eq["falida_em"] = st["ano"]
    for p in st["pilotos"].values():
        for k in ("contrato", "contrato_futuro"):
            ct = p.get(k)
            if ct and ct.get("categoria") == cid and ct.get("equipe") == eq["id"]:
                p[k] = None
                p["categoria_atual"] = cid
    for pat in c["patrocinadores"].values():
        if pat.get("contrato") and pat["contrato"].get("equipe") == eq["id"]:
            pat["contrato"] = None
    eq["emprestimos"] = []
    from .state import eh_da_pessoa
    if eh_da_pessoa(st, cid, eq["id"]) and st.get("multiplayer"):
        for j in st["multiplayer"]["jogadores"].values():
            if j["categoria"] == cid and j["equipe"] == eq["id"]:
                j["eliminado"] = {"motivo": "falencia", "ano": st["ano"], "semana": st["semana"]}
        noticia(st, f"FALÊNCIA: a {eq['nome']} não conseguiu honrar as dívidas e encerra as atividades. O jogador "
                    f"está fora da liga.", cid, "usuario", equipe=eq["id"])
    elif eh_da_pessoa(st, cid, eq["id"]):
        from .state import equipes_do_usuario
        restantes = [list(x) for x in equipes_do_usuario(st) if tuple(x) != (cid, eq["id"])]
        if restantes:                                 # várias equipes: perde só esta
            st["equipes_usuario"] = restantes
            if (st["usuario"].get("categoria"), st["usuario"].get("equipe")) == (cid, eq["id"]):
                st["usuario"] = {"categoria": restantes[0][0], "equipe": restantes[0][1]}
            noticia(st, f"FALÊNCIA: a {eq['nome']} não conseguiu honrar as dívidas e encerra as atividades. Você "
                        f"segue com as outras equipes.", cid, "usuario", equipe=eq["id"])
        else:
            st["fim_de_jogo"] = {"motivo": "falencia", "ano": st["ano"], "semana": st["semana"]}
            noticia(st, "FALÊNCIA: sua equipe não conseguiu honrar as dívidas e encerra as atividades.", cid, "usuario")
    else:
        noticia(st, f"FALÊNCIA: a {eq['nome']} não consegue pagar as dívidas e deixa a {c['categoria']['nome']}.",
                cid, "equipe")
