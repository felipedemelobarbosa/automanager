"""Carreira de diretor de equipe (diretoria, reputação, vagas, ofertas, candidaturas, demissão), várias equipes por jogador
(uma por categoria) e contas do multijogador."""
import copy
import os
import random
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from automanager import db, state, routines, gerencia, acoes, economia, multiplayer as mp  # noqa: E402

ALFA, BETA = "formula_alfa", "formula_beta"


def jogo(cid=ALFA, eid="nordwind", carreira=True):
    st = state.novo_jogo(db.arquivos_do_ano(2026), semente=6)
    state.escolher_equipe(st, cid, eid)
    st["carreira_tecnico"] = carreira
    gerencia.definir_metas(st)
    return st


def ia(st, cid, exceto=()):
    return [e["id"] for e in st["categorias"][cid]["equipes"].values() if e.get("ativa") and e["id"] not in exceto]


def posicoes(mapa):
    """posicao_atual simulada: {eid: posição}; as demais ficam na meta."""
    def f(st, cid, eid, ano=None):
        return mapa.get(eid, (st["categorias"][cid]["equipes"][eid].get("diretoria") or {}).get("meta"))
    return f


class TestDiretoria(unittest.TestCase):
    def test_metas_unicas_por_categoria(self):
        st = jogo()
        for cid in (ALFA, BETA):
            metas = sorted(e["diretoria"]["meta"] for e in st["categorias"][cid]["equipes"].values() if e.get("ativa"))
            self.assertEqual(metas, list(range(1, len(metas) + 1)))

    def test_vaga_so_de_equipe_da_ia_em_crise(self):
        st = jogo()
        st["semana"] = gerencia.SEMANA_JANELA
        crise = {eid: 99 for eid in ia(st, ALFA)}                 # todas muito abaixo da meta
        with mock.patch.object(gerencia, "posicao_atual", posicoes(crise)):
            gerencia.semanal(st, random.Random(1))
        abertas = {(v["categoria"], v["equipe"]) for v in gerencia.vagas(st)}
        self.assertNotIn((ALFA, "nordwind"), abertas)              # a do jogador nunca vira vaga
        self.assertGreater(len([1 for c, _ in abertas if c == ALFA]), 3)
        self.assertTrue(any("MERCADO DE DIRETORES DE EQUIPE" in n["texto"] for n in st["noticias"]))

    def test_desligada_nao_faz_nada(self):
        st = jogo(carreira=False)
        st["semana"] = gerencia.SEMANA_JANELA
        with mock.patch.object(gerencia, "posicao_atual", posicoes({eid: 99 for eid in ia(st, ALFA)})):
            routines.avancar_semana(st, random.Random(1))
        self.assertEqual(gerencia.vagas(st), [])


class TestMercadoDeTecnicos(unittest.TestCase):
    def abrir(self, st, cid, eid, req=0):
        st["semana"] = gerencia.SEMANA_JANELA
        gerencia.dados(st)["vagas"][f"{cid}/{eid}"] = {"categoria": cid, "equipe": eid, "ano": st["ano"],
                                                       "requisito": req}

    def test_oferta_aceita_vale_na_virada(self):
        st = jogo()
        alvo = ia(st, ALFA, ["nordwind"])[0]
        self.abrir(st, ALFA, alvo)
        gerencia.dados(st)["ofertas"].append({"conta": "voce", "categoria": ALFA, "equipe": alvo, "ano": st["ano"],
                                              "semana": st["semana"]})
        self.assertEqual(gerencia.saidas_possiveis(st, "voce", ALFA), [(ALFA, "nordwind")])   # uma por categoria
        self.assertIsNotNone(acoes.executar(st, "aceitar_oferta_tecnico", categoria=ALFA, equipe=alvo, sai=None))
        self.assertIsNone(acoes.executar(st, "aceitar_oferta_tecnico", categoria=ALFA, equipe=alvo,
                                         sai=[ALFA, "nordwind"]))
        self.assertEqual(gerencia.vagas(st), [])
        with mock.patch.object(gerencia, "posicao_atual", posicoes({})):
            gerencia.virada(st, st["ano"])
        self.assertEqual(state.equipes_do_usuario(st), [(ALFA, alvo)])
        self.assertEqual(st["usuario"], {"categoria": ALFA, "equipe": alvo})
        self.assertFalse(state.eh_humana(st, ALFA, "nordwind"))   # a antiga volta para a IA

    def test_somar_equipe_de_outra_categoria(self):
        st = jogo()
        alvo = ia(st, BETA)[0]
        self.abrir(st, BETA, alvo)
        gerencia.dados(st)["ofertas"].append({"conta": "voce", "categoria": BETA, "equipe": alvo, "ano": st["ano"],
                                              "semana": st["semana"]})
        self.assertIn(None, gerencia.saidas_possiveis(st, "voce", BETA))
        self.assertIsNone(gerencia.aceitar_oferta(st, "voce", BETA, alvo, None))
        with mock.patch.object(gerencia, "posicao_atual", posicoes({})):
            gerencia.virada(st, st["ano"])
        self.assertEqual(sorted(state.equipes_do_usuario(st)), sorted([(ALFA, "nordwind"), (BETA, alvo)]))
        self.assertEqual(state.humanas(st), {(ALFA, "nordwind"), (BETA, alvo)})

    def test_candidatura_respondida_na_semana_seguinte(self):
        st = jogo()
        forte, fraca = ia(st, ALFA, ["nordwind"])[:2]
        self.abrir(st, ALFA, forte, req=95)
        self.abrir(st, ALFA, fraca, req=10)
        self.assertIsNone(gerencia.candidatar(st, "voce", ALFA, forte, (ALFA, "nordwind")))
        st["semana"] += 1
        gerencia._responder_candidaturas(st)
        self.assertEqual(gerencia.acordos(st), [])                 # reputação 50 < 95 - 5
        self.assertIsNone(gerencia.candidatar(st, "voce", ALFA, fraca, (ALFA, "nordwind")))
        gerencia._responder_candidaturas(st)                       # mesma semana: ainda sem resposta
        self.assertEqual(gerencia.acordos(st), [])
        st["semana"] += 1
        gerencia._responder_candidaturas(st)
        self.assertEqual(gerencia.acordos(st)[0]["equipe"], fraca)

    def test_fora_da_janela(self):
        st = jogo()
        alvo = ia(st, ALFA, ["nordwind"])[0]
        self.abrir(st, ALFA, alvo)
        st["semana"] = 10
        self.assertIn("janela", gerencia.candidatar(st, "voce", ALFA, alvo, (ALFA, "nordwind")))


class TestDemissao(unittest.TestCase):
    def test_duas_temporadas_ruins_vaga_em_categoria_inferior(self):
        st = jogo()
        st["categorias"][ALFA]["equipes"]["nordwind"]["diretoria"].update(meta=1, ruins=1)
        rep0 = st["gerente"]["reputacao"] if "gerente" in st else gerencia.REPUTACAO_INICIAL
        with mock.patch.object(gerencia, "posicao_atual", posicoes({"nordwind": 10})):
            gerencia.virada(st, st["ano"])
        (cid, eid), = state.equipes_do_usuario(st)
        self.assertEqual(cid, BETA)                                # Fórmula Beta: tier 2
        self.assertLess(st["gerente"]["reputacao"], rep0)
        self.assertTrue(any("DEMISSÃO" in n["texto"] for n in st["noticias"]))
        self.assertIsNone(st.get("fim_de_jogo"))

    def test_uma_temporada_ruim_so_avisa(self):
        st = jogo()
        st["categorias"][ALFA]["equipes"]["nordwind"]["diretoria"].update(meta=1, ruins=0)
        with mock.patch.object(gerencia, "posicao_atual", posicoes({"nordwind": 10})):
            gerencia.virada(st, st["ano"])
        self.assertEqual(state.equipes_do_usuario(st), [(ALFA, "nordwind")])
        self.assertEqual(st["categorias"][ALFA]["equipes"]["nordwind"]["diretoria"]["ruins"], 1)

    def test_na_categoria_mais_baixa_fica_na_mesma(self):
        st = jogo(BETA, ia(state.novo_jogo(db.arquivos_do_ano(2026), semente=6), BETA)[0])
        cid, eid = state.equipes_do_usuario(st)[0]
        st["categorias"][cid]["equipes"][eid]["diretoria"].update(meta=1, ruins=1)
        with mock.patch.object(gerencia, "posicao_atual", posicoes({eid: 12})):
            gerencia.virada(st, st["ano"])
        (cid2, eid2), = state.equipes_do_usuario(st)
        self.assertEqual(cid2, BETA)
        self.assertNotEqual(eid2, eid)


class TestVariasEquipes(unittest.TestCase):
    def test_uma_por_categoria_e_eventos_da_semana(self):
        st = state.novo_jogo(db.arquivos_do_ano(2026), semente=6)
        state.escolher_equipe(st, ALFA, "nordwind")
        b = ia(st, BETA)[0]
        state.escolher_equipe(st, BETA, b, somar=True)
        state.escolher_equipe(st, BETA, ia(st, BETA)[1], somar=True)      # troca a da Beta, não soma outra
        self.assertEqual(len(state.equipes_do_usuario(st)), 2)
        self.assertEqual(state.quem(st, ALFA, "nordwind"), "Sua equipe")
        # semana com corrida nas duas categorias
        semanas = {e["semana"] for e in st["categorias"][ALFA]["calendario"] if e.get("ativo") and e["especie"] == "corrida"} & \
            {e["semana"] for e in st["categorias"][BETA]["calendario"] if e.get("ativo") and e["especie"] == "corrida"}
        st["semana"] = min(semanas)
        pend = routines.eventos_pendentes_do_usuario(st)
        self.assertEqual({p[0] for p in pend}, {ALFA, BETA})
        self.assertEqual(pend[0][0], st["usuario"]["categoria"])          # a equipe em foco primeiro
        routines.deixar_no_automatico(st, pend[0][0], pend[0][2])
        self.assertEqual(len(routines.eventos_pendentes_do_usuario(st)), 1)

    def test_falencia_de_uma_nao_encerra_o_jogo(self):
        st = state.novo_jogo(db.arquivos_do_ano(2026), semente=6)
        state.escolher_equipe(st, ALFA, "nordwind")
        b = ia(st, BETA)[0]
        state.escolher_equipe(st, BETA, b, somar=True)
        economia.falir(st, BETA, st["categorias"][BETA]["equipes"][b])
        self.assertIsNone(st.get("fim_de_jogo"))
        self.assertEqual(state.equipes_do_usuario(st), [(ALFA, "nordwind")])
        self.assertEqual(st["usuario"]["categoria"], ALFA)


class TestMultijogador(unittest.TestCase):
    def liga(self):
        st = state.novo_jogo(db.arquivos_do_ano(2026), semente=6)
        self.b = ia(st, BETA)[0]
        mp.criar_liga(st, "Liga", [{"nome": "Ana", "categoria": ALFA, "equipe": "vortex", "senha": "a"},
                                   {"nome": "Ana", "categoria": BETA, "equipe": self.b, "senha": "a"},
                                   {"nome": "Bia", "categoria": ALFA, "equipe": "tucano", "senha": "b"}],
                      carreira=True)
        return st

    def test_conta_com_duas_equipes_um_arquivo(self):
        st = self.liga()
        js = st["multiplayer"]["jogadores"]
        self.assertEqual({k: v["conta"] for k, v in js.items()}, {"ana": "ana", "ana2": "ana", "bia": "bia"})
        sj = mp.entrar(copy.deepcopy(mp.versao_jogadores(st)), "ana", "a")
        self.assertEqual(mp.equipes_da_sessao(sj), [(ALFA, "vortex"), (BETA, self.b)])
        self.assertIsNone(acoes.executar(sj, "emprestimo", valor=1000000, prazo=None))
        mp.focar_vaga(sj, BETA)
        self.assertIsNone(acoes.executar(sj, "emprestimo", valor=500000, prazo=None))
        arq = mp.salvar_ordens(sj, os.path.join(tempfile.mkdtemp(), "ana.json"))
        self.assertEqual(mp.importar_ordens(st, mp.ler_ordens(arq)), "ana")
        self.assertEqual(sorted(st["multiplayer"]["recebidas"]), ["ana", "ana2"])
        mp.pular(st, "bia")
        self.assertEqual(mp.rodar_semana(st, random.Random(1))["erros"], [])
        for cid, eid in ((ALFA, "vortex"), (BETA, self.b)):
            self.assertEqual(len(st["categorias"][cid]["equipes"][eid]["emprestimos"]), 1)

    def test_criacao_recusa_duas_na_mesma_categoria_ou_senha_diferente(self):
        for jogs in ([{"nome": "Ana", "categoria": ALFA, "equipe": "vortex", "senha": "a"},
                      {"nome": "ana", "categoria": ALFA, "equipe": "tucano", "senha": "a"}],
                     [{"nome": "Ana", "categoria": ALFA, "equipe": "vortex", "senha": "a"},
                      {"nome": "Ana", "categoria": BETA, "equipe": "falke", "senha": "x"}]):
            with self.assertRaises(mp.ErroLiga):
                mp.criar_liga(state.novo_jogo(db.arquivos_do_ano(2026), semente=6), "X", jogs)

    def test_acordo_precisa_do_comissario(self):
        st = self.liga()
        alvo = ia(st, ALFA, ["vortex", "tucano"])[0]
        st["semana"] = gerencia.SEMANA_JANELA
        gerencia.dados(st)["vagas"][f"{ALFA}/{alvo}"] = {"categoria": ALFA, "equipe": alvo, "ano": st["ano"],
                                                         "requisito": 0}
        # Bia (reputação maior) e Ana se candidatam à mesma vaga: vence a maior reputação
        st["multiplayer"].setdefault("contas", {})
        gerencia.contas(st)["bia"]["rec"]["reputacao"] = 70
        self.assertIsNone(gerencia.candidatar(st, "ana", ALFA, alvo, (ALFA, "vortex")))
        self.assertIsNone(gerencia.candidatar(st, "bia", ALFA, alvo, (ALFA, "tucano")))
        st["semana"] += 1
        gerencia._responder_candidaturas(st)
        (a,) = gerencia.acordos(st)
        self.assertEqual((a["conta"], a["aprovado"]), ("bia", False))
        with mock.patch.object(gerencia, "posicao_atual", posicoes({})):
            copia = copy.deepcopy(st)
            gerencia.virada(copia, copia["ano"])                    # sem aprovação: cai
            self.assertEqual(copia["multiplayer"]["jogadores"]["bia"]["equipe"], "tucano")
            gerencia.aprovar(st, 0, True)
            gerencia.virada(st, st["ano"])
        self.assertEqual(st["multiplayer"]["jogadores"]["bia"]["equipe"], alvo)
        self.assertNotIn((ALFA, "tucano"), state.humanas(st))

    def test_demitido_no_multijogador_ganha_vaga_e_mantem_a_senha(self):
        st = self.liga()
        st["categorias"][ALFA]["equipes"]["tucano"]["diretoria"] = {"ano": st["ano"], "meta": 1, "n": 10, "ruins": 1}
        with mock.patch.object(gerencia, "posicao_atual", posicoes({"tucano": 10})):
            gerencia.virada(st, st["ano"])
        js = st["multiplayer"]["jogadores"]
        ativas = [(k, v["categoria"]) for k, v in js.items() if v["conta"] == "bia" and not v.get("eliminado")]
        self.assertEqual(len(ativas), 1)
        self.assertEqual(ativas[0][1], BETA)
        sj = mp.entrar(copy.deepcopy(mp.versao_jogadores(st)), ativas[0][0], "b")
        self.assertEqual(sj["usuario"]["categoria"], BETA)


if __name__ == "__main__":
    unittest.main()
