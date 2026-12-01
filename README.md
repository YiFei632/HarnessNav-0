<div align="center">

# Vector OS Nano

### A Generalizable Agentic Runtime for Long-Horizon Robot Tasks

Natural language in. Verified robot behavior out.

</div>

## Introduction

Vector OS Nano is a cross-embodiment agent runtime for robots. It combines language models, specialized perception models, classical robotics skills, simulation backends, and robot interfaces into one closed-loop execution system.

The runtime is designed around a hierarchical **Agent–Skill–Robot** architecture:

- The **Agent** interprets language and observations, decomposes long-horizon goals, maintains task progress, and replans when the world changes.
- The **Skill** layer exposes reusable perception, navigation, manipulation, and interaction capabilities through structured interfaces.
- The **Robot** layer translates semantic skill requests into embodiment-specific commands for simulation, ROS 2 systems, or physical hardware.

The interactive navigation configuration built on this runtime is described in `root.pdf` as HarnessNav-0. This repository contains the runtime, robot integrations, skills, simulation paths, and evaluation tooling used by that system.

## Highlights

- **Agent–Skill–Robot separation.** High-level reasoning is decoupled from reusable skills and low-level robot control, allowing the same task logic to be adapted to different embodiments.
- **Closed-loop long-horizon execution.** Instructions are decomposed into smaller steps and executed through an observe → act → verify → replan loop instead of an open-loop action sequence.
- **Evidence-gated completion.** Execution traces, structured feedback, world state, and deterministic verification predicates are used to decide whether a step or task is actually complete.
- **Semantic spatial memory.** The agent maintains scene objects, rooms, spatial relations, robot state, and interaction state as the environment is explored and modified.
- **Composable interactive navigation.** Perception, navigation, and environmental interaction can be composed for tasks involving doors, drawers, containers, and target objects.
- **Hybrid navigation.** OneRING provides vision-language navigation actions, while RGB-D and global/local A* planners provide a deterministic fallback path when model navigation is unavailable or fails.
- **Cross-model orchestration.** Chat models, Grounding DINO, VLM-based perception, navigation policies, and classical planners can be routed as separate capabilities rather than fused into one monolithic policy.
- **Simulation-first development.** MuJoCo paths support SO-101, Go2, Go2 with Piper, and G1 fixed-base operation; ROS 2 and hardware adapters provide extension points for deployment.
- **Multiple frontends.** The same execution kernel is available through `vector-cli`, `vector-os-mcp`, structured Python APIs, and benchmark policy adapters.
- **No task-specific training loop.** Vector OS Nano orchestrates pretrained models and deterministic robotics modules; it is not a model-training or fine-tuning framework.

## News

- **`2026/12/01`**: Interactive navigation support is added for MolmoSpaces RBY1, including structured scene observation, object detection, door and joint interaction, OneRING navigation, and A* fallback.
- **`2026/12/01`**: Benchmark evaluation tools are added for navigation-only and interactive navigation episodes, including quick tests, full evaluation, and A* ablations.
- **`2026/12/01`**: The repository consolidates the Agent–Skill–Robot runtime, MuJoCo simulation workflows, ROS 2 interfaces, MCP tools, and verified task execution under one project.

## Guide

### Installation

Requirements:

- Python 3.10 or newer
- `uv` or another Python environment manager
- MuJoCo for simulation workflows
- ROS 2 only for ROS 2 integrations
- CUDA and external model environments only for optional navigation and perception services

Create an environment and install the complete simulation and perception stack:

```bash
git clone https://github.com/VectorRobotics/vector-os-nano.git
cd vector-os-nano

uv venv .venv
source .venv/bin/activate
uv pip install -e ".[all]"
```

Install development dependencies when running the test suite:

```bash
uv pip install -e ".[dev]"
```

The optional dependency groups are defined in `pyproject.toml`:

- `sim`: MuJoCo simulation
- `perception`: VLM, detection, tracking, RGB-D, and point-cloud components
- `ik`: Pinocchio-based kinematics
- `go2`: Go2 locomotion dependencies
- `mcp`: Model Context Protocol server
- `real`: physical-camera and hardware-oriented dependencies

### Configuration

Copy the credential template and configure one model provider:

```bash
cp .env.example .env
```

Supported configuration paths include:

- `DEEPSEEK_API_KEY` for an OpenAI-compatible DeepSeek endpoint;
- `OPENROUTER_API_KEY` for multi-model routing;
- `ANTHROPIC_API_KEY` for direct Anthropic access;
- `OPENAI_API_KEY` with `VECTOR_PROVIDER=openai_compat` for an OpenAI-compatible endpoint.

The active model can be selected with `VECTOR_MODEL` or `vector-cli --model`. Never commit `.env` or API keys to the repository.

### Basic CLI Usage

Start the interactive agent without a robot backend:

```bash
vector-cli
```

Start the SO-101 arm in MuJoCo:

```bash
vector-cli --sim
```

Example commands inside the CLI:

```text
wave
go home
pick up the mug
```

Start the Go2 room simulation:

```bash
vector-cli --sim-go2
```

Example commands:

```text
explore the house
go to the kitchen
where am I?
```

The G1 simulation path can be started with:

```bash
vector-cli --sim-g1
```

Use `--headless` when a viewer is not available:

```bash
vector-cli --sim-go2 --headless
```

For one non-interactive turn, use `-p`:

```bash
vector-cli --sim -p "pick up the mug"
```

For automation and CI, `--json` emits a machine-readable `VECTOR_VERDICT` line:

```bash
vector-cli --sim -p "go home" --json
```

### How the Runtime Works

Every robot task follows the same high-level pattern:

1. **Observe.** Collect language, RGB/RGB-D observations, robot state, scene memory, and previous execution results.
2. **Decompose.** Convert a long-horizon instruction into semantic subgoals with preconditions and completion criteria.
3. **Route.** Select a skill, tool, primitive, or specialized model for the current subgoal.
4. **Execute.** Run the selected skill through the active embodiment adapter.
5. **Verify.** Compare the resulting state with deterministic predicates and structured feedback.
6. **Update and replan.** Update the task trace and semantic scene state, then retry or generate the next subgoal when necessary.

The three layers are implemented as follows:

| Layer | Responsibility | Examples |
| --- | --- | --- |
| Agent | Language understanding, task decomposition, progress tracking, model and skill routing | `VectorEngine`, VGG cognitive layer, native tool-use loop |
| Skill | Reusable robot capabilities with structured inputs and results | detection, navigation, pick/place, door and drawer interaction |
| Robot | Embodiment-specific execution and sensor interfaces | MuJoCo, ROS 2, SO-101, Go2, G1, MolmoSpaces RBY1 |

The agent does not treat a returned `success` flag as sufficient evidence by itself. The execution trace, result data, world state, and verification predicates are kept as part of the task record so that completion can be inspected and replayed.

### Interactive Navigation

The interactive navigation stack combines visual perception, navigation, and environmental interaction:

1. Grounding-DINO or another configured detector identifies task-relevant objects from the current RGB observation.
2. OneRING proposes vision-language navigation actions for unknown targets and partially observed scenes.
3. The navigation embodiment converts model actions into robot motion and checks the resulting pose and observation.
4. If OneRING is unavailable, returns an invalid action, or repeatedly fails, the system can fall back to global or local RGB-D A* planning.
5. Interaction skills operate supported doors, drawers, containers, and other simulator joints through the MolmoSpaces bridge.
6. Updated observations and interaction results are written back to the scene graph and task progress state before the next decision.

The main navigation modules are:

- `vector_os_nano/skills/navigation_vln.py`: OneRING and Grounding-DINO skill interfaces;
- `vector_os_nano/navigation/trajectory_planners.py`: RGB-D occupancy-grid A* planning;
- `vector_os_nano/navigation/embodiment.py`: navigation adapters and action conversion;
- `vector_os_nano/integrations/molmospaces/`: MolmoSpaces bridge, perception, and robot-layer integration;
- `vector_os_nano/skills/molmospaces_rby1.py`: structured RBY1 observation and interaction skills.

### MolmoSpaces RBY1 Bridge

The bridge server is intentionally kept separate from the main package so that the MolmoSpaces environment can own its simulator and renderer. The external adapter must implement the bridge contract documented in `docs/MOLMOSPACES_RBY1_BRIDGE_SERVER.md`.

Start the bridge from the MolmoSpaces environment:

```bash
python scripts/molmospaces_rby1_bridge_server.py \
  --adapter molmo_spaces.bridge.rby1_interactive_adapter:create_adapter \
  --host 127.0.0.1 \
  --port 8766
```

Connect the CLI to the bridge:

```bash
vector-cli \
  --molmospaces-rby1-agent-text \
  --molmospaces-rby1-host 127.0.0.1 \
  --molmospaces-rby1-port 8766
```

Useful commands inside the CLI include:

```text
/rby1 connect
/rby1 observe
/rby1 reset <scene-name>
/rby1 open the door
/rby1 stop
```

For the complete OneRING, bridge, camera, and fallback-navigation setup, see [`docs/RBY1_ONERING_NAVIGATION.md`](docs/RBY1_ONERING_NAVIGATION.md).

### Benchmark Evaluation

The benchmark adapter connects Vector OS Nano to an external InteractiveNav evaluator. The external evaluator, OneRING model checkpoint, MolmoSpaces resources, and Grounding-DINO checkpoint are not bundled in this repository.

Before running the launcher, update the external paths in `scripts/run_benchmark_evaluation.sh` for your machine and create the required environments for the model, simulator, and Vector OS Nano.

Check the local prerequisites:

```bash
bash scripts/check_prerequisites.sh
```

Run a small smoke test:

```bash
bash scripts/run_benchmark_quick_test.sh
```

Run the complete evaluation:

```bash
bash scripts/run_benchmark_full.sh
```

Useful variants:

```bash
# Navigation-only episodes
bash scripts/run_benchmark_navigation_only.sh

# A* navigation ablation
bash scripts/run_benchmark_astar_ablation.sh

# Custom small run
EPISODES_PER_DOMAIN=1 WORKERS=1 MAX_STEPS=300 \
  bash scripts/run_benchmark_evaluation.sh
```

The launcher starts the OneRING server and MolmoSpaces bridge, runs the evaluator, collects logs, and cleans up child processes. Results are written to `BENCHMARK_OUTPUT_DIR` or the configured benchmark output directory. The summary contains navigation success, interaction-conditioned success, per-domain statistics, and episode-level results.

Detailed benchmark instructions are available in [`docs/BENCHMARK_EVALUATION_GUIDE.md`](docs/BENCHMARK_EVALUATION_GUIDE.md).

### MCP Server

The MCP frontend exposes robot skills, camera resources, and world-state resources to compatible clients:

```bash
vector-os-mcp --sim --stdio
vector-os-mcp --hardware --stdio
vector-os-mcp --sim
```

The CLI and MCP server share the same agent engine, skill registry, world model, permissions, and verification path.

### Extending the System

The preferred extension points are:

1. Add a skill under `vector_os_nano/skills/` with structured parameters, preconditions, postconditions, and failure reporting.
2. Add or extend a robot adapter under `vector_os_nano/hardware/`, `vector_os_nano/navigation/`, or `vector_os_nano/integrations/`.
3. Register a model or algorithm capability when a specialized detector, planner, or policy should be routed independently.
4. Add deterministic verification predicates for state changes that must be checked by the runtime.
5. Add unit tests and, when applicable, a real CLI or simulation integration test.

### Testing

Run the unit and integration test suite from an activated development environment:

```bash
pytest -q
```

For a faster iteration loop:

```bash
pytest -q tests/unit
```

Simulation, ROS 2, GPU perception, external model servers, and hardware tests require their corresponding optional dependencies and runtime services.

## Project Contents

| Component | Location | Description |
| --- | --- | --- |
| Agent kernel and SDK | `vector_os_nano/core/`, `vector_os_nano/vcli/` | Agent execution, world registration, tools, sessions, verification, and CLI |
| Skills | `vector_os_nano/skills/` | Manipulation, locomotion, navigation, perception, and interaction skills |
| Perception | `vector_os_nano/perception/` | VLM, Grounding-DINO, tracking, RGB-D, point clouds, and calibration |
| Navigation | `vector_os_nano/navigation/` | Embodiment adapters, trajectory planning, and trajectory tracking |
| Robot backends | `vector_os_nano/hardware/` | SO-101, Go2, G1, MuJoCo, PyBullet, ROS 2, and simulation transports |
| External integrations | `vector_os_nano/integrations/` | MolmoSpaces, SysNav, navigation models, and online navigation |
| MCP | `vector_os_nano/mcp/` | MCP server, tools, and camera/world resources |
| ROS 2 | `vector_os_nano/ros2/` | ROS 2 nodes, launch files, and bridge interfaces |
| Evaluation | `vector_os_nano/evaluation/`, `scripts/run_benchmark_*.sh` | Interactive navigation policy adapters and benchmark launchers |
| Configuration | `config/`, `pyproject.toml`, `.env.example` | Default runtime, robot, navigation, and provider configuration |
| Documentation | `docs/`, `root.pdf` | Architecture, integration guides, benchmark instructions, and research design |

## Scope and Limitations

- External model servers, checkpoints, simulator resources, and benchmark datasets must be installed separately.
- Hardware, ROS 2, MuJoCo, GPU perception, and benchmark paths are optional and have different system requirements.
- Some robot integrations are simulation or bridge baselines rather than complete production deployments.
- The G1 integration currently focuses on the implemented fixed-base, simulation, and bridge contracts; full real-world locomotion and manipulation require additional platform-specific work.
- Benchmark launcher paths are environment-specific and should be reviewed before use on another machine.

## License

Vector OS Nano is released under the Apache License 2.0. See [`LICENSE`](LICENSE) and [`NOTICE`](NOTICE) for the complete terms and third-party notices.
