# Estante — recomendação de livros por temas

[Abrir a prévia interativa no navegador](https://gabrielbraga-ux.github.io/Avaliacao-Desenvolvimento-de-Sistemas-de-IA/)

Na prévia, escolha temas para explorar o catálogo e comparar a afinidade de cada livro. A demonstração faz o cálculo no navegador. Os cadastros e a persistência em SQLite estão disponíveis ao executar a API.

**Integrantes:** Gabriel Braga Ledo Luduvico e Thiago Raniery

A Estante responde à pergunta “o que posso ler se gosto de mar e mistério?”. Cada sugestão traz a pontuação e os temas em comum para que o leitor entenda a escolha.

## Executar com Docker

Instale o Docker com o plugin Compose (no Windows, Docker Desktop com contêineres Linux). Com o Docker em execução, abra um terminal na pasta que contém o Dockerfile e rode:

```sh
docker compose up --build
```

Quando o Uvicorn iniciar, abra http://localhost:8000/docs. A primeira construção precisa de internet para obter a imagem e os pacotes. Para encerrar, use Ctrl+C e rode `docker compose down`. O volume nomeado conserva os livros e leitores entre execuções.

## Executar localmente no Windows

Use Python 3.12 com o comando `python` no PATH. Na pasta do projeto, execute no PowerShell:

```powershell
.\instalar.ps1
.\executar.ps1
```

Se preferir executar os comandos diretamente:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-test.txt
.\.venv\Scripts\python.exe -m uvicorn api:app
```

No Linux/macOS, crie o ambiente com `python3.12 -m venv .venv` e use `.venv/bin/python` nos comandos de instalação e execução. O endereço do Swagger é o mesmo nas duas modalidades. O banco local fica em `dados/estante.db`. A variável `ESTANTE_DB` permite escolher outro caminho.

## Demonstração no Swagger UI

Expanda a operação, clique em **Try it out**, preencha os campos e clique em **Execute**. Use o identificador devolvido no primeiro passo nas demais chamadas.

| Passo | Operação | Entrada e resultado esperado |
|---|---|---|
| 1 | POST /usuarios | Envie `{"nome":"Ana"}`. A resposta 201 contém o campo `id`. |
| 2 | GET /itens | Consulte os títulos e escolha temas existentes. |
| 3 | PUT /usuarios/{usuario_id}/preferencias | Envie `{"temas":["mar","mistério"]}`. |
| 4 | GET /usuarios/{usuario_id}/recomendacoes | Com `limite=2` e o catálogo inicial, aparecem **O relógio submerso** (1,0) e **O farol de cobre** (0,8165). Ambos mostram mar e mistério em `em_comum`. |
| 5 | PUT /usuarios/{usuario_id}/preferencias | Substitua os temas por `{"temas":["espaço","ficção científica"]}`. Repita a consulta. **Órbita silenciosa** passa ao primeiro lugar. |
| 6 | POST /itens | Envie `{"titulo":"Sinais no vazio","temas":["espaço","ficção científica"]}`. Consulte novamente com `limite=2`. O novo título aparece junto de **Órbita silenciosa**, ambos com pontuação 1. |

Um leitor sem preferências ou sem correspondências recebe uma lista vazia. O limite padrão é cinco e pode variar de 1 a 50. Um leitor inexistente gera HTTP 404. Dados inválidos, como um título em branco ou limite zero, geram HTTP 422. O contrato OpenAPI está em `/openapi.json`.

## Dados e modelo

O arquivo `catalogo.json` contém 12 títulos fictícios, criados para esta atividade, classificados manualmente por tema. É um conjunto didático reproduzível. Na primeira inicialização a aplicação importa o catálogo para o SQLite. Itens cadastrados pela API passam a participar imediatamente das consultas.

A filtragem baseada em conteúdo representa cada leitor e cada livro por um vetor binário. Cada posição corresponde a um tema, com valor 1 se ele estiver presente e 0 caso contrário. O modelo calcula a similaridade do cosseno diretamente com conjuntos;

```text
afinidade = quantidade de temas em comum / √(quantidade de temas do leitor × quantidade de temas do livro)
```

Para um leitor que escolheu mar e mistério, **O relógio submerso** tem exatamente os dois temas e recebe 2/√4 = 1. **O farol de cobre** também tem aventura e recebe 2/√6 ≈ 0,8165. O denominador considera quantos temas descrevem cada livro. O algoritmo descarta itens sem interseção, ordena pela pontuação integral e desempata pelo menor ID. A resposta arredonda a pontuação para quatro casas decimais.

O uso de preferências explícitas permite recomendar desde o primeiro cadastro de temas, sem histórico de avaliações. A normalização remove duplicatas e uniformiza espaços e maiúsculas. Sinônimos e variações de acentuação continuam distintos. A pontuação mede coincidência temática. O catálogo fictício e a ausência de avaliações reais limitam conclusões sobre satisfação dos leitores.

## Organização e testes

- `api.py` define validação, rotas, ciclo de vida da aplicação e persistência. O SQLite mantém o projeto executável com um serviço e registra alterações em transações.
- `modelo.py` calcula a afinidade independentemente da API e do banco. O modelo percorre o catálogo a cada consulta, uma escolha adequada ao tamanho do conjunto didático.
- `tests/test_modelo.py` verifica normalização, pontuações, desempate e limite.
- `tests/test_api.py` exercita a API com um banco temporário, incluindo cadastro, mudança de preferências, persistência ao reabrir, rejeição de entradas e documentação automática.

Após instalar as dependências de teste, execute na raiz:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

No Linux/macOS, use `.venv/bin/python -m unittest discover -s tests -v`. A suíte contém quatro testes. Cada teste de integração cria uma base isolada.
