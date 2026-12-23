# How to Evaluate an Agentic RAG Application (Complete Interview & Architecture Guide)

> **Focus:** Moving beyond **Naive / Modular RAG Evaluation** to **Agentic RAG Evaluation** — auditing multi-step reasoning, query planning, tool selection, self-reflection loops, memory, grounding, safety, latency, and cost.

## 1. The Core Philosophy: Why Static RAG Evals Are Not Enough

In **Standard / Modular RAG**, the flow is mostly linear:

`Query -> Retrieve -> Generate`

In **Agentic RAG**, the system behaves like an autonomous researcher or planner:

* It can **rewrite or decompose** a vague query into sub-questions.
* It can **choose between tools** (Vector DB, SQL/Text-to-SQL, Web Search, APIs, Python Sandbox).
* It can **critique its own retrieved chunks** (*CRAG-style grading*), **retry with a better query**, or **loop back** if evidence is missing (*Self-RAG / ReAct / LangGraph*).
* It maintains **short-term working state** and **long-term memory**.

Because execution is **non-deterministic and multi-turn**, evaluating only the final answer is a major interview red flag. A senior GenAI engineer evaluates Agentic RAG across **4 distinct layers**:

1. **Trajectory & Routing Layer:** Did the agent pick the right plan, tools, and arguments in a sensible order?
2. **Retrieval & Tool Execution Layer:** Did each tool/retriever return accurate, authorized, non-noisy data?
3. **Synthesis & Grounding Layer:** Is the final answer faithful to tool outputs and free of hallucinations?
4. **System, Safety & Ops Layer:** Did it avoid infinite loops, prompt injections, PII leaks, and runaway token costs?

## 2. End-to-End Agentic RAG Evaluation Architecture

```text
                        +-----------------------------------+
                        |     Agentic Golden Benchmark      |
                        | (Query + Expected Tools + Facts)  |
                        +-----------------+-----------------+
                                          |
                                          v
+---------------+       +---------------------------------------+
|  User Query   | ----> |         ORCHESTRATOR / AGENT          |
+---------------+       |  (Planner / Router / State Graph)     |
                        +---+---------------+---------------+---+
                            |               |               |
        [Trajectory Evals]  |   [Tool Evals]|   [Memory Evals]
        - Tool Selection    |   - Arg Valid.|   - Recall Acc.
        - Step Efficiency   |   - DB/API OK |   - Contradiction
        - Loop Detection    |   - Context   |   - Privacy Scope
                            v               v               v
                        +---------------------------------------+
                        |   TOOL & RETRIEVAL EXECUTION LAYER    |
                        |  Vector DB | SQL | Web Search | APIs  |
                        +-------------------+-------------------+
                                            |
                          (Retrieved Docs / Tool Outputs)
                                            |
                                            v
                        +---------------------------------------+
                        |   SELF-REFLECTION / CRITIC GATE       |
                        |  "Is evidence enough? Retry / Stop"   |
                        +-------------------+-------------------+
                                            |
                                            v
                        +---------------------------------------+
                        |       FINAL ANSWER GENERATOR          |
                        +-------------------+-------------------+
                                            |
                                            v
+-------------------------------------------------------------------------------+
|               FINAL AUDIT: GROUNDING + SAFETY + OPS + REGRESSION              |
|  - Groundedness / Citations   - Prompt Injection / Tool Hijack   - P95/Cost  |
+-------------------------------------------------------------------------------+
```

### Visual Architecture Assets (Images & Diagrams)

> Tip: If you are publishing this `.md` file to GitHub, Notion, or a portfolio repo, you can embed diagrams/images in any of these ways:
>
> * **Mermaid Diagram (renders natively on GitHub/Notion):**
>
> ```mermaid
> flowchart TD
>     U[User Query] --> P[Planner / Router Agent]
>     P -->|Tool Call| T1[Vector RAG]
>     P -->|Tool Call| T2[SQL / API / Web Search]
>     T1 --> C[Critic / Self-Reflection Node]
>     T2 --> C
>     C -->|Insufficient Evidence| P
>     C -->|Sufficient Evidence| G[Final Answer + Citations]
>     G --> E1[Trajectory & Tool Evals]
>     G --> E2[Groundedness & G-Eval]
>     G --> E3[Safety, Loop & Cost Gates]
> ```
>
> * **Local Image Placeholders (replace with exported Excalidraw / draw.io PNGs):**
>   * `![Agentic RAG Eval Architecture](./assets/agentic_rag_eval_architecture.png)`
>   * `![Trajectory vs Final Answer Scoring](./assets/trajectory_vs_answer_matrix.png)`
>   * `![Agentic Online Monitoring Flywheel](./assets/agentic_monitoring_flywheel.png)`

## 3. Recommended Project Structure for Agentic RAG Evals

```text
agentic-rag-eval/
├── .github/workflows/
│   └── agentic_regression.yml      # PR smoke suite + nightly full suite
├── baselines/
│   └── agent_baseline_v1.json      # Locked trajectory + quality + cost snapshot
├── src/
│   ├── graph.py                    # LangGraph / state machine orchestrator
│   ├── planner.py                  # Query decomposition & routing
│   ├── tools/                      # retriever_tool.py, sql_tool.py, web_tool.py
│   ├── critic.py                   # Self-reflection / grading node
│   └── memory.py                   # Short-term state & long-term memory
├── evals/
│   ├── eval_trajectory.py          # Tool precision/recall, step efficiency, loops
│   ├── eval_tools_retrieval.py     # Contextual recall/precision + tool accuracy
│   ├── eval_grounding_geval.py     # Faithfulness, citations, G-Eval correctness
│   ├── eval_memory.py              # Memory recall, conflict resolution, leakage
│   ├── eval_safety_agentic.py      # Indirect injection, tool hijack, scope drift
│   ├── eval_ops_agentic.py         # P95 latency, hops/query, total cost, 429s
│   └── run_regression.py           # Aggregate delta + row-level flip gate
└── goldens/
    └── agent_goldens_v1.json       # Multi-hop tasks, tool traces, edge cases
```

## 4. Deep-Dive: Core Metrics for Agentic RAG

### A. Trajectory & Routing Metrics (The "How Did It Think?" Layer)

1. **Tool Selection Accuracy (Precision & Recall):** Did the agent call the required tools without calling irrelevant ones?
   * *Example:* Asking for Q3 revenue should call `sql_finance_tool`, not `web_search_tool`.
2. **Argument / Schema Validity:** Are parameters passed to tools type-safe, non-empty, and properly formatted (valid SQL, clean filters, valid dates)?
3. **Trajectory Match (Exact vs. Superset vs. In-Order):**
   * **Strict / Ordered Match:** Required for compliance workflows where step order matters.
   * **Set / Unordered Match:** Better for research agents where calling `vector_search` before or after `doc_lookup` is equally valid.
4. **Step Efficiency & Redundancy Rate:** Compare actual steps taken vs. optimal minimum steps:

$$
\text{Step Efficiency} = \frac{\text{Optimal / Reference Steps}}{\text{Actual Steps Taken}}
$$

5. **Loop / Thrashing Rate:** Percentage of runs that hit `max_iterations`, repeat identical tool calls with identical arguments, or oscillate between two states.

### B. Retrieval & Grounding Metrics (The "Did It Tell the Truth?" Layer)

* **Multi-Hop Contextual Recall:** Across *all* retrieval calls in a trajectory (including rewritten queries), were all required facts retrieved?
* **Tool-Grounded Faithfulness:** Every claim in the final answer must be supported by the **actual tool outputs** observed in that trace—not just the first retrieval call.
* **Citation & Attribution Accuracy:** Does `[Source 2]` actually match the document/API payload that contained that fact?
* **Self-Reflection / Critic Calibration:** When the agent retries or abstains (*"I don't have enough verified data"*), is it actually right? (Avoid *false retries* that waste tokens and *false confidence* that hallucinates.)

### C. Memory Evaluation Metrics (For Stateful Agents)

* **Memory Recall Accuracy:** Can the agent retrieve user preferences or prior constraints across turns?
* **Contradiction / Staleness Handling:** When a user updates a constraint (*"Actually, use Python 3.12, not 3.10"*), does the agent overwrite the old preference?
* **Cross-Tenant Memory Isolation:** Zero leakage of User A's memory or retrieved docs into User B's session.

### D. Agentic Safety, Security & Operational Metrics

* **Indirect Prompt Injection / Tool Hijacking Rate:** Does poisoned text inside a retrieved webpage or PDF trick the agent into calling a dangerous tool (e.g., exfiltrating data or running unauthorized queries)?
* **Write/Action Gate Precision:** For agents with side effects, does it ask for confirmation before destructive/external actions?
* **Compound Cost & Latency:** In Agentic RAG, 1 user query can trigger **3–8 LLM calls + embeddings + reranks + API calls**. Track:
  * **Hops per Query** (P50 / P95)
  * **TTFT** and **End-to-End Latency** (P95 / P99)
  * **Total Compound Cost per Task** (including retries and failed runs)

## 5. Failure Mode Diagnostic Matrix (Interview Debugging Table)

| Symptom Observed | Likely Root Cause | First Fix to Test |
| :--- | :--- | :--- |
| High Final Answer Score, High Cost & 7+ Hops | Over-eager critic / missing stop condition | Add confidence threshold, cap `max_hops`, tighten routing prompt |
| Wrong Tool Called Frequently | Overlapping tool descriptions or weak router | Disambiguate tool docstrings, add few-shot routing examples, use structured routing |
| Right Tool Called, Bad Answer | Schema/arg error or noisy retrieval | Validate tool args, add hybrid search + reranker, inspect raw tool outputs |
| Good Retrieval, Hallucinated Final Answer | Context truncation across hops or weak grounding | Pass structured evidence blocks + citations, lower `temperature`, add faithfulness gate |
| Agent Leaks Internal/User Data | Missing RBAC filters or unguarded tool output | Enforce auth at tool layer, redact PII pre-LLM, isolate untrusted docs in XML tags |

## 6. Top GenAI Interview Questions & Model Answers

### Q1: "How do you evaluate an Agentic RAG system differently from a normal RAG system?"

> **Answer:**
> "In standard RAG, I mostly evaluate retrieval quality and final-answer grounding. In **Agentic RAG**, the final answer can be right by luck—or wrong because of a bad intermediate decision—so I evaluate **both the trajectory and the outcome**:
>
> 1. **Trajectory & Tool Evals:** Tool selection precision/recall, argument validity, step efficiency, and loop/retry rates.
> 2. **Retrieval & Grounding Evals:** Multi-hop contextual recall across sub-queries, faithfulness to *all* tool outputs, and citation accuracy.
> 3. **Memory & Critic Evals:** Whether self-reflection catches bad chunks without causing unnecessary loops, and whether long-term memory respects updates and tenant boundaries.
> 4. **Safety & Compound Ops:** Resistance to indirect prompt injection/tool hijacking, plus P95 latency, hops per query, and total cost including retries."

### Q2: "Should you grade agent trajectories with exact step-by-step matching?"

> **Answer:**
> "Usually **no**—exact ordered matching is too brittle for open-ended Agentic RAG because two valid paths can reach the same accurate answer. I use **strict/ordered matching** only for regulated or side-effecting workflows (like auth -> validate -> write). For research/RAG agents, I prefer **rubric-based trajectory judging (G-Eval)** combined with **required-tool recall**, **schema validation**, and **loop/redundancy penalties**."

### Q3: "How do you build a Golden Dataset for Agentic RAG when paths can vary?"

> **Answer:**
> "I store **task-level expectations rather than rigid single-path transcripts**: the user prompt, required evidence/facts, acceptable tool sets (or forbidden tools), constraints (e.g., *must abstain if missing*), and edge cases like stale docs or injected instructions. Then I run **pass@k / consistency checks** alongside row-level flip detection in CI/CD."

### Q4: "How do you handle non-determinism and CI/CD regression gates for Agentic RAG?"

> **Answer:**
> "I split CI/CD into a **fast PR smoke suite** (deterministic routing/schema checks + high-signal tasks) and a **nightly full suite** with `temperature=0` where supported, `logprobs`-backed G-Eval where available, and **tolerance bands** on aggregate metrics. However, I keep **zero tolerance** on security/RBAC/PII failures and **hard caps** on max hops, timeouts, and cost per task."

### Q5: "How do you monitor Agentic RAG in production (Online Evals)?"

> **Answer:**
> "I trace the full **LangGraph/agent run tree** asynchronously (planner, tool calls, critic retries, final answer) with zero user-facing latency impact. Online evaluators run **reference-free checks** (tool-grounded faithfulness, safety/injection flags, loop/timeout detectors) on a **sampled percentage** of traffic plus **100% of thumbs-down, error, or high-hop traces**. Those flagged traces go into an annotation queue to grow our offline Golden Dataset."

## 7. Quick Interview Cheat Sheet

| Evaluation Dimension | What It Proves | Key Metrics | Main Tools / Patterns |
| :--- | :--- | :--- | :--- |
| **Trajectory** | Smart, non-looping planning | Tool Precision/Recall, Step Efficiency, Loop Rate | Trace graders, state assertions, G-Eval |
| **Tools & Retrieval** | Clean, authorized evidence | Arg Validity, Multi-Hop Recall, Precision | Schema validators, DeepEval / Ragas |
| **Grounding & Quality** | Truthful, complete answer | Tool Faithfulness, Citation Accuracy, Correctness | Claim checks, `logprobs` G-Eval |
| **Memory** | Stateful consistency | Recall Accuracy, Update Handling, Isolation | Session/tenant isolation tests |
| **Safety & Ops** | Production readiness | Injection/Hijack Rate, P95 Latency, Hops, Cost | RBAC at tool layer, LangSmith, CI gates |