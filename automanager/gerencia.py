"""Carreira de diretor de equipe: expectativa da diretoria, reputação, vagas, ofertas, candidaturas e demissão.

Ligada por jogo (st["carreira_tecnico"] = True; novos jogos e ligas perguntam, padrão ligado).

- Diretoria: no início de cada temporada cada equipe recebe uma meta (posição esperada no campeonato de equipes),
  pela força relativa na categoria (orçamento previsto e nota do carro). Temporada "ruim" = terminar mais de
  max(2, 25% do grid de equipes) posições abaixo da meta.
- Reputação do diretor de equipe (0-100, começa em 50): sobe ou desce com o resultado contra a meta (±10 por temporada no
  máximo), títulos de equipe (+6) e de piloto (+4); vale para qualquer categoria (as de tier menor pesam 0,7).
- Janela de transferências (semana 40 até o fim da temporada): na semana 40 a diretoria de cada equipe da IA que
  está bem abaixo da meta abre a vaga (70%; sem crise, 5% – o diretor de equipe sai). Só vagas abertas podem ser ocupadas.
  Cada vaga exige uma reputação mínima (equipes fortes de categorias de topo exigem mais). Nas semanas 40, 44 e 48
  as equipes com vaga fazem ofertas aos diretores de equipe com reputação suficiente; o diretor de equipe também pode se candidatar
  (resposta na semana seguinte; com mais de um candidato, vence a maior reputação). Oferta aceita ou candidatura
  aprovada = acordo, que vale na virada da temporada (no multijogador, depois de aprovado pelo comissário).
- Uma equipe por categoria: ao aceitar, o diretor de equipe escolhe qual equipe deixa (obrigatório se já tem uma na
  categoria da vaga; senão pode somar a equipe nova às que já tem).
- Demissão: duas temporadas ruins seguidas na mesma equipe. Sem nenhuma equipe e sem acordo, o diretor de equipe recebe uma
  vaga numa categoria inferior (tier maior); sem categoria inferior, a equipe mais fraca da IA na mesma.
"""
import random as _random

from . import state
from .state import noticia

SEMANA_JANELA = 40
SEMANAS_OFERTA = (40, 44, 48)
TEMPORADAS_PARA_DEMISSAO = 2
REPUTACAO_INICIAL = 50.0


def ativo(st):
    return bool(st.get("carreira_tecnico"))


def dados(st):
    return st.setdefault("gerencia", {"vagas": {}, "ofertas": [], "candidaturas": [], "acordos": []})


def _chave(cid, eid):
    return f"{cid}/{eid}"


# ---------------------------------------------------------------- diretores de equipe (um jogador ou contas do multijogador)
equipes_do_usuario = state.equipes_do_usuario


def contas(st):
    """{conta: {"nome", "equipes": [(cid, eid)], "rec": registro com reputação e histórico}}."""
    mp = st.get("multiplayer")
    out = {}
    if not mp:
        rec = st.setdefault("gerente", {"nome": "Você", "reputacao": REPUTACAO_INICIAL, "historico": []})
        return {"voce": {"nome": rec["nome"], "equipes": equipes_do_usuario(st), "rec": rec}}
    regs = mp.setdefault("contas", {})
    for jid, j in mp["jogadores"].items():
        conta = j.get("conta") or jid
        rec = regs.setdefault(conta, {"nome": j["nome"], "reputacao": REPUTACAO_INICIAL, "historico": []})
        d = out.setdefault(conta, {"nome": rec["nome"], "equipes": [], "rec": rec})
        if not j.get("eliminado") and j.get("equipe"):
            d["equipes"].append((j["categoria"], j["equipe"]))
    return out


def conta_da_equipe(st, cid, eid):
    for conta, d in contas(st).items():
        if (cid, eid) in d["equipes"]:
            return conta
    return None


def reputacao(st, conta):
    return contas(st)[conta]["rec"]["reputacao"]


# ---------------------------------------------------------------- diretoria
def _tier(st, cid):
    return int(st["categorias"][cid]["categoria"].get("tier", 1) or 1)


def _ativas(st, cid):
    return [e for e in st["categorias"][cid]["equipes"].values() if e.get("ativa")]


def definir_metas(st):
    """Início da temporada: posição esperada de cada equipe ativa (média do ranking de orçamento e de carro)."""
    from . import economia, ratings
    for cid, c in st["categorias"].items():
        eqs = _ativas(st, cid)
        if not eqs:
            continue
        cat = c["categoria"]
        orc = {e["id"]: economia.receita_prevista(st, cid, e) - economia.despesas_fixas_previstas(st, cid, e)
               + 0.5 * e["financas"]["caixa"] for e in eqs}
        carro = {e["id"]: ratings.nota_geral_carro(state.chassis_da_equipe(st, cid, e),
                                                   state.motor_da_equipe(st, cid, e), cat) for e in eqs}
        r_orc = {eid: i for i, eid in enumerate(sorted(orc, key=lambda k: -orc[k]))}
        r_car = {eid: i for i, eid in enumerate(sorted(carro, key=lambda k: -carro[k]))}
        ordem = sorted(orc, key=lambda k: (r_orc[k] + r_car[k], r_orc[k]))
        for pos, eid in enumerate(ordem, 1):
            d = c["equipes"][eid].setdefault("diretoria", {"ruins": 0})
            d.update(ano=st["ano"], meta=pos, n=len(ordem))


def garantir_metas(st):
    """Metas da temporada atual (jogo que acabou de ligar a carreira)."""
    for cid in st["categorias"]:
        eqs = _ativas(st, cid)
        if eqs and any((e.get("diretoria") or {}).get("ano") != st["ano"] for e in eqs):
            definir_metas(st)
            return


def meta(st, cid, eid):
    d = st["categorias"][cid]["equipes"][eid].get("diretoria") or {}
    return d if d.get("ano") == st["ano"] else None


def posicao_atual(st, cid, eid, ano=None):
    from . import campeonato
    _, eqs = campeonato.classificacao(st, cid, ano)
    for i, e in enumerate(eqs, 1):
        if e["id"] == eid:
            return i
    return None


def _margem(n):
    return max(2, round(n * 0.25))


def ruim(meta_, pos, n):
    return pos is not None and pos > meta_ + _margem(n)


def requisito(st, cid, eid):
    """Reputação mínima para assumir a equipe: 30 a 85 pela força (meta) e menos 10 por tier abaixo do topo."""
    d = meta(st, cid, eid) or {"meta": len(_ativas(st, cid)), "n": len(_ativas(st, cid))}
    forca = 1 - (d["meta"] - 1) / max(1, d["n"] - 1)
    return round(max(10.0, 30 + 55 * forca - 10 * (_tier(st, cid) - 1)), 1)


# ---------------------------------------------------------------- semana a semana
def semanal(st, rng=_random):
    """Chamada no fim de cada semana (antes de avançar): abre vagas na semana 40, faz ofertas e responde
    candidaturas na janela."""
    if not ativo(st):
        return
    garantir_metas(st)
    if st["semana"] == SEMANA_JANELA:
        _abrir_vagas(st, rng)
    if st["semana"] >= SEMANA_JANELA:
        _responder_candidaturas(st)
    if st["semana"] in SEMANAS_OFERTA:
        _fazer_ofertas(st, rng)


def _abrir_vagas(st, rng):
    g = dados(st)
    humanas = {e for d in contas(st).values() for e in d["equipes"]}
    for cid, c in st["categorias"].items():
        for eq in _ativas(st, cid):
            m = meta(st, cid, eq["id"])
            if not m:
                continue
            pos = posicao_atual(st, cid, eq["id"])
            crise = ruim(m["meta"], pos, m["n"])
            if (cid, eq["id"]) in humanas:
                if crise and m.get("ruins", 0) >= TEMPORADAS_PARA_DEMISSAO - 1:
                    noticia(st, f"A diretoria da {eq['nome']} está insatisfeita: meta {m['meta']}º lugar, equipe em "
                                f"{pos}º. Outra temporada assim e o diretor de equipe é demitido.", cid, "usuario",
                            equipe=eq["id"])
                continue
            if rng.random() < (0.7 if crise else 0.05):
                g["vagas"][_chave(cid, eq["id"])] = {"categoria": cid, "equipe": eq["id"], "ano": st["ano"],
                                                     "requisito": requisito(st, cid, eq["id"])}
                motivo = f"abaixo da meta ({pos}º, meta {m['meta']}º)" if crise else "o diretor de equipe deixa a equipe"
                noticia(st, f"MERCADO DE DIRETORES DE EQUIPE: a {eq['nome']} abre a vaga de diretor de equipe para {st['ano'] + 1} "
                            f"({motivo}). Reputação exigida: {requisito(st, cid, eq['id']):.0f}.", cid, "contrato")


def vagas(st):
    """Vagas abertas ainda sem acordo: [{categoria, equipe, ano, requisito}]."""
    g = dados(st)
    ocupadas = {_chave(a["categoria"], a["equipe"]) for a in g["acordos"]}
    return [v for k, v in g["vagas"].items() if k not in ocupadas and v["ano"] == st["ano"]]


def _vaga(st, cid, eid):
    return next((v for v in vagas(st) if (v["categoria"], v["equipe"]) == (cid, eid)), None)


def _fazer_ofertas(st, rng):
    g = dados(st)
    for conta, d in contas(st).items():
        if not d["equipes"]:
            continue
        rep = d["rec"]["reputacao"]
        ja = {(o["categoria"], o["equipe"]) for o in g["ofertas"] if o["conta"] == conta}
        possiveis = [v for v in vagas(st) if v["requisito"] <= rep and (v["categoria"], v["equipe"]) not in ja]
        possiveis.sort(key=lambda v: -v["requisito"])               # as melhores equipes que o aceitam
        for v in possiveis[:2]:
            if rng.random() < 0.5:
                continue
            g["ofertas"].append({"conta": conta, "categoria": v["categoria"], "equipe": v["equipe"],
                                 "ano": st["ano"], "semana": st["semana"]})
            eq = st["categorias"][v["categoria"]]["equipes"][v["equipe"]]
            cid0, eid0 = d["equipes"][0]
            cat_v = st["categorias"][v["categoria"]]["categoria"]["nome"]
            if st.get("multiplayer"):
                txt = (f"OFERTA: a {eq['nome']} ({cat_v}) quer {d['nome']} como diretor de equipe em {st['ano'] + 1}. "
                       f"Veja em Carreira > Diretor de equipe.")
            else:
                txt = (f"OFERTA: a {eq['nome']} ({cat_v}) quer você como diretor de equipe em {st['ano'] + 1}. Veja em "
                       f"Carreira > Diretor de equipe.")
            noticia(st, txt, cid0, "usuario", equipe=eid0)


def ofertas(st, conta):
    vivas = {(v["categoria"], v["equipe"]) for v in vagas(st)}
    return [o for o in dados(st)["ofertas"] if o["conta"] == conta and (o["categoria"], o["equipe"]) in vivas]


def candidaturas(st, conta):
    return [c for c in dados(st)["candidaturas"] if c["conta"] == conta]


def acordos(st, conta=None):
    return [a for a in dados(st)["acordos"] if conta is None or a["conta"] == conta]


def saidas_possiveis(st, conta, cid):
    """Equipes que o diretor de equipe pode deixar ao assumir uma vaga na categoria `cid` (None = soma a equipe nova)."""
    eqs = contas(st)[conta]["equipes"]
    mesma = [e for e in eqs if e[0] == cid]
    return mesma if mesma else [None] + eqs


def _validar(st, conta, cid, eid, sai):
    if not ativo(st):
        return "A carreira de diretor de equipe está desligada neste jogo."
    if not st["semana"] >= SEMANA_JANELA:
        return f"A janela de transferências de diretores de equipe abre na semana {SEMANA_JANELA}."
    if not _vaga(st, cid, eid):
        return "Esta vaga não está mais aberta."
    if acordos(st, conta):
        return "Você já tem um acordo para a próxima temporada."
    sai = tuple(sai) if sai else None
    if sai not in saidas_possiveis(st, conta, cid):
        return "Uma equipe por categoria: escolha deixar a sua equipe desta categoria."
    return None


def candidatar(st, conta, cid, eid, sai=None):
    erro = _validar(st, conta, cid, eid, sai)
    if erro:
        return erro
    if any((c["categoria"], c["equipe"]) == (cid, eid) for c in candidaturas(st, conta)):
        return "Você já se candidatou a esta vaga."
    dados(st)["candidaturas"].append({"conta": conta, "categoria": cid, "equipe": eid,
                                      "sai": list(sai) if sai else None, "semana": st["semana"]})
    return None


def aceitar_oferta(st, conta, cid, eid, sai=None):
    if not any((o["categoria"], o["equipe"]) == (cid, eid) for o in ofertas(st, conta)):
        return "Não há oferta desta equipe."
    erro = _validar(st, conta, cid, eid, sai)
    if erro:
        return erro
    _acordo(st, conta, cid, eid, sai)
    return None


def _acordo(st, conta, cid, eid, sai):
    g = dados(st)
    mp = st.get("multiplayer")
    g["acordos"].append({"conta": conta, "categoria": cid, "equipe": eid, "sai": list(sai) if sai else None,
                         "aprovado": not mp, "ano": st["ano"]})
    g["candidaturas"] = [c for c in g["candidaturas"] if c["conta"] != conta]
    g["ofertas"] = [o for o in g["ofertas"] if o["conta"] != conta]
    d = contas(st)[conta]
    eq = st["categorias"][cid]["equipes"][eid]
    cid0, eid0 = (d["equipes"] or [(cid, None)])[0]
    if mp:
        noticia(st, f"ACORDO: {d['nome']} será o diretor de equipe da {eq['nome']} em {st['ano'] + 1}. Aguarda a aprovação do "
                    f"comissário.", cid0, "usuario", equipe=eid0)
    else:
        noticia(st, f"ACORDO: você será o diretor de equipe da {eq['nome']} em {st['ano'] + 1}.", cid0, "usuario", equipe=eid0)


def _responder_candidaturas(st):
    g = dados(st)
    por_vaga = {}
    for c in g["candidaturas"]:
        if c["semana"] < st["semana"]:                       # resposta na semana seguinte
            por_vaga.setdefault((c["categoria"], c["equipe"]), []).append(c)
    for (cid, eid), lista in por_vaga.items():
        v = _vaga(st, cid, eid)
        reps = {c["conta"]: reputacao(st, c["conta"]) for c in lista}
        aptos = [c for c in lista if v and reps[c["conta"]] >= v["requisito"] - 5]
        vencedor = max(aptos, key=lambda c: reps[c["conta"]]) if aptos else None
        for c in lista:
            g["candidaturas"].remove(c)
            d = contas(st)[c["conta"]]
            eq = st["categorias"][cid]["equipes"][eid]
            if c is vencedor:
                _acordo(st, c["conta"], cid, eid, c["sai"])
            elif d["equipes"]:
                cid0, eid0 = d["equipes"][0]
                txt = f"A {eq['nome']} recusa a candidatura de {d['nome']} para diretor de equipe." if \
                    st.get("multiplayer") else f"A {eq['nome']} recusa a sua candidatura para diretor de equipe."
                noticia(st, txt, cid0, "usuario", equipe=eid0)


# ---------------------------------------------------------------- comissário (multijogador)
def aprovar(st, indice, sim=True):
    g = dados(st)
    a = g["acordos"][indice]
    d = contas(st)[a["conta"]]
    eq = st["categorias"][a["categoria"]]["equipes"][a["equipe"]]
    cid0, eid0 = (d["equipes"] or [(a["categoria"], None)])[0]
    if sim:
        a["aprovado"] = True
        noticia(st, f"O comissário aprova: {d['nome']} será o diretor de equipe da {eq['nome']} em {st['ano'] + 1}.", cid0,
                "usuario", equipe=eid0)
    else:
        del g["acordos"][indice]
        noticia(st, f"O comissário não aprova a ida de {d['nome']} para a {eq['nome']}; a vaga volta ao mercado.",
                cid0, "usuario", equipe=eid0)


# ---------------------------------------------------------------- virada da temporada
def virada(st, ano):
    """Fim da temporada `ano` (antes de o ano mudar): reputação, demissões, acordos e vaga para quem ficou sem
    equipe. Retorna as mudanças [(conta, sai, entra)]."""
    if not ativo(st):
        return []
    from . import campeonato
    g = dados(st)
    mudancas = []
    todas = contas(st)
    for conta, d in todas.items():
        rec = d["rec"]
        for cid, eid in list(d["equipes"]):
            eq = st["categorias"][cid]["equipes"][eid]
            m = eq.get("diretoria") or {}
            pos = posicao_atual(st, cid, eid, ano)
            if m.get("ano") != ano or pos is None:
                continue
            n = m["n"]
            desempenho = (m["meta"] - pos) / max(1, n - 1)
            delta = 10 * max(-1.0, min(1.0, desempenho))
            pil, eqs = campeonato.classificacao(st, cid, ano)
            if eqs and eqs[0]["id"] == eid:
                delta += 6
            if pil and pil[0]["equipe"] == eq["nome"]:
                delta += 4
            if _tier(st, cid) > 1:
                delta *= 0.7
            rec["reputacao"] = round(max(0.0, min(100.0, rec["reputacao"] + delta)), 1)
            m["ruins"] = m.get("ruins", 0) + 1 if ruim(m["meta"], pos, n) else 0
            rec.setdefault("historico", []).append({"ano": ano, "categoria": cid, "equipe": eid, "nome": eq["nome"],
                                                    "meta": m["meta"], "posicao": pos, "reputacao": rec["reputacao"]})
            quem_rep = f"Reputação de {d['nome']}" if st.get("multiplayer") else "Sua reputação"
            noticia(st, f"Balanço da diretoria da {eq['nome']}: meta {m['meta']}º, terminou em {pos}º. {quem_rep}: "
                        f"{rec['reputacao']:.0f}.", cid, "usuario", equipe=eid)
    # acordos (no multijogador, só os aprovados)
    for a in list(g["acordos"]):
        if not a.get("aprovado"):
            d = todas.get(a["conta"])
            if d and d["equipes"]:
                noticia(st, f"O acordo de {d['nome']} com a {st['categorias'][a['categoria']]['equipes'][a['equipe']]['nome']} "
                            f"não foi aprovado pelo comissário e caiu.", d["equipes"][0][0], "usuario",
                        equipe=d["equipes"][0][1])
            continue
        if conta_da_equipe(st, a["categoria"], a["equipe"]):
            continue                                          # outra pessoa já está lá
        sai = tuple(a["sai"]) if a["sai"] else None
        transferir(st, a["conta"], sai, (a["categoria"], a["equipe"]))
        mudancas.append((a["conta"], sai, (a["categoria"], a["equipe"])))
    # demissões (duas temporadas ruins seguidas); quem saiu por acordo não é demitido
    for conta, d in contas(st).items():
        for cid, eid in list(d["equipes"]):
            eq = st["categorias"][cid]["equipes"][eid]
            if (eq.get("diretoria") or {}).get("ruins", 0) >= TEMPORADAS_PARA_DEMISSAO:
                eq["diretoria"]["ruins"] = 0
                transferir(st, conta, (cid, eid), None)
                mudancas.append((conta, (cid, eid), None))
                if st.get("multiplayer"):
                    txt = (f"DEMISSÃO: a diretoria da {eq['nome']} demite {d['nome']} depois de "
                           f"{TEMPORADAS_PARA_DEMISSAO} temporadas abaixo da meta.")
                else:
                    txt = (f"DEMISSÃO: a diretoria da {eq['nome']} demite você depois de {TEMPORADAS_PARA_DEMISSAO} "
                           f"temporadas abaixo da meta.")
                noticia(st, txt, cid, "usuario", equipe=eid)
                if not contas(st)[conta]["equipes"]:
                    nova = vaga_inferior(st, cid, eid)
                    if nova:
                        transferir(st, conta, None, nova)
                        mudancas.append((conta, None, nova))
                        neq = st["categorias"][nova[0]]["equipes"][nova[1]]
                        quem_rec = d["nome"] if st.get("multiplayer") else "Você"
                        noticia(st, f"{quem_rec} recomeça como diretor de equipe da {neq['nome']} "
                                    f"({st['categorias'][nova[0]]['categoria']['nome']}).", nova[0], "usuario",
                                equipe=nova[1])
                    else:
                        _sem_equipe(st, conta)
    st["gerencia"] = {"vagas": {}, "ofertas": [], "candidaturas": [], "acordos": []}
    return mudancas


def vaga_inferior(st, cid, eid_saiu):
    """(cid, eid) para um diretor de equipe demitido: equipe da IA numa categoria inferior (a de tier logo abaixo; a mais
    fraca pela meta). Sem categoria inferior, a mais fraca da IA na mesma categoria."""
    humanas = {e for d in contas(st).values() for e in d["equipes"]}
    tier = _tier(st, cid)

    def livres(c):
        return [e for e in _ativas(st, c) if (c, e["id"]) not in humanas and (c, e["id"]) != (cid, eid_saiu)]
    inferiores = sorted((c for c in st["categorias"] if _tier(st, c) > tier and livres(c)), key=lambda c: _tier(st, c))
    alvo = inferiores[0] if inferiores else (cid if livres(cid) else None)
    if not alvo:
        return None
    eq = max(livres(alvo), key=lambda e: ((e.get("diretoria") or {}).get("meta", 0), -e.get("recursos", 50)))
    return (alvo, eq["id"])


def _sem_equipe(st, conta):
    mp = st.get("multiplayer")
    if mp:
        return                                        # o slot já ficou fora da liga em transferir()
    st["fim_de_jogo"] = {"motivo": "demissao", "ano": st["ano"], "semana": st["semana"]}


def transferir(st, conta, sai, entra):
    """Troca de equipe de um diretor de equipe: `sai` deixa de ser dele (volta à IA), `entra` passa a ser. Um dos dois pode
    ser None (só sai = demitido; só entra = soma uma equipe)."""
    mp = st.get("multiplayer")
    if not mp:
        lista = [list(x) for x in equipes_do_usuario(st) if tuple(x) != sai]
        if entra:
            lista.append(list(entra))
        st["equipes_usuario"] = lista
        u = st.get("usuario") or {}
        if lista and [u.get("categoria"), u.get("equipe")] not in lista:
            alvo = tuple(entra) if entra else tuple(lista[0])
            st["usuario"] = {"categoria": alvo[0], "equipe": alvo[1]}
        return
    jogs = mp["jogadores"]
    slot = next((jid for jid, j in jogs.items() if (j.get("conta") or jid) == conta and not j.get("eliminado")
                 and (j["categoria"], j["equipe"]) == sai), None) if sai else None
    if entra and slot:
        jogs[slot]["categoria"], jogs[slot]["equipe"] = entra
        return
    if slot:
        jogs[slot]["eliminado"] = {"motivo": "demissao", "ano": st["ano"], "semana": st["semana"]}
    if entra:
        base = next((jid for jid, j in jogs.items() if (j.get("conta") or jid) == conta), None)
        novo = f"{base}_{len(jogs) + 1}"
        while novo in jogs:
            novo += "_"
        b = jogs[base]
        jogs[novo] = {"nome": b["nome"], "conta": conta, "categoria": entra[0], "equipe": entra[1],
                      **{k: b[k] for k in ("sal", "chave", "verificador") if k in b}}
