# Reinforcement Learning for IoT Interoperability

A Python project demonstrating how a Q-learning agent can learn to control a simulated IoT room through a REST API.

The project is based on the paper **“Reinforcement Learning for IoT Interoperability”** by Sebastian Kotstein and Christian Decker, published at the 2019 IEEE International Conference on Software Architecture Companion (ICSA-C).

The agent discovers resources and supported operations, observes the effects of HTTP requests, and receives rewards from a separate observer. Its objective is to learn a short sequence of requests that reaches a predefined room configuration.

No physical IoT hardware is required.

## Contents

- [Project objective](#project-objective)
- [Relationship to the paper](#relationship-to-the-paper)
- [Architecture](#architecture)
- [Room simulation](#room-simulation)
- [REST API](#rest-api)
- [Installation](#installation)
- [Quick start](#quick-start)
- [Training](#training)
- [Replaying a saved policy](#replaying-a-saved-policy)
- [BFS reference](#bfs-reference)
- [Visual demonstration](#visual-demonstration)
- [Plotting results](#plotting-results)
- [Additional read-only resources](#additional-read-only-resources)
- [Tests and coverage](#tests-and-coverage)
- [Recorded training results](#recorded-training-results)
- [Repository structure](#repository-structure)
- [Current limitations](#current-limitations)
- [Troubleshooting](#troubleshooting)
- [Contributors](#contributors)
- [Reference](#reference)
- [License](#license)

## Project objective

The project investigates the following question:

> Can a Q-learning agent discover a short, goal-reaching sequence of REST requests without being given the correct action sequence or the service's transition rules?

The client already knows how to communicate over HTTP and how to read the agreed JSON representation. However, the learning policy does not receive hardcoded rules such as:

- Power must be enabled before moving the blinds.
- The blinds must be closed before switching on the lamp.
- Activating the fan is unnecessary for the selected goal.

The agent learns useful action choices through interaction and reward feedback.

This is a controlled demonstration of learning service behavior. It does not attempt to infer arbitrary JSON schemas, translate between communication protocols, or integrate arbitrary real-world devices automatically.

## Relationship to the paper

The paper proposes modeling a REST service as a Markov Decision Process and adapting Q-learning to the properties of REST.

This project implements the following ideas:

| Paper concept | Project implementation |
|---|---|
| REST service as an environment | Flask API backed by a room simulator |
| State as the combined resource states | Sorted resource-path/value pairs |
| Action as HTTP method and URL | `Action(method, path)` |
| Resource discovery through links | Traversal starting at `GET /` |
| Discovery of supported operations | HTTP `OPTIONS` and the `Allow` header |
| Separate reward observer | `Observer` in `observer.py` |
| Learning through interaction | `QLearningPolicy` in `policies.py` |
| Resettable training episodes | `POST /admin/reset` |
| Cost of observing many resources | Configurable additional read-only resources |

The following are project-specific design choices:

- Four binary room properties.
- The particular device dependencies.
- Opaque resource identifiers such as `/r/17`.
- Payload-free POST and DELETE operations.
- A maximum of 30 control attempts per episode by default.
- A breadth-first search reference.
- A graphical trace viewer.
- The concrete training configuration and evaluation tooling.

The reward values `-1` and `+10` follow the simple example discussed in the paper.

## Architecture

```text
                         Episode Runner
                               |
                 coordinates the interaction
                               |
          +--------------------+--------------------+
          |                    |                    |
          v                    v                    v
    Learning Policy       REST Client           Observer
    chooses actions       sends HTTP          evaluates goal
    updates Q-values      reads states        returns reward
                               |
                               v
                          Flask Server
                               |
                               v
                         Room Simulator
```

### Components

**Room simulator — `room.py`**

Stores the device states and implements deterministic transition rules.

**REST server — `server.py`**

Exposes the simulator through HTTP. A single `Room` instance is shared between requests in the server process.

**REST client — `client.py`**

Discovers resources, queries supported methods, observes states, executes actions, resets episodes, and counts HTTP requests.

**Observer — `observer.py`**

Checks whether the configured target resource values have been reached and calculates the reward.

**Policies — `policies.py`**

Contains the common policy interface, a random policy, and the tabular Q-learning policy.

**Runner — `runner.py`**

Coordinates an episode and records its transitions. It distinguishes reaching the goal from exhausting the step budget.

### Interaction sequence

1. Reset the room.
2. Discover resources if they have not already been discovered.
3. Read the current resource states.
4. Query supported control methods.
5. Let the policy choose an action.
6. Execute the HTTP request.
7. Read the resulting resource states.
8. Calculate reward and goal status.
9. Update Q-values during training.
10. Continue until the goal is reached or the step limit is exhausted.

GET and OPTIONS requests are performed by the client infrastructure. The policy chooses control actions using POST and DELETE.

## Room simulation

The simulated room has four binary properties.

| Resource | Device | Value `0` | Value `1` |
|---|---|---|---|
| `/r/17` | Power | Off | On |
| `/r/42` | Blinds | Open | Closed |
| `/r/83` | Lamp | Off | On |
| `/r/96` | Fan | Off | On |

The identifiers are intentionally opaque. Their names do not describe device behavior.

The server and presentation tools know what the resources represent. The policy treats resource paths as identifiers.

### Initial state

```python
{
    "/r/17": 0,
    "/r/42": 0,
    "/r/83": 0,
    "/r/96": 0,
}
```

### Goal state

```python
{
    "/r/17": 1,
    "/r/42": 1,
    "/r/83": 1,
    "/r/96": 0,
}
```

The objective is to enable power, close the blinds, switch on the lamp, and leave the fan off.

### Transition rules

| Request | Prerequisite | Effect |
|---|---|---|
| `POST /r/17` | None | Enable power |
| `DELETE /r/17` | None | Disable power, lamp, and fan; preserve blind position |
| `POST /r/42` | Power on | Close blinds |
| `DELETE /r/42` | Power on | Open blinds and switch off the lamp |
| `POST /r/83` | Power on and blinds closed | Switch on the lamp |
| `DELETE /r/83` | None | Switch off the lamp |
| `POST /r/96` | Power on | Switch on the fan |
| `DELETE /r/96` | None | Switch off the fan |

An operation whose prerequisites are not satisfied returns `409` and leaves the room unchanged.

An accepted operation can leave the state unchanged, for example when enabling power that is already on.

In this teaching API, DELETE deactivates a device or opens the blinds. It does not remove the resource URL.

### Shortest successful sequence

```text
POST /r/17
POST /r/42
POST /r/83
```

This sequence contains three control actions. It is used as a reference, not supplied to the learning policy.

### Reward

The observer returns:

```text
+10  if the goal is reached
 -1  otherwise
```

The three-action solution therefore has an undiscounted episode return of:

```text
-1 -1 +10 = 8
```

A rejected or ineffective control request still consumes a step and receives `-1` if the goal has not been reached.

Additional read-only resources are not part of the target conditions. The observer checks only the configured target paths.

## REST API

Default base URL:

```text
http://127.0.0.1:5000
```

| Endpoint | Methods | Purpose |
|---|---|---|
| `/` | GET | Discover resource links |
| `/r/<resource_id>` | GET | Read a device value |
| `/r/<resource_id>` | POST, DELETE | Perform a device action |
| `/r/<resource_id>` | OPTIONS | Read supported methods |
| `/extra/<int:resource_id>` | GET | Read a constant additional resource |
| `/extra/<int:resource_id>` | OPTIONS | Read supported read-only methods |
| `/admin/reset` | POST | Restore the initial room state |

Flask also supports HEAD for the GET routes.

### Discovery response

```json
{
  "links": [
    {"href": "/r/17"},
    {"href": "/r/42"},
    {"href": "/r/83"},
    {"href": "/r/96"}
  ]
}
```

Configured additional resources are appended to this list.

The administrative reset endpoint is not included in discovery.

### Resource response

Example: `GET /r/17`

```json
{
  "value": 0,
  "links": []
}
```

### Action response

Example of an accepted action:

```json
{
  "status": 200
}
```

The HTTP response status also reflects the outcome.

### Status codes

| Code | Meaning |
|---|---|
| `200` | Request accepted |
| `404` | Unknown resource for the requested resource lookup |
| `405` | Method not supported by the route |
| `409` | Device prerequisite not satisfied |

A supported method is not necessarily executable successfully in every state. OPTIONS may advertise POST for the lamp while a POST request still returns `409` because power is off.

### Manual example

With the server running:

```bash
curl -X POST http://127.0.0.1:5000/admin/reset
curl -X POST http://127.0.0.1:5000/r/17
curl -X POST http://127.0.0.1:5000/r/42
curl -X POST http://127.0.0.1:5000/r/83
curl http://127.0.0.1:5000/r/83
```

Inspect supported methods:

```bash
curl -i -X OPTIONS http://127.0.0.1:5000/r/83
```

## Installation

### Requirements

- Python supporting Python 3.10+ syntax. The pinned dependencies may require a newer Python version.
- pip.
- Git, if cloning the repository.
- A desktop environment and Tkinter for the optional graphical viewer.

### Clone the repository

```bash
git clone https://github.com/BenitoBachmeyer/hwr_ai_reinforcement_learning_iot.git
cd hwr_ai_reinforcement_learning_iot
```

### Create a virtual environment

```bash
python -m venv .venv
```

Linux/macOS:

```bash
source .venv/bin/activate
```

Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

### Install dependencies

```bash
python -m pip install -r requirements.txt
python -m pip install numpy matplotlib
```

The second command explicitly installs packages used by the learning and plotting modules. They are not both explicitly declared in the current requirements file.

Run the commands below from the repository root because several scripts use relative paths.

## Quick start

### Terminal 1: start the server

```bash
python server.py
```

Keep this process running.

The default server configuration uses:

```text
Host: 127.0.0.1
Port: 5000
Debug mode: disabled
Threaded request handling: disabled
```

### Terminal 2: verify the HTTP workflow

Activate the virtual environment in the second terminal, then run:

```bash
python smoke_test.py
```

The smoke test:

1. Resets the room.
2. Enables power.
3. Closes the blinds.
4. Switches on the lamp.
5. Verifies all four final resource values.
6. Reports success or exits with an error.

### Train the agent

```bash
python train.py
```

### Replay the saved policy

```bash
python replay.py
```

The server must remain running for training, HTTP replay, and the smoke test.

Run these operations sequentially. They share the same room, and each episode reset changes that shared environment.

## Training

Start training with the defaults:

```bash
python train.py
```

### Default configuration

| Parameter | Default |
|---|---:|
| Training episodes | 20 |
| Maximum control attempts per episode | 30 |
| Learning rate `alpha` | 0.2 |
| Discount factor `gamma` | 0.95 |
| Initial exploration rate | 1.0 |
| Final exploration rate | 0.05 |
| Random seed | 42 |
| Output file | `saved_policy.json` |

Exploration decreases linearly across episodes.

The policy uses epsilon-greedy action selection:

- With probability epsilon, select a random available action.
- Otherwise, select an action with the highest known Q-value.
- Break ties randomly.

The standard tabular Q-learning update is:

```text
Q(s, a) ← Q(s, a) + α [r + γ max Q(s', a') − Q(s, a)]
```

For a terminal goal state, the future-value term should be zero. See the current implementation note under “Current limitations.”

### Custom configuration

`train.py` exposes a Python function rather than a command-line argument parser.

Example:

```bash
python -c "from train import train; train(num_episodes=500, seed=42, output_path='policy_500.json')"
```

If the output path contains a new directory, create that directory before training.

Running the default command overwrites `saved_policy.json`. Use another output path to preserve the committed example.

### Saved output

The policy file contains:

- Random seed.
- Hyperparameters.
- HTTP request counters.
- Per-episode results.
- Q-table records.

Each episode result includes:

- Episode index.
- Exploration rate.
- Number of steps.
- Total reward.
- Goal termination status.
- Step-limit truncation status.

Training episode indices in this file begin at `0`.

The runner also creates detailed transition records in memory. The current training script saves the episode summaries, but does not automatically export those detailed records as a viewer trace or plotting CSV.

## Replaying a saved policy

Run:

```bash
python replay.py
```

This loads `saved_policy.json`, sets epsilon to zero, disables Q-value updates, and executes an episode against the running REST server.

The console output includes:

- Selected action.
- Q-value.
- HTTP status.
- Reward.
- Resulting state.
- Final success status, step count, and return.

To use another saved policy:

```bash
python -c "from replay import run_replay; run_replay(policy_path='policy_500.json')"
```

Use the same resource configuration that was used during training. Adding extra resources changes the full state key and therefore changes which Q-table entries are looked up.

## BFS reference

Run:

```bash
python bfs_reference.py
```

This script uses breadth-first search directly on independent copies of the room simulator.

It does not require the Flask server.

BFS explores shorter action sequences before longer ones and skips previously visited states. It finds a shortest goal-reaching sequence under the simulator rules.

Expected solution:

```text
POST /r/17
POST /r/42
POST /r/83
```

Expected length:

```text
3 actions
```

BFS is an independent reference for assessing policy efficiency. Its solution is not provided to the Q-learning agent.

Unlike the HTTP agent, BFS can copy simulator states and explore alternative branches directly.

## Visual demonstration

Run the offline viewer:

```bash
python demo.py
```

Without a file argument, it displays the built-in synthetic example.

The viewer shows:

- Device states.
- Most recent request.
- Reward.
- Goal status.
- Step number.
- Raw JSON for the selected step.

Available controls:

- **Next step**
- **Previous**
- **Restart**
- **Load JSON**
- **Export example**

The viewer does not send HTTP requests or execute a learning policy.

### Load a recorded trace

```bash
python demo.py path/to/trace.json
```

This expects a transition trace, not `saved_policy.json`.

The policy file stores Q-values and episode summaries. The viewer requires individual actions and their resulting states.

### Trace format

```json
{
  "name": "Example episode",
  "steps": [
    {
      "action": null,
      "state": {
        "/r/17": 0,
        "/r/42": 0,
        "/r/83": 0,
        "/r/96": 0
      },
      "reward": null,
      "goal_reached": false
    },
    {
      "action": {
        "method": "POST",
        "path": "/r/17"
      },
      "state": {
        "/r/17": 1,
        "/r/42": 0,
        "/r/83": 0,
        "/r/96": 0
      },
      "reward": -1,
      "goal_reached": false
    }
  ]
}
```

The first entry represents the initial state. Subsequent entries contain an action and the observed state after that action.

The current runner's transition format requires conversion before it can be loaded into the viewer. Automatic trace export is not yet integrated.

## Plotting results

Run:

```bash
python plot_results.py
```

By default, this reads:

```text
data/synthetic_episodes.csv
```

and generates:

```text
results/plots/training_success.png
results/plots/episode_lengths.png
results/plots/baseline_comparison.png
```

The images are saved to disk; the script does not open an interactive plot window.

**The bundled CSV contains synthetic demonstration data. Its plots are not measured project results.**

### CSV schema

Each row represents one episode.

```csv
agent,phase,seed,episode,success,steps
q_learning,train,42,1,0,30
q_learning,train,42,2,1,12
q_learning,eval,42,1,1,3
random,eval,42,1,0,30
```

| Column | Meaning |
|---|---|
| `agent` | `q_learning` or `random` |
| `phase` | `train` or `eval` |
| `seed` | Run seed |
| `episode` | Episode number, beginning at `1` |
| `success` | `1` for success, otherwise `0` |
| `steps` | Number of control attempts |

Control attempts include rejected and ineffective actions. Observation and discovery requests are not included in `steps`.

### Charts

**Training success**

Shows a rolling success rate for each seed. The default window is 20 episodes.

**Episode lengths**

Distinguishes successful episodes from failures and shows the three-action BFS reference. By default, it displays the lowest available training seed.

**Baseline comparison**

Compares evaluation success rates and mean control attempts among successful episodes. If an agent has no successful episodes, no zero-action mean is reported.

The comparison pools episodes across seeds. Use equal evaluation budgets per seed when comparing runs.

### Using actual training results

`train.py` currently writes JSON, while the plotting script reads CSV. The formats are not connected automatically.

Map training output fields as follows:

| Policy-file field | Plotting CSV field |
|---|---|
| Top-level `seed` | `seed` |
| Episode `episode + 1` | `episode` |
| Episode `terminated`, converted to 0/1 | `success` |
| Episode `steps` | `steps` |
| Constant `q_learning` | `agent` |
| Constant `train` | `phase` |

Actual evaluation data must be collected separately. Do not relabel exploratory training episodes as frozen-policy evaluation.

The full plotting script requires evaluation rows for both `random` and `q_learning`. Training-only data can be used with the two training plotting functions directly.

For actual results, pass `synthetic=False` and update the input path.

## Additional read-only resources

The API can expose additional constant resources to investigate observation overhead.

Configure this value in `server.py`:

```python
EXTRA_RESOURCES_COUNT = 0
```

Allowed values:

```text
0, 10, 50
```

Restart the server after changing the configuration.

The count is selected explicitly, not randomly.

### Behavior

Additional paths are:

```text
/extra/0
/extra/1
...
```

Each returns:

```json
{
  "value": 0,
  "links": []
}
```

Their supported methods are:

```text
GET, HEAD, OPTIONS
```

They:

- Appear in the root discovery links.
- Remain constant.
- Introduce no POST or DELETE control actions.
- Do not change the room transition rules.
- Do not change the target conditions.

### Expected observation cost

The client reads each discovered resource individually.

| Additional resources | Total resources | GETs per full observation |
|---:|---:|---:|
| 0 | 4 | 4 |
| 10 | 14 | 14 |
| 50 | 54 | 54 |

These are calculated request counts, not measured latency results.

For an episode with three control actions and one initial observation, four full observations require 16, 56, or 216 observation GETs respectively. Discovery, control, and reset requests are additional.

The client records counters for:

```text
discovery
observation
control
reset
```

These counters accumulate over the client instance's lifetime.

Use a fresh client or training process after changing the resource configuration, because discovery paths are cached. Train separate policies for different configurations because the state representation includes the additional resources.

## Tests and coverage

Run all tests:

```bash
python -m pytest -v
```

Run simulator tests:

```bash
python -m pytest tests/test_room.py -v
```

Run API tests:

```bash
python -m pytest tests/test_server.py -v
```

The API tests use Flask's test client. A separately running server is not required.

### Test scope

The existing tests cover areas including:

- Initial state.
- Successful goal-reaching sequence.
- Device prerequisites.
- Power-off side effects.
- Opening-blinds side effects.
- Unknown resources and unsupported methods.
- Reset.
- Snapshot independence.
- Independence between room instances.
- API discovery and OPTIONS responses.
- Additional read-only resources.
- Resource-count boundaries.

### Coverage report

```bash
python -m pytest --cov=room --cov=server --cov-report=term-missing
```

Generate an HTML report:

```bash
python -m pytest --cov=room --cov=server --cov-report=term-missing --cov-report=html
```

Open:

```text
htmlcov/index.html
```

These commands measure the selected modules, not the whole project.

### Smoke test

The smoke test is separate from the Flask test-client tests:

```bash
python smoke_test.py
```

It requires a running server and performs real HTTP requests.

- Exit code `0`: successful workflow.
- Exit code `1`: a handled verification or connection failure.

No fixed passing-test count or coverage percentage is claimed here. Run the tests on the current checkout to obtain those results.

## Recorded training results

The committed `saved_policy.json` in revision `c28f9475` contains one training run with:

- Seed: `42`.
- Episodes: `20`.
- Maximum steps per episode: `30`.
- Successful episodes: `16`, or `80%`.
- Episodes reaching the goal in three actions: `5`.
- First three-action episode: episode `13` when counted from one.
- Mean attempts in the first five episodes: `26.2`.
- Mean attempts in the last five episodes: `4.0`.

The means include unsuccessful episodes that reached the step limit.

The unique highest Q-values along the goal-reaching path select:

```text
POST /r/17 → POST /r/42 → POST /r/83
```

This is consistent with the three-action shortest-path reference.

### Recorded HTTP counts

| Category | Requests |
|---|---:|
| Discovery | 85 |
| Observation | 960 |
| Control | 220 |
| Reset | 20 |
| **Total** | **1,285** |

Observation requests account for approximately `74.7%` of the recorded traffic.

These figures describe the stored training run. They are not a multi-seed benchmark or an independently measured random-policy comparison.

Exploration decreases during training, so the change in episode length reflects both learning and changing exploration.

Running training again with the default output path replaces this saved file.

## Repository structure

```text
hwr_ai_reinforcement_learning_iot/
├── README.md
├── LICENSE
├── requirements.txt
├── contracts.py
├── room.py
├── server.py
├── client.py
├── observer.py
├── policies.py
├── runner.py
├── train.py
├── replay.py
├── saved_policy.json
├── bfs_reference.py
├── smoke_test.py
├── demo.py
├── plot_results.py
├── q_learning_example.py
├── discovery.py
├── q_learning.py
├── evaluate.py
├── data/
│   └── synthetic_episodes.csv
└── tests/
    ├── test_room.py
    └── test_server.py
```

| File | Purpose |
|---|---|
| `contracts.py` | Shared action, result, and state types |
| `room.py` | Device states and transition rules |
| `server.py` | Flask REST API |
| `client.py` | Discovery, observation, execution, and request counters |
| `observer.py` | Goal detection and rewards |
| `policies.py` | Random and Q-learning policies |
| `runner.py` | Episode orchestration and transition records |
| `train.py` | Training and policy persistence |
| `replay.py` | Frozen-policy HTTP replay |
| `saved_policy.json` | Committed example policy and training summary |
| `bfs_reference.py` | Shortest-path search using simulator copies |
| `smoke_test.py` | End-to-end HTTP verification |
| `demo.py` | Offline transition viewer |
| `plot_results.py` | CSV validation and chart generation |
| `q_learning_example.py` | Separate introductory matrix-based Q-learning example |

At the documented repository state, `discovery.py`, `q_learning.py`, and `evaluate.py` are empty placeholders.

Resource discovery is implemented in `client.py`, and the actual room-control Q-learning policy is implemented in `policies.py`.

## Current limitations

### Controlled environment

The system assumes:

- One local agent.
- A deterministic simulator.
- Fully observable resource values.
- A known representation format.
- A human-defined target and reward function.
- A resettable environment.
- A small discrete state and action space.

It does not implement real-device integration, arbitrary request payload discovery, or multi-agent coordination.

### Evaluation pipeline

A complete multi-seed evaluation runner is not implemented in `evaluate.py`.

The random policy exists, but the repository does not include a measured random-baseline evaluation dataset.

### Terminal-state update handling

`QLearningPolicy.update()` accepts a `terminated` flag but currently does not use it to suppress the next-state bootstrap value.

For episodic Q-learning, that future-value term should be zero when the goal terminates the episode.

The stored run leaves goal-state Q-values at zero, making the effective terminal bootstrap zero in that run. Explicit terminal handling remains an implementation improvement.

### Data integration

Training summaries, detailed runner transitions, plotting CSVs, and viewer traces use different formats.

Automatic export and conversion between all these formats are not yet integrated.

### Runtime state

The room state exists only in memory and is lost when the server restarts.

The server is intended for local experimentation. The reset endpoint has no authentication, and the current single-process setup is not a production deployment design.

### Interpretation of demonstrations

The built-in viewer trace and bundled plotting CSV are synthetic examples. They illustrate functionality and should not be presented as measured learning results.

## Troubleshooting

### Connection refused

Start the server first:

```bash
python server.py
```

Check that the client is using:

```text
http://127.0.0.1:5000
```

An HTTP URL without `:5000` normally targets port 80.

### Missing module

Activate the project environment and install the dependencies:

```bash
python -m pip install -r requirements.txt
python -m pip install numpy matplotlib
```

### Plotting CSV not found

Run the script from the repository root and confirm that this file exists:

```text
data/synthetic_episodes.csv
```

### No evaluation episodes available

The baseline plot requires `phase=eval` rows for both supported agents.

If only training results are available, generate the training charts separately.

### Tkinter is unavailable

Check Tkinter with:

```bash
python -m tkinter
```

If the import fails, install the Tkinter package provided by your operating system or Python distribution.

### The graphical viewer cannot open a window

The viewer requires a graphical desktop session. It may not run in a headless terminal or remote environment without a display.

### Saved policy behaves differently after adding resources

Additional resources change the full state key.

Restart the client and train a policy under the new configuration rather than assuming that the existing Q-table transfers automatically.

### Training unexpectedly resets the room during another operation

Training, replay, and smoke tests share the same server-side room. Run them sequentially.

## Contributors

- Benito Bachmeyer
- Samuel Naumann
- Samuel Szopa
- Damian Kern

## Reference

Sebastian Kotstein and Christian Decker.  
**Reinforcement Learning for IoT Interoperability.**  
2019 IEEE International Conference on Software Architecture Companion (ICSA-C), pp. 11–18.

DOI: [10.1109/ICSA-C.2019.00010](https://doi.org/10.1109/ICSA-C.2019.00010)

## License

The repository is distributed under the MIT License. See `LICENSE` for details.