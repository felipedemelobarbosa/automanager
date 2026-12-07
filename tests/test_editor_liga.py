"""Editor do jogo em andamento (comissário): exportar a categoria no formato da database, editar, criar e excluir
registros, corrigir resultados e gravar de volta, sem notícias para os jogadores."""
import copy
import os
import random
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from automanager import db, state, multiplayer as mp, campeonato, editor_liga as el  # noqa: E402

ALFA = "formula_alfa"


def liga():
    st = state.novo_jogo(db.arquivos_do_ano(2026), semente=4)
    mp.criar_liga(st, "Editor", [{"nome": "Ana", "categoria": ALFA, "senha": "a", "equipe": "vortex"},
                                 {"nome": "Bia", "categoria": ALFA, "senha": "b", "equipe": "tucano"}])
    return st


def item(dados, chave, id_):
    return next(x for x in dados[chave] if x["id"] == id_)


def da_equipe(st, eid):
    return [p for p in st["pilotos"].values() if (p.get("contrato") or {}).get("categoria") == ALFA
            and p["contrato"].get("equipe") == eid]


class TestEditarExistentes(unittest.TestCase):
    def test_sem_mudancas_nao_muda_nada(self):
        st = liga()
        d = el.exportar(st, ALFA)
        self.assertEqual(el.validar(st, ALFA, d), [])
        self.assertEqual(el.efeitos(st, ALFA, d), [])
        self.assertEqual(el.aplicar(st, ALFA, d), [])
        self.assertEqual(el.exportar(st, ALFA), d)

    def test_edita_piloto_equipe_regra_e_calendario_sem_noticia(self):
        st = liga()
        noticias = len(st["noticias"])
        d = el.exportar(st, ALFA)
        pil = next(p for p in d["pilotos"] if (p.get("contrato") or {}).get("equipe") == "atlas")
        pil["atributos"]["consistencia"] = 99
        item(d, "equipes", "vortex")["financas"]["caixa"] = 123456789
        d["categoria"]["regras"]["orcamento_medio"] = 77000000
        d["calendario"][0]["voltas_corrida"] = 12
        self.assertEqual(el.aplicar(st, ALFA, d), [])
        c = st["categorias"][ALFA]
        self.assertEqual(st["pilotos"][pil["id"]]["atributos"]["consistencia"], 99)
        self.assertEqual(st["pilotos"][pil["id"]]["contrato"]["categoria"], ALFA)
        self.assertNotIn("_orig", st["pilotos"][pil["id"]])
        self.assertEqual(c["equipes"]["vortex"]["financas"]["caixa"], 123456789)
        self.assertEqual(c["categoria"]["regras"]["orcamento_medio"], 77000000)
        self.assertEqual(c["calendario"][0]["voltas_corrida"], 12)
        self.assertEqual(len(st["noticias"]), noticias)

    def test_padroes_da_aba_categoria_nao_vao_para_o_jogo(self):
        st = liga()
        d = el.exportar(st, ALFA)
        d["categoria"]["estrutura"] = {"ativa": False}               # a aba preenche ao abrir
        d["categoria"]["regras"]["negociacao_partes"] = {"ativa": False}
        d["_base_categoria"] = copy.deepcopy(d["categoria"])
        self.assertFalse(el.mudou(st, ALFA, d))
        d["categoria"]["regras"]["orcamento_medio"] = 1234000        # o que o comissário muda
        self.assertTrue(el.mudou(st, ALFA, d))
        self.assertEqual(el.aplicar(st, ALFA, d), [])
        cat = st["categorias"][ALFA]["categoria"]
        self.assertEqual(cat["regras"]["orcamento_medio"], 1234000)
        self.assertNotIn("estrutura", cat)
        self.assertNotIn("negociacao_partes", cat["regras"])

    def test_contrata_piloto_livre(self):
        st = liga()
        d = el.exportar(st, ALFA)
        livre = next(p for p in d["pilotos"] if not p.get("contrato"))
        livre["contrato"] = {"equipe": "atlas", "valor_por_corrida": 1000, "situacao": "teste", "temporadas": 1}
        self.assertEqual(el.aplicar(st, ALFA, d), [])
        self.assertEqual(st["pilotos"][livre["id"]]["contrato"]["categoria"], ALFA)

    def test_id_e_ano_da_categoria_nao_mudam(self):
        st = liga()
        d = el.exportar(st, ALFA)
        d["categoria"]["ano"] = 2030
        self.assertTrue(el.aplicar(st, ALFA, d))
        self.assertEqual(st["categorias"][ALFA]["categoria"]["ano"], 2026)

    def test_id_nao_muda(self):
        st = liga()
        d = el.exportar(st, ALFA)
        item(d, "equipes", "atlas")["id"] = "outra"
        self.assertTrue(any("ID não muda" in e for e in el.aplicar(st, ALFA, d)))
        self.assertIn("atlas", st["categorias"][ALFA]["equipes"])

    def test_erro_de_validacao_nao_grava(self):
        st = liga()
        d = el.exportar(st, ALFA)
        pil = next(p for p in d["pilotos"] if p.get("contrato"))
        pil["contrato"]["equipe"] = "nao_existe"
        pil["atributos"]["consistencia"] = 1
        erros = el.aplicar(st, ALFA, d)
        self.assertTrue(any("nao_existe" in e for e in erros))
        self.assertNotEqual(st["pilotos"][pil["id"]]["atributos"]["consistencia"], 1)


class TestNovosEExcluidos(unittest.TestCase):
    def test_piloto_e_equipe_novos(self):
        st = liga()
        d = el.exportar(st, ALFA)
        d["pilotos"].append({"id": "novato", "nome": "Novato", "nacionalidade": "Brasil", "idade": 19,
                             "atributos": dict(d["pilotos"][0]["atributos"]), "contrato": None})
        d["equipes"].append({"id": "nova", "nome": "Nova", "ativa": True, "nacionalidade": "Brasil", "recursos": 50,
                             "chassis": None, "motor": None, "prob_fechamento": 0.0, "prob_surgimento": 0.0})
        self.assertEqual(el.aplicar(st, ALFA, d), [])
        p = st["pilotos"][f"{ALFA}/novato"]
        self.assertEqual(p["categoria_origem"], ALFA)
        self.assertTrue(p.get("ano_pico") and p.get("ano_aposentadoria"))
        eq = st["categorias"][ALFA]["equipes"]["nova"]
        self.assertGreater(eq["financas"]["caixa"], 0)
        self.assertIn("despesas", eq["financas"]["ano"])

    def test_duplicado_ganha_contas_novas(self):
        st = liga()
        d = el.exportar(st, ALFA)
        copia = dict(item(d, "equipes", "atlas"), id="atlas_2", nome="Atlas B")
        copia.pop("_orig")                                     # o editor tira a marca do duplicado
        copia["financas"] = {"caixa": 5, "ano": {"receitas": {"x": 99}, "despesas": {}}}
        d["equipes"].append(copia)
        self.assertEqual(el.aplicar(st, ALFA, d), [])
        fin = st["categorias"][ALFA]["equipes"]["atlas_2"]["financas"]
        self.assertEqual(fin["caixa"], 5)
        self.assertNotIn("x", fin["ano"]["receitas"])
        self.assertIn("atlas", st["categorias"][ALFA]["equipes"])

    def test_excluir_piloto_e_patrocinador(self):
        st = liga()
        d = el.exportar(st, ALFA)
        pil = next(p for p in d["pilotos"] if not p.get("contrato"))
        st.setdefault("propostas_usuario", {})[f"{ALFA}|vortex|{pil['id']}"] = {"categoria": ALFA, "equipe": "vortex",
                                                                               "piloto": pil["id"]}
        pat = d["patrocinadores"][0]
        d["pilotos"].remove(pil)
        d["patrocinadores"].remove(pat)
        self.assertEqual(el.aplicar(st, ALFA, d), [])
        self.assertNotIn(pil["id"], st["pilotos"])
        self.assertEqual(st["propostas_usuario"], {})
        self.assertNotIn(pat["id"], st["categorias"][ALFA]["patrocinadores"])

    def test_excluir_motor_de_fornecedor_tira_das_equipes(self):
        st = liga()
        c = st["categorias"][ALFA]
        d = el.exportar(st, ALFA)
        mot = next(m for m in d["motores"] if (m.get("fabricante") or {}).get("tipo") == "fabricante"
                   and any((e.get("motor") or {}).get("id") == m["id"] for e in d["equipes"]))
        usam = [e["id"] for e in d["equipes"] if (e.get("motor") or {}).get("id") == mot["id"]]
        d["motores"].remove(mot)
        self.assertTrue(any(mot["id"] in f for f in el.efeitos(st, ALFA, d)))
        self.assertEqual(el.aplicar(st, ALFA, d), [])
        for eid in usam:
            self.assertIsNone(c["equipes"][eid]["motor"])

    def test_excluir_equipe_de_jogador(self):
        st = liga()
        c = st["categorias"][ALFA]
        noticias = len(st["noticias"])
        jid = mp.jogador_da_equipe(st, ALFA, "vortex")
        pilotos = [p["id"] for p in da_equipe(st, "vortex")]
        cliente = c["equipes"]["kestrel"]
        self.assertEqual(state.dono_da_parte(st, ALFA, cliente, "motor")["id"], "vortex")
        d = el.exportar(st, ALFA)
        d["equipes"].remove(item(d, "equipes", "vortex"))
        self.assertTrue(any("Ana sai da liga" in f for f in el.efeitos(st, ALFA, d)))
        self.assertEqual(el.aplicar(st, ALFA, d), [])
        self.assertNotIn("vortex", c["equipes"])
        self.assertFalse([x for x in c["chassis"].values() if x.get("equipe") == "vortex"])
        self.assertFalse([x for x in c["motores"].values() if (x.get("fabricante") or {}).get("equipe") == "vortex"])
        self.assertIsNone(cliente["motor"])
        for pid in pilotos:
            self.assertIsNone(st["pilotos"][pid]["contrato"])
        self.assertEqual(st["multiplayer"]["jogadores"][jid]["eliminado"]["motivo"], "equipe_encerrada")
        self.assertEqual(len(st["noticias"]), noticias)
        mp.rodar_semana(st, random.Random(1))                 # a liga continua rodando

    def test_desativar_equipe_da_ia(self):
        st = liga()
        c = st["categorias"][ALFA]
        d = el.exportar(st, ALFA)
        item(d, "equipes", "atlas")["ativa"] = False
        self.assertEqual(el.aplicar(st, ALFA, d), [])
        self.assertFalse(c["equipes"]["atlas"]["ativa"])
        self.assertTrue(c["equipes"]["atlas"]["fora_da_liga"])
        self.assertEqual(da_equipe(st, "atlas"), [])
        d = el.exportar(st, ALFA)                              # e volta
        item(d, "equipes", "atlas")["ativa"] = True
        self.assertEqual(el.aplicar(st, ALFA, d), [])
        self.assertNotIn("fora_da_liga", c["equipes"]["atlas"])


class TestResultados(unittest.TestCase):
    def setUp(self):
        self.st = liga()
        reg = {"evento": "x", "nome": "GP X", "resultado": [
            {"pos": 1, "piloto": "p1", "nome": "P1", "equipe": "atlas", "equipe_nome": "Atlas", "pontos": 25,
             "status": "Fim", "nacionalidade": "Brasil"},
            {"pos": 2, "piloto": "p2", "nome": "P2", "equipe": "vortex", "equipe_nome": "Vortex", "pontos": 18,
             "status": "Fim", "nacionalidade": "Brasil"}]}
        campeonato._temporada(self.st, ALFA)["corridas"].append(reg)

    def test_corrigir_pontos_e_posicoes(self):
        d = el.exportar(self.st, ALFA)
        linhas = d["_resultados"][0]["resultado"]
        linhas[0]["pos"], linhas[1]["pos"] = 2, 1
        linhas[0]["pontos"], linhas[1]["pontos"] = 0, 25
        self.assertEqual(el.aplicar(self.st, ALFA, d), [])
        pil, eqs = campeonato.classificacao(self.st, ALFA)
        self.assertEqual(pil[0]["id"], "p2")
        self.assertEqual(eqs[0]["id"], "vortex")
        self.assertEqual(campeonato._temporada(self.st, ALFA)["corridas"][0]["resultado"][0]["piloto"], "p2")

    def test_posicao_repetida_e_recusada(self):
        d = el.exportar(self.st, ALFA)
        d["_resultados"][0]["resultado"][1]["pos"] = 1
        self.assertTrue(el.aplicar(self.st, ALFA, d))

    def test_corrida_cancelada_nao_conta(self):
        d = el.exportar(self.st, ALFA)
        d["_resultados"][0]["cancelada"] = True
        self.assertEqual(el.aplicar(self.st, ALFA, d), [])
        self.assertEqual(campeonato.classificacao(self.st, ALFA), ([], []))


if __name__ == "__main__":
    unittest.main()
