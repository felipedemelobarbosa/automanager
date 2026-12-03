"""Preços e patrocínios por carro: conversão de arquivos/saves antigos, cobrança de chassis/motor pelos carros que
largaram, patrocínio da equipe (modo A) e por carro (modo B), previsão de prêmios por carro e validação."""
import copy
import json
import os
import random
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from automanager import db, state, economia, routines, mercado, carros  # noqa: E402

ALFA, BETA = "formula_alfa", "formula_beta"


def jogo():
    return state.novo_jogo(db.arquivos_do_ano(2026), semente=5)


def resultado(eid, largaram, nao_largaram=0):
    linhas = [{"pos": i + 1, "equipe": eid, "pontos": 0, "status": "Fim" if i == 0 else "Abandono"}
              for i in range(largaram)]
    linhas += [{"pos": None, "equipe": eid, "pontos": 0, "status": "Não largou"} for _ in range(nao_largaram)]
    return {"evento": "x", "resultado": linhas}


def receita(eq, chave):
    return eq["financas"]["ano"]["receitas"].get(chave, 0)


def despesa(eq, chave):
    return eq["financas"]["ano"]["despesas"].get(chave, 0)


class TestConversao(unittest.TestCase):
    def test_arquivo_antigo_e_dividido_uma_vez(self):
        caminho = next(c for c in db.arquivos_do_ano(2026) if "beta" in c)
        with open(caminho, encoding="utf-8") as f:
            novo = json.load(f)
        self.assertTrue(novo["categoria"]["regras"]["precos_por_carro"])
        antigo = copy.deepcopy(novo)
        del antigo["categoria"]["regras"]["precos_por_carro"]
        for ent in antigo["chassis"] + antigo["motores"]:
            if ent.get("contrato"):
                ent["contrato"]["valor_por_corrida"] *= 2
        for p in antigo["patrocinadores"]:
            p["valor_base"] *= 2
            if p.get("contrato"):
                p["contrato"]["valor"] *= 2
        pasta = tempfile.mkdtemp()
        arq = os.path.join(pasta, "antigo.json")
        with open(arq, "w", encoding="utf-8") as f:
            json.dump(antigo, f)
        avisos = []
        lido = db.carregar_arquivo(arq, validar=False, avisos=avisos)
        self.assertTrue(avisos and "divididos por 2" in avisos[0])
        self.assertEqual([c["contrato"]["valor_por_corrida"] for c in lido["chassis"]],
                         [c["contrato"]["valor_por_corrida"] for c in novo["chassis"]])
        self.assertEqual([p["valor_base"] for p in lido["patrocinadores"]],
                         [p["valor_base"] for p in novo["patrocinadores"]])
        self.assertEqual(carros.converter_dados(lido), 0)                 # já marcado: não divide de novo

    def test_save_antigo(self):
        st = jogo()
        c = st["categorias"][BETA]
        regras = c["categoria"]["regras"]
        ent = next(e for e in c["chassis"].values() if e.get("contrato"))
        preco = ent["contrato"]["valor_por_corrida"]
        del regras["precos_por_carro"]
        ent["contrato"]["valor_por_corrida"] = preco * 2
        self.assertIn(BETA, carros.converter_estado(st))
        self.assertEqual(ent["contrato"]["valor_por_corrida"], preco)
        self.assertEqual(carros.converter_estado(st), [])


class TestCobrancaDePartes(unittest.TestCase):
    def setUp(self):
        self.st = jogo()
        self.c = self.st["categorias"][ALFA]
        self.cli = self.c["equipes"]["kestrel"]                # motor de equipe (vortex)
        self.dono = self.c["equipes"]["vortex"]
        self.preco = self.cli["motor"]["contrato"]["valor_por_corrida"]

    def test_paga_pelos_carros_que_largaram(self):
        routines._financas_corrida(self.st, ALFA, self.cli, resultado("kestrel", 1, nao_largaram=1))
        self.assertEqual(despesa(self.cli, "motor"), self.preco)
        self.assertEqual(receita(self.dono, "fornecimento"), self.preco)      # o fornecedor recebe o mesmo
        routines._financas_corrida(self.st, ALFA, self.cli, resultado("kestrel", 2))
        self.assertEqual(despesa(self.cli, "motor"), 3 * self.preco)          # abandono conta

    def test_sem_carros_paga_um(self):
        routines._financas_corrida(self.st, ALFA, self.cli, resultado("kestrel", 0))
        self.assertEqual(despesa(self.cli, "motor"), self.preco)

    def test_cobranca_por_equipe(self):
        self.c["categoria"]["regras"]["cobranca_partes"] = "por_equipe"
        routines._financas_corrida(self.st, ALFA, self.cli, resultado("kestrel", 1))
        self.assertEqual(despesa(self.cli, "motor"), 2 * self.preco)

    def test_multa_e_previsao_por_carros(self):
        n = economia.corridas(self.st, ALFA)
        carros_k = carros.carros_cobrados(self.st, ALFA, self.cli)
        self.assertEqual(carros_k, 2)
        base = mercado.multa(self.st, self.cli["motor"]["contrato"], ALFA)
        self.assertAlmostEqual(mercado.multa_parte(self.st, ALFA, self.cli, "motor"), base * 2)
        sem = copy.deepcopy(self.cli)
        sem["motor"] = None
        self.assertAlmostEqual(economia.despesas_fixas_previstas(self.st, ALFA, self.cli)
                               - economia.despesas_fixas_previstas(self.st, ALFA, sem), self.preco * n * 2)


class TestPremiosPrevistos(unittest.TestCase):
    def test_premio_por_carro(self):
        st = jogo()
        c = st["categorias"][ALFA]
        ativas = [e for e in c["equipes"].values() if e.get("ativa")]
        total = sum(carros.carros_previstos(st, ALFA, e) for e in ativas)
        self.assertAlmostEqual(economia.premio_por_carro(st, ALFA),
                               economia.premio_total_por_corrida(c["categoria"]) / total)
        # equipe com um carro a menos prevê menos prêmio
        eq = ativas[0]
        antes = economia.receita_prevista(st, ALFA, eq)
        p = carros.pilotos_dos_carros(st, ALFA, eq)[-1]
        p["contrato"]["situacao"] = "teste"
        self.assertLess(economia.receita_prevista(st, ALFA, eq), antes)


class TestPatrocinioModoA(unittest.TestCase):
    def test_paga_por_carro_que_largou(self):
        st = jogo()
        c = st["categorias"][BETA]
        eq = c["equipes"]["prisma"]
        for p in c["patrocinadores"].values():
            if p.get("contrato") and p["contrato"]["equipe"] == eq["id"]:
                p["contrato"] = None
        pat = next(iter(c["patrocinadores"].values()))
        pat["ativo"] = True
        pat["contrato"] = {"equipe": eq["id"], "valor": 1000, "pagamento": "por_corrida", "duracao": 5,
                           "unidade": "corridas"}
        routines._financas_corrida(st, BETA, eq, resultado(eq["id"], 2))
        self.assertEqual(receita(eq, "patrocinio"), 2000)
        routines._financas_corrida(st, BETA, eq, resultado(eq["id"], 0))     # nenhum largou: recebe um carro
        self.assertEqual(receita(eq, "patrocinio"), 3000)


class TestPatrocinioModoB(unittest.TestCase):
    def setUp(self):
        self.st = jogo()
        self.c = self.st["categorias"][BETA]
        self.c["categoria"]["regras"]["patrocinio_por"] = "carro"
        self.eq = self.c["equipes"]["prisma"]

    def test_carro_que_nao_largou_nao_recebe(self):
        for p in self.c["patrocinadores"].values():
            p["contrato"] = None
        pats = list(self.c["patrocinadores"].values())[:2]
        for k, pat in enumerate(pats, 1):
            pat["ativo"] = True
            pat["contrato"] = {"equipe": self.eq["id"], "valor": 1000 * k, "pagamento": "por_corrida",
                               "duracao": 5, "unidade": "corridas", "carro": k}
        routines._financas_corrida(self.st, BETA, self.eq, resultado(self.eq["id"], 1, nao_largaram=1))
        self.assertEqual(receita(self.eq, "patrocinio"), 1000)
        self.assertEqual(pats[1]["contrato"]["duracao"], 5)                   # só conta corrida paga
        routines._financas_corrida(self.st, BETA, self.eq, resultado(self.eq["id"], 2))
        self.assertEqual(receita(self.eq, "patrocinio"), 4000)

    def test_todo_carro_ganha_um_antes_do_segundo(self):
        st, c = self.st, self.c
        for p in c["patrocinadores"].values():
            p["contrato"] = None
        st["ofertas_patrocinio"] = []
        cfg = c["categoria"].setdefault("mercado_patrocinio", {})
        cfg["prob_busca_semanal"] = 1.0
        for o in st["categorias"]:
            if o != BETA:
                st["categorias"][o]["categoria"]["regras"]["patrocinios"] = False
        rng = random.Random(3)
        equipes = [e for e in c["equipes"].values() if e.get("ativa")]
        for _ in range(3):
            mercado.rotina_patrocinadores(st, rng)
            for o in list(st.get("ofertas_patrocinio", [])):
                mercado.responder_patrocinio(st, o, True)
        vagas = mercado._vagas_por_carro(st, BETA, equipes)
        self.assertTrue(all(q >= 1 for q in vagas.values()))
        for eq in equipes:
            qtd = carros.contar_por_carro(st, BETA, eq)
            self.assertLessEqual(max(qtd.values()) - min(qtd.values()), 1)
            self.assertLessEqual(max(qtd.values()), carros.limite_por_carro(c["categoria"]))
        self.assertTrue(all(p["contrato"].get("carro") for p in c["patrocinadores"].values() if p.get("contrato")))

    def test_limite_por_carro(self):
        self.c["categoria"]["regras"]["patrocinadores_por_carro"] = 1
        for p in self.c["patrocinadores"].values():
            p["contrato"] = None
        equipes = [e for e in self.c["equipes"].values() if e.get("ativa")]
        livres = list(self.c["patrocinadores"].values())
        i = 0
        for eq in equipes:
            for k in carros.lista_de_carros(self.st, BETA, eq):
                pat = livres[i] if i < len(livres) else None
                if pat is None:
                    pid = f"extra{i}"
                    pat = self.c["patrocinadores"][pid] = dict(copy.deepcopy(livres[0]), id=pid)
                pat["contrato"] = {"equipe": eq["id"], "valor": 1, "pagamento": "por_corrida", "duracao": 5,
                                   "unidade": "corridas", "carro": k}
                i += 1
        self.assertIsNone(mercado._sortear_carro(self.st, BETA, equipes, livres[0], random.Random(1)))

    def test_contrato_sem_carro_e_distribuido(self):
        for p in self.c["patrocinadores"].values():
            p["contrato"] = None
        pats = list(self.c["patrocinadores"].values())[:2]
        for pat in pats:
            pat["contrato"] = {"equipe": self.eq["id"], "valor": 1, "pagamento": "por_corrida", "duracao": 5,
                               "unidade": "corridas"}
        carros.distribuir_patrocinios(self.st, BETA)
        self.assertEqual(sorted(p["contrato"]["carro"] for p in pats), [1, 2])


class TestValidacao(unittest.TestCase):
    def test_opcoes_e_carro(self):
        caminho = next(c for c in db.arquivos_do_ano(2026) if "beta" in c)
        d = db.carregar_arquivo(caminho)
        self.assertEqual(db.validar_por_carro(d), [])
        r = d["categoria"]["regras"]
        r.update(cobranca_partes=None, patrocinio_por=None, patrocinadores_por_carro=None)   # editor: em branco
        self.assertEqual(db.validar_por_carro(d), [])
        self.assertTrue(carros.cobranca_por_carro(d["categoria"]))
        self.assertFalse(carros.patrocinio_por_carro(d["categoria"]))
        r.update(cobranca_partes="x", patrocinio_por="y", patrocinadores_por_carro=0)
        self.assertEqual(len(db.validar_por_carro(d)), 3)
        r.update(cobranca_partes="por_equipe", patrocinio_por="carro", patrocinadores_por_carro=1)
        com = [p for p in d["patrocinadores"] if p.get("contrato")]
        com[0]["contrato"]["carro"] = 3
        self.assertTrue(any("'carro' deve ser de 1 a 2" in e for e in db.validar_por_carro(d)))
        com[0]["contrato"]["carro"] = 1
        com[1]["contrato"].update(carro=1, equipe=com[0]["contrato"]["equipe"])
        self.assertTrue(any("máximo 1 por carro" in e for e in db.validar_por_carro(d)))


if __name__ == "__main__":
    unittest.main()
