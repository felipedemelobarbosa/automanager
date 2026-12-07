"""Multijogador por arquivos (um comissário e vários jogadores).

Fluxo de cada semana (1 semana = 1 turno):
  1. O comissário exporta o arquivo da liga para os jogadores (sem as senhas e sem as ordens dos outros).
  2. Cada jogador abre o arquivo no modo jogador, entra com a senha, toma as decisões da sua equipe
     (propostas a pilotos, contratos de chassis/motor, patrocínios, empréstimos, desenvolvimento) e define o
     plano dos eventos da semana. Salva um arquivo de ordens assinado com a senha.
  3. O comissário importa os arquivos de ordens e roda a semana: as ações de cada jogador são reaplicadas
     (em ordem sorteada entre os jogadores), os planos de evento valem para os carros dele nas simulações e a
     semana avança como no jogo de um jogador.

Política para quem não mandou o arquivo (escolhida na criação da liga, pode ser trocada):
  "ia"       a IA conduz a equipe nesta semana;
  "repetir"  repete o desenvolvimento e o plano de evento das últimas ordens (sem novas ações de mercado);
  "bloquear" a semana só roda com todos os arquivos (ou se o comissário pular o jogador: IA nesta semana).

Com a liga em andamento o comissário pode (Arquivo > Equipes e jogadores):
  - adicionar um jogador, sempre com uma equipe nova (ele cria nas primeiras ordens; corre quando tiver o mínimo
    de pilotos e chassis/motor);
  - encerrar uma equipe (de jogador ou da IA): ela sai da liga, os pilotos, patrocinadores e peças ficam livres
    sem multa, os clientes do chassis/motor dela perdem o fornecimento (sem multa) e os pontos ficam na temporada;
    o jogador fica fora da liga (as outras equipes da conta dele continuam);
  - incluir uma equipe que não está correndo, conduzida pela IA.
  Encerrar e incluir valem ao rodar a próxima semana (lista "pendentes", que o comissário pode cancelar).

st["multiplayer"] = {
  "id", "nome", "politica", "papel": "comissario"|"jogador", "criada_em",
  "jogadores": {jid: {"nome", "categoria", "equipe", "sal", "verificador", "chave"*, "eliminado"?}},
  "recebidas"*: {jid: ordens}, "ultimas"*: {jid: ordens}, "ultimo_plano"*: {jid: planos},
  "pular": [jid], "ia_nesta_semana": [jid], "planos_semana"*: {jid: planos}, "historico": [...],
  "pendentes": [{"tipo": "encerrar"|"incluir", "categoria", "equipe"}],
  "sessao" (só no modo jogador, em memória): {"jogador", "acoes", "planos", "_chave"}}
  (* só no arquivo do comissário)
"""
import base64
import copy
import hashlib
import hmac
import json
import os
import random
import re
import secrets
import time
import unicodedata

from . import state, routines, acoes
from .event import planos as planos_evento
from .util import PASTA_DADOS

PASTA_LIGAS = os.path.join(PASTA_DADOS, "ligas")
POLITICAS = ("ia", "repetir", "bloquear")
FORMATO_ORDENS = "automanager-ordens"
SECRETOS = ("recebidas", "ultimas", "ultimo_plano", "planos_semana", "envios", "auto", "pasta_compartilhada",
            "pasta_ordens_privada", "recebidas_mac")
ACOES_REPETIVEIS = ("dev_modo", "dev_investir")


class ErroLiga(Exception):
    pass


# ---------------------------------------------------------------- senhas e assinatura
def _derivar(senha, sal):
    return hashlib.pbkdf2_hmac("sha256", senha.encode("utf-8"), bytes.fromhex(sal), 100_000).hex()


def _verificador(chave):
    return hashlib.sha256(("verificador:" + chave).encode()).hexdigest()


def _canonico(d):
    return json.dumps(d, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def _assinar(chave, dados):
    return hmac.new(bytes.fromhex(chave), _canonico(dados).encode("utf-8"), hashlib.sha256).hexdigest()


# ---------------------------------------------------------------- ordens cifradas
# O arquivo de ordens vai cifrado com a chave do jogador (a mesma que o comissário guarda): numa pasta
# compartilhada, no Discord ou por e-mail, os outros jogadores só veem de quem e de que semana ele é.
# Cifra de fluxo com HMAC-SHA256 em modo contador (nonce aleatório de 16 bytes) e autenticação
# encrypt-then-MAC (HMAC-SHA256 sobre o cabeçalho, o nonce e o texto cifrado), chaves separadas para cifra e MAC.
VERSAO_CIFRADA = 4
CABECALHO_CIFRADO = ("formato", "versao", "liga", "jogador", "ano", "semana")


def _chaves_cifra(chave):
    base = bytes.fromhex(chave)
    return (hmac.new(base, b"automanager:ordens:cifra", hashlib.sha256).digest(),
            hmac.new(base, b"automanager:ordens:mac", hashlib.sha256).digest())


def _fluxo(kc, nonce, n):
    out = bytearray()
    i = 0
    while len(out) < n:
        out += hmac.new(kc, nonce + i.to_bytes(8, "big"), hashlib.sha256).digest()
        i += 1
    return bytes(out[:n])


def _mac(km, cab, nonce, cifrado):
    return hmac.new(km, _canonico(cab).encode("utf-8") + nonce + cifrado, hashlib.sha256).hexdigest()


def cifrar_ordens(chave, dados):
    """Envelope cifrado das ordens: só o cabeçalho (liga, jogador, ano, semana) fica legível."""
    kc, km = _chaves_cifra(chave)
    cab = {"formato": FORMATO_ORDENS, "versao": VERSAO_CIFRADA, "liga": dados["liga"], "jogador": dados["jogador"],
           "ano": dados["ano"], "semana": dados["semana"]}
    texto = _canonico(dados).encode("utf-8")
    nonce = secrets.token_bytes(16)
    cif = bytes(a ^ b for a, b in zip(texto, _fluxo(kc, nonce, len(texto))))
    return dict(cab, cifrado={"nonce": nonce.hex(), "dados": base64.b64encode(cif).decode("ascii"),
                              "mac": _mac(km, cab, nonce, cif)})


def abrir_ordens(chave, env):
    """Abre um envelope cifrado. Levanta ErroLiga se a chave não for a do jogador ou o arquivo foi alterado."""
    try:
        cab = {k: env[k] for k in CABECALHO_CIFRADO}
        nonce = bytes.fromhex(env["cifrado"]["nonce"])
        cif = base64.b64decode(env["cifrado"]["dados"], validate=True)
        mac = str(env["cifrado"]["mac"])
    except (KeyError, TypeError, ValueError) as e:
        raise ErroLiga("Arquivo de ordens cifrado incompleto.") from e
    kc, km = _chaves_cifra(chave)
    if not hmac.compare_digest(_mac(km, cab, nonce, cif), mac):
        raise ErroLiga("Não foi possível abrir as ordens cifradas (arquivo alterado ou senha diferente).")
    try:
        dados = json.loads(bytes(a ^ b for a, b in zip(cif, _fluxo(kc, nonce, len(cif)))).decode("utf-8"))
    except (ValueError, UnicodeDecodeError) as e:
        raise ErroLiga("Arquivo de ordens cifrado ilegível.") from e
    if any(dados.get(k) != cab[k] for k in ("liga", "jogador", "ano", "semana")):
        raise ErroLiga("O cabeçalho das ordens cifradas não confere com o conteúdo.")
    return dados


def cifradas(dados):
    return isinstance(dados, dict) and "cifrado" in dados


def _slug(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "_", s).strip("_") or "jogador"


# ---------------------------------------------------------------- liga
def criar_liga(st, nome, jogadores, politica="ia", todos_livres=False, carreira=False):
    """jogadores: [{"nome", "categoria", "equipe" ou "nova_equipe": {"nome", "nacionalidade", "cor",
    "cor_secundaria"}, "senha"}]. Transforma o estado novo em liga (tudo ou nada).
    todos_livres: nas categorias em que os jogadores criam equipes novas, as equipes da database saem e todos os
    pilotos (titulares, de testes e contratos futuros), patrocinadores e fornecimentos de chassis/motor ficam livres
    – a liga começa do zero, só com as equipes dos jogadores.
    Um jogador pode ter várias equipes (uma por categoria): entradas com o mesmo nome formam uma conta (mesma senha).
    carreira: liga com carreira de diretor de equipe (gerencia.py)."""
    antes = {"categorias": copy.deepcopy(st["categorias"]), "noticias": list(st.get("noticias", [])),
             "pilotos": copy.deepcopy(st["pilotos"])}
    try:
        mp = _criar_liga(st, nome, jogadores, politica, todos_livres)
        if carreira:
            st["carreira_tecnico"] = True
        return mp
    except ErroLiga:
        st.update(antes)                         # desfaz equipes novas já criadas
        raise


def categorias_do_zero(jogadores):
    """Categorias em que algum jogador cria uma equipe nova."""
    return sorted({j["categoria"] for j in jogadores if j.get("nova_equipe")})


def liberar_categoria(st, cid):
    """Tira da categoria todas as equipes da database (não voltam a surgir) e deixa livres os pilotos delas
    (contrato atual e futuro), os patrocinadores e os fornecimentos de chassis/motor."""
    c = st["categorias"][cid]
    ids = set(c["equipes"])
    for eq in c["equipes"].values():
        eq["ativa"] = False
        eq["fora_da_liga"] = True
        for parte in ("chassis", "motor"):
            info = eq.get(parte) or {}
            if info.get("origem") not in (None, "proprio"):
                eq[parte] = None                  # fornecimento de outra equipe ou de fornecedor termina
            eq.pop(f"{parte}_futuro", None)
        eq.pop("projeto", None)
        eq["emprestimos"] = []
    for p in st["pilotos"].values():
        for k in ("contrato", "contrato_futuro"):
            ct = p.get(k)
            if ct and ct.get("categoria") == cid and ct.get("equipe") in ids:
                p[k] = None
                p["categoria_atual"] = cid
    for pat in c["patrocinadores"].values():
        if pat.get("contrato") and pat["contrato"].get("equipe") in ids:
            pat["contrato"] = None
        if pat.get("contrato_futuro") and pat["contrato_futuro"].get("equipe") in ids:
            pat["contrato_futuro"] = None


def _criar_liga(st, nome, jogadores, politica, todos_livres=False):
    if politica not in POLITICAS:
        raise ErroLiga("Política inválida.")
    if not nome.strip():
        raise ErroLiga("Informe o nome da liga.")
    if not jogadores:
        raise ErroLiga("Inclua pelo menos um jogador.")
    vistos, js, contas_nome = set(), {}, {}
    for j in jogadores:
        if not j.get("nome", "").strip() or not j.get("senha"):
            raise ErroLiga("Cada jogador precisa de nome e senha.")
        if todos_livres and not j.get("nova_equipe") and j.get("categoria") in categorias_do_zero(jogadores):
            raise ErroLiga(f"Com todos os pilotos livres, as equipes da database saem da categoria: {j['nome']} "
                           f"precisa criar uma equipe nova.")
        if j.get("nova_equipe"):
            # vaga para equipe nova: quem cria (nome, país, cores) e faz o desenvolvimento inicial é o jogador,
            # ao abrir a liga – vai nas ordens dele (acoes 'criar_equipe' e 'dev_inicial')
            if j.get("categoria") not in st["categorias"]:
                raise ErroLiga(f"Categoria inválida para {j['nome']}.")
            j = dict(j, equipe=None)
        else:
            eq = st["categorias"].get(j["categoria"], {}).get("equipes", {}).get(j.get("equipe"))
            if not eq or not eq.get("ativa"):
                raise ErroLiga(f"Equipe inválida para {j['nome']}.")
            if (j["categoria"], j["equipe"]) in vistos:
                raise ErroLiga(f"A {eq['nome']} foi escolhida por mais de um jogador.")
            vistos.add((j["categoria"], j["equipe"]))
        jid, n = _slug(j["nome"]), 1
        while jid in js:
            n += 1
            jid = f"{_slug(j['nome'])}{n}"
        base = contas_nome.get(j["nome"].strip().lower())
        if base:                                          # mais uma equipe do mesmo jogador (mesma conta)
            b = js[base]
            if any(x["categoria"] == j["categoria"] for x in js.values() if x["conta"] == base):
                raise ErroLiga(f"{j['nome']}: no máximo uma equipe por categoria.")
            if not hmac.compare_digest(_derivar(j["senha"], b["sal"]), b["chave"]):
                raise ErroLiga(f"{j['nome']}: use a mesma senha em todas as equipes do jogador.")
            js[jid] = {"nome": b["nome"], "conta": base, "categoria": j["categoria"], "equipe": j["equipe"],
                       "sal": b["sal"], "chave": b["chave"], "verificador": b["verificador"]}
            continue
        contas_nome[j["nome"].strip().lower()] = jid
        sal = secrets.token_hex(16)
        chave = _derivar(j["senha"], sal)
        js[jid] = {"nome": j["nome"].strip(), "conta": jid, "categoria": j["categoria"], "equipe": j["equipe"],
                   "sal": sal, "chave": chave, "verificador": _verificador(chave)}
    if todos_livres and not categorias_do_zero(jogadores):
        raise ErroLiga("Com todos os pilotos livres, pelo menos um jogador precisa criar uma equipe nova.")
    st["multiplayer"] = {"id": secrets.token_hex(8), "nome": nome.strip(), "politica": politica,
                         "papel": "comissario", "criada_em": time.strftime("%Y-%m-%d %H:%M"), "jogadores": js,
                         "recebidas": {}, "ultimas": {}, "ultimo_plano": {}, "pular": [], "historico": []}
    st["usuario"] = {"categoria": None, "equipe": None}
    if todos_livres:
        st["multiplayer"]["todos_livres"] = categorias_do_zero(jogadores)
        for cid in st["multiplayer"]["todos_livres"]:
            liberar_categoria(st, cid)
            state.noticia(st, f"A liga {nome.strip()} começa do zero na {st['categorias'][cid]['categoria']['nome']}: "
                              f"só as equipes dos jogadores; todos os pilotos e patrocinadores estão livres.", cid,
                          "usuario")
    for j in js.values():
        if not j["equipe"]:
            state.noticia(st, f"{j['nome']} entra na liga {nome.strip()} com uma equipe nova na "
                              f"{st['categorias'][j['categoria']]['categoria']['nome']}.", j["categoria"], "usuario")
            continue
        eq = st["categorias"][j["categoria"]]["equipes"][j["equipe"]]
        state.noticia(st, f"{j['nome']} assume o comando da {eq['nome']} na liga {nome.strip()}.", j["categoria"],
                      "usuario", equipe=j["equipe"])
    return st["multiplayer"]


# ---------------------------------------------------------------- mudanças com a liga em andamento
def adicionar_jogador(st, nome, senha, cid):
    """Jogador novo com a liga em andamento: sempre com uma equipe nova, que ele cria nas primeiras ordens (como
    na criação da liga). O mesmo nome de um jogador da liga soma uma equipe à conta dele (mesma senha, uma equipe
    por categoria). Retorna o id do jogador."""
    mp = st["multiplayer"]
    js = mp["jogadores"]
    nome = (nome or "").strip()
    if not nome or not senha:
        raise ErroLiga("Cada jogador precisa de nome e senha.")
    if cid not in st["categorias"]:
        raise ErroLiga(f"Categoria inválida para {nome}.")
    base = next((k for k, j in js.items() if (j.get("conta") or k) == k and j["nome"].lower() == nome.lower()), None)
    if base:
        b = js[base]
        if not hmac.compare_digest(_derivar(senha, b["sal"]), b["chave"]):
            raise ErroLiga(f"{nome}: use a mesma senha em todas as equipes do jogador.")
        if any(x["categoria"] == cid for k, x in js.items() if (x.get("conta") or k) == base and not x.get("eliminado")):
            raise ErroLiga(f"{nome}: no máximo uma equipe por categoria.")
    jid, n = _slug(nome), 1
    while jid in js:
        n += 1
        jid = f"{_slug(nome)}{n}"
    if base:
        b = js[base]
        js[jid] = {"nome": b["nome"], "conta": base, "categoria": cid, "equipe": None,
                   **{k: b[k] for k in ("sal", "chave", "verificador")}}
    else:
        sal = secrets.token_hex(16)
        chave = _derivar(senha, sal)
        js[jid] = {"nome": nome, "conta": jid, "categoria": cid, "equipe": None, "sal": sal, "chave": chave,
                   "verificador": _verificador(chave)}
    js[jid]["entrou"] = {"ano": st["ano"], "semana": st["semana"]}
    state.noticia(st, f"{js[jid]['nome']} entra na liga {mp['nome']} com uma equipe nova na "
                      f"{st['categorias'][cid]['categoria']['nome']}.", cid, "usuario")
    return jid


def jogador_da_equipe(st, cid, eid):
    """jid do jogador que comanda a equipe (None = IA)."""
    return next((k for k, j in st["multiplayer"]["jogadores"].items()
                 if not j.get("eliminado") and j["categoria"] == cid and j.get("equipe") == eid), None)


def pendentes(st):
    """Mudanças marcadas pelo comissário que valem ao rodar a próxima semana: [{tipo, categoria, equipe}]."""
    return st["multiplayer"].setdefault("pendentes", [])


def pendente_da_equipe(st, cid, eid):
    return next((p for p in pendentes(st) if p["categoria"] == cid and p["equipe"] == eid), None)


def encerrar_equipe(st, cid, eid):
    """Marca a equipe (de jogador ou da IA) para sair da liga ao rodar a próxima semana. None ou o erro."""
    eq = st["categorias"].get(cid, {}).get("equipes", {}).get(eid)
    if not eq or not eq.get("ativa"):
        return "A equipe não está na liga."
    if pendente_da_equipe(st, cid, eid):
        return "Já há uma mudança marcada para esta equipe."
    pendentes(st).append({"tipo": "encerrar", "categoria": cid, "equipe": eid})
    return None


def equipes_para_incluir(st, cid):
    """Equipes da categoria que não estão correndo (inativas, que saíram da liga ou da database que não começou)."""
    return [e for e in st["categorias"][cid]["equipes"].values() if not e.get("ativa")]


def incluir_equipe(st, cid, eid):
    """Marca uma equipe que não está correndo para entrar na liga, conduzida pela IA, ao rodar a próxima semana."""
    eq = st["categorias"].get(cid, {}).get("equipes", {}).get(eid)
    if not eq or eq.get("ativa"):
        return "A equipe já está na liga."
    if pendente_da_equipe(st, cid, eid):
        return "Já há uma mudança marcada para esta equipe."
    pendentes(st).append({"tipo": "incluir", "categoria": cid, "equipe": eid})
    return None


def cancelar_pendente(st, cid, eid):
    p = pendente_da_equipe(st, cid, eid)
    if p:
        pendentes(st).remove(p)


def _saindo(st):
    """jids cujas equipes saem da liga ao rodar esta semana (não precisam mandar ordens)."""
    out = set()
    for p in pendentes(st):
        if p["tipo"] == "encerrar":
            jid = jogador_da_equipe(st, p["categoria"], p["equipe"])
            if jid:
                out.add(jid)
    return out


def _aplicar_pendentes(st):
    mp = st["multiplayer"]
    for p in list(pendentes(st)):
        if p["tipo"] == "encerrar":
            _encerrar_agora(st, p["categoria"], p["equipe"])
        else:
            rng = random.Random(f"{mp.get('id')}|{st['ano']}|{st['semana']}|{p['categoria']}|{p['equipe']}")
            _incluir_agora(st, p["categoria"], p["equipe"], rng)
    mp["pendentes"] = []


def _dono(st, cid, parte, info):
    """Equipe que faz a peça contratada em `info` (chassis/motor de outra equipe) ou None."""
    c = st["categorias"][cid]
    ent = (c["chassis"] if parte == "chassis" else c["motores"]).get((info or {}).get("id")) or {}
    if parte == "chassis":
        return ent.get("equipe")
    fab = ent.get("fabricante") or {}
    return fab.get("equipe") if fab.get("tipo") == "equipe" else None


def _encerrar_agora(st, cid, eid, avisar=True):
    """A equipe sai da liga: pilotos, patrocinadores e peças compradas ficam livres (sem multa); quem comprava o
    chassis/motor dela perde o fornecimento e pode fechar outro sem multa. Os pontos ficam na temporada."""
    c = st["categorias"][cid]
    eq = c["equipes"].get(eid)
    if not eq or not eq.get("ativa"):
        return
    mp = st["multiplayer"]
    jid = jogador_da_equipe(st, cid, eid)
    eq["ativa"] = False
    eq["fora_da_liga"] = True                      # não volta sozinha (só se o comissário incluir de novo)
    for parte in ("chassis", "motor"):
        info = eq.get(parte) or {}
        if info.get("origem") not in (None, "proprio"):
            eq[parte] = None
        eq.pop(f"{parte}_futuro", None)
    eq.pop("projeto", None)
    for p in st["pilotos"].values():
        for k in ("contrato", "contrato_futuro"):
            ct = p.get(k)
            if ct and ct.get("categoria") == cid and ct.get("equipe") == eid:
                p[k] = None
                p["categoria_atual"] = cid
    for pat in c["patrocinadores"].values():
        for k in ("contrato", "contrato_futuro"):
            if (pat.get(k) or {}).get("equipe") == eid:
                pat[k] = None
    for o in list(st.get("ofertas_patrocinio") or []):
        if o.get("categoria") == cid and o.get("equipe") == eid:
            st["ofertas_patrocinio"].remove(o)
            c["patrocinadores"].get(o["patrocinador"], {}).pop("oferta_pendente", None)
    for chave, pr in list((st.get("propostas_usuario") or {}).items()):
        if pr.get("categoria") == cid and pr.get("equipe") == eid:
            del st["propostas_usuario"][chave]
    for chave, pr in list((st.get("propostas_partes") or {}).items()):
        if pr.get("categoria") == cid and pr.get("equipe") == eid:
            del st["propostas_partes"][chave]
    for outra in c["equipes"].values():              # clientes perdem o fornecimento, sem multa
        if outra["id"] == eid:
            continue
        for parte in ("chassis", "motor"):
            for chave in (parte, f"{parte}_futuro"):
                info = outra.get(chave)
                if info and info.get("origem") not in (None, "proprio") and _dono(st, cid, parte, info) == eid:
                    if chave == parte:
                        outra[parte] = None
                    else:
                        outra.pop(chave)
                    if outra.get("ativa") and avisar:
                        state.noticia(st, f"{outra['nome']} perde o fornecimento de {parte} da {eq['nome']}, que "
                                          f"saiu da liga: pode fechar outro contrato sem multa.", cid,
                                      "usuario" if state.eh_humana(st, cid, outra["id"]) else "contrato",
                                      equipe=outra["id"])
    if jid:
        j = mp["jogadores"][jid]
        j["eliminado"] = {"motivo": "equipe_encerrada", "ano": st["ano"], "semana": st["semana"]}
        mp.get("recebidas", {}).pop(jid, None)
        if jid in mp.get("pular", []):
            mp["pular"].remove(jid)
        if avisar:
            state.noticia(st, f"A {eq['nome']} de {j['nome']} sai da liga {mp['nome']}: a equipe é encerrada e os "
                              f"pilotos e patrocinadores ficam livres.", cid, "usuario", equipe=eid)
    elif avisar:
        state.noticia(st, f"A {eq['nome']} sai da liga {mp['nome']}: a equipe é encerrada e os pilotos e "
                          f"patrocinadores ficam livres.", cid, "equipe")


def _incluir_agora(st, cid, eid, rng):
    """A equipe entra na liga conduzida pela IA (caixa novo; carro próprio sem cadastro é construído do zero)."""
    eq = st["categorias"][cid]["equipes"].get(eid)
    if not eq or eq.get("ativa"):
        return
    eq.pop("fora_da_liga", None)
    eq.pop("falida_em", None)
    from .routines import _ativar_equipe
    _ativar_equipe(st, cid, eq, rng)


def jogadores_ativos(st):
    return {jid: j for jid, j in st["multiplayer"]["jogadores"].items() if not j.get("eliminado")}


def nome_arquivo(st, sufixo):
    mp = st["multiplayer"]
    return f"{_slug(mp['nome'])}_{st['ano']}_s{st['semana']:02d}_{sufixo}.json"


def salvar_liga(st, caminho):
    """Arquivo completo do comissário (com senhas derivadas e ordens recebidas)."""
    os.makedirs(os.path.dirname(os.path.abspath(caminho)), exist_ok=True)
    tmp = caminho + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(st, f, ensure_ascii=False, indent=1)
    os.replace(tmp, caminho)
    return caminho


def carregar_liga(caminho):
    st = state.carregar(caminho, converter=False)      # a conversão de preços vem depois do checksum
    if not st.get("multiplayer"):
        raise ErroLiga("Este arquivo não é de uma liga multijogador.")
    soma = st["multiplayer"].pop("checksum_liga", None)
    if soma is not None:
        st.pop("nome_save", None)
        if _hash(st) != soma:
            raise ErroLiga("Checksum do arquivo da liga não confere: o arquivo foi alterado ou corrompido.")
        st["nome_save"] = os.path.splitext(os.path.basename(caminho))[0]
    from . import carros
    carros.converter_estado(st)                         # liga antiga: preços da equipe inteira passam a ser por carro
    return st


def versao_jogadores(st):
    """Cópia para distribuir: sem as chaves dos jogadores e sem as ordens recebidas."""
    d = copy.deepcopy(st)
    mp = d["multiplayer"]
    for k in SECRETOS:
        mp.pop(k, None)
    mp.pop("sessao", None)
    for j in mp["jogadores"].values():
        j.pop("chave", None)
    mp["papel"] = "jogador"
    for p in list(d.get("pilotos", {}).values()) + list(d.get("aposentados", {}).values()):
        p.pop("pref_acerto", None)                    # anti-trapaça: a preferência de acerto fica com o comissário
    return d


def exportar_para_jogadores(st, caminho):
    d = versao_jogadores(st)
    d["multiplayer"]["checksum_liga"] = _hash({k: v for k, v in d.items() if k != "nome_save"})
    return salvar_liga(d, caminho)


# ---------------------------------------------------------------- modo jogador
def entrar(st_liga, jid, senha):
    """Abre a liga como jogador: devolve uma cópia do estado com a equipe dele como 'usuário' e a sessão
    que grava as ações. Levanta ErroLiga se a senha não confere."""
    mp = st_liga.get("multiplayer") or {}
    j = mp.get("jogadores", {}).get(jid)
    if not j:
        raise ErroLiga("Jogador não encontrado.")
    if j.get("eliminado"):
        raise ErroLiga("Este jogador está fora da liga.")
    chave = _derivar(senha, j["sal"])
    if not hmac.compare_digest(_verificador(chave), j["verificador"]):
        raise ErroLiga("Senha incorreta.")
    return _abrir_sessao(st_liga, jid, chave)


def entrar_com_chave(st_liga, jid, chave):
    """Reabre a liga (nova semana da pasta compartilhada) com a chave já derivada da senha na sessão atual. Se a
    equipe `jid` saiu da conta (demissão, falência), abre outra equipe ativa da mesma conta."""
    js = (st_liga.get("multiplayer") or {}).get("jogadores", {})
    j = js.get(jid)
    if j and j.get("eliminado"):
        conta = j.get("conta") or jid
        jid = next((k for k, x in js.items() if (x.get("conta") or k) == conta and not x.get("eliminado")), None)
        j = js.get(jid)
    if not j or j.get("eliminado") or not hmac.compare_digest(_verificador(chave), j["verificador"]):
        raise ErroLiga("Não foi possível reabrir a liga com este jogador.")
    return _abrir_sessao(st_liga, jid, chave)


def vagas_da_conta(st, jid):
    """[jid] das equipes ativas da conta de `jid` (uma por categoria), na ordem da liga."""
    js = st["multiplayer"]["jogadores"]
    conta = js[jid].get("conta") or jid
    return [k for k, x in js.items() if (x.get("conta") or k) == conta and not x.get("eliminado")]


def _abrir_sessao(st_liga, jid, chave):
    st = versao_jogadores(st_liga)
    j = st["multiplayer"]["jogadores"][jid]
    st["usuario"] = {"categoria": j["categoria"], "equipe": j["equipe"]}
    st["multiplayer"]["sessao"] = {"jogador": jid, "conta": j.get("conta") or jid, "acoes": [], "planos": {},
                                   "_chave": chave,
                                   "outras": {k: {"acoes": [], "planos": {}} for k in vagas_da_conta(st, jid) if k != jid}}
    return st


def equipes_da_sessao(st):
    """[(cid, eid)] das equipes do jogador da sessão (eid None = equipe nova ainda não criada)."""
    s = sessao(st)
    js = st["multiplayer"]["jogadores"]
    return [(js[k]["categoria"], js[k]["equipe"]) for k in vagas_da_conta(st, s["jogador"])]


def focar_vaga(st, cid):
    """Troca a equipe em foco da sessão (a da categoria `cid`): cada equipe guarda as próprias ações e planos."""
    s = sessao(st)
    js = st["multiplayer"]["jogadores"]
    alvo = next((k for k in vagas_da_conta(st, s["jogador"]) if js[k]["categoria"] == cid), None)
    if alvo is None or alvo == s["jogador"]:
        return
    outras = s.setdefault("outras", {})
    outras[s["jogador"]] = {"acoes": s.get("acoes", []), "planos": s.get("planos", {})}
    d = outras.pop(alvo, {"acoes": [], "planos": {}})
    s["acoes"], s["planos"], s["jogador"] = d["acoes"], d["planos"], alvo
    st["usuario"] = {"categoria": js[alvo]["categoria"], "equipe": js[alvo]["equipe"]}


def sessao(st):
    return (st.get("multiplayer") or {}).get("sessao")


# ---------------------------------------------------------------- integridade
CAMPOS_ORDENS = ("formato", "versao", "liga", "jogador", "equipe", "ano", "semana", "acoes", "planos", "resultado_esperado",
                 "checksum", "assinatura")


def _hash(d):
    return hashlib.sha256(_canonico(d).encode("utf-8")).hexdigest()


def impressao_equipe(st, cid, eid):
    """Resumo (SHA-256) de tudo o que as ordens de uma equipe podem mudar: caixa e finanças, contratos de
    chassis/motor, projetos e valores do carro, empréstimos, pilotos com contrato (atual e futuro), propostas
    pendentes (a pilotos e a fornecedores), patrocinadores e ofertas de patrocínio da equipe. Notícias ficam de fora."""
    c = st["categorias"][cid]
    if not eid:
        return _hash({"sem_equipe": cid})        # vaga de equipe nova ainda não criada pelo jogador
    eq = c["equipes"][eid]

    def da_equipe(ct):
        return bool(ct) and ct.get("categoria", cid) == cid and ct.get("equipe") == eid
    dados = {
        "equipe": eq,
        "pilotos": {pid: [p.get("contrato"), p.get("contrato_futuro")] for pid, p in st["pilotos"].items()
                    if da_equipe(p.get("contrato")) or da_equipe(p.get("contrato_futuro"))},
        "propostas": {k: v for k, v in st.get("propostas_usuario", {}).items()
                      if v.get("equipe") == eid and v.get("categoria") == cid},
        "propostas_partes": {k: v for k, v in st.get("propostas_partes", {}).items()
                             if v.get("equipe") == eid and v.get("categoria") == cid},
        "patrocinadores": {k: v.get("contrato") for k, v in c["patrocinadores"].items()
                           if (v.get("contrato") or {}).get("equipe") == eid},
        "ofertas": [o for o in st.get("ofertas_patrocinio", []) if o.get("equipe") == eid and o.get("categoria") == cid],
        "chassis": {k: v for k, v in c["chassis"].items() if v.get("equipe") == eid},
        "motores": {k: v for k, v in c["motores"].items() if (v.get("fabricante") or {}).get("equipe") == eid},
    }
    return _hash(dados)


def _planos_enxutos(st, planos):
    """Só o que o comissário precisa: eventos desta semana da categoria do jogador, pilotos inscritos da equipe,
    grupos de sessão do evento (teste coletivo = só 'treino'), valores já normalizados."""
    from .event.inscritos import montar_inscritos
    u = st["usuario"]
    c = st["categorias"][u["categoria"]]
    comp = _compostos(st, u["categoria"])
    troca = c["categoria"]["regras_pitstop"].get("troca_de_pneus", True)
    out = {}
    for ev in c["calendario"]:
        if ev["id"] not in planos or ev["semana"] != st["semana"] or not ev.get("ativo"):
            continue
        meus = {i["piloto"]["id"] for i in montar_inscritos(st, u["categoria"], u["equipe"], ev) if i["usuario"]}
        grupos = ("treino",) if ev["especie"] == "treino" else planos_evento.GRUPOS
        por_piloto = {}
        for pid, pl in planos[ev["id"]].items():
            if pid in meus:
                n = planos_evento.normalizar({g: pl[g] for g in grupos if g in (pl or {})}, comp, troca)
                if n:
                    por_piloto[pid] = n
        if por_piloto:
            out[ev["id"]] = por_piloto
    return out


def ordens_da_sessao(st):
    """Arquivo de ordens: só o necessário para reproduzir as decisões no jogo do comissário (ações de gestão e
    plano dos eventos da semana), o resumo do resultado que o jogador viu, checksum e assinatura."""
    s = sessao(st)
    mp = st["multiplayer"]
    u = st["usuario"]
    eq = st["categorias"][u["categoria"]]["equipes"].get(u.get("equipe")) or {}
    dados = {"formato": FORMATO_ORDENS, "versao": 3, "liga": mp["id"], "jogador": s["jogador"],
             "equipe": {"id": eq.get("id"), "nome": eq.get("nome")}, "ano": st["ano"],
             "semana": st["semana"], "acoes": [dict(a) for a in s.get("acoes", [])],
             "planos": _planos_enxutos(st, s.get("planos", {})),
             "resultado_esperado": impressao_equipe(st, u["categoria"], u["equipe"])}
    dados["checksum"] = _hash(dados)
    dados["assinatura"] = _assinar(s["_chave"], dados)
    return dados


def ordens_para_arquivo(st):
    """As ordens da sessão como vão para o arquivo: cifradas com a chave do jogador. Conta com várias equipes: um
    pacote com as ordens (cifradas e assinadas) de cada uma."""
    s = sessao(st)
    if not s.get("outras"):
        return cifrar_ordens(s["_chave"], ordens_da_sessao(st))
    js = st["multiplayer"]["jogadores"]
    foco = js[s["jogador"]]["categoria"]
    pacote = []
    try:
        for k in vagas_da_conta(st, s["jogador"]):
            focar_vaga(st, js[k]["categoria"])
            pacote.append(cifrar_ordens(s["_chave"], ordens_da_sessao(st)))
    finally:
        focar_vaga(st, foco)
    return {"formato": FORMATO_ORDENS, "liga": st["multiplayer"]["id"], "jogador": s.get("conta") or s["jogador"],
            "ano": st["ano"], "semana": st["semana"], "pacote": pacote}


def salvar_ordens(st, caminho):
    with open(caminho, "w", encoding="utf-8") as f:
        json.dump(ordens_para_arquivo(st), f, ensure_ascii=False, indent=1)
    return caminho


def ler_ordens(caminho):
    try:
        with open(caminho, encoding="utf-8") as f:
            d = json.load(f)
    except (OSError, ValueError) as e:
        raise ErroLiga(f"Não foi possível ler {os.path.basename(caminho)}: {e}") from e
    if not isinstance(d, dict) or d.get("formato") != FORMATO_ORDENS:
        raise ErroLiga(f"{os.path.basename(caminho)} não é um arquivo de ordens.")
    return d


def retomar_ordens(st, dados):
    """No modo jogador: reaplica um arquivo de ordens já salvo desta semana (para continuar editando).
    Retorna a lista de erros."""
    s = sessao(st)
    mp = st["multiplayer"]
    if "pacote" in dados:
        js = mp["jogadores"]
        foco = js[s["jogador"]]["categoria"]
        erros = []
        try:
            for d in dados["pacote"]:
                k = d.get("jogador")
                if k not in vagas_da_conta(st, s["jogador"]):
                    raise ErroLiga("Estas ordens são de outra liga ou de outro jogador.")
                focar_vaga(st, js[k]["categoria"])
                erros += retomar_ordens(st, d)
        finally:
            focar_vaga(st, foco)
        return erros
    if dados.get("liga") != mp["id"] or dados.get("jogador") != s["jogador"]:
        raise ErroLiga("Estas ordens são de outra liga ou de outro jogador.")
    if cifradas(dados):
        dados = abrir_ordens(s["_chave"], dados)
    if (dados.get("ano"), dados.get("semana")) != (st["ano"], st["semana"]):
        raise ErroLiga("Estas ordens são de outra semana.")
    erros = []
    for a in dados.get("acoes", []):
        e = acoes.executar(st, a["acao"], **{k: v for k, v in a.items() if k != "acao"})
        if e:
            erros.append(e)
    s["planos"] = copy.deepcopy(dados.get("planos") or {})
    return erros


# ---------------------------------------------------------------- comissário
def importar_ordens(st, dados):
    """Confere liga, jogador, semana e assinatura e guarda as ordens. Retorna o id do jogador (pacote de uma conta
    com várias equipes: importa as ordens de cada uma e retorna o id da conta)."""
    mp = st["multiplayer"]
    if mp.get("papel") != "comissario":
        raise ErroLiga("Só o arquivo do comissário importa ordens.")
    if "pacote" in dados:
        if dados.get("liga") != mp["id"]:
            raise ErroLiga("As ordens são de outra liga.")
        conta = dados.get("jogador")
        for d in dados["pacote"]:
            j = mp["jogadores"].get(d.get("jogador")) or {}
            if (j.get("conta") or d.get("jogador")) != conta:
                raise ErroLiga("O pacote de ordens mistura jogadores diferentes.")
        for d in dados["pacote"]:
            importar_ordens(st, d)
        return conta
    if dados.get("liga") != mp["id"]:
        raise ErroLiga("As ordens são de outra liga.")
    jid = dados.get("jogador")
    j = mp["jogadores"].get(jid)
    if not j:
        raise ErroLiga("Jogador desconhecido.")
    if j.get("eliminado"):
        raise ErroLiga(f"{j['nome']} está fora da liga.")
    mac = None
    if cifradas(dados):                                  # só o comissário (com a chave do jogador) abre
        mac = (dados.get("cifrado") or {}).get("mac")
        try:
            dados = abrir_ordens(j["chave"], dados)
        except ErroLiga as e:
            raise ErroLiga(f"Ordens de {j['nome']}: {e}") from e
    if (dados.get("ano"), dados.get("semana")) != (st["ano"], st["semana"]):
        raise ErroLiga(f"As ordens de {j['nome']} são da semana {dados.get('semana')}/{dados.get('ano')}; a liga "
                       f"está na semana {st['semana']}/{st['ano']}.")
    sobra = set(dados) - set(CAMPOS_ORDENS)
    if dados.get("versao") != 3 or sobra or any(k not in dados for k in CAMPOS_ORDENS):
        raise ErroLiga(f"O arquivo de ordens de {j['nome']} não está no formato esperado.")
    corpo = {k: v for k, v in dados.items() if k not in ("checksum", "assinatura")}
    if not hmac.compare_digest(_hash(corpo), str(dados["checksum"])):
        raise ErroLiga(f"Checksum não confere nas ordens de {j['nome']}: o arquivo foi alterado ou corrompido.")
    esperado = _assinar(j["chave"], {k: v for k, v in dados.items() if k != "assinatura"})
    if not hmac.compare_digest(esperado, str(dados.get("assinatura", ""))):
        raise ErroLiga(f"Assinatura inválida nas ordens de {j['nome']} (arquivo alterado ou senha diferente).")
    # reproduz as ações numa cópia: o resultado tem de ser exatamente o que o jogador viu
    copia = copy.deepcopy({k: v for k, v in st.items() if k != "noticias"})
    copia["noticias"] = []
    erros = []
    with acoes.como(copia, j["categoria"], j["equipe"]):
        for a in dados["acoes"]:
            e = acoes.aplicar(copia, a.get("acao"), a)
            if e:
                erros.append(e)
    eid = copia["multiplayer"]["jogadores"][jid]["equipe"]          # pode ter sido criada nestas ordens
    if not erros and (dados.get("equipe") or {}).get("id") != eid:
        erros.append("a equipe do arquivo não é a do jogador")
    if erros or impressao_equipe(copia, j["categoria"], eid) != dados["resultado_esperado"]:
        raise ErroLiga(f"As ordens de {j['nome']} não reproduzem o mesmo resultado no jogo do comissário "
                       f"(o jogador usou um arquivo da liga diferente do desta semana?)"
                       + (f": {'; '.join(erros)}" if erros else "."))
    mp["recebidas"][jid] = dados
    marcas = mp.setdefault("recebidas_mac", {})          # identifica o arquivo cifrado (não importar duas vezes)
    if mac:
        marcas[jid] = mac
    else:
        marcas.pop(jid, None)
    if jid in mp.get("pular", []):
        mp["pular"].remove(jid)
    return jid


def situacao(st):
    """Linhas para a tela do comissário: [(jid, jogador, equipe, estado)]."""
    mp = st["multiplayer"]
    out = []
    for jid, j in mp["jogadores"].items():
        eq = st["categorias"][j["categoria"]]["equipes"].get(j["equipe"]) or {"nome": "(equipe nova – o jogador cria)"}
        if j.get("eliminado"):
            est = "fora da liga"
        elif jid in _saindo(st):
            est = "sai da liga ao rodar a semana"
        elif jid in mp.get("recebidas", {}):
            est = "ordens recebidas"
        elif jid in mp.get("pular", []):
            est = "pulado (IA nesta semana)"
        else:
            est = "aguardando"
        out.append((jid, j["nome"], eq.get("nome", "?"), est))
    return out


def faltando(st):
    mp = st["multiplayer"]
    saindo = _saindo(st)
    return [jid for jid in jogadores_ativos(st) if jid not in mp.get("recebidas", {}) and jid not in saindo]


def pular(st, jid):
    mp = st["multiplayer"]
    if jid not in mp.setdefault("pular", []):
        mp["pular"].append(jid)


def pode_rodar(st):
    mp = st["multiplayer"]
    if mp["politica"] != "bloquear":
        return True, []
    pend = [jid for jid in faltando(st) if jid not in mp.get("pular", [])]
    return not pend, pend


def planos_do_evento(st, cid, evento_id):
    """{piloto_id: plano} dos jogadores desta categoria para o evento (só pilotos da própria equipe)."""
    mp = st.get("multiplayer") or {}
    out = {}
    for jid, planos in (mp.get("planos_semana") or {}).items():
        j = mp["jogadores"].get(jid)
        if not j or j["categoria"] != cid or jid in (mp.get("ia_nesta_semana") or []):
            continue
        meus = {p["id"] for p in state.pilotos_da_equipe(st, cid, j["equipe"])}
        do_evento = planos.get(evento_id) or planos.get("*") or {}
        out.update({pid: pl for pid, pl in do_evento.items() if pid in meus})
    return out


def _compostos(st, cid):
    pn = st["categorias"][cid]["categoria"]["pneus"]
    return list(pn.get("compostos_disponiveis") or pn["compostos"])


def _dev_inicial_ia(st, j):
    """Jogador que não mandou ordens com a equipe ainda sem carro: a IA faz o desenvolvimento inicial (como nas
    equipes novas do PC: parte do orçamento no chassis e no motor próprios)."""
    from . import desenvolvimento
    cid = j["categoria"]
    if not j.get("equipe"):
        return                                   # o jogador ainda não criou a equipe
    eq = st["categorias"][cid]["equipes"][j["equipe"]]
    if not eq.get("dev_inicial_pendente"):
        return
    ch, mo = state.precisa_desenvolvimento_inicial(st, cid, eq["id"])
    if st["categorias"][cid]["categoria"].get("desenvolvimento"):
        for parte, ok, frac in (("chassis", ch, 0.35), ("motor", mo, 0.15)):
            if ok:
                desenvolvimento.construir_do_zero(st, cid, eq, parte, eq["financas"]["caixa"] * frac)
    else:
        from .db import ATRIBUTOS_CHASSIS
        base = state.config_dev_inicial(st, cid, "chassis")["atributo_base"]
        attrs = {k: base for k in ATRIBUTOS_CHASSIS} if ch else None
        pot = state.config_dev_inicial(st, cid, "motor")["atributo_base"] if mo else None
        state.aplicar_desenvolvimento_inicial(st, cid, eq["id"], attrs, pot, 0.0)
    eq.pop("dev_inicial_pendente", None)
    state.noticia(st, f"{eq['nome']}: sem ordens de {j['nome']}, a IA faz o desenvolvimento inicial do carro.", cid,
                  "usuario", equipe=eq["id"])


def _responder_curtas(st):
    """Equipes de jogadores abaixo do mínimo para a corrida desta semana: os pilotos respondem já às propostas."""
    from . import mercado
    for cid, eid, _f, _ev in mercado.equipes_curtas(st, humanas_apenas=True):
        mercado.responder_agora(st, cid, eid, random.Random(f"{st['ano']}|{st['semana']}|{cid}|{eid}"))


def _curtas_para_corrida(st, ordens, ia):
    """Simula numa cópia as ordens desta semana e as respostas imediatas dos pilotos: equipes de jogadores que
    continuariam abaixo do mínimo de titulares para a corrida desta semana ("Equipe (2 de 3)")."""
    from . import mercado
    if not any(mercado.minimo_pilotos(st, cid) and mercado.corridas_da_semana(st, cid) for cid in st["categorias"]):
        return []
    cp = copy.deepcopy(st)
    _aplicar_pendentes(cp)                          # como vai ficar depois das mudanças do comissário
    cp["multiplayer"]["ia_nesta_semana"] = list(ia)
    for jid in sorted(ordens):
        j = cp["multiplayer"]["jogadores"][jid]
        with acoes.como(cp, j["categoria"], j["equipe"]):
            for a in ordens[jid].get("acoes", []):
                acoes.aplicar(cp, a.get("acao"), a)
    _responder_curtas(cp)
    out = []
    for cid, eid, falta, ev in mercado.equipes_curtas(cp, humanas_apenas=True):
        minimo = mercado.minimo_pilotos(cp, cid)
        out.append(f"{cp['categorias'][cid]['equipes'][eid]['nome']} ({minimo - falta}/{minimo}, {ev['nome']})")
    return out


def rodar_semana(st, rng=random):
    """Aplica as ordens e avança uma semana. Retorna {"noticias", "erros", "ia", "repetidas", "recebidas"}."""
    mp = st["multiplayer"]
    ok, pend = pode_rodar(st)
    if not ok:
        nomes = ", ".join(mp["jogadores"][j]["nome"] for j in pend)
        raise ErroLiga(f"Faltam as ordens de: {nomes}. (Política: bloquear – importe ou pule o jogador.)")
    saindo = _saindo(st)                          # equipes que o comissário encerra nesta semana: sem ordens
    ativos = [jid for jid in jogadores_ativos(st) if jid not in saindo]
    ordens, ia, repetidas = {}, [], []
    for jid in ativos:
        if jid in mp["recebidas"]:
            ordens[jid] = mp["recebidas"][jid]
        elif jid in mp.get("pular", []) or mp["politica"] == "ia":
            ia.append(jid)
        elif mp["politica"] == "repetir" and (mp["ultimas"].get(jid) or mp["ultimo_plano"].get(jid)):
            ult = mp["ultimas"].get(jid) or {}
            ordens[jid] = {"acoes": [a for a in ult.get("acoes", []) if a.get("acao") in ACOES_REPETIVEIS],
                           "planos": {"*": mp["ultimo_plano"].get(jid, {})}}
            repetidas.append(jid)
        else:
            ia.append(jid)
    curtas = _curtas_para_corrida(st, ordens, ia)
    if curtas:
        raise ErroLiga("Equipes abaixo do mínimo de pilotos titulares para a corrida desta semana: "
                       + "; ".join(curtas) + ". (Os jogadores precisam contratar – Mercado > Pilotos – e mandar as "
                       "ordens de novo; os pilotos respondem na hora.)")
    _aplicar_pendentes(st)                         # equipes que saem e que entram (mudanças do comissário)
    mp["ia_nesta_semana"] = ia
    for jid in ia:
        _dev_inicial_ia(st, mp["jogadores"][jid])
    erros = []
    ordem = sorted(ordens)
    rng.shuffle(ordem)                              # quem age primeiro no mercado é sorteado a cada semana
    planos_semana = {}
    for jid in ordem:
        j = mp["jogadores"][jid]
        d = ordens[jid]
        with acoes.como(st, j["categoria"], j["equipe"]):
            for a in d.get("acoes", []):
                e = acoes.aplicar(st, a.get("acao"), a)
                if e:
                    erros.append((jid, a.get("acao"), e))
                    state.noticia(st, f"Ordem não executada ({j['nome']}): {e}", j["categoria"], "usuario",
                                  equipe=j["equipe"])
        comp = _compostos(st, j["categoria"])
        troca = st["categorias"][j["categoria"]]["categoria"]["regras_pitstop"].get("troca_de_pneus", True)
        planos_semana[jid] = {ev: {pid: planos_evento.normalizar(pl, comp, troca) for pid, pl in por_piloto.items()}
                              for ev, por_piloto in (d.get("planos") or {}).items()}
        if jid in mp["recebidas"]:
            mp["ultimas"][jid] = d
            novos = {}
            for por_piloto in planos_semana[jid].values():
                novos.update(por_piloto)
            if novos:
                mp["ultimo_plano"][jid] = dict(mp["ultimo_plano"].get(jid, {}), **novos)
    mp["planos_semana"] = planos_semana
    _responder_curtas(st)
    semana, ano = st["semana"], st["ano"]
    try:
        noticias = routines.avancar_semana(st, rng)
    finally:
        mp["planos_semana"] = {}
        mp["ia_nesta_semana"] = []
    rec = sorted(mp["recebidas"])
    mp["recebidas"] = {}
    mp["pular"] = []
    mp.setdefault("historico", []).append({"ano": ano, "semana": semana, "recebidas": rec, "ia": ia,
                                           "repetidas": repetidas, "erros": len(erros)})
    return {"noticias": noticias, "erros": erros, "ia": ia, "repetidas": repetidas, "recebidas": rec}
