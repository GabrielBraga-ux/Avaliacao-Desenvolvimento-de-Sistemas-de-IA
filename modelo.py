"""Recomendação por similaridade do cosseno entre vetores binários de temas."""

from math import sqrt


def normalizar(temas):
    return sorted({" ".join(t.split()).casefold() for t in temas if t.strip()})


def recomendar(preferencias, livros, limite):
    perfil = set(preferencias)
    resultados = []
    for livro in livros:
        temas = set(livro["temas"])
        comuns = sorted(perfil & temas)
        if not comuns:
            continue
        score = len(comuns) / sqrt(len(perfil) * len(temas))
        resultados.append(({**livro, "em_comum": comuns}, score))
    resultados.sort(key=lambda par: (-par[1], par[0]["id"]))
    return [dict(livro, pontuacao=round(score, 4))
            for livro, score in resultados[:limite]]
