import json
from pathlib import Path

from client import RestClient
from observer import Observer
from policies import QLearningPolicy
from runner import Runner
import config as conf

GOAL_STATE = conf.GOAL_STATE

def main():
    train()

def train(
    base_url: str = conf.base_url,
    num_episodes: int = conf.num_episodes,
    max_steps: int = conf.max_steps,
    alpha: float = conf.alpha,
    gamma: float = conf.gamma,
    epsilon_start: float = conf.epsilon_start,
    epsilon_end: float = conf.epsilon_end,
    seed: int = conf.seed,
    output_path: str | Path = conf.output_path,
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