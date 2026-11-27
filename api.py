import json
import os
import sqlite3
from contextlib import asynccontextmanager, closing
from pathlib import Path
from typing import Annotated

from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field, StringConstraints, field_validator

from modelo import normalizar, recomendar

Texto = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
Tema = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=60)]


class Preferencias(BaseModel):
    temas: list[Tema] = Field(max_length=30)

    @field_validator("temas")
    @classmethod
    def padronizar(cls, temas):
        return normalizar(temas)


class NovoUsuario(BaseModel):
    nome: Texto


class NovoLivro(Preferencias):
    titulo: Texto
    temas: list[Tema] = Field(min_length=1, max_length=30)


class Usuario(NovoUsuario, Preferencias):
    id: int


class Livro(NovoLivro):
    id: int


class Indicacao(Livro):
    em_comum: list[str]
    pontuacao: float


def criar_app(caminho=None):
    banco = Path(caminho or os.getenv("ESTANTE_DB", "dados/estante.db"))

    def conectar():
        conn = sqlite3.connect(banco, timeout=10)
        conn.row_factory = sqlite3.Row
        return conn

    @asynccontextmanager
    async def iniciar(app):
        banco.parent.mkdir(parents=True, exist_ok=True)
        with closing(conectar()) as conn, conn:
            conn.execute("CREATE TABLE IF NOT EXISTS usuarios (id INTEGER PRIMARY KEY, nome TEXT NOT NULL, temas TEXT NOT NULL)")
            conn.execute("CREATE TABLE IF NOT EXISTS livros (id INTEGER PRIMARY KEY, titulo TEXT NOT NULL, temas TEXT NOT NULL)")
            # A reserva de escrita mantém a carga inicial única entre processos.
            conn.execute("BEGIN IMMEDIATE")
            if not conn.execute("SELECT 1 FROM livros LIMIT 1").fetchone():
                arquivo = Path(__file__).with_name("catalogo.json")
                for livro in json.loads(arquivo.read_text(encoding="utf-8")):
                    conn.execute("INSERT INTO livros(titulo, temas) VALUES (?, ?)",
                                 (livro["titulo"], json.dumps(normalizar(livro["temas"]))))
        yield

    app = FastAPI(title="Estante · Recomendação de livros", version="1.0",
                  description="Cadastre um leitor, informe seus temas e consulte os livros sugeridos.",
                  lifespan=iniciar)

    def listar_livros(conn):
        return [dict(id=r["id"], titulo=r["titulo"], temas=json.loads(r["temas"]))
                for r in conn.execute("SELECT * FROM livros ORDER BY id")]

    @app.post("/usuarios", status_code=201, tags=["Leitores"])
    def adicionar_usuario(dados: NovoUsuario) -> Usuario:
        with closing(conectar()) as conn, conn:
            cursor = conn.execute("INSERT INTO usuarios(nome, temas) VALUES (?, '[]')", (dados.nome,))
            return Usuario(id=cursor.lastrowid, nome=dados.nome, temas=[])

    @app.put("/usuarios/{usuario_id}/preferencias", tags=["Leitores"])
    def atualizar_preferencias(usuario_id: int, dados: Preferencias) -> Usuario:
        """Substitui os temas do leitor. Envie uma lista vazia para limpar o perfil."""
        with closing(conectar()) as conn, conn:
            cursor = conn.execute("UPDATE usuarios SET temas=? WHERE id=?", (json.dumps(dados.temas), usuario_id))
            if not cursor.rowcount:
                raise HTTPException(404, "Leitor não encontrado")
            nome = conn.execute("SELECT nome FROM usuarios WHERE id=?", (usuario_id,)).fetchone()[0]
            return Usuario(id=usuario_id, nome=nome, temas=dados.temas)

    @app.post("/itens", status_code=201, tags=["Catálogo"])
    def adicionar_livro(dados: NovoLivro) -> Livro:
        with closing(conectar()) as conn, conn:
            cursor = conn.execute("INSERT INTO livros(titulo, temas) VALUES (?, ?)",
                                  (dados.titulo, json.dumps(dados.temas)))
            return Livro(id=cursor.lastrowid, **dados.model_dump())

    @app.get("/itens", tags=["Catálogo"])
    def catalogo() -> list[Livro]:
        with closing(conectar()) as conn:
            return listar_livros(conn)

    @app.get("/usuarios/{usuario_id}/recomendacoes", tags=["Recomendações"])
    def recomendacoes(usuario_id: int, limite: int = Query(5, ge=1, le=50)) -> list[Indicacao]:
        """Ordena por afinidade e mostra os temas que explicam cada indicação."""
        with closing(conectar()) as conn:
            leitor = conn.execute("SELECT temas FROM usuarios WHERE id=?", (usuario_id,)).fetchone()
            if leitor is None:
                raise HTTPException(404, "Leitor não encontrado")
            return recomendar(json.loads(leitor["temas"]), listar_livros(conn), limite)

    return app


app = criar_app()
