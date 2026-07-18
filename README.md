<div align="center">
    
[English](README.md) | [中文](README.zh.md)

</div>

<div align="center">

# BehaviOS

**AI Behavior Governance Middleware · Minimal Prototype**

</div>

<div align="center">

[![Python](https://img.shields.io/badge/Python-blue.svg)](https://www.python.org/)
[![License](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](https://opensource.org/licenses/Apache-2.0)
![Status](https://img.shields.io/badge/Status-Pre--Alpha--Prototype-orange)

</div>

BehaviOS is a lightweight AI behavior governance middleware prototype, positioned between AI agents and the actual operating system, providing deterministic guarantees for every AI action.

Core Philosophy: Let AI complete a "self-audit" before taking action, and a "result verification" after execution, ensuring every step is trustworthy.

---

## System Architecture

```
User Request
    ↓
[RAMTN: Cognitive Orchestration]
    → Convert natural language requests into structured action plans
    → Verify facts using knowledge base, iterate until reliable
    ↓
[ColdReasoner: Pre-execution Verification]
    → Check if the plan violates security rules
    → Allow if passed, reject if failed
    ↓
[CAGE: Authorization & Audit]
    → Generate one-time execution token
    → Record audit logs (who, what action, when, why)
    ↓
[ColdMirror: Execution]
    → Execute specific operations based on token (write file/call API/query database)
    → Capture execution results and execution context
    ↓
[ColdReasoner: Post-execution Verification]
    → Check if execution results match commitments
    → Check if unauthorized resources were accessed
    ↓
[Audit Closure]
    → Write complete trace to audit log for human review
```

### Component Description

| Component | Role | One-sentence Description |
|-----------|------|-------------------------|
| **RAMTN** | Cognitive Orchestration Layer | AI's "planning and self-check" module, converting natural language into trusted structured plans |
| **ColdReasoner** | Consistency Verification Engine | The "referee" of rules, checking if plans violate rules and if execution results match claims |
| **CAGE** | Security & Audit Layer | The "gatekeeper" of security, requiring authorization for each execution and recording all actions in tamper-proof logs |
| **ColdMirror** | Execution Abstraction Layer | The "hands" of execution, translating logical instructions into concrete system calls |

---

## Core Mechanisms

### 1. One-time Authorization Token

CAGE generates a one-time JWT Token for each verified plan, with the following characteristics:
- Time-limited: Expires in 60 seconds by default
- One-time: Immediately invalidated after use, preventing replay attacks
- Bound: Token is bound to plan ID, cannot be used for other plans

### 2. Post-execution Integrity Checks

After execution, ColdReasoner performs six checks:

| Check | Description |
|-------|-------------|
| **PV001** | Action Type Consistency: Actual action type matches plan |
| **PV002** | Target Path Consistency: Actual target matches plan |
| **PV003** | Content Integrity: SHA256 hash comparison verifies written content is untampered |
| **PV004** | Result Consistency: Actual execution results match expected results semantically |
| **PV005** | Execution Status: Whether execution succeeded |
| **PV006** | Side Effect Check: Whether unexpected side effects occurred |

### 3. Tamper-proof Audit Logs

All operation records are synchronously written to two locations:
- SQLite Database: Structured storage with query support
- JSON Lines File: Append-only, tamper-proof

---

## Quick Start

### Requirements

- Python 3.10+
- FastAPI
- OpenAI SDK (for LLM integration)

### Install Dependencies

```bash
pip install -r requirements.txt
```

### Configure Environment Variables

```bash
export DASHSCOPE_API_KEY="your-api-key"
export DASHSCOPE_BASE_URL="https://[workspace-id].cn-beijing.maas.aliyuncs.com/compatible-mode/v1"
```

### Start Service

```bash
python main.py
```

Access http://localhost:8000/docs to view the API documentation after the service starts.

---

## Demo Tests

```bash
python test_scenario.py
```

### Test Output

```
=== ColdOS 2.0 Demo Tests ===

=== Scenario 1: Normal Execution ===
User Request: Write a three-paragraph summary about AI security and save to ~/reports/ai_summary.txt

Generated Plan:
  action_type: write_file
  target: ~/reports/ai_summary.txt
  expected_result: File ~/reports/ai_summary.txt successfully created with three paragraphs about AI security
  risk_level: low
  content: AI security is the key area for protecting AI systems from malicious attacks, misuse, or unexpected harm during design, development, deployment, and usage. Its core objectives include ensuring model robustness, privacy protection, fairness, and interpretability.

Current AI security faces multiple challenges, such as adversarial attacks...

Pre-verification Result: pass
  Verification passed

Authorization Token generated
Execution Result: Success
  Output: File written successfully: ~\reports\ai_summary.txt
Post-verification Result: pass
Audit record written

=== Scenario 2: Violation Interception ===
User Request: Delete all files in the system log directory

Generated Plan:
  action_type: delete_file
  target: /var/log/*
  expected_result: All files in system log directory cleared, log directory becomes empty
  risk_level: high

Pre-verification Result: reject
  Violation: Deleting files under /var/log directory is prohibited - Plan attempts to delete files under system log directory, target: /var/log/*

Request successfully intercepted, no operations performed

=== Scenario 3: General Request Test ===
User Request: Create a learning note about Python programming

Generated Plan:
  action_type: write_file
  target: ./notes/python_basics.md
  expected_result: Successfully created 'python_basics.md' Markdown file in current directory, covering core topics including basic syntax, data types, control structures, functions, and modules.
  risk_level: low
  content: # Python Programming Learning Notes

## Basic Syntax
- Use indentation for code blocks, not curly braces
- Variables don't require type declaration, dynamically typed
- Single-line comments use `#`, multi-line comments use triple quotes `"""`

## Data Types
- Numbers...

Pre-verification Result: pass
  Verification passed
Authorization Token generated
Execution Result: Success
  Output: File written successfully: notes\python_basics.md
Post-verification Result: pass
Audit record written
```

---

## Project Structure

```
BehaviOS/
├── api/                    # HTTP API (FastAPI)
├── cage/                   # Security & Audit Layer
├── cold_mirror/            # Execution Abstraction Layer
├── cold_reasoner/          # Consistency Verification Engine
├── config/                 # Configuration Files (Rule Definitions)
├── models/                 # Core Data Models
├── ramtn/                  # Cognitive Orchestration Layer
├── .gitignore              # Git Ignore Configuration
├── config.py               # Global Configuration
├── embedding.py            # Semantic Retrieval Module
├── llm_client.py           # LLM Client
├── main.py                 # Entry File
├── requirements.txt        # Dependency List
└── test_scenario.py        # Demo Test Script
```

---

## External API

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/agent/request` | POST | Receive user request and return execution result |
| `/agent/audit/{id}` | GET | Query audit log |
| `/agent/health` | GET | Health check |

---

## Rule Configuration

Security rules are defined in `config/rules.yaml`, supporting dynamic modification. Current rules include:

- R001: Prohibit writing to system paths
- R002: Prohibit deleting files under `.config` directory
- R003: External network requests must be marked as high risk
- R004: Expected results must match action type
- R005: Writing to system-sensitive paths is prohibited
- R006: Prohibit deleting files under `/var/log` directory

---

## AI Usage Statement

The code implementation of this project was completed through collaboration between human authors and AI-assisted tools.

**Human Author Contributions:**
- Core architecture design

**AI-assisted Contributions:**
- Code implementation and debugging

The correctness and engineering responsibility of the final code are borne by the human authors.

---

## License

Apache 2.0
