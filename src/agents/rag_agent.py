import os
from src.agents.base import BaseAgent
from src.core.environment import Percept

try:
    from langchain_community.vectorstores import FAISS
except ImportError:  # pragma: no cover
    FAISS = None


class RAGAgent(BaseAgent):
    def __init__(self, vector_db_path: str | None = None, llm=None, vector_db=None):
        self.llm = llm
        self.vector_db = vector_db

        if self.llm is None:
            from langchain_openai import ChatOpenAI
            self.llm = ChatOpenAI(model=os.getenv("LLM_MODEL", "gpt-4-turbo"), temperature=0)

        if self.vector_db is None:
            if FAISS is None:
                raise ImportError("langchain_community is required to use RAGAgent")
            if vector_db_path is None:
                raise ValueError("vector_db_path is required when no vector_db is injected")
            self.vector_db = FAISS.load_local(vector_db_path)

    def _retrieve_knowledge(self, query: str):
        return self.vector_db.similarity_search(query, k=2)

    def act(self, percept: Percept) -> str:
        context = self._retrieve_knowledge(str(percept))
        prompt = f"Context: {context}\nPercepts: {percept}\nAction:"
        return self.llm.predict(prompt)
