###100% AI, nur für Test

import json
from pathlib import Path

from client import RestClient
from contracts import Action, StateKey
from observer import Observer
from policies import QLearningPolicy
from runner import Runner

GOAL_STATE = (
    ("/r/17", 1),
    ("/r/42", 1),
    ("/r/83", 1),
    ("/r/96", 0),
)


def load_policy(policy_path: str | Path = "saved_policy.json") -> tuple[QLearningPolicy, int]:
    data = json.loads(Path(policy_path).read_text(encoding="utf-8"))
    hp = data["hyperparameters"]

    # epsilon=0.0 schaltet zufällige Exploration komplett ab
    policy = QLearningPolicy(
        alpha=hp["alpha"],
        gamma=hp["gamma"],
        epsilon=0.0,
        seed=data["seed"],
    )

    for entry in data["q_table"]:
        state: StateKey = tuple((item[0], int(item[1])) for item in entry["state"])
        action = Action(
            method=entry["action"]["method"],
            path=entry["action"]["path"],
        )
        policy.q[(state, action)] = float(entry["value"])

    return policy, data["seed"]


def run_replay(
    policy_path: str | Path = "saved_policy.json",
    base_url: str = "http://127.0.0.1:5000",
) -> None:
    policy, seed = load_policy(policy_path)
    client = RestClient(base_url=base_url)
    observer = Observer(target=GOAL_STATE)
    runner = Runner(client=client, observer=observer, policy=policy, max_steps=30)

    # training=False deaktiviert Q-Updates
    _, total_reward, terminated, transitions = runner.run_episode(
        episode=0,
        seed=seed,
        training=False,
    )

    print("=== Greedy Replay (epsilon = 0.0) ===")
    for t in transitions:
        state_tuple = tuple((p, v) for p, v in json.loads(t["state"]))
        action = Action(t["action_method"], t["action_path"])
        q_val = policy.q[(state_tuple, action)]

        print(
            f"Step {t['step']}: {action.method} {action.path} "
            f"(Q={q_val:.3f}, HTTP {t['status_code']}) "
            f"-> Reward={t['reward']} | Next={t['next_state']}"
        )

    print(f"\nErgebnis: Ziel erreicht={terminated}, Schritte={len(transitions)}, Return={total_reward}")


if __name__ == "__main__":
    run_replay()