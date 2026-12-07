"""Listas de números gravadas como texto pelo editor antigo voltam a ser listas ao abrir database / save."""
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from automanager import db  # noqa: E402


def _regravar(lista, vezes):
    """Simula o editor antigo: 1ª gravação vira texto; cada nova gravação junta os caracteres com ', '."""
    s = ", ".join(str(x) for x in lista)
    for _ in range(vezes - 1):
        s = ", ".join(str(x) for x in s)
    return s


class TestListasNumTexto(unittest.TestCase):
    def test_texto_simples_e_regravado(self):
        pts = [20, 16, 14, 12, 10, 8, 6, 5, 4, 3, 2, 1]
        for vezes in (1, 2, 3):
            self.assertEqual(db.texto_para_lista_num(_regravar(pts, vezes)), pts)
        self.assertEqual(db.texto_para_lista_num("0.05, 0.1"), [0.05, 0.1])
        self.assertEqual(db.texto_para_lista_num("2, 4"), [2, 4])               # algarismos: não confunde com "24"
        self.assertEqual(db.texto_para_lista_num(_regravar([2, 4], 3)), [2, 4])
        self.assertIsNone(db.texto_para_lista_num("abc"))

    def test_reparar_categoria_e_calendario(self):
        d = {"categoria": {"pontuacao": {"posicoes": _regravar([10, 6, 4], 3), "pole": 1},
                           "regulamento": {"limite_duracao": "2, 4"}},
             "calendario": [{"id": "x", "anos_entrada": "2028, 2030"}]}
        self.assertEqual(db.reparar_listas_num(d), 3)
        self.assertEqual(d["categoria"]["pontuacao"]["posicoes"], [10, 6, 4])
        self.assertEqual(d["categoria"]["regulamento"]["limite_duracao"], [2, 4])
        self.assertEqual(d["calendario"][0]["anos_entrada"], [2028, 2030])
        self.assertEqual(db.reparar_listas_num(d), 0)

    def test_carregar_arquivo_repara(self):
        caminho = os.path.join(os.path.dirname(__file__), "..", "database", "2026", "formula_alfa_2026.json")
        with open(caminho, encoding="utf-8") as f:
            d = json.load(f)
        original = list(d["categoria"]["pontuacao"]["posicoes"])
        d["categoria"]["pontuacao"]["posicoes"] = _regravar(original, 2)
        with tempfile.TemporaryDirectory() as tmp:
            novo = os.path.join(tmp, "cat.json")
            with open(novo, "w", encoding="utf-8") as f:
                json.dump(d, f)
            self.assertEqual(db.carregar_arquivo(novo)["categoria"]["pontuacao"]["posicoes"], original)


if __name__ == "__main__":
    unittest.main()
