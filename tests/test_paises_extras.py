"""Países acrescentados no editor (database/paises.json): extintos da Wikipedia e criados, com bandeiras."""
import base64
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from automanager import util, imagens, paises  # noqa: E402
from automanager.editor import paises_wiki  # noqa: E402

# PNG 2x1 válido (para testar a gravação da bandeira sem depender de arquivos do jogo)
PNG = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAIAAAABCAYAAAD0In+KAAAAEUlEQVR4nGP4z8DwnwEIGGEMAD7nAvyLZGSKAAAAAElFTkSuQmCC")

TEXTO = """====Southeastern Europe====
* In [[Serbia]]:
** {{flagicon image|Flag of SFR Yugoslavia.svg}} [[Socialist Federal Republic of Yugoslavia]] (1943–1992)
** {{flagicon image|Flag of Yugoslavia (1918–1941).svg}} [[Kingdom of Yugoslavia]] (1929–1943)
* {{flagicon|TCH}} [[Czechoslovak Socialist Republic]] (1948–1989; before 1960 as Czechoslovak Republic)
** {{flag|East Germany}} (1949–1990)
* {{flagcountry|Rhodesia}} (1965–1979)
* {{flagicon image|Old.svg}} [[Ancient Kingdom|Old Kingdom]] (1200–1300)
** {{flagicon image|Flag of SFR Yugoslavia.svg}} [[Socialist Federal Republic of Yugoslavia]] (1943–1992)
"""


class TestPaisesExtras(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.antes = (util.PASTA_DATABASE, imagens.PASTA_IMAGENS)
        util.PASTA_DATABASE = self.tmp
        imagens.PASTA_IMAGENS = os.path.join(self.tmp, "imagens")
        paises.recarregar()

    def tearDown(self):
        util.PASTA_DATABASE, imagens.PASTA_IMAGENS = self.antes
        paises.recarregar()
        shutil.rmtree(self.tmp)

    def test_adicionar_renomear_e_remover(self):
        self.assertIsNone(paises.adicionar("Socialist Federal Republic of Yugoslavia",
                                           "Socialist Federal Republic of Yugoslavia", "extinto", "1943–1992",
                                           "Flag of SFR Yugoslavia.svg"))
        self.assertIn("Socialist Federal Republic of Yugoslavia", paises.PT_PARA_EN)
        imagens.salvar_bytes(PNG, "bandeiras/socialist_federal_republic_of_yugoslavia.png", imagens.LADO_BANDEIRA)
        self.assertIsNone(paises.adicionar("Iugoslávia", "Socialist Federal Republic of Yugoslavia", "extinto",
                                           "1943–1992", substituir="Socialist Federal Republic of Yugoslavia"))
        self.assertEqual(paises.em_portugues("Socialist Federal Republic of Yugoslavia"), "Iugoslávia")
        self.assertEqual(paises.em_portugues("iugoslavia"), "Iugoslávia")
        self.assertEqual(imagens.bandeira("Iugoslávia"), "bandeiras/iugoslavia.png")      # a bandeira foi junto
        self.assertEqual(paises.arquivo_wikimedia("Iugoslávia"), "Flag of SFR Yugoslavia.svg")
        self.assertEqual(paises.info("Iugoslávia")["tipo"], "extinto")
        self.assertIn("Já existe", paises.adicionar("Brasil"))                          # nome da lista fixa
        self.assertIn("Já existe", paises.adicionar("iugoslávia"))
        self.assertIsNotNone(paises.remover("Brasil"))                                   # fixo não sai
        self.assertIsNone(paises.remover("Iugoslávia"))
        self.assertNotIn("Iugoslávia", paises.PT_PARA_EN)

    def test_criado_aparece_na_lista_de_paises_do_jogo(self):
        self.assertIsNone(paises.adicionar("Arcádia", tipo="criado"))
        self.assertIn("Arcádia", paises.PT_PARA_EN)
        self.assertEqual(paises.chave("arcadia"), "arcadia")
        # arquivo de outro lugar: some ao recarregar
        util.PASTA_DATABASE = tempfile.mkdtemp()
        paises.recarregar()
        self.assertNotIn("Arcádia", paises.PT_PARA_EN)
        shutil.rmtree(util.PASTA_DATABASE)

    def test_lista_da_wikipedia(self):
        lista = paises_wiki.ler_lista(TEXTO)
        por = {x["titulo"]: x for x in lista}
        self.assertEqual(len(lista), 6)                                       # sem repetir o artigo
        y = por["Socialist Federal Republic of Yugoslavia"]
        self.assertEqual((y["bandeira"], y["inicio"], y["fim"]), ("Flag of SFR Yugoslavia.svg", 1943, 1992))
        self.assertEqual((por["Czechoslovak Socialist Republic"]["fim"], por["Czechoslovak Socialist Republic"]["bandeira"]),
                         (1989, None))                                         # primeiro intervalo; bandeira do artigo
        self.assertIn("East Germany", por)
        self.assertIn("Rhodesia", por)
        self.assertEqual(por["Ancient Kingdom"]["nome"], "Old Kingdom")


if __name__ == "__main__":
    unittest.main()
