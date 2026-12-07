"""Multijogador com a liga em andamento: adicionar jogador (sempre com equipe nova), encerrar equipe (de jogador ou
da IA) e incluir equipe da IA – encerrar e incluir valem ao rodar a próxima semana."""
import os
import random
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from automanager import db, state, multiplayer as mp, campeonato  # noqa: E402

ALFA, BETA = "formula_alfa", "formula_beta"


def liga():
    st = state.novo_jogo(db.arquivos_do_ano(2026), semente=4)
    mp.criar_liga(st, "Andamento", [{"nome": "Ana", "categoria": ALFA, "senha": "a", "equipe": "vortex"},
                                    {"nome": "Ana", "categoria": BETA, "senha": "a", "equipe": "prisma"},
                                    {"nome": "Bia", "categoria": ALFA, "senha": "b", "equipe": "tucano"}])
    return st


def contratados(st, cid, eid):
    return [p for p in st["pilotos"].values()
            if any((p.get(k) or {}).get("categoria") == cid and (p.get(k) or {}).get("equipe") == eid
                   for k in ("contrato", "contrato_futuro"))]


class TestAdicionarJogador(unittest.TestCase):
    def test_jogador_novo_com_equipe_nova(self):
        st = liga()
        jid = mp.adicionar_jogador(st, "Caio", "c", BETA)
        j = st["multiplayer"]["jogadores"][jid]
        self.assertIsNone(j["equipe"])
        self.assertEqual(j["conta"], jid)
        sess = mp.entrar(mp.versao_jogadores(st), jid, "c")                 # entra com a senha
        self.assertEqual(sess["usuario"]["categoria"], BETA)
        with self.assertRaises(mp.ErroLiga):
            mp.entrar(mp.versao_jogadores(st), jid, "x")

    def test_mesmo_nome_soma_equipe_na_conta(self):
        st = liga()
        with self.assertRaises(mp.ErroLiga):
            mp.adicionar_jogador(st, "Bia", "errada", BETA)                   # senha diferente
        with self.assertRaises(mp.ErroLiga):
            mp.adicionar_jogador(st, "Bia", "b", ALFA)                        # já tem equipe na Alfa
        jid = mp.adicionar_jogador(st, "Bia", "b", BETA)
        self.assertEqual(st["multiplayer"]["jogadores"][jid]["conta"], "bia")
        self.assertEqual(len(mp.vagas_da_conta(st, "bia")), 2)


class TestEncerrarEIncluir(unittest.TestCase):
    def test_encerrar_equipe_de_jogador_vale_na_proxima_semana(self):
        st = liga()
        c = st["categorias"][ALFA]
        jid = mp.jogador_da_equipe(st, ALFA, "tucano")
        self.assertIsNone(mp.encerrar_equipe(st, ALFA, "tucano"))
        self.assertIsNotNone(mp.encerrar_equipe(st, ALFA, "tucano"))        # já marcada
        self.assertTrue(c["equipes"]["tucano"]["ativa"])                    # ainda não
        self.assertNotIn(jid, mp.faltando(st))                              # não precisa mandar ordens
        pilotos = contratados(st, ALFA, "tucano")
        self.assertTrue(pilotos)
        mp.rodar_semana(st, random.Random(1))
        self.assertFalse(c["equipes"]["tucano"]["ativa"])
        self.assertTrue(c["equipes"]["tucano"]["fora_da_liga"])
        self.assertEqual(contratados(st, ALFA, "tucano"), [])
        self.assertFalse([p for p in c["patrocinadores"].values()
                          if (p.get("contrato") or {}).get("equipe") == "tucano"])
        self.assertEqual(st["multiplayer"]["jogadores"][jid]["eliminado"]["motivo"], "equipe_encerrada")
        self.assertEqual(mp.pendentes(st), [])
        with self.assertRaises(mp.ErroLiga):
            mp.entrar(mp.versao_jogadores(st), jid, "b")

    def test_conta_com_outra_equipe_continua(self):
        st = liga()
        mp.encerrar_equipe(st, ALFA, "vortex")
        mp.rodar_semana(st, random.Random(1))
        self.assertEqual([st["multiplayer"]["jogadores"][k]["categoria"] for k in mp.vagas_da_conta(st, "ana")],
                         [BETA])

    def test_clientes_perdem_o_fornecimento_sem_multa(self):
        st = liga()
        c = st["categorias"][ALFA]
        cliente = c["equipes"]["kestrel"]                                   # motor da Vortex
        self.assertEqual(state.dono_da_parte(st, ALFA, cliente, "motor")["id"], "vortex")
        multas = cliente["financas"]["ano"]["despesas"].get("multas", 0)
        mp.encerrar_equipe(st, ALFA, "vortex")
        mp._aplicar_pendentes(st)
        self.assertIsNone(cliente.get("motor"))
        self.assertEqual(cliente["financas"]["ano"]["despesas"].get("multas", 0), multas)

    def test_pontos_ficam_na_temporada(self):
        st = liga()
        reg = {"evento": "x", "resultado": [{"pos": 1, "piloto": "p", "nome": "P", "equipe": "atlas",
                                             "equipe_nome": "Atlas", "pontos": 25, "status": "Fim",
                                             "nacionalidade": "Brasil"}]}
        campeonato._temporada(st, ALFA)["corridas"].append(reg)
        mp.encerrar_equipe(st, ALFA, "atlas")
        mp._aplicar_pendentes(st)
        self.assertEqual(campeonato.posicao_equipe(st, ALFA, "atlas"), 1)

    def test_incluir_equipe_da_ia_e_cancelar(self):
        st = liga()
        c = st["categorias"][ALFA]
        fora = [e["id"] for e in mp.equipes_para_incluir(st, ALFA)]
        self.assertTrue(fora)
        eid = fora[0]
        self.assertIsNone(mp.incluir_equipe(st, ALFA, eid))
        mp.cancelar_pendente(st, ALFA, eid)
        self.assertEqual(mp.pendentes(st), [])
        mp.incluir_equipe(st, ALFA, eid)
        self.assertIsNotNone(mp.incluir_equipe(st, ALFA, "vortex"))         # já corre
        mp.rodar_semana(st, random.Random(2))
        self.assertTrue(c["equipes"][eid]["ativa"])
        self.assertIsNone(mp.jogador_da_equipe(st, ALFA, eid))              # conduzida pela IA
        self.assertGreater(c["equipes"][eid]["financas"]["caixa"], 0)

    def test_equipe_encerrada_pode_voltar_pela_ia(self):
        st = liga()
        mp.encerrar_equipe(st, ALFA, "atlas")
        mp._aplicar_pendentes(st)
        self.assertIn("atlas", [e["id"] for e in mp.equipes_para_incluir(st, ALFA)])
        mp.incluir_equipe(st, ALFA, "atlas")
        mp._aplicar_pendentes(st)
        eq = st["categorias"][ALFA]["equipes"]["atlas"]
        self.assertTrue(eq["ativa"])
        self.assertNotIn("fora_da_liga", eq)


if __name__ == "__main__":
    unittest.main()
