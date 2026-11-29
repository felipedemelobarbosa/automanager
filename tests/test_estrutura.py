"""Estrutura (instalações): obras, manutenção, desgaste, IA, efeitos no desenvolvimento e equipes novas."""
import copy
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from automanager import db, state, estrutura, economia, acoes, desenvolvimento as dev, multiplayer as mp  # noqa: E402

ALFA = "formula_alfa"


def jogo():
    st = state.novo_jogo(db.arquivos_do_ano(2026), semente=7)
    state.escolher_equipe(st, ALFA, "nordwind")
    return st


def temporada(st):
    """Roda só a estrutura por uma temporada inteira e faz a virada."""
    for s in range(1, estrutura.SEMANAS + 1):
        st["semana"] = s
        estrutura.semanal(st)
    estrutura.virada(st, st["ano"])
    st["ano"] += 1
    st["semana"] = 1


class TestEstrutura(unittest.TestCase):
    def setUp(self):
        self.st = jogo()
        self.eq = self.st["categorias"][ALFA]["equipes"]["nordwind"]

    def test_obra_paga_em_parcelas_e_pronta_na_virada(self):
        st, eq = self.st, self.eq
        n0 = eq["recursos"]
        custo = estrutura.custo_obra(st, ALFA, n0, 5)
        self.assertIsNone(acoes.executar(st, "estrutura_obra", pontos=5))
        self.assertIn("No máximo 3", acoes.executar(st, "estrutura_obra", pontos=4))        # limite de 8
        caixa0 = eq["financas"]["caixa"]
        manut = estrutura.manutencao_anual(st, ALFA, eq)
        temporada(st)
        self.assertEqual(eq["recursos"], n0 + 5)
        self.assertAlmostEqual(caixa0 - eq["financas"]["caixa"], custo + manut, delta=1)
        self.assertEqual(estrutura.dados(eq)["hist"][str(st["ano"] - 1)], n0)
        self.assertTrue(any("inaugura" in n["texto"] for n in st["noticias"]))

    def test_ponto_acima_de_50_custa_mais(self):
        self.assertGreater(estrutura.custo_ponto(self.st, ALFA, 80), 2 * estrutura.custo_ponto(self.st, ALFA, 40))

    def test_sem_manutencao_desgasta(self):
        st, eq = self.st, self.eq
        n0 = eq["recursos"]
        self.assertIsNone(acoes.executar(st, "estrutura_manutencao", pagar=False))
        caixa0 = eq["financas"]["caixa"]
        temporada(st)
        self.assertEqual(eq["recursos"], n0 - round(estrutura.desgaste(st, ALFA, n0)))
        self.assertAlmostEqual(eq["financas"]["caixa"], caixa0)
        acoes.executar(st, "estrutura_manutencao", pagar=True)
        n1 = eq["recursos"]
        temporada(st)
        self.assertEqual(eq["recursos"], n1)

    def test_manutencao_entra_nas_despesas_previstas(self):
        st, eq = self.st, self.eq
        com = economia.despesas_fixas_previstas(st, ALFA, eq)
        estrutura.definir_manutencao(st, ALFA, eq, False)
        self.assertAlmostEqual(com - economia.despesas_fixas_previstas(st, ALFA, eq),
                               estrutura.manutencao_anual(st, ALFA, eq))

    def test_equipe_criada_no_jogo_comeca_com_35(self):
        eq = state.criar_equipe(self.st, ALFA, "Arara GP", "Brasil")
        self.assertEqual(eq["recursos"], 35)

    def test_efeitos_centrados_na_media_da_categoria(self):
        st, eq = self.st, self.eq
        m = estrutura.media_base(st, ALFA)
        eq["recursos"] = round(m)
        self.assertEqual(dev.bonus_projeto_novo(st, ALFA, eq), 0)
        base = dev.perda_manutencao(st, ALFA, "chassis")
        self.assertAlmostEqual(dev.perda_manutencao(st, ALFA, "chassis", eq=eq), base, delta=0.01)
        eq["recursos"] = min(100, round(m) + 40)
        self.assertEqual(dev.bonus_projeto_novo(st, ALFA, eq), 4)
        self.assertLess(dev.perda_manutencao(st, ALFA, "chassis", eq=eq), base)
        eq["recursos"] = round(m) - 30
        self.assertEqual(dev.bonus_projeto_novo(st, ALFA, eq), -3)
        self.assertGreater(dev.perda_manutencao(st, ALFA, "chassis", eq=eq), base)
        # o projeto novo já mostra o bônus
        dev.mudar_modo(eq, "chassis", "novo")
        self.assertTrue(all(v == 0 for v in dev.valores_projeto(st, ALFA, eq, "chassis").values()))   # -3 → 0

    def test_ia_constroi_abaixo_da_meta_e_deixa_cair_acima(self):
        st = self.st
        c = st["categorias"][ALFA]
        ia = [e for e in c["equipes"].values() if e.get("ativa") and e["id"] != "nordwind"]
        rica = max(ia, key=lambda e: estrutura.meta(st, ALFA, e))
        pobre = min(ia, key=lambda e: estrutura.meta(st, ALFA, e))
        rica["recursos"] = estrutura.meta(st, ALFA, rica) - 10
        pobre["recursos"] = estrutura.meta(st, ALFA, pobre) + 10
        st["semana"] = 1
        estrutura.semanal(st)
        self.assertTrue(estrutura.obra(st, rica))
        self.assertLessEqual(estrutura.obra(st, rica)["pontos"], 5)                 # metade da distância
        self.assertFalse(estrutura.dados(pobre)["manutencao"])
        self.assertTrue(estrutura.dados(self.eq)["manutencao"])                    # a do jogador não é da IA

    def test_jogo_antigo_nao_muda(self):
        st, eq = self.st, self.eq
        st["estrutura_evolui"] = False
        n0, caixa0 = eq["recursos"], eq["financas"]["caixa"]
        self.assertIsNotNone(acoes.executar(st, "estrutura_obra", pontos=2))
        temporada(st)
        self.assertEqual((eq["recursos"], eq["financas"]["caixa"]), (n0, caixa0))
        self.assertEqual(dev.bonus_projeto_novo(st, ALFA, dict(eq, recursos=99)), 0)

    def test_obra_pelas_ordens_do_multijogador(self):
        st = state.novo_jogo(db.arquivos_do_ano(2026), semente=7)
        mp.criar_liga(st, "Liga", [{"nome": "Ana", "categoria": ALFA, "equipe": "tucano", "senha": "a"}])
        sj = mp.entrar(copy.deepcopy(mp.versao_jogadores(st)), "ana", "a")
        self.assertIsNone(acoes.executar(sj, "estrutura_obra", pontos=3))
        self.assertEqual(mp.importar_ordens(st, mp.ordens_da_sessao(sj)), "ana")


if __name__ == "__main__":
    unittest.main()
