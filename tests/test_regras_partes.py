"""Grande mudança de regulamento que cobre chassis, motor ou os dois; cláusula de desempenho dos contratos de peças
comprados para a temporada seguinte; previsão da peça no Mercado."""
import os
import random
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from automanager import db, state, mercado, regulamento, fornecedores, acoes, desenvolvimento as dev  # noqa: E402

ALFA, BETA = "formula_alfa", "formula_beta"


def jogo():
    return state.novo_jogo(db.arquivos_do_ano(2026), semente=8)


def anunciar(st, cid, partes, perda=0.2):
    r = regulamento.estado(st["categorias"][cid])
    cobre = partes or ["chassis"]
    m = {"tipo": "grande", "importancia_carro": 0.6, "perda": perda if "chassis" in cobre else 0.0}
    if partes is not None:
        m["perda_motor"] = perda if "motor" in partes else 0.0
    if partes is not None:
        m["partes"] = partes
    r["anuncio"] = {"ano": st["ano"] + 1, "mudancas": [m]}


class TestGrandeMudancaPorParte(unittest.TestCase):
    def test_sorteio_das_partes_segue_os_pesos(self):
        rng = random.Random(1)
        n = {"chassis": 0, "motor": 0, "ambos": 0}
        for _ in range(4000):
            p = regulamento._sortear_partes(regulamento.PADRAO, rng)
            n["ambos" if len(p) == 2 else p[0]] += 1
        self.assertAlmostEqual(n["chassis"] / 4000, 0.6, delta=0.03)
        self.assertAlmostEqual(n["motor"] / 4000, 0.2, delta=0.03)
        self.assertAlmostEqual(n["ambos"] / 4000, 0.2, delta=0.03)
        self.assertEqual(regulamento._sortear_partes({"partes_grande_mudanca": {"chassis": 0, "motor": 1, "ambos": 0}},
                                                     rng), ["motor"])

    def test_perda_extra_so_da_parte_coberta(self):
        st = jogo()
        anunciar(st, ALFA, ["motor"])
        self.assertEqual(regulamento.perda_extra(st, ALFA, "chassis"), 0.0)
        self.assertAlmostEqual(regulamento.perda_extra(st, ALFA, "motor"), 0.2)
        anunciar(st, ALFA, None)                              # anúncio de save antigo: só chassis
        self.assertAlmostEqual(regulamento.perda_extra(st, ALFA, "chassis"), 0.2)
        self.assertFalse(regulamento.grande_mudanca_parte(st, ALFA, "motor", st["ano"] + 1))

    def test_fornecedores_lancam_motor_novo(self):
        st = jogo()
        c = st["categorias"][BETA]
        c["categoria"]["regras"]["evolucao_fornecedores"] = {"prob_novo_modelo": 0.0}
        anunciar(st, BETA, ["motor"])
        st["ano"] += 1
        fornecedores.evoluir(st, random.Random(2))
        novas = [n["texto"] for n in st["noticias"] if "modelo novo" in n["texto"]]
        motores = {m["nome"] for m in c["motores"].values()}
        chassis = {ch["nome"] for ch in c["chassis"].values()}
        self.assertTrue(novas)
        self.assertTrue(all(any(nm in t for t in novas) for nm in motores))
        self.assertFalse(any(nm in t for t in novas for nm in chassis))

    def test_fabricantes_embaralham_com_regra_de_motor(self):
        st = jogo()
        c = st["categorias"][ALFA]
        antes = {k: m["potencia"] for k, m in c["motores"].items() if (m.get("fabricante") or {}).get("tipo") == "fabricante"}
        sem = {}
        for cobre in (False, True):
            st2 = jogo()
            if cobre:
                anunciar(st2, ALFA, ["motor"])
            st2["ano"] += 1
            dev.evoluir_fabricantes(st2, random.Random(3))
            sem[cobre] = {k: st2["categorias"][ALFA]["motores"][k]["potencia"] for k in antes}
        self.assertNotEqual(sem[False], sem[True])

    def test_anuncio_diz_as_partes(self):
        st = jogo()
        c = st["categorias"][BETA]
        c["categoria"]["regulamento"].update(prob_grande_mudanca=1.0, prob_limite_desenvolvimento=0.0,
                                             partes_grande_mudanca={"chassis": 0, "motor": 0, "ambos": 1})
        st["semana"] = regulamento.cfg(c["categoria"])["semana_anuncio"]
        regulamento.semanal(st, random.Random(4))
        txt = " ".join(n["texto"] for n in st["noticias"] if n["texto"].startswith("REGULAMENTO"))
        self.assertIn("(chassis e motores)", txt)
        self.assertIn("os fornecedores lançam chassis novos", txt)
        self.assertIn("os fabricantes lançam motores novos", txt)


class TestClausulaDeDesempenho(unittest.TestCase):
    def setUp(self):
        self.st = jogo()
        self.c = self.st["categorias"][BETA]
        self.eid = sorted(e for e, x in self.c["equipes"].items() if x.get("ativa"))[0]
        state.escolher_equipe(self.st, BETA, self.eid)
        self.eq = self.c["equipes"][self.eid]
        atual = (self.eq.get("chassis") or {}).get("id")
        self.alvo = next(k for k in self.c["chassis"] if k != atual)

    def comprar_e_virar(self, queda):
        st, eq = self.st, self.eq
        self.assertIsNone(mercado.contratar_parte(st, BETA, eq, "chassis", self.alvo, 1, "temporadas", "proxima"))
        self.assertIn("nivel_assinatura", eq["chassis_futuro"]["contrato"])
        ent = self.c["chassis"][self.alvo]
        for k in ent["atributos"]:
            ent["atributos"][k] -= queda                       # a peça evoluiu (para pior) na virada
        eq["chassis"]["contrato"]["temporadas"] = 1
        st["ano"] += 1
        st["semana"] = 1
        mercado.virada_partes(st, BETA)
        self.assertEqual(eq["chassis"]["id"], self.alvo)

    def test_queda_grande_libera_rescisao_sem_multa_ate_a_semana_4(self):
        self.comprar_e_virar(5)
        st, eq = self.st, self.eq
        self.assertTrue(mercado.clausula_ativa(st, eq, "chassis"))
        self.assertEqual(mercado.multa_parte(st, BETA, eq, "chassis"), 0.0)
        self.assertTrue(any("Cláusula de desempenho" in n["texto"] for n in st["noticias"]))
        st["semana"] = 5
        self.assertFalse(mercado.clausula_ativa(st, eq, "chassis"))
        self.assertGreater(mercado.multa_parte(st, BETA, eq, "chassis"), 0)
        st["semana"] = 4
        caixa = eq["financas"]["caixa"]
        self.assertIsNone(acoes.executar(st, "rescindir_parte", parte="chassis"))
        self.assertEqual(eq["financas"]["caixa"], caixa)
        self.assertIsNone(eq.get("chassis"))

    def test_queda_pequena_nao_libera(self):
        self.comprar_e_virar(2)
        self.assertFalse(mercado.clausula_ativa(self.st, self.eq, "chassis"))

    def test_chassis_de_outra_equipe_nao_tem_clausula(self):
        st = jogo()
        c = st["categorias"][ALFA]
        c["categoria"]["regras"]["fontes_de_chassis_permitidas"] = ["proprio", "equipe"]
        eq = c["equipes"]["tucano"]
        mercado.contratar_parte(st, ALFA, eq, "chassis", "ch_vortex", 1, "temporadas", "proxima")
        self.assertNotIn("nivel_assinatura", (eq.get("chassis_futuro") or {}).get("contrato", {}))


class TestPrevisao(unittest.TestCase):
    def test_textos(self):
        st = jogo()
        ch = next(iter(st["categorias"][BETA]["chassis"].values()))
        self.assertIn("atualização", fornecedores.previsao(st, BETA, "chassis", ch))
        anunciar(st, BETA, ["chassis"])
        self.assertIn("modelo novo obrigatório", fornecedores.previsao(st, BETA, "chassis", ch))


if __name__ == "__main__":
    unittest.main()
