import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from api import criar_app


class ApiTest(unittest.TestCase):
    def setUp(self):
        pasta = self.enterContext(tempfile.TemporaryDirectory())
        self.banco = Path(pasta) / "teste.db"
        self.api = self.enterContext(TestClient(criar_app(self.banco)))

    def test_fluxo_do_leitor(self):
        resposta = self.api.post("/usuarios", json={"nome": "Bia"})
        self.assertEqual(resposta.status_code, 201)
        base = "/usuarios/" + str(resposta.json()["id"])
        self.assertEqual(self.api.get(base + "/recomendacoes").json(), [])
        item = self.api.post("/itens", json={"titulo": "Mar aberto", "temas": [" MAR "]})
        self.assertEqual(item.status_code, 201)
        self.assertEqual(self.api.put(base + "/preferencias", json={"temas": ["mar"]}).status_code, 200)
        melhor, = self.api.get(base + "/recomendacoes?limite=1").json()
        self.assertEqual(melhor["id"], item.json()["id"])
        self.assertEqual(melhor["pontuacao"], 1)
        with TestClient(criar_app(self.banco)) as reaberta:
            self.assertEqual(len(reaberta.get("/itens").json()), 13)
            self.assertEqual(reaberta.get(base + "/recomendacoes?limite=1").json(), [melhor])
        self.api.put(base + "/preferencias", json={"temas": ["fantasia"]})
        self.assertTrue(all("fantasia" in r["em_comum"] for r in self.api.get(base + "/recomendacoes").json()))
        self.api.put(base + "/preferencias", json={"temas": []})
        self.assertEqual(self.api.get(base + "/recomendacoes").json(), [])

    def test_erros_e_documentacao(self):
        self.assertEqual(self.api.get("/usuarios/100/recomendacoes").status_code, 404)
        self.assertEqual(self.api.put("/usuarios/100/preferencias", json={"temas": []}).status_code, 404)
        self.assertEqual(self.api.get("/usuarios/1/recomendacoes?limite=0").status_code, 422)
        self.assertEqual(self.api.post("/itens", json={"titulo": "Livro", "temas": [" "]}).status_code, 422)
        self.assertEqual(self.api.get("/docs").status_code, 200)
        self.assertIn("/usuarios", self.api.get("/openapi.json").json()["paths"])
