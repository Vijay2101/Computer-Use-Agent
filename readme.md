# Closed-Loop Computer Use Agent (CUA)

An end-to-end **Closed-Loop Computer Use Agent (CUA)** that autonomously operates a real computer (browser, OS UI) using vision-based feedback, OpenAI's computer-use model, and deterministic graph-based orchestration.

It implements a **sense → think → act → observe → repeat** loop using **LangGraph**, **PyAutoGUI**, and **OpenAI multimodal models**, together with an **automated evaluation harness** that uses an LLM-as-Judge.

**Result: 9/10 tasks completed (90%), manually verified against the saved traces, averaging 18.4 steps per task.** See [Results](#results).

<!-- Add a demo GIF here: ![demo](docs/demo.gif) -->

---

## Table of Contents

- [Key Features](#key-features)
- [High-Level Architecture](#high-level-architecture)
- [Results](#results)
- [Project Structure](#project-structure)
- [Setup Guide](#setup-guide)
- [Running the Agent](#running-the-agent)
- [Core Components Explained](#core-components-explained)
- [Safety & Stability](#safety--stability)
- [Output Artifacts](#output-artifacts)
- [What This Project Demonstrates](#what-this-project-demonstrates)
- [Limitations](#limitations)
- [Notes](#notes)
- [Author](#author)

---

## Key Features

- **Closed-loop control** using screenshots as environment feedback
- **Vision-enabled planning** via the `computer-use-preview` model
- **Deterministic execution graph** using LangGraph
- **Real OS control** (mouse, keyboard, scrolling, typing)
- **Step-by-step logging** with screenshots and actions
- **Automated evaluation** using a vision LLM as a judge
- **Safety-aware execution** with mandatory safety check acknowledgements

---

## High-Level Architecture

```mermaid
flowchart TD
    G[Human Goal] --> M[LangGraph: call_model]
    M --> O[OpenAI Computer-Use Model]
    O -->|computer_call: action plan| A[take_computer_action: PyAutoGUI executes on OS]
    A --> S[Screenshot: environment observation]
    S -->|ToolMessage| M
    O -->|plain message| E[End]
    M -->|max steps reached| E
```

Plain-text view of the loop:

```
Human Goal
   ↓
LangGraph (call_model)
   ↓
OpenAI Computer-Use Model
   ↓
computer_call (action plan)
   ↓
PyAutoGUI (OS execution)
   ↓
Screenshot (environment observation)
   ↓
ToolMessage → back to model
   ↓
Repeat until goal is satisfied
```

The loop continues until:

- the model stops issuing actions, or
- a maximum step limit is reached (loop safety).

---

## Results

10-task browser benchmark, one run per task. Each verdict was checked manually against the saved trace and final screenshot.

| ID | Task | Result | Steps |
|----|------|--------|-------|
| T1 | Search "Python" on Wikipedia | Pass | 19 |
| T2 | Calculate 999/3 in Chrome | Pass | 11 |
| T3 | Search "latest tech news", open the first article | Pass | 17 |
| T4 | YouTube: search "cute cat videos", play the first video | Pass | 23 |
| T5 | Search Future AGI, open its homepage | Pass | 17 |
| T6 | Find today's weather forecast for New York City | Pass | 21 |
| T7 | ChatGPT: log in with Google, start a new chat about CUA models | Pass | 19 |
| T8 | Search "top 10 movies of 2024", click the first link | Pass | 23 |
| T9 | Find Apple Inc.'s latest stock price | Pass | 11 |
| T10 | Gmail: compose a new email with a given recipient and subject | Fail | 23 |

- **Success rate:** 90% (9/10)
- **Mean steps per task:** 18.4

**Failure analysis (T10):** the run ended on the Gmail inbox after 23 steps, with no composed email carrying the requested recipient and subject. <!-- Add root cause from trace.jsonl: compose button missed, wrong field, step cap, etc. -->

Full traces for every run are in [`logs/`](logs/).

---

## Project Structure

```
├── cua/
│  ├── graph.py      # Core LangGraph agent logic
│  ├── utils.py      # Tool-call extraction & logging utilities
│  ├── run.py        # Single-task interactive execution
│  └── run_eval.py   # Multi-task automated evaluation harness
├── logs/            # Auto-generated execution traces
├── .env.example     # API keys and environment variables example
├── requirements.txt
└── README.md
```

---

## Setup Guide

### 1. System Requirements

- **OS**: Linux (tested)
- **Python**: 3.12+
- **Display**: Required (this controls a real screen)
- **Browser**: Chrome / Firefox recommended

> **Warning:** this agent directly controls your mouse and keyboard.

### 2. Clone the Repository

```bash
git clone https://github.com/Vijay2101/Computer-Use-Agent.git
cd Computer-Use-Agent
```

### 3. Create Virtual Environment

```bash
python3 -m venv env
source env/bin/activate
```

### 4. Install Dependencies

```bash
pip install -r requirements.txt
```

Required libraries include:

- `langgraph`
- `langchain`
- `langchain-openai`
- `pyautogui`
- `pillow`
- `python-dotenv`

### 5. Configure Environment Variables

Copy `.env.example` to `.env` and set your key:

```
OPENAI_API_KEY=your_api_key_here
```

Ensure your OpenAI account has access to:

- `computer-use-preview`
- `gpt-4o` (for evaluation)

---

## Running the Agent

### Single Task Execution

Run a single autonomous task:

```bash
python cua/run.py
```

Example task:

```
Open a new browser tab, search for 'best programming languages in 2024',
and click on the first link.
```

The agent will:

- open a new tab
- search the query
- visually identify results
- click the correct link
- stop when done

### Automated Multi-Task Evaluation

Run benchmark-style evaluation:

```bash
python cua/run_eval.py
```

What happens:

1. Each task is executed autonomously
2. Full execution trace is logged
3. A final screenshot is captured
4. A vision LLM judges success (`YES / NO`)
5. Results are saved per task

A summary table is printed at the end.

---

## Core Components Explained

### `graph.py` - Agent Brain & Control Flow

Defines a **LangGraph state machine** with two nodes.

#### `call_model`

- Sends the full conversation + screenshots to the LLM
- Receives either:
  - a `computer_call` (action), or
  - a normal message (stop condition)
- Enforces the max-step limit

#### `take_computer_action`

- Executes model instructions using PyAutoGUI
- Supports:
  - clicks, double-clicks
  - mouse movement and drag
  - keyboard shortcuts
  - typing
  - scrolling
- Captures a screenshot after every action
- Sends visual feedback back to the model

Routing keeps the loop clean:

```
call_model → take_computer_action → call_model → ...
```

### `utils.py` - Tool Parsing & Logging

#### `extract_computer_call`

Safely extracts structured `computer_call` instructions from model output.

#### `CUALogger`

Creates a full execution trace:

- screenshots per step
- actions taken
- AI reasoning
- final evaluation summary

This makes the agent **auditable and debuggable**.

### `run.py` - Single Task Runner

Runs one goal end to end and writes its trace to `logs/`.

### `run_eval.py` - Automated Judge

Implements **LLM-as-a-Judge** evaluation:

- Captures the final UI state
- Sends screenshot + task goal to `gpt-4o`
- The judge returns `YES / NO` with reasoning
- Results are stored in JSON for analysis

The judge is an aid, not ground truth: the results above were also reviewed manually.

---

## Safety & Stability

- **Max step limit** prevents infinite loops
- **Mandatory safety check acknowledgements**
- **Explicit UI delays** for OS stability
- **Controlled tool execution only**

---

## Output Artifacts

Each run produces:

```
logs/
└── TASK_ID_timestamp/
    ├── step_1.png
    ├── step_2.png
    ├── trace.jsonl
    ├── judge_final_state.png
    └── evaluation_verdict.json
```

`evaluation_verdict.json` example:

```json
{
  "task_id": "T5",
  "goal": "Open a new browser tab and search Future AGI website and open home page.",
  "success": true,
  "judge_raw_output": "YES - The correct website, \"Future AGI,\" is visible on the homepage.",
  "total_steps": 17,
  "final_screenshot": "logs/T5_20260119_233233/judge_final_state.png"
}
```

---

## What This Project Demonstrates

- Practical understanding of **embodied AI agents**
- Vision-grounded planning and execution
- Deterministic agent orchestration with LangGraph
- Automated evaluation of UI agents, validated by manual review
- Production-style logging and safety controls

It is not a scripted bot: actions are chosen by the model from live screenshots at every step.

---

## Limitations

- Small benchmark (10 tasks, one run each), mostly short web tasks
- Tested on Linux only
- Multi-field form tasks (T10) are the known weak spot
- The LLM judge can be lenient; manual verification is recommended

---

## Notes

- Best run in a VM or isolated desktop
- Avoid running on your primary machine
- Browser pop-ups may affect performance

---

## Author

**Vijay Kumar**

AI / Data Engineering

Focused on autonomous agents, optimization systems, and applied ML
