
# 🖥️ Closed-Loop Computer Use Agent (CUA)

An end-to-end **Closed-Loop Computer Use Agent (CUA)** that can autonomously operate a real computer (browser, OS UI) using vision-based feedback, OpenAI’s computer-use model, and deterministic graph-based orchestration.

This project implements a **sense → think → act → observe → repeat** agent loop using **LangGraph**, **PyAutoGUI**, and **OpenAI multimodal models**, along with an **automated evaluation harness** using an LLM-as-Judge.

---

## ✨ Key Features

- 🔁 **Closed-loop control** using screenshots as environment feedback
- 🧠 **Vision-enabled planning** via `computer-use-preview` model
- 🧭 **Deterministic execution graph** using LangGraph
- 🖱️ **Real OS control** (mouse, keyboard, scrolling, typing)
- 📸 **Step-by-step logging** with screenshots and actions
- ⚖️ **Automated evaluation** using a vision LLM as a judge
- 🛑 **Safety-aware execution** with mandatory safety check acknowledgements

---

## 🏗️ High-Level Architecture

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

This loop continues until:
- the model stops issuing actions, or
- a maximum step limit is reached (loop safety).

---

## 📁 Project Structure

```

├── cua/
│  ├── graph.py      # Core LangGraph agent logic
│  ├── utils.py      # Tool-call extraction & logging utilities
│  ├── run.py        # Single-task interactive execution
│  └── run_eval.py   # Multi-task automated evaluation harness
├── logs/            # Auto-generated execution traces
├── .env.example     # API keys and environment variables example
└── README.md

````

---

## ⚙️ Setup Guide

### 1️⃣ System Requirements

- **OS**: Linux (tested)
- **Python**: 3.12+
- **Display**: Required (this controls a real screen)
- **Browser**: Chrome / Firefox recommended

> ⚠️ This agent directly controls your mouse and keyboard.  


---

### 2️⃣ Clone the Repository

```bash
git clone https://github.com/your-username/cua-agent.git
cd cua-agent
````

---

### 3️⃣ Create Virtual Environment

```bash
python3 -m venv env
source env/bin/activate
```

---

### 4️⃣ Install Dependencies

```bash
pip install -r requirements.txt
```

Required libraries include:

* `langgraph`
* `langchain`
* `langchain-openai`
* `pyautogui`
* `pillow`
* `python-dotenv`

---

### 5️⃣ Configure Environment Variables

Create a `.env` file:

```env
OPENAI_API_KEY=your_api_key_here
```

Ensure your OpenAI account has access to:

* `computer-use-preview`
* `gpt-4o` (for evaluation)

---

## ▶️ Running the Agent

### 🔹 Single Task Execution

Run a single autonomous task:

```bash
python run.py
```

Example task:

```text
Open a new browser tab, search for 'best programming languages in 2024',
and click on the first link.
```

The agent will:

* open a new tab
* search the query
* visually identify results
* click the correct link
* stop when done

---

### 🔹 Automated Multi-Task Evaluation

Run benchmark-style evaluation:

```bash
python run_eval.py
```

What happens:

1. Each task is executed autonomously
2. Full execution trace is logged
3. A final screenshot is captured
4. A vision LLM judges success (`YES / NO`)
5. Results are saved per task

A summary table is printed at the end.

---

## 🧠 Core Components Explained

---

### 🔸 `graph.py` — Agent Brain & Control Flow

Defines a **LangGraph state machine** with two nodes:

#### `call_model`

* Sends full conversation + screenshots to the LLM
* Receives either:

  * a `computer_call` (action), or
  * a normal message (stop condition)
* Enforces max-step safety

#### `take_computer_action`

* Executes model instructions using PyAutoGUI
* Supports:

  * clicks, double-clicks
  * mouse movement & drag
  * keyboard shortcuts
  * typing
  * scrolling
* Captures screenshot after every action
* Sends visual feedback back to the model

Routing ensures a clean loop:

```
call_model → take_computer_action → call_model → ...
```

---

### 🔸 `utils.py` — Tool Parsing & Logging

#### `extract_computer_call`

Safely extracts structured `computer_call` instructions from model output.

#### `CUALogger`

Creates a full execution trace:

* screenshots per step
* actions taken
* AI reasoning
* final evaluation summary

This makes the agent **auditable and debuggable**.

---

### 🔸 `run_eval.py` — Automated Judge

Implements **LLM-as-a-Judge** evaluation:

* Captures final UI state
* Sends screenshot + task goal to `gpt-4o`
* Judge returns `YES / NO` with reasoning
* Results stored in JSON for analysis

This mimics real-world benchmarks like OSWorld / WebArena.

---

## 🛡️ Safety & Stability

* **Max step limit** prevents infinite loops
* **Mandatory safety check acknowledgements**
* **Explicit UI delays** for OS stability
* **Controlled tool execution only**

---

## 📊 Output Artifacts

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

---

## 🚀 What This Project Demonstrates

* Practical understanding of **embodied AI agents**
* Vision-grounded planning & execution
* Deterministic agent orchestration with LangGraph
* Automated evaluation of UI agents
* Production-style logging and safety controls

This is **not a scripted bot** — it is a **true closed-loop autonomous agent**.

---

## 📌 Notes

* Best run in a VM or isolated desktop
* Avoid running on your primary machine
* Browser pop-ups may affect performance

---

## 📬 Author

**Vijay Kumar**

AI / Data Engineering

Focused on autonomous agents, optimization systems, and applied ML

