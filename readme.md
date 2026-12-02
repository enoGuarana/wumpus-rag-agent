# 🏹 Wumpus RAG Agent

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python](https://img.shields.io/badge/python-3.13-blue.svg)](https://www.python.org/downloads/)
[![Flask](https://img.shields.io/badge/Flask-available-green.svg)](https://flask.palletsprojects.com/)
[![Python Tests](https://github.com/enoGuarana/wumpus-rag-agent/actions/workflows/python-tests.yml/badge.svg)](https://github.com/enoGuarana/wumpus-rag-agent/actions/workflows/python-tests.yml)
[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/enoGuarana/wumpus-rag-agent/blob/main/Thinking_Like_a_Machine_Propositional_Logic_vs_RAG_Agent_Benchmark.ipynb)

Uma implementação didática do **Wumpus World** que compara um agente simbólico (`LogicAgent`) com um agente híbrido de **Recuperação-Aumentada por Geração** (`RAGAgent`).

## ✨ O que você encontra aqui

- Ambiente Python do clássico **Wumpus World**
- `LogicAgent` baseado em regras simples
- `RAGAgent` integrado a um LLM + índice FAISS
- Frontend web didático em Flask
- Logs de execução e métricas básicas de comparação
- Testes automatizados prontos para usar

## 🧭 Duas implementações neste repositório

| Onde | Agente lógico | Agente RAG | Para que serve |
|---|---|---|---|
| `Thinking_Like_a_Machine_..._Benchmark.ipynb` | Lógica proposicional com o solver **Z3** (prova que uma casa é segura antes de entrar) | **FAISS** + embeddings `all-MiniLM-L6-v2` + LLM local (Flan-T5), usando o artigo como base de conhecimento | Experimento da iniciação científica: comparação em 20 episódios (taxa de sucesso, latência, passos). Roda no Colab, sem chave de API. |
| `src/` + `app.py` + `main.py` | `LogicAgent` reativo, com regras simples | `RAGAgent` com OpenAI + índice FAISS fornecido por você | Versão didática com ambiente, CLI, interface Flask e testes. |

> Os resultados do notebook são preliminares (20 episódios por agente) e servem como ponto de partida, não como conclusão.

🕹️ Quer só ver a ideia funcionando? Há uma versão jogável no navegador, com um agente lógico que mostra cada inferência: https://enoguarana.github.io/#wumpus

## 🎯 Por que este projeto é útil

Este repositório é ideal para quem quer aprender:

- como um agente simbólico age em um mundo parcialmente observável
- como integrar um modelo de linguagem em uma arquitetura de agentes
- como comparar decisões de agentes de forma prática
- como criar uma interface simples para demonstrar inteligência artificial

## 🚀 Como rodar

### 1. Instale as dependências

```powershell
python -m pip install -r requirements.txt
```

### 2. Execute o frontend

```powershell
python app.py
```

### 3. Abra no navegador

```text
http://127.0.0.1:5000
```

## 🧠 Como executar localmente

### Agente lógico
```powershell
python main.py --agent logic --episodes 10 --grid-size 4
```

### Agente RAG
```powershell
$env:OPENAI_API_KEY="SUA_CHAVE_AQUI"   # Linux/macOS: export OPENAI_API_KEY="SUA_CHAVE_AQUI"
python main.py --agent rag --episodes 10 --grid-size 4
```

> O `RAGAgent` exige uma chave OpenAI e um índice FAISS em `./data/faiss_index`.

## 🧪 Testes

```powershell
python -m pytest -q
```

## 📁 Estrutura do projeto

```text
wumpus-rag-agent/
├── app.py
├── main.py
├── requirements.txt
├── readme.md
├── static/
│   └── style.css
├── templates/
│   └── index.html
├── src/
│   ├── agents/
│   │   ├── base.py
│   │   ├── logic_agent.py
│   │   └── rag_agent.py
│   └── core/
│       └── environment.py
└── tests/
    ├── test_agents.py
    └── test_environment.py
```

## 💡 Próximos passos para evoluir o projeto

- adicionar visualização gráfica do mapa e posição do agente
- tornar o `LogicAgent` mais inteligente com inferência proposicional
- fazer o `RAGAgent` funcionar com modelos locais
- gerar relatórios em CSV e gráficos comparativos
- documentar resultados e conclusões

---

MIT © 2026 João Victor Rikio Enomoto
