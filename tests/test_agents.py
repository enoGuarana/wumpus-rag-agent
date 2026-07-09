from unittest.mock import MagicMock, patch

from src.agents.logic_agent import LogicAgent
from src.agents.rag_agent import RAGAgent
from src.core.environment import Percept


def test_logic_agent_grabs_when_glitter():
    agent = LogicAgent()
    action = agent.act(Percept(glitter=True))
    assert action == "GRAB"


def test_logic_agent_turns_after_bump():
    agent = LogicAgent()
    action = agent.act(Percept(bump=True))
    assert action == "TURN_RIGHT"


@patch("src.agents.rag_agent.FAISS")
def test_rag_agent_decides_action(mock_faiss):
    mock_vector_db = MagicMock()
    mock_faiss.load_local.return_value = mock_vector_db

    mock_llm = MagicMock()
    mock_llm.predict.return_value = "FORWARD"
    agent = RAGAgent(vector_db_path="fake/path", llm=mock_llm)

    percept = Percept(stench=False, breeze=False, glitter=False, bump=False, scream=False)
    action = agent.act(percept)

    assert action == "FORWARD"
    assert mock_llm.predict.called
