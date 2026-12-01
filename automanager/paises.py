"""Países: nome em inglês (Wikipedia) -> nome em português (database) e arquivo da bandeira na Wikimedia.

Além da lista fixa abaixo, database/paises.json guarda os países acrescentados no editor (Países e bandeiras):
extintos (buscados na Wikipedia, ex.: Iugoslávia) e criados pelo usuário. Eles entram na mesma lista (campos de
país, conferência de nomes, importadores):
  {"paises": [{"nome": "Iugoslávia", "en": "Socialist Federal Republic of Yugoslavia", "tipo": "extinto",
               "periodo": "1945–1992", "bandeira_wiki": "Flag of Yugoslavia (1946-1992).svg"}, ...]}
A bandeira fica em database/imagens/bandeiras/<nome sem acentos>.png, como as outras.
"""
import json
import os
import re
import unicodedata

# inglês -> português
PAISES = {
    "Argentina": "Argentina", "Australia": "Austrália", "Austria": "Áustria", "Belgium": "Bélgica",
    "Brazil": "Brasil", "Canada": "Canadá", "China": "China", "Colombia": "Colômbia", "Denmark": "Dinamarca",
    "Finland": "Finlândia", "France": "França", "Germany": "Alemanha", "West Germany": "Alemanha Ocidental",
    "East Germany": "Alemanha Oriental", "Hungary": "Hungria", "India": "Índia", "Indonesia": "Indonésia",
    "Ireland": "Irlanda", "Republic of Ireland": "Irlanda", "Italy": "Itália", "Japan": "Japão",
    "Malaysia": "Malásia", "Mexico": "México", "Monaco": "Mônaco", "Netherlands": "Holanda",
    "New Zealand": "Nova Zelândia", "Poland": "Polônia", "Portugal": "Portugal", "Russia": "Rússia",
    "South Africa": "África do Sul", "Spain": "Espanha", "Sweden": "Suécia", "Switzerland": "Suíça",
    "Thailand": "Tailândia", "United Kingdom": "Reino Unido", "United States": "Estados Unidos",
    "Venezuela": "Venezuela", "Chile": "Chile", "Uruguay": "Uruguai", "Czech Republic": "República Tcheca",
    "Czechia": "República Tcheca", "Bahrain": "Bahrein", "Saudi Arabia": "Arábia Saudita",
    "Azerbaijan": "Azerbaijão", "Singapore": "Singapura", "Qatar": "Catar",
    "United Arab Emirates": "Emirados Árabes Unidos", "Turkey": "Turquia", "Korea": "Coreia do Sul",
    "South Korea": "Coreia do Sul", "Israel": "Israel", "Liechtenstein": "Liechtenstein", "Estonia": "Estônia",
    "England": "Inglaterra", "Scotland": "Escócia", "Wales": "País de Gales", "Northern Ireland": "Irlanda do Norte",
    "Luxembourg": "Luxemburgo", "Norway": "Noruega", "Iceland": "Islândia", "Greece": "Grécia",
    "Slovakia": "Eslováquia", "Slovenia": "Eslovênia", "Croatia": "Croácia", "Serbia": "Sérvia",
    "Ukraine": "Ucrânia", "Latvia": "Letônia", "Lithuania": "Lituânia", "Romania": "Romênia",
    "Bulgaria": "Bulgária", "Belarus": "Bielorrússia", "Kazakhstan": "Cazaquistão", "Andorra": "Andorra",
    "San Marino": "San Marino", "Malta": "Malta", "Cyprus": "Chipre", "Soviet Union": "União Soviética",
    "Rhodesia": "Rodésia", "Zimbabwe": "Zimbábue", "Kenya": "Quênia", "Morocco": "Marrocos", "Egypt": "Egito",
    "Algeria": "Argélia", "Philippines": "Filipinas", "Taiwan": "Taiwan", "Hong Kong": "Hong Kong",
    "Macau": "Macau", "Vietnam": "Vietnã", "Pakistan": "Paquistão", "Sri Lanka": "Sri Lanka", "Iran": "Irã",
    "Lebanon": "Líbano", "Kuwait": "Kuwait", "Oman": "Omã", "Peru": "Peru", "Ecuador": "Equador",
    "Paraguay": "Paraguai", "Bolivia": "Bolívia", "Costa Rica": "Costa Rica", "Guatemala": "Guatemala",
    "Puerto Rico": "Porto Rico", "Cuba": "Cuba", "Dominican Republic": "República Dominicana",
    "Jamaica": "Jamaica", "Barbados": "Barbados", "Panama": "Panamá", "El Salvador": "El Salvador",
}
# português -> título do arquivo da bandeira (Wikimedia Commons), quando não é "Flag of <inglês>.svg"
ARQUIVOS_ESPECIAIS = {
    "China": "Flag of the People's Republic of China.svg", "Alemanha Ocidental": "Flag of Germany.svg",
    "Rodésia": "Flag of Rhodesia (1968–1979).svg", "Taiwan": "Flag of the Republic of China.svg",
    "Holanda": "Flag of the Netherlands.svg", "Reino Unido": "Flag of the United Kingdom.svg",
    "Estados Unidos": "Flag of the United States.svg", "República Tcheca": "Flag of the Czech Republic.svg",
    "Emirados Árabes Unidos": "Flag of the United Arab Emirates.svg", "Filipinas": "Flag of the Philippines.svg",
    "República Dominicana": "Flag of the Dominican Republic.svg", "União Soviética": "Flag of the Soviet Union.svg",
    "Coreia do Sul": "Flag of South Korea.svg", "Irlanda": "Flag of Ireland.svg",
    "Irlanda do Norte": "Flag of Northern Ireland (1953–1972).svg",
}
PT_PARA_EN = {}
for _en, _pt in PAISES.items():
    PT_PARA_EN.setdefault(_pt, _en)


def _norm(s):
    s = unicodedata.normalize("NFKD", str(s or "")).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "_", s).strip("_")


_POR_NORMA = {_norm(pt): pt for pt in PT_PARA_EN}
_POR_NORMA.update({_norm(en): pt for en, pt in PAISES.items()})


def em_portugues(nome):
    """Nome do país em português (aceita português ou inglês, sem diferenciar acentos/maiúsculas)."""
    return _POR_NORMA.get(_norm(nome), (nome or "").strip())


def do_local(local):
    """'Serra Azul, Brasil' -> 'Brasil'."""
    return (local or "").split(",")[-1].strip()


def arquivo_wikimedia(pais_pt):
    pais_pt = em_portugues(pais_pt)
    if pais_pt in ARQUIVOS_ESPECIAIS:
        return ARQUIVOS_ESPECIAIS[pais_pt]
    en = PT_PARA_EN.get(pais_pt, pais_pt)
    return f"Flag of {en}.svg"


def chave(pais):
    """Nome do arquivo local da bandeira (sem pasta/extensão)."""
    return _norm(em_portugues(pais))


# ---------------------------------------------------------------- países acrescentados (database/paises.json)
_BASE = (dict(PAISES), dict(ARQUIVOS_ESPECIAIS), dict(PT_PARA_EN))
TIPOS_EXTRA = ("extinto", "criado")


def arquivo_extras():
    from .util import PASTA_DATABASE
    return os.path.join(PASTA_DATABASE, "paises.json")


def extras():
    """Lista dos países acrescentados no editor (dicts com nome, en, tipo, periodo, bandeira_wiki)."""
    try:
        with open(arquivo_extras(), encoding="utf-8") as f:
            d = json.load(f)
    except (OSError, ValueError):
        return []
    return [x for x in (d.get("paises") or []) if isinstance(x, dict) and (x.get("nome") or "").strip()]


def recarregar():
    """Refaz a lista de países: a fixa + os de database/paises.json."""
    PAISES.clear(), PAISES.update(_BASE[0])
    ARQUIVOS_ESPECIAIS.clear(), ARQUIVOS_ESPECIAIS.update(_BASE[1])
    PT_PARA_EN.clear(), PT_PARA_EN.update(_BASE[2])
    for x in extras():
        nome = x["nome"].strip()
        en = (x.get("en") or "").strip() or nome
        PAISES.setdefault(en, nome)
        PT_PARA_EN[nome] = en
        if x.get("bandeira_wiki"):
            ARQUIVOS_ESPECIAIS[nome] = x["bandeira_wiki"]
    _POR_NORMA.clear()
    _POR_NORMA.update({_norm(pt): pt for pt in PT_PARA_EN})
    _POR_NORMA.update({_norm(en): pt for en, pt in PAISES.items()})


def info(nome):
    """Registro do país acrescentado (ou None se for da lista fixa)."""
    n = _norm(nome)
    return next((x for x in extras() if _norm(x["nome"]) == n), None)


def salvar_extras(lista):
    caminho = arquivo_extras()
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    with open(caminho, "w", encoding="utf-8") as f:
        json.dump({"paises": lista}, f, ensure_ascii=False, indent=1)
    recarregar()


def adicionar(nome, en="", tipo="criado", periodo="", bandeira_wiki="", substituir=None):
    """Acrescenta (ou, com `substituir` = nome antigo, altera) um país. Retorna None ou a mensagem de erro."""
    nome = (nome or "").strip()
    if not nome:
        return "Informe o nome do país."
    if tipo not in TIPOS_EXTRA:
        return "Tipo inválido."
    anterior = info(substituir) if substituir else None
    bandeira_wiki = bandeira_wiki or (anterior or {}).get("bandeira_wiki", "")     # editar mantém a da Wikipedia
    lista = [x for x in extras() if not substituir or _norm(x["nome"]) != _norm(substituir)]
    if _norm(nome) in {_norm(x["nome"]) for x in lista} or \
            (_norm(nome) in {_norm(p) for p in _BASE[2]} and not substituir):
        return f"Já existe um país chamado {nome}."
    item = {"nome": nome, "en": (en or "").strip(), "tipo": tipo, "periodo": (periodo or "").strip()}
    if bandeira_wiki:
        item["bandeira_wiki"] = bandeira_wiki
    lista.append(item)
    salvar_extras(sorted(lista, key=lambda x: _norm(x["nome"])))
    if substituir and _norm(substituir) != _norm(nome):          # renomeado: a bandeira vai junto
        from . import imagens
        de, para = (imagens.caminho_absoluto(f"bandeiras/{_norm(n)}.png") for n in (substituir, nome))
        if os.path.isfile(de) and not os.path.exists(para):
            os.replace(de, para)
    return None


def remover(nome):
    """Tira um país acrescentado (os da lista fixa não saem). A bandeira fica na pasta."""
    lista = extras()
    nova = [x for x in lista if _norm(x["nome"]) != _norm(nome)]
    if len(nova) == len(lista):
        return "Só países acrescentados (extintos ou criados) podem ser removidos."
    salvar_extras(nova)
    return None


recarregar()
