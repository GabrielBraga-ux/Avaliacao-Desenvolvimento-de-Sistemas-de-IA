import unittest

from modelo import normalizar, recomendar


class ModeloTest(unittest.TestCase):
    def test_normalizacao(self):
        self.assertEqual(normalizar([" MAR ", "mar", "Ficção   Científica"]), ["ficção científica", "mar"])

    def test_afinidade_desempate_e_limite(self):
        livros = [{"id": i, "temas": ts} for i, ts in
                  [(3, ["mar"]), (2, ["mar"]), (1, ["mar", "mistério"]), (4, ["romance"])]]
        ranking = recomendar(["mar", "mistério"], livros, 2)
        self.assertEqual([r["id"] for r in ranking], [1, 2])
        self.assertEqual([r["pontuacao"] for r in ranking], [1, 0.7071])
        self.assertEqual(ranking[0]["em_comum"], ["mar", "mistério"])
