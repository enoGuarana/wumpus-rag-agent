# 🏹 Wumpus RAG Agent

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python](https://img.shields.io/badge/python-3.13-blue.svg)](https://www.python.org/downloads/)
[![Flask](https://img.shields.io/badge/Flask-available-green.svg)](https://flask.palletsprojects.com/)

Uma implementação didática do **Wumpus World** que compara um agente simbólico (`LogicAgent`) com um agente híbrido de **Recuperação-Aumentada por Geração** (`RAGAgent`).

## ✨ O que você encontra aqui

- Ambiente Python do clássico **Wumpus World**
- `LogicAgent` baseado em regras simples
- `RAGAgent` integrado a um LLM + índice FAISS
- Frontend web didático em Flask
- Logs de execução e métricas básicas de comparação
- Testes automatizados prontos para usar

## 🎯 Por que este projeto é útil

Este repositório é ideal para quem quer aprender:

- como um agente simbólico age em um mundo parcialmente observável
- como integrar um modelo de linguagem em uma arquitetura de agentes
- como comparar decisões de agentes de forma prática
- como criar uma interface simples para demonstrar inteligência artificial

## 🚀 Como rodar

### 1. Instale as dependências

```powershell
& 'C:/Users/Enomoto/AppData/Local/Programs/Python/Python313/python.exe' -m pip install -r requirements.txt
```

### 2. Execute o frontend

```powershell
& 'C:/Users/Enomoto/AppData/Local/Programs/Python/Python313/python.exe' app.py
```

### 3. Abra no navegador

```text
http://127.0.0.1:5000
```

## 🧠 Como executar localmente

### Agente lógico
```powershell
& 'C:/Users/Enomoto/AppData/Local/Programs/Python/Python313/python.exe' main.py --agent logic --episodes 10 --grid-size 4
```

### Agente RAG
```powershell
$env:OPENAI_API_KEY="SUA_CHAVE_AQUI"
& 'C:/Users/Enomoto/AppData/Local/Programs/Python/Python313/python.exe' main.py --agent rag --episodes 10 --grid-size 4
```

> O `RAGAgent` exige uma chave OpenAI e um índice FAISS em `./data/faiss_index`.

## 🧪 Testes

```powershell
& 'C:/Users/Enomoto/AppData/Local/Programs/Python/Python313/python.exe' -m pytest -q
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

MIT © 2026 Wumpus RAG Agent
