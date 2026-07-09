from flask import Flask, render_template, request

from src.core.environment import WumpusWorld
from src.agents.logic_agent import LogicAgent
from src.agents.rag_agent import RAGAgent

app = Flask(__name__)


def create_agent(agent_type: str):
    if agent_type == "rag":
        return RAGAgent(vector_db_path="./data/faiss_index")
    return LogicAgent()


def run_simulation(agent_type: str, episodes: int, grid_size: int):
    env = WumpusWorld(grid_size=grid_size)
    agent = create_agent(agent_type)
    logs = []
    success = 0
    death = 0
    max_steps = grid_size * grid_size * 4

    for episode in range(1, episodes + 1):
        env.reset()
        agent.reset()
        step_count = 0
        episode_log = []

        while step_count < max_steps:
            percept = env.get_percepts()
            action = agent.act(percept)
            next_percept, reward, done = env.step(action)

            episode_log.append(
                {
                    "episode": episode,
                    "step": step_count + 1,
                    "percept": percept,
                    "action": action,
                    "reward": reward,
                    "done": done,
                }
            )

            step_count += 1
            if done:
                if reward > 0:
                    success += 1
                else:
                    death += 1
                break

        logs.extend(episode_log)

    metrics = {
        "episodes": episodes,
        "grid_size": grid_size,
        "success": success,
        "death": death,
        "average_steps": sum(log["step"] for log in logs) / episodes if episodes else 0,
        "total_steps": len(logs),
    }
    return metrics, logs


@app.route("/", methods=["GET", "POST"])
def index():
    result = None
    error = None
    form = {
        "agent": "logic",
        "episodes": 1,
        "grid_size": 4,
    }

    if request.method == "POST":
        form["agent"] = request.form.get("agent", "logic")
        form["episodes"] = int(request.form.get("episodes", 1))
        form["grid_size"] = int(request.form.get("grid_size", 4))

        try:
            result, logs = run_simulation(
                agent_type=form["agent"],
                episodes=form["episodes"],
                grid_size=form["grid_size"],
            )
            return render_template(
                "index.html",
                form=form,
                result=result,
                logs=logs,
                error=None,
            )
        except Exception as exc:
            error = str(exc)

    return render_template("index.html", form=form, result=result, logs=[], error=error)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
