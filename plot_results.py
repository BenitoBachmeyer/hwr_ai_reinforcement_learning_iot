import json
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import config as conf

REQUIRED_COLUMNS = {
    "agent", "phase", "seed", "episode", "success", "steps"
}


def validate_data(data: pd.DataFrame) -> pd.DataFrame:
    """Validate episode DataFrame contents and types."""
    if not isinstance(data, pd.DataFrame):
        raise TypeError("Expected data to be a pandas DataFrame.")

    missing = REQUIRED_COLUMNS - set(data.columns)
    if missing:
        raise ValueError(
            f"Missing required columns: {', '.join(sorted(missing))}"
        )

    if data.empty:
        raise ValueError("The dataset does not contain any episodes.")

    if data[list(REQUIRED_COLUMNS)].isna().any().any():
        raise ValueError("Required columns contain missing values.")

    for column in ("agent", "phase"):
        data[column] = data[column].astype(str).str.strip()

    for column in ("seed", "episode", "success", "steps"):
        values = pd.to_numeric(data[column], errors="raise")

        if (
            values.isin([float("inf"), float("-inf")]).any()
            or (values % 1 != 0).any()
        ):
            raise ValueError(
                f"Column '{column}' must contain finite integers."
            )

        data[column] = values.astype(int)

    if not data["agent"].isin(["q_learning", "random"]).all():
        raise ValueError(
            "Column 'agent' must contain 'q_learning' or 'random'."
        )

    if not data["phase"].isin(["train", "eval"]).all():
        raise ValueError(
            "Column 'phase' must contain 'train' or 'eval'."
        )

    if not data["success"].isin([0, 1]).all():
        raise ValueError(
            "Column 'success' must contain only 0 or 1."
        )

    if (data["episode"] < 1).any():
        raise ValueError(
            "Episode numbers must be at least 1."
        )

    if (data["steps"] < 0).any():
        raise ValueError(
            "Column 'steps' must contain non-negative integers."
        )

    keys = ["agent", "phase", "seed", "episode"]

    if data.duplicated(keys).any():
        raise ValueError(
            "Duplicate combination of agent, phase, seed, and episode."
        )

    return data.sort_values(keys).reset_index(drop=True)


def load_json_data(json_paths: str | Path | list[str | Path]) -> pd.DataFrame:
    """Load episode data from one or multiple saved_policy.json files."""
    if isinstance(json_paths, (str, Path)):
        paths = [Path(json_paths)]
    else:
        paths = [Path(p) for p in json_paths]

    rows: list[dict] = []

    for path in paths:
        raw = json.loads(path.read_text(encoding="utf-8"))
        default_seed = int(raw.get("seed", conf.seed))

        train_episodes = raw.get("episode_results", [])
        zero_indexed_train = any(ep.get("episode", 1) == 0 for ep in train_episodes)

        for ep in train_episodes:
            ep_num = int(ep["episode"]) + (1 if zero_indexed_train else 0)
            success_val = ep["success"] if "success" in ep else ep["terminated"]
            rows.append({
                "agent": ep.get("agent", "q_learning"),
                "phase": ep.get("phase", "train"),
                "seed": int(ep.get("seed", default_seed)),
                "episode": ep_num,
                "success": int(bool(success_val)),
                "steps": int(ep["steps"]),
            })

        eval_episodes = raw.get("eval_results", [])
        zero_indexed_eval = any(ep.get("episode", 1) == 0 for ep in eval_episodes)

        for ep in eval_episodes:
            ep_num = int(ep["episode"]) + (1 if zero_indexed_eval else 0)
            success_val = ep["success"] if "success" in ep else ep["terminated"]
            rows.append({
                "agent": ep.get("agent", "q_learning"),
                "phase": "eval",
                "seed": int(ep.get("seed", default_seed)),
                "episode": ep_num,
                "success": int(bool(success_val)),
                "steps": int(ep["steps"]),
            })

    df = pd.DataFrame(rows)
    return validate_data(df)


def save_plot(fig, output_path):
    """Save the figure."""
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    fig.tight_layout()
    fig.savefig(output_path, dpi=150)
    plt.close(fig)

    print(f"saved figure to {output_path}")


def plot_training_success(data, output_path, window=conf.num_episodes, synthetic=False):
    """Plot success rate during training."""
    if window < 1:
        raise ValueError("window must be at least 1")

    training = data[
        (data["agent"] == "q_learning")
        & (data["phase"] == "train")
    ]

    if training.empty:
        raise ValueError("no q_learning training data existing")

    fig, ax = plt.subplots(figsize=(9, 5))

    for seed, run in training.groupby("seed"):
        run = run.sort_values("episode")
        success_rate = (
            run["success"]
            .rolling(window=window, min_periods=1)
            .mean()
            * 100
        )

        ax.plot(
            run["episode"],
            success_rate,
            label=f"Seed {seed}",
        )

    prefix = "Synthetic data - " if synthetic else ""
    ax.set_title(f"{prefix}Training Success Rate")
    ax.set_xlabel("Training Episode")
    ax.set_ylabel(f"Success rate over last {window} episodes (%)")
    ax.set_ylim(-2, 102)
    ax.grid(alpha=0.3)
    ax.legend()

    save_plot(fig, output_path)


def plot_episode_lengths(data, output_path, seed=None, optimal_steps=3, synthetic=False):
    """Plot successful and failing episodes."""
    training = data[
        (data["agent"] == "q_learning")
        & (data["phase"] == "train")
    ]

    if training.empty:
        raise ValueError("No q_learning training data present")

    if seed is None:
        seed = training["seed"].min()

    run = training[training["seed"] == seed].sort_values("episode")

    if run.empty:
        raise ValueError(f"no training data for seed {seed}.")

    successful = run[run["success"] == 1]
    failed = run[run["success"] == 0]

    fig, ax = plt.subplots(figsize=(9, 5))

    ax.scatter(
        successful["episode"],
        successful["steps"],
        label="successful",
        color="tab:blue",
        alpha=0.7,
    )
    ax.scatter(
        failed["episode"],
        failed["steps"],
        label="failed",
        color="tab:red",
        marker="x",
    )
    ax.axhline(
        optimal_steps,
        color="tab:green",
        linestyle="--",
        label=f"BFS-Minimum: {optimal_steps} actions",
    )

    prefix = "Synthetic data - " if synthetic else ""
    ax.set_title(f"{prefix}Episode Lengths (Seed {seed})")
    ax.set_xlabel("Training Episode")
    ax.set_ylabel("Executed steering actions")
    ax.set_ylim(bottom=0)
    ax.grid(alpha=0.3)
    ax.legend()

    save_plot(fig, output_path)


def plot_baseline_comparison(data, output_path, optimal_steps=3, synthetic=False):
    """Compare evaluation results of the agents."""
    evaluation = data[data["phase"] == "eval"]

    agents = ["random", "q_learning"]
    labels = ["Random Agent", "Q-Learning"]

    for agent in agents:
        if evaluation[evaluation["agent"] == agent].empty:
            raise ValueError(
                f"no evaluation episodes for '{agent}' present"
            )

    fig, (success_ax, steps_ax) = plt.subplots(
        1, 2, figsize=(11, 5)
    )

    for position, agent in enumerate(agents):
        episodes = evaluation[evaluation["agent"] == agent]
        successful = episodes[episodes["success"] == 1]

        total = len(episodes)
        successes = len(successful)
        success_rate = successes / total * 100

        success_ax.bar(position, success_rate, color="tab:blue")
        success_ax.text(
            position,
            success_rate + 2,
            f"{success_rate:.1f}%\n({successes}/{total})",
            ha="center",
        )

        if successful.empty:
            steps_ax.text(
                position,
                0.05,
                "no successful\nepisodes",
                transform=steps_ax.get_xaxis_transform(),
                ha="center",
                va="bottom",
            )
        else:
            mean_steps = successful["steps"].mean()
            steps_ax.bar(position, mean_steps, color="tab:orange")
            steps_ax.annotate(
                f"{mean_steps:.1f}",
                xy=(position, mean_steps),
                xytext=(0, 5),
                textcoords="offset points",
                ha="center",
            )

    success_ax.set_title("Success Rate")
    success_ax.set_ylabel("Successful Episodes (%)")
    success_ax.set_ylim(0, 115)

    steps_ax.set_title("Average Actions on Success")
    steps_ax.set_ylabel("Control actions")
    steps_ax.axhline(
        optimal_steps,
        color="tab:green",
        linestyle="--",
        label=f"BFS-Minimum: {optimal_steps}",
    )
    steps_ax.set_ylim(bottom=0)
    steps_ax.margins(y=0.2)
    steps_ax.legend()

    for ax in (success_ax, steps_ax):
        ax.set_xticks(range(len(labels)), labels)
        ax.set_xlim(-0.6, 1.6)
        ax.grid(axis="y", alpha=0.3)
        ax.set_axisbelow(True)

    prefix = "Synthetic data - " if synthetic else ""
    fig.suptitle(f"{prefix}Comparison of the Evaluation Episodes")

    save_plot(fig, output_path)


if __name__ == "__main__":
    data = load_json_data("saved_policy.json")
    output_directory = Path("results/plots")

    plot_training_success(
        data,
        output_directory / "training_success.png",
        synthetic=False,
    )
    plot_episode_lengths(
        data,
        output_directory / "episode_lengths.png",
        synthetic=False,
    )

    if not data[data["phase"] == "eval"].empty:
        plot_baseline_comparison(
            data,
            output_directory / "baseline_comparison.png",
            synthetic=False,
        )
    else:
        print("Hinweis: Keine 'eval'-Daten in saved_policy.json vorhanden – baseline_comparison.png wurde übersprungen.")