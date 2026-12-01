import json
from pathlib import Path

from client import RestClient
from contracts import Action, StateKey
from observer import Observer
from policies import QLearningPolicy, RandomPolicy
from runner import Runner
import config as conf

GOAL_STATE = (conf.GOAL_STATE)


def load_frozen_policy(data: dict) -> QLearningPolicy:
    hp = data["hyperparameters"]
    policy = QLearningPolicy(
        alpha=hp["alpha"],
        gamma=hp["gamma"],
        epsilon=0.0,  # Kein Zufall in der Evaluation
        seed=data["seed"],
    )
    for entry in data["q_table"]:
        state: StateKey = tuple((item[0], int(item[1])) for item in entry["state"])
        action = Action(
            method=entry["action"]["method"],
            path=entry["action"]["path"],
        )
        policy.q[(state, action)] = float(entry["value"])
    return policy


def evaluate_policy(
    policy_path: str | Path = "saved_policy.json",
    base_url: str = conf.base_url,
    num_eval_episodes: int = conf.num_eval_episodes,
    max_steps: int = conf.max_steps,
) -> None:
    path = Path(policy_path)
    data = json.loads(path.read_text(encoding="utf-8"))
    seed = int(data["seed"])

    observer = Observer(target=GOAL_STATE)
    eval_results: list[dict] = []

    agents = {
        "q_learning": load_frozen_policy(data),
        "random": RandomPolicy(seed=seed),
    }

    for agent_name, policy in agents.items():
        client = RestClient(base_url=base_url)
        runner = Runner(
            client=client,
            observer=observer,
            policy=policy,
            max_steps=max_steps,
        )

        for episode in range(num_eval_episodes):
            _, total_reward, terminated, transitions = runner.run_episode(
                episode=episode,
                seed=seed,
                training=False,  # Q-Tabelle bleibt eingefroren
            )
            eval_results.append({
                "agent": agent_name,
                "seed": seed,
                "episode": episode,
                "steps": len(transitions),
                "total_reward": total_reward,
                "terminated": terminated,
                "truncated": transitions[-1]["truncated"] if transitions else False,
            })

    data["eval_results"] = eval_results
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")
    print(f"Evaluation abgeschlossen ({len(eval_results)} Episoden gespeichert in {path}).")


if __name__ == "__main__":
    evaluate_policy()