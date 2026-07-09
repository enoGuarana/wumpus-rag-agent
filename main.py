import argparse
from src.core.environment import WumpusWorld
from src.agents.logic_agent import LogicAgent
from src.agents.rag_agent import RAGAgent


def create_agent(agent_type: str):
    if agent_type == "rag":
        return RAGAgent(vector_db_path="./data/faiss_index")
    if agent_type == "logic":
        return LogicAgent()
    raise ValueError(f"Unknown agent type: {agent_type}")


def run_simulation(agent_type: str, episodes: int, grid_size: int):
    env = WumpusWorld(grid_size=grid_size)
    agent = create_agent(agent_type)

    episode_metrics = {"success": 0, "death": 0, "steps": []}
    max_steps = grid_size * grid_size * 4

    for episode in range(episodes):
        env.reset()
        agent.reset()
        step_count = 0

        while step_count < max_steps:
            percept = env.get_percepts()
            action = agent.act(percept)
            _, reward, done = env.step(action)
            step_count += 1
            if done:
                if reward > 0:
                    episode_metrics["success"] += 1
                else:
                    episode_metrics["death"] += 1
                break

        episode_metrics["steps"].append(step_count)

    print(f"Simulation finished: {episodes} episodes")
    print(f"Agent: {agent_type}")
    print(f"Successes: {episode_metrics['success']}")
    print(f"Deaths: {episode_metrics['death']}")
    print(f"Average steps: {sum(episode_metrics['steps']) / len(episode_metrics['steps']):.2f}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Execute um agente no ambiente Wumpus World.")
    parser.add_argument("--agent", type=str, default="logic", choices=["rag", "logic"])
    parser.add_argument("--episodes", type=int, default=10)
    parser.add_argument("--grid-size", type=int, default=4)
    args = parser.parse_args()
    run_simulation(args.agent, args.episodes, args.grid_size)
