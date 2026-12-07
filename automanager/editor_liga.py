"""Editor do jogo em andamento (comissário do multijogador): a categoria inteira no formato da database – regras,
pilotos, chassis, motores, equipes, patrocinadores, calendário da temporada – mais os resultados da temporada,
editados com os formulários do editor da database e gravados de volta no jogo na hora.

  dados = exportar(st, cid)            cópia editável (cada registro guarda o ID original em "_orig")
  efeitos(st, cid, dados)              o que mais muda ao gravar (equipes que saem, contratos que caem...)
  erros = validar(st, cid, dados)      [] se pode gravar
  erros = aplicar(st, cid, dados)      valida e grava; [] = gravado

No jogo em andamento os IDs não mudam (registros novos ganham ID próprio). Pilotos: os da categoria (com contrato
nela) e os livres. Equipe: "Caixa atual" é o caixa de agora (financas.caixa). Excluir uma equipe ou desativá-la a
encerra como em "Equipes e jogadores": pilotos, patrocinadores e peças livres, sem multas; clientes perdem o
fornecimento; o jogador dela sai da liga; os pontos ficam. Chassis e motores dela excluídos saem das equipes que os
usavam. Resultados: posição, pontos e situação de cada piloto, e corrida cancelada (não conta). O dinheiro já pago
(prêmios, salários) não é recalculado. As mudanças são silenciosas: sem notícia para os jogadores."""
import copy

from . import db, state

SECOES = ("pilotos", "chassis", "motores", "equipes", "patrocinadores", "calendario")


# ---------------------------------------------------------------- exportar
def _da_categoria(p, cid):
    """Piloto que o editor da categoria mostra: com contrato nela, ou livre (sem contrato em outra categoria)."""
    for k in ("contrato", "contrato_futuro"):
        ct = p.get(k)
        if ct and ct.get("categoria", cid) != cid:
            return False
    return True


def _marcar(x):
    x = copy.deepcopy(x)
    x["_orig"] = x.get("id")
    return x


def exportar(st, cid):
    c = st["categorias"][cid]
    corridas = st.get("temporadas", {}).get(str(st["ano"]), {}).get(cid, {}).get("corridas", [])
    return {"versao_formato": 1,
            "categoria": copy.deepcopy(c["categoria"]),
            "pilotos": [_marcar(p) for p in st["pilotos"].values() if _da_categoria(p, cid)],
            "chassis": [_marcar(x) for x in c["chassis"].values()],
            "motores": [_marcar(x) for x in c["motores"].values()],
            "equipes": [_marcar(x) for x in c["equipes"].values()],
            "patrocinadores": [_marcar(x) for x in c["patrocinadores"].values()],
            "calendario": copy.deepcopy(c["calendario"]),
            "_resultados": copy.deepcopy(corridas)}


def _limpo(x):
    x = copy.deepcopy(x)
    x.pop("_orig", None)
    return x


def _normal(x):
    """Sem as chaves vazias (o formulário grava None onde o registro não tinha a chave)."""
    if isinstance(x, dict):
        return {k: _normal(v) for k, v in x.items() if v is not None}
    if isinstance(x, list):
        return [_normal(v) for v in x]
    return x


def _como_antes(novo, velho):
    """Tira as chaves None que o formulário criou e o registro não tinha."""
    if isinstance(novo, dict):
        for k in list(novo):
            if novo[k] is None and (not isinstance(velho, dict) or k not in velho):
                del novo[k]
            elif isinstance(novo[k], dict):
                _como_antes(novo[k], velho.get(k) if isinstance(velho, dict) else None)
    return novo


def _mesclar(real, base, atual):
    """Só o que mudou de `base` para `atual`, aplicado sobre `real`."""
    if not (isinstance(real, dict) and isinstance(base, dict) and isinstance(atual, dict)):
        return copy.deepcopy(atual)
    out = copy.deepcopy(real)
    for k in set(base) | set(atual):
        if k not in atual:
            out.pop(k, None)
        elif k not in base or atual[k] != base[k]:
            out[k] = _mesclar(real.get(k), base.get(k), atual[k])
    return out


def _com_categoria_real(st, cid, dados):
    """A aba Categoria do editor preenche padrões ao abrir (ex.: estrutura desligada onde o jogo a liga). Com
    "_base_categoria" (a categoria como a aba a deixou ao abrir), só o que o comissário mudou vai para o jogo."""
    d = copy.deepcopy(dados)
    base = d.pop("_base_categoria", None)
    if base is not None:
        d["categoria"] = _mesclar(st["categorias"][cid]["categoria"], base, d["categoria"])
    return d


def mudou(st, cid, dados):
    """Os dados editados diferem do jogo?"""
    return _normal(_com_categoria_real(st, cid, dados)) != _normal(exportar(st, cid))


# ---------------------------------------------------------------- efeitos em cascata (sobre os dados)
def _saindo(st, cid, dados):
    """Equipes que estavam ativas e saem: excluídas ou desativadas."""
    c = st["categorias"][cid]
    novas = {e.get("id"): e for e in dados["equipes"]}
    return [eid for eid, e in c["equipes"].items() if e.get("ativa") and not (novas.get(eid) or {}).get("ativa")]


def _cascata(st, cid, dados):
    """Ajusta os dados para as exclusões e equipes que saem. Retorna as frases do que mudou."""
    c = st["categorias"][cid]
    frases = []
    ids_eq = {e.get("id") for e in dados["equipes"]}
    excluidas = [eid for eid in c["equipes"] if eid not in ids_eq]
    saem = set(_saindo(st, cid, dados)) | set(excluidas)
    nome_eq = {eid: e.get("nome", eid) for eid, e in c["equipes"].items()}
    for e in dados["equipes"]:
        nome_eq.setdefault(e.get("id"), e.get("nome"))
    # peças das equipes excluídas (chassis e motores próprios) saem com elas
    for x in list(dados["chassis"]):
        if x.get("equipe") in excluidas:
            dados["chassis"].remove(x)
            frases.append(f"O chassis {x.get('nome')} sai com a {nome_eq.get(x['equipe'])}.")
    for x in list(dados["motores"]):
        fab = x.get("fabricante") or {}
        if fab.get("tipo") == "equipe" and fab.get("equipe") in excluidas:
            dados["motores"].remove(x)
            frases.append(f"O motor {x.get('nome')} sai com a {nome_eq.get(fab['equipe'])}.")
    for x in dados["motores"]:
        exc = x.get("exclusividade") or {}
        if exc.get("exclusivo") and exc.get("equipe") in {nome_eq.get(e) for e in excluidas}:
            x["exclusividade"] = {"exclusivo": False, "equipe": None}
    ids_ch = {x.get("id") for x in dados["chassis"]}
    ids_mo = {x.get("id") for x in dados["motores"]}
    dono_ch = {x.get("id"): x.get("equipe") for x in dados["chassis"]}
    dono_mo = {x.get("id"): (x.get("fabricante") or {}).get("equipe") for x in dados["motores"]
               if (x.get("fabricante") or {}).get("tipo") == "equipe"}
    dono_ch_antes = {k: v.get("equipe") for k, v in c["chassis"].items()}
    dono_mo_antes = {k: (v.get("fabricante") or {}).get("equipe") for k, v in c["motores"].items()
                     if (v.get("fabricante") or {}).get("tipo") == "equipe"}
    for e in dados["equipes"]:
        for parte, ids, dono, dono_antes in (("chassis", ids_ch, dono_ch, dono_ch_antes),
                                             ("motor", ids_mo, dono_mo, dono_mo_antes)):
            for chave in (parte, f"{parte}_futuro"):
                info = e.get(chave)
                if not info or not info.get("id"):
                    continue
                pid = info["id"]
                perdeu = pid not in ids
                comprado = info.get("origem") not in (None, "proprio")
                de_quem = dono.get(pid, dono_antes.get(pid))
                if not perdeu and comprado and de_quem in saem and de_quem != e.get("id"):
                    perdeu = True                     # fornecedor (equipe) saiu: o cliente perde, sem multa
                if e.get("id") in saem and comprado:
                    perdeu = True                     # a equipe que sai devolve as peças compradas
                if perdeu:
                    if chave == parte:
                        e[parte] = None
                    else:
                        e.pop(chave, None)
                    if e.get("id") not in saem:
                        frases.append(f"{e.get('nome')} perde o chassis ({pid})." if parte == "chassis"
                                      else f"{e.get('nome')} perde o motor ({pid}).")
    for p in dados["pilotos"]:
        for k in ("contrato", "contrato_futuro"):
            ct = p.get(k)
            if ct and ct.get("equipe") in saem:
                p[k] = None
                p["categoria_atual"] = cid
                frases.append(f"{p.get('nome')} fica livre (a {nome_eq.get(ct['equipe'])} sai).")
    for x in dados["patrocinadores"]:
        for k in ("contrato", "contrato_futuro"):
            ct = x.get(k)
            if ct and ct.get("equipe") in saem:
                x[k] = None
                frases.append(f"O patrocinador {x.get('nome')} fica livre (a {nome_eq.get(ct['equipe'])} sai).")
    mp = st.get("multiplayer") or {}
    for eid in sorted(saem):
        jid = next((j for j, v in mp.get("jogadores", {}).items()
                    if v.get("categoria") == cid and v.get("equipe") == eid and not v.get("eliminado")), None)
        nome, jog = nome_eq.get(eid), (mp["jogadores"][jid]["nome"] if jid else None)
        if eid in excluidas:
            frases.insert(0, f"A {nome} é excluída: {jog} sai da liga." if jog else f"A {nome} é excluída.")
        else:
            frases.insert(0, f"A {nome} é desativada: {jog} sai da liga." if jog else f"A {nome} é desativada.")
    return frases


def efeitos(st, cid, dados):
    """Frases do que mais muda ao gravar (sem alterar `dados`)."""
    return _cascata(st, cid, _com_categoria_real(st, cid, dados))


# ---------------------------------------------------------------- validação
def validar(st, cid, dados):
    d = _com_categoria_real(st, cid, dados)
    _cascata(st, cid, d)
    return _validar_preparados(st, cid, d)


def _validar_preparados(st, cid, d):
    c = st["categorias"][cid]
    erros = []
    cat = d.get("categoria") or {}
    if cat.get("id") != c["categoria"]["id"]:
        erros.append("categoria: o ID da categoria não muda com o jogo em andamento")
    if cat.get("ano") != c["categoria"].get("ano"):
        erros.append("categoria: o ano não muda com o jogo em andamento")
    for chave in SECOES:
        for x in d.get(chave, []):
            if x.get("_orig") and x.get("id") != x["_orig"]:
                erros.append(_ID_FIXO[chave].format(x["_orig"]))
    ja_havia = set(_erros_db(exportar(st, cid)))   # problemas que o jogo já tinha (ex.: ano de entrada que passou)
    erros += [e for e in _erros_db(d) if e not in ja_havia]
    outros = {pid for pid, p in st["pilotos"].items() if not _da_categoria(p, cid)} | set(st.get("aposentados", {}))
    for p in d["pilotos"]:
        if p.get("id") in outros:
            erros.append(f"piloto {p['id']}: já existe um piloto com este ID em outra categoria")
    for reg in d.get("_resultados", []):
        posicoes = [l.get("pos") for l in reg.get("resultado") or []]
        if any(not isinstance(x, int) or x < 1 for x in posicoes) or len(set(posicoes)) != len(posicoes):
            erros.append(f"resultado {reg.get('nome')}: as posições devem ser 1, 2, 3... sem repetir")
        for l in reg.get("resultado") or []:
            if not isinstance(l.get("pontos"), (int, float)):
                erros.append(f"resultado {reg.get('nome')}: pontos de {l.get('nome')} devem ser um número")
    return erros


def _erros_db(d):
    base = dict(d, **{k: [_limpo(x) for x in d.get(k, [])] for k in SECOES})
    base.pop("_resultados", None)
    return db.validar_dados(base)


_ID_FIXO = {"pilotos": "piloto {0}: com o jogo em andamento o ID não muda",
            "chassis": "chassis {0}: com o jogo em andamento o ID não muda",
            "motores": "motor {0}: com o jogo em andamento o ID não muda",
            "equipes": "equipe {0}: com o jogo em andamento o ID não muda",
            "patrocinadores": "patrocinador {0}: com o jogo em andamento o ID não muda",
            "calendario": "calendário {0}: com o jogo em andamento o ID não muda"}


# ---------------------------------------------------------------- gravar
def _id_global_livre(st, cid, id_):
    base = id_ if "/" in id_ else state.id_global_piloto(cid, id_)
    novo, n = base, 2
    while novo in st["pilotos"] or novo in st.get("aposentados", {}):
        novo = f"{base}_{n}"
        n += 1
    return novo


def aplicar(st, cid, dados):
    """Valida e grava. Retorna a lista de erros ([] = gravado)."""
    d = _com_categoria_real(st, cid, dados)
    _cascata(st, cid, d)
    erros = _validar_preparados(st, cid, d)
    if erros:
        return erros
    from . import carreira, carros, regulamento
    c = st["categorias"][cid]
    novas_eq = {e["id"]: e for e in d["equipes"]}
    excluidas = [eid for eid in c["equipes"] if eid not in novas_eq]
    saem = set(_saindo(st, cid, dados))
    # equipes que saem: encerradas como em 'Equipes e jogadores' (jogador sai da liga, propostas caem), sem notícia
    if st.get("multiplayer"):
        from . import multiplayer as mp
        for eid in sorted(saem) + [e for e in excluidas if not c["equipes"][e].get("ativa")]:
            mp._encerrar_agora(st, cid, eid, avisar=False)
            st["multiplayer"]["pendentes"] = [x for x in mp.pendentes(st)
                                              if (x["categoria"], x["equipe"]) != (cid, eid)]
    for eid in excluidas:
        _sem_referencias_da_equipe(st, cid, eid)
    # categoria
    c["categoria"] = _como_antes(d["categoria"], c["categoria"])
    # chassis, motores, patrocinadores
    for chave in ("chassis", "motores", "patrocinadores"):
        antes = set(c[chave])
        velhos = c[chave]
        c[chave] = {x["id"]: _como_antes(_limpo(x), velhos.get(x["id"])) for x in d[chave]}
        for rid in antes - set(c[chave]):
            _sem_referencias(st, cid, chave, rid)
    # equipes
    regras = c["categoria"]["regras"]
    equipes = {}
    for e in d["equipes"]:
        velha = c["equipes"].get(e["id"])
        e = _como_antes(_limpo(e), velha)
        if velha is None:                           # nova (ou duplicada): contas do zero
            caixa = (e.get("financas") or {}).get("caixa")
            e["financas"] = {"caixa": state._caixa_inicial(e, regras) if caixa is None else caixa,
                             "ano": state.financas_zeradas()}
            e.pop("projeto", None)
        elif not isinstance(e.get("financas"), dict) or e["financas"].get("caixa") is None:
            e["financas"] = dict(velha.get("financas") or {}, **{k: v for k, v in (e.get("financas") or {}).items()
                                                                 if v is not None})
        if e.get("ativa"):
            e.pop("fora_da_liga", None)
            e.pop("falida_em", None)
        elif e["id"] in saem:                       # desativada: encerrada, não volta sozinha
            e["fora_da_liga"] = True
            e.pop("projeto", None)
            e.pop("chassis_futuro", None)
            e.pop("motor_futuro", None)
        equipes[e["id"]] = e
    c["equipes"] = equipes
    # pilotos
    antes = {pid for pid, p in st["pilotos"].items() if _da_categoria(p, cid)}
    vistos = set()
    for p in d["pilotos"]:
        orig = p.get("_orig")
        p = _como_antes(_limpo(p), st["pilotos"].get(orig) if orig else None)
        for k in ("contrato", "contrato_futuro"):
            if p.get(k):
                p[k]["categoria"] = cid
        if orig and p["id"] == orig and orig in st["pilotos"]:
            st["pilotos"][orig] = p
            vistos.add(orig)
            continue
        p["id_db"] = p["id"].split("/")[-1]
        p["id"] = _id_global_livre(st, cid, p["id"])
        p["categoria_origem"] = cid
        for k in ("atributos_iniciais", "ano_inicio_carreira", "temporadas_sem_contrato", "pref_acerto"):
            p.pop(k, None)                          # piloto novo (ou duplicado): a carreira começa agora
        carreira.preparar_piloto(p, st["ano"])
        st["pilotos"][p["id"]] = p
    for pid in antes - vistos:
        _sem_referencias(st, cid, "pilotos", pid)
        del st["pilotos"][pid]
    # calendário e resultados
    velhos = {ev.get("id"): ev for ev in c["calendario"]}
    c["calendario"] = [_como_antes(ev, velhos.get(ev.get("id"))) for ev in d["calendario"]]
    t = st.get("temporadas", {}).get(str(st["ano"]), {}).get(cid)
    if t is not None:
        for reg in d.get("_resultados", []):
            reg["resultado"] = sorted(reg.get("resultado") or [], key=lambda l: l["pos"])
        t["corridas"] = d.get("_resultados", [])
    carros.distribuir_patrocinios(st, cid)
    if regulamento.cfg(c["categoria"])["ativo"]:
        regulamento.estado(c)
    return []


def _sem_referencias_da_equipe(st, cid, eid):
    """Equipe excluída: some das propostas, vagas e acordos da carreira de diretor e das mudanças marcadas."""
    for chave in ("propostas_usuario", "propostas_partes"):
        for k, pr in list((st.get(chave) or {}).items()):
            if pr.get("categoria") == cid and pr.get("equipe") == eid:
                del st[chave][k]
    st["ofertas_patrocinio"] = [o for o in st.get("ofertas_patrocinio") or []
                                if not (o.get("categoria") == cid and o.get("equipe") == eid)]
    g = st.get("gerencia")
    if g:
        g["vagas"] = {k: v for k, v in g.get("vagas", {}).items()
                      if not (v.get("categoria") == cid and v.get("equipe") == eid)}
        for lista in ("ofertas", "candidaturas", "acordos"):
            g[lista] = [x for x in g.get(lista, []) if not (x.get("categoria") == cid and x.get("equipe") == eid)]


def _sem_referencias(st, cid, chave, rid):
    """Registro excluído: propostas e ofertas pendentes que apontam para ele caem."""
    if chave == "pilotos":
        for k, pr in list((st.get("propostas_usuario") or {}).items()):
            if pr.get("piloto") == rid or k.endswith(f"|{rid}"):
                del st["propostas_usuario"][k]
    elif chave in ("chassis", "motores"):
        parte = "chassis" if chave == "chassis" else "motor"
        for k, pr in list((st.get("propostas_partes") or {}).items()):
            if pr.get("categoria") == cid and pr.get("parte") == parte and pr.get("id") == rid:
                del st["propostas_partes"][k]
    elif chave == "patrocinadores":
        st["ofertas_patrocinio"] = [o for o in st.get("ofertas_patrocinio") or []
                                    if not (o.get("categoria") == cid and o.get("patrocinador") == rid)]
