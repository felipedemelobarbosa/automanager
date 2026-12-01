"""Países extintos da Wikipedia (em inglês) e as bandeiras deles.

A lista vem de "List of former sovereign states", seção "Modern states and territories by geography": cada linha
traz a bandeira (arquivo da Wikimedia), o artigo e os anos (ex.: "[[Socialist Federal Republic of Yugoslavia]]
(1945–1992)"). A bandeira é baixada da Wikimedia e salva como as outras (database/imagens/bandeiras).
"""
import re

from .. import imagens, paises
from .wikipedia import _get
from .imagens_wiki import baixar

PAGINA = "List of former sovereign states"
SECAO = "Modern states and territories by geography"
_TEMPLATE = re.compile(r"\{\{\s*(flagicon image|flagicon|flagdeco|flagcountry|flag)\s*\|\s*([^}|]+?)\s*(?:\|[^}]*)?\}\}")
_LINK = re.compile(r"^\s*'*\[\[([^\]|#]+)(?:\|([^\]]+))?\]\]'*")
_PERIODO = re.compile(r"^\s*\(([^)]*)\)")


def _anos(texto):
    """(início, fim) do primeiro intervalo ('1948–1989; ...' → 1948, 1989) ou do ano único."""
    m = re.search(r"(\d{3,4})\s*[–-]\s*(\d{3,4})", texto or "")
    if m:
        return int(m.group(1)), int(m.group(2))
    m = re.search(r"\d{3,4}", texto or "")
    return (int(m.group(0)), int(m.group(0))) if m else (None, None)


def ler_lista(wikitexto):
    """[{titulo, nome, bandeira, inicio, fim, periodo}] a partir do texto da página (sem repetir artigos)."""
    out, vistos = [], set()
    for linha in wikitexto.splitlines():
        m = _TEMPLATE.search(linha)
        if not m:
            continue
        tipo, valor, resto = m.group(1), m.group(2).strip(), linha[m.end():]
        arquivo = valor if tipo == "flagicon image" else None
        link = _LINK.match(resto)
        if link:
            titulo, rotulo = link.group(1).strip(), (link.group(2) or link.group(1)).strip()
            resto = resto[link.end():]
        elif tipo in ("flag", "flagcountry"):            # {{flag|East Germany}}: o nome vem no próprio modelo
            titulo = rotulo = valor
        else:
            continue
        if titulo in vistos:
            continue
        vistos.add(titulo)
        per = _PERIODO.match(resto)
        periodo = per.group(1).strip() if per else ""
        ini, fim = _anos(periodo)
        out.append({"titulo": titulo, "nome": rotulo, "bandeira": arquivo, "inicio": ini, "fim": fim,
                    "periodo": periodo})
    return out


def listar():
    """Lista dos estados extintos (modernos) da Wikipedia."""
    d = _get({"action": "parse", "page": PAGINA, "prop": "sections", "redirects": "1"})
    indice = next((s["index"] for s in d.get("parse", {}).get("sections", []) if s.get("line") == SECAO), None)
    if indice is None:
        return []
    d = _get({"action": "parse", "page": PAGINA, "prop": "wikitext", "section": indice, "redirects": "1"})
    t = d.get("parse", {}).get("wikitext", "")
    return ler_lista(t if isinstance(t, str) else t.get("*", ""))


def bandeira_do_artigo(titulo):
    """Arquivo da bandeira no quadro de informações do artigo (image_flag) ou 'Flag of <título>.svg'."""
    d = _get({"action": "parse", "page": titulo, "prop": "wikitext", "section": "0", "redirects": "1"})
    t = d.get("parse", {}).get("wikitext", "")
    t = t if isinstance(t, str) else t.get("*", "")
    m = re.search(r"\|\s*image_flag\s*=\s*([^\n|{]+)", t)
    return m.group(1).strip() if m and m.group(1).strip() else f"Flag of {titulo}.svg"


def baixar_bandeira(arquivo, nome_pais, titulo_artigo=None):
    """Baixa a bandeira (arquivo da Wikimedia, ex.: 'Flag of Yugoslavia (1946-1992).svg'; sem ele, a do artigo)
    para o país. Retorna o caminho relativo ou None."""
    arquivo = arquivo or bandeira_do_artigo(titulo_artigo or nome_pais)
    titulo = arquivo if arquivo.lower().startswith("file:") else "File:" + arquivo
    d = _get({"action": "query", "prop": "imageinfo", "iiprop": "url", "iiurlwidth": 120, "titles": titulo})
    for p in d.get("query", {}).get("pages", []):
        for ii in p.get("imageinfo", []):
            url = ii.get("thumburl") or ii.get("url")
            if url:
                return imagens.salvar_bytes(baixar(url), f"bandeiras/{paises.chave(nome_pais)}.png",
                                            imagens.LADO_BANDEIRA)
    return None
