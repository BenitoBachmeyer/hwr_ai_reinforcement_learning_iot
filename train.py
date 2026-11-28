import json
from pathlib import Path

from client import RestClient
from observer import Observer
from policies import QLearningPolicy
from runner import Runner

GOAL_STATE = (
    ("/r/17", 1),
    ("/r/42", 1),
    ("/r/83", 1),
    ("/r/96", 0),
)

def main():
    train()

def train(
    base_url: str = "http://127.0.0.1:5000",
    num_episodes: int = 20,
    max_steps: int = 30,
    alpha: float = 0.2,
    gamma: float = 0.95,
    epsilon_start: float = 1.0,
    epsilon_end: float = 0.05,
    seed: int = 42,
    output_path: str | Path = "saved_policy.json",
) -> Path:
    client = RestClient(base_url=base_url)
    observer = Observer(target=GOAL_STATE)
    policy = QLearningPolicy(
        alpha=alpha,
        gamma=gamma,
        epsilon=epsilon_start,
        seed=seed,
    )
    runner = Runner(
        client=client,
        observer=observer,
        policy=policy,
        max_steps=max_steps,
    )

    episode_results: list[dict] = []

    for episode in range(num_episodes):
        print(f"Running episode {episode + 1}/{num_episodes}...")
        fraction = episode / max(1, num_episodes - 1)
        policy.epsilon = max(
            epsilon_end,
            epsilon_start - (epsilon_start - epsilon_end) * fraction,
        )

        _, total_reward, terminated, transitions = runner.run_episode(
            episode=episode,
            seed=seed,
            training=True,
        )

        episode_results.append({
            "episode": episode,
            "epsilon": round(policy.epsilon, 4),
            "steps": len(transitions),
            "total_reward": total_reward,
            "terminated": terminated,
            "truncated": transitions[-1]["truncated"] if transitions else False,
        })

    q_records = [
        {
            "state": [[path, val] for path, val in state],
            "action": {"method": action.method, "path": action.path},
            "value": q_value,
        }
        for (state, action), q_value in policy.q.items()
    ]

    payload = {
        "seed": seed,
        "hyperparameters": {
            "num_episodes": num_episodes,
            "max_steps": max_steps,
            "alpha": alpha,
            "gamma": gamma,
            "epsilon_start": epsilon_start,
            "epsilon_end": epsilon_end,
        },
        "request_counts": dict(client.counters),
        "episode_results": episode_results,
        "q_table": q_records,
    }

    save_file = Path(output_path)
    save_file.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"Training completed. Results saved to {save_file.resolve()}")
    return save_file


if __name__ == "__main__":
    main()