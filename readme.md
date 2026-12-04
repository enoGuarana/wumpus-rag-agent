# Wumpus Lab · RAG Agent

[![Tests and container](https://github.com/enoGuarana/wumpus-rag-agent/actions/workflows/python-tests.yml/badge.svg)](https://github.com/enoGuarana/wumpus-rag-agent/actions/workflows/python-tests.yml)
[![MIT](https://img.shields.io/badge/license-MIT-c9f582)](LICENSE)

Laboratório de agentes em um mundo parcialmente observável. Execute mapas reproduzíveis, acompanhe cada decisão e compare estratégias com resultados auditáveis.

[**Explore os resultados comparativos no navegador ↗**](https://enoguarana.github.io/wumpus-rag-agent/) · [Código e simulador local](#executar)

**Comece sem API:** a interface compara o agente reativo original com um agente lógico que explora células seguras. A CLI também permite avaliar RAG com um LLM configurado, local ou remoto.

![Interface real do Wumpus Lab: configuração, métricas e replay](docs/screens/desktop.png)

[Ver tela mobile](docs/screens/mobile.png) · [Dados 4×4](docs/results/4x4-seed42/results.json) · [Dados 6×6](docs/results/6x6-seed42/results.json) · [Notebook histórico](Thinking_Like_a_Machine_Propositional_Logic_vs_RAG_Agent_Benchmark.ipynb)

## Executar

Python 3.11–3.14:

```bash
python -m venv .venv
# Windows PowerShell: .\.venv\Scripts\Activate.ps1
# Linux/macOS: source .venv/bin/activate
python -m pip install -r requirements.txt
python -m waitress --listen=127.0.0.1:8080 app:app
```

Abra **http://127.0.0.1:8080**. Escolha o mapa, a semente e a densidade de poços. Clique em **Simular agentes**, selecione o episódio e use o replay. A interface permite até 30 mapas por execução; a CLI permite até 1.000.

Também funciona com `docker compose up --build -d --wait`. Para parar: `docker compose down`. O Compose publica somente em `127.0.0.1:8080`; não constitui hospedagem pública.

## Resultados medidos

Execução local em Windows, Python 3.14, **500 mundos por tamanho × 2 agentes = 2.000 episódios**. Sementes 42–541, densidade de poços 20%, início `(0,0)` voltado ao norte, limite `4 × tamanho²` ações. Os agentes recebem exatamente os mesmos mapas em cada comparação.

| Mapa | Agente | Sucesso | IC 95% | Saída sem ouro | Limite atingido | Passos médios | Recompensa média |
|---|---|---:|---|---:|---:|---:|---:|
| 4×4 | Reativo | 68/500 · **13,6%** | 10,9–16,9% | 0 | 432 | 55,99 | −120,65 |
| 4×4 | Lógico | 169/500 · **33,8%** | 29,8–38,1% | 331 | 0 | 7,39 | 26,75 |
| 6×6 | Reativo | 27/500 · **5,4%** | 3,7–7,7% | 0 | 473 | 136,50 | −267,37 |
| 6×6 | Lógico | 103/500 · **20,6%** | 17,3–24,4% | 397 | 0 | 13,13 | 7,68 |

O lógico ganhou **20,2 pontos percentuais** de sucesso em 4×4 e **15,2 pontos** em 6×6 nesta amostra. Não houve mortes nem erros nos dois agentes. O reativo frequentemente gira ou tenta atirar até esgotar o limite; o lógico encerra ao não encontrar uma fronteira comprovadamente segura. Portanto, menos passos também refletem desistências, não apenas eficiência para encontrar ouro.

**Esses resultados não medem um LLM.** Não foram feitas chamadas a um modelo real nesta atualização. O caminho RAG é validado por testes com respostas controladas; não há taxa de sucesso RAG inventada nem fallback disfarçado de geração.

Para reproduzir:

```bash
python main.py --episodes 500 --seed 42 --grid-size 4 --output results/4x4
python main.py --episodes 500 --seed 42 --grid-size 6 --output results/6x6
python main.py --episodes 20 --seed 42 --trace --output results/replay
```

Cada pasta contém `results.json` e `episodes.csv`: configuração, desfechos, ações executadas, recompensa, duração por episódio, tokens informados pelo provedor, SHA do mapa, resumo estatístico e proveniência. `--trace` inclui posições, percepções, ações, justificativas e IDs dos documentos recuperados. Um diretório com resultado existente não é sobrescrito.

Os arquivos publicados registram a revisão-base, árvore de trabalho modificada e SHA-256 do código avaliado. A reexecução reproduz mapas e decisões dos agentes determinísticos; horários e latências variam. Latência inclui o loop de decisão/ambiente, mas exclui criação do modelo e carregamento inicial; não é um teste de carga da aplicação.

## Agentes e metodologia

| Agente | Como decide | Limitação explícita |
|---|---|---|
| `reactive` | Regras originais: brilho → pegar, colisão → virar, fedor → atirar, brisa → virar | Sem memória espacial; pode repetir ações inúteis |
| `logic` | Infere segurança pela ausência de brisa/fedor, acumula evidências e usa busca em largura para navegar | Conservador; não é um solver SAT completo e pode abandonar mapas solucionáveis |
| `rag` | Recupera até 3 passagens, inclui percepções/memória/proposta simbólica e pede uma ação ao LLM | Híbrido guiado pelo lógico; não isola o efeito da recuperação; depende do modelo e pode errar |

- A regra desta variante é **recolher ouro = sucesso**. Não exige retornar com o ouro, diferentemente de outras formulações do Wumpus.
- Uma única flecha por episódio. Um tiro custa −10, uma ação comum −1, morte −100 e coleta +100. Tentar atirar sem flecha continua custando −10, sem produzir outro disparo.
- `success`, `death`, `exit`, `timeout` e `error` são categorias distintas. Erros entram no denominador; não desaparecem das métricas.
- A geração mantém ouro, Wumpus e poços distintos e fora da entrada. Poços são amostrados nas células restantes; a densidade configurada não é a fração exata de todas as células.
- **Sem filtro de solvabilidade:** alguns mundos podem não permitir alcançar ouro. O mapa completo é usado apenas pelo ambiente e pela visualização, nunca pelo agente.
- IC de Wilson de 95% descreve a incerteza da proporção nessa amostragem. Não é um intervalo para a diferença pareada, nem garantia de desempenho geral.
- Os testes cobrem isolamento de sementes, pareamento dos mapas, segurança das ações lógicas, mecânica da flecha, contagem de passos, falhas do LLM, API e artefatos CLI.

## RAG com um modelo real

A base versionada é [`knowledge.json`](src/agents/knowledge.json). A recuperação lexical usa interseção de palavras ponderada por frequência inversa dos documentos e normalização por tamanho. Não requer FAISS, embeddings ou arquivos externos. Documentos, pontuações e proposta simbólica são incluídos no prompt. O LLM recebe apenas percepções e memória observada.

```powershell
python -m pip install -r requirements-rag.txt
$env:OPENAI_API_KEY="sua-chave"
$env:LLM_MODEL="identificador-do-modelo"
python main.py --include-rag --episodes 10 --seed 42 --trace --output results/with-rag
```

No Bash, use `export OPENAI_API_KEY=...` e `export LLM_MODEL=...`. Para um servidor local compatível com **Chat Completions**, configure `OPENAI_BASE_URL` ou `--base-url http://127.0.0.1:8000/v1`, a credencial aceita pelo servidor e o identificador do modelo carregado. A implementação envia `temperature=0` e `max_tokens=30`; o endpoint/modelo deve suportar esses parâmetros. O projeto não instala nem baixa pesos de modelos.

`--include-rag` acrescenta o RAG à comparação pareada; `--agent rag` executa somente ele. Cada ação pode gerar uma chamada, com timeout de 20 segundos e sem tentativas automáticas. Ações fora do enum, erros do provedor e timeouts encerram aquele episódio como `error`; a classe do erro é registrada sem mensagens que possam revelar credenciais. Tokens são os reportados pelo provedor, não uma estimativa de custo; ausência de uso reportado não comprova consumo zero. A interface web nunca chama serviços de LLM.

Para uma comparação científica do RAG, registre o modelo/versão e parâmetros e acrescente repetições, avaliação da recuperação e uma ablação sem documentos. Temperatura zero não garante determinismo do provedor. O corpus pequeno serve para estudar o fluxo; não demonstra vantagem de embeddings ou de RAG sobre lógica.

## Infraestrutura e validação

- Flask com [Waitress](https://flask.palletsprojects.com/en/stable/deploying/waitress/), debug desativado, dependências de runtime fixadas e dependências opcionais separadas.
- `GET /healthz` para saúde; `POST /api/simulate` aceita JSON com `episodes`, `grid_size`, `seed`, `pit_density`. Limite de corpo 4 KB; entradas inválidas retornam HTTP 400 e corpos excessivos 413.
- Contêiner executado como usuário não root. Compose com filesystem somente leitura, `/tmp` limitado, capacidades removidas, limites de CPU/memória e healthcheck.
- CI executa testes e lint em Python 3.11, 3.12, 3.13 e 3.14, publica artefatos do benchmark, verifica a interface com Chromium e constrói/testa o contêiner.
- Layout responsivo, operação por teclado, foco visível e respeito a movimento reduzido. Replay animado somente após comando do usuário.

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -q
python -m ruff check .
python -m ruff format --check .

# Teste de navegador e capturas das telas
python -m pip install playwright
python -m playwright install chromium
python scripts/browser_smoke.py
```

No Windows, `BROWSER_CHANNEL=msedge` seleciona o Edge instalado. Capturas vão para `results/screens`; `SCREENSHOT_DIR` muda o destino. O script testa replay, controles, exportação, tela mobile, mapa 8×8 e recuperação após falha de rede.

O serviço não persiste sessões e ainda não inclui autenticação, rate limiting distribuído, TLS nem telemetria de produção. Para exposição pública, configure esses itens no proxy/plataforma. O contêiner padrão contém somente os agentes locais; execute experimentos RAG no ambiente com `requirements-rag.txt`.

## Organização

```text
src/core/environment.py    mecânica e geração dos mundos
src/agents/                reativo, lógico, RAG e corpus
src/benchmark.py           motor único da CLI e da API
main.py                    experimentos e exportação
app.py                     interface e API local
templates/ + static/       painel e replay sem framework JS
tests/                     testes de comportamento e regressão
scripts/browser_smoke.py   validação de navegador
docs/                      telas reais e resultados medidos
```

O [notebook original](Thinking_Like_a_Machine_Propositional_Logic_vs_RAG_Agent_Benchmark.ipynb) permanece como experimento histórico independente, com Z3/FAISS/Flan-T5 e amostra preliminar de 20 episódios. Não foi reexecutado nesta atualização; seus resultados e regras não devem ser misturados com as métricas da CLI atual.

MIT © 2026 João Victor Rikio Enomoto
