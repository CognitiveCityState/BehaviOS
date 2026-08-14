<div align="center">

[English](README.md) | [中文](README.zh.md)

# ColdRuntime

### L5 · Runtime — the Protocol-Aware Runtime Layer of the Cold Trust Protocol Stack

[![Python](https://img.shields.io/badge/Python-blue.svg)](https://www.python.org/)
[![License](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](https://opensource.org/licenses/Apache-2.0)
[![Field](https://img.shields.io/badge/Field-CSS%20%7C%20HCI-6f42c1.svg)](https://github.com/cold-os)
![Status](https://img.shields.io/badge/Status-Pre--Alpha--Prototype-orange)

</div>

> **Layer:** L5 · Runtime — Cold Trust Protocol Stack  
> **Research Question:** What does a full protocol-aware agent runtime look like — one where every action is pre-authorized, post-verified, and fully auditable?  
> **Method:** FastAPI middleware: RAMTN planning → ColdReasoner pre-verification → one-time authorization token → execution → six post-checks → tamper-evident dual audit.  
> **Status:** Pre-alpha prototype · not for production use.  
> **Related:** [ColdReasoner](https://github.com/cold-os/ColdReasoner) (L3) · [Cold Trust Protocol Stack](https://github.com/cold-os) · arXiv:2512.08740 · figshare:31696846

---

## 🧊 What It Is

ColdRuntime is the *execution* layer of the trust protocol: the middleware that makes the protocol's promises operational in real time. It positions itself between the AI agent and the actual operating system, so that **every AI action is deterministic, traceable, and auditable** — not by hoping the model behaves, but by enforcing the protocol around it.

Core philosophy: the AI completes a **self-audit** before acting, and a **result verification** after execution — every step trustworthy by construction.

## 🔍 Why It Matters

- **Computational social science:** the audit trail *is* the data layer. Every request produces a structured trace — who asked, what was planned, what was verified, what was executed, and what was rejected — a ready-made dataset for computationally studying how interaction governance shapes human–AI behavior.
- **HCI:** the `/agent/audit/{id}` endpoint is "show me why" — auditability made available to the human, not only to the machine.
- **AI governance:** enforcement-by-runtime — authorization by token, verification by rule, closure by audit; guarantees are deterministic, not aspirational.

## 🎯 System Architecture

```
User Request
    ↓
[RAMTN: Cognitive Orchestration]      → natural language → structured, trusted action plans
    ↓
[ColdReasoner: Pre-execution Verification] → plan vs. security rules; allow or reject
    ↓
[CAGE: Authorization & Audit]        → one-time execution token; audit log (who, what, when, why)
    ↓
[ColdMirror: Execution]              → execute only with token (file / API / database)
    ↓
[ColdReasoner: Post-execution Verification] → results match commitments? unauthorized access?
    ↓
[Audit Closure]                      → complete trace written for human review
```

| Component | Role | One-sentence Description |
|-----------|------|--------------------------|
| **RAMTN** | Cognitive Orchestration | "planning and self-check" — turns natural language into trusted structured plans |
| **ColdReasoner** | Consistency Verification | the "referee" — plans vs. rules, results vs. claims |
| **CAGE** | Security & Audit | the "gatekeeper" — authorization per execution, tamper-proof logs |
| **ColdMirror** | Execution Abstraction | the "hands" — logical instructions → concrete system calls |

## ⚙️ Core Mechanisms

**1. One-time authorization token** — CAGE issues a JWT per verified plan: time-limited (60 s default), one-time (invalidated after use), bound to plan ID (no cross-plan reuse).

**2. Post-execution integrity checks** — six verifications after every action:

| Check | Description |
|-------|-------------|
| PV001 | Action Type Consistency — actual action matches plan |
| PV002 | Target Path Consistency — actual target matches plan |
| PV003 | Content Integrity — SHA256 comparison, content untampered |
| PV004 | Result Consistency — results match expected outcome |
| PV005 | Execution Status — success or failure |
| PV006 | Side Effect Check — unexpected side effects detected |

**3. Tamper-evident audit logs** — every record written to two places: SQLite (structured, queryable) + JSON Lines (append-only).

## 🚀 Quick Start

```bash
pip install -r requirements.txt
export DASHSCOPE_API_KEY="your-api-key"
export DASHSCOPE_BASE_URL="https://[workspace-id].cn-beijing.maas.aliyuncs.com/compatible-mode/v1"
python main.py        # then open http://localhost:8000/docs
```

Demo: `python test_scenario.py` — three scenarios: normal execution, violation interception (e.g., deleting `/var/log/*` is rejected before any operation), and general requests.

## 🧪 Status & Limitations

Honest state: pre-alpha prototype. The runtime integrates the protocol layers at API level, but: rule bases cover demo-level scenarios; token and isolation mechanisms are simulated, not production-grade; no real-user or large-scale validation. **No empirical studies yet** — the audit traces it produces are intended as future research data (CSS) and its audit interface as a subject of user studies (HCI).

## 🛣️ Roadmap

1. Log full structured traces for computational analysis of trust and governance dynamics (CSS).
2. User studies on the audit interface — does "show me why" change reliance and calibration (HCI)?
3. Deeper integration with mainstream agent frameworks (e.g., LangChain) and real permission isolation.

## 📜 AI Usage Statement

The code implementation of this project was completed through collaboration between human authors and AI-assisted tools.

**Human Author Contributions:**
- Core architecture design

**AI-assisted Contributions:**
- Code implementation and debugging

The correctness and engineering responsibility of the final code are borne by the human authors.

## 📄 License

Apache 2.0

---

*Part of the [Cold Trust Protocol Stack](https://github.com/cold-os) — trust protocols for human–AI interaction, anchored in computational social science.*
