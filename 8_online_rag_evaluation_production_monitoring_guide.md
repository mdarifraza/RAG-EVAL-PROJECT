# Online RAG Evaluation: Monitoring Production LLMs with LangSmith (Hands-On Guide)

> **Video Reference:** *Online RAG Evaluation: Monitoring Production LLMs with LangSmith with Code Demo* by **CampusX (Nitish Singh)**
>
> **GitHub Repository:** `campusx-official/rag-eval-deepeval`

## 1. The Core Philosophy: Offline Evals vs. Online Production Monitoring

Up until now, everything we built (Retriever Evals, RAG Triad, G-Eval, Safety, Ops, and CI/CD Regression Testing) happened **Offline**—*before* deploying to users, using a fixed Golden Dataset.

However, **production reality is messy and unpredictable**:
1. **Distribution Shift & Novel Queries:** Real users ask vague, misspelled, multi-lingual, or brand-new questions that never existed in your Golden Dataset.
2. **Knowledge Base Drift:** Company policies, course videos, or product docs change over time—making old chunks stale.
3. **Silent Upstream Model Updates:** Even if you don't touch a single line of code, LLM API providers quietly update weights or safety filters behind the scenes.

**Online Evaluation** solves this by continuously observing live production traffic using **LangSmith**, sampling traces asynchronously, scoring them with **Reference-Free Evaluators**, and feeding failures back into your offline Golden Dataset (**The Continuous Improvement Flywheel**).

---

## 2. Production Observability & Online Evaluation Architecture

```
[Live Production User]
         │
         ▼
+-------------------------------------------------------------------+
|               INSTRUMENTED RAG APP (`@traceable`)                 |
|  1. Query Ingestion  ──► 2. ChromaDB Retrieval ──► 3. LLM Answer  |
+-------------------------------------------------------------------+
         │                                                 │
         │ (Async Background Trace Logging - Zero Latency) │ (User sees response)
         ▼                                                 ▼
+---------------------------------+       +-------------------------+
|    LANGSMITH OBSERVABILITY      |       | Explicit User Feedback  |
|  - Hierarchical Run Trees       |       | (👍 / 👎 UI Buttons)    |
|  - Input / Output / Context     |       +------------+------------+
|  - Latency, TTFT & Token Cost   |                    │
+----------------+----------------+                    │
                 │                                     │
                 ├─────────────────────────────────────┘
                 │ (Sampling Filter: e.g., 5%–10% Traffic OR All 👎 Runs)
                 ▼
+-------------------------------------------------------------------+
|              ONLINE EVALUATORS (Reference-Free)                   |
|  1. Faithfulness (Hallucination Check against Retrieved Context)  |
|  2. Answer Relevance (Does output solve the live user query?)     |
|  3. Safety / Toxicity / PII Leakage Check                         |
|  4. Heuristic Rules (Latency > 4s, Empty Context, Refusal Check)  |
+-------------------------------------------------------------------+
                 │
                 ▼
+-------------------------------------------------------------------+
|           ALERTING & DATA FLYWHEEL (Closing the Loop)             |
|  - Slack / Webhook Alerts if Faithfulness < 0.85 or Error Rate ↑  |
|  - Export Failed Live Traces ──► Annotate ──► Golden Dataset v2   |
+-------------------------------------------------------------------+
```

---

## 3. Core Concepts in LangSmith Production Monitoring

### 1. Tracing & Hierarchical Run Trees (`@traceable`)
* A **Trace** represents one complete end-to-end user interaction.
* Inside each Trace is a **Run Tree** (nested spans):
  * `rag_pipeline` (Parent Trace: total latency, total cost, metadata like `user_id`, `prompt_version`, `env="prod"`).
  * `retriever_step` (Child Run: exact user query, retrieved chunks, similarity scores, retrieval latency).
  * `generator_step` (Child Run: formatted system prompt, LLM model name, TTFT, input/output tokens, raw response).
* **Zero Latency Impact:** LangSmith logs traces **asynchronously** in the background, so observability never slows down the user's chat experience.

### 2. Why Online Evaluators Must Be "Reference-Free"
* In production, **there is no ground-truth `expected_output`**. A live user types a question for the very first time, so you cannot run reference-based metrics like *Contextual Recall* or *Reference-Based Answer Correctness*.
* Instead, Online Evaluation relies on **Reference-Free Metrics**:
  1. **Faithfulness (Groundedness):** Compares the live `output` strictly against the live `retrieved_context` to catch hallucinations in real time.
  2. **Answer Relevance:** Compares the live `output` against the live `input` query.
  3. **Toxicity & PII Checks:** Flags unsafe or leaking responses immediately.
  4. **Code/Heuristic Evaluators:** Zero-cost Python rules (e.g., *"Did the retriever return 0 chunks?"*, *"Did latency exceed 5 seconds?"*, *"Did the response contain forbidden phrases?"*).

### 3. Smart Traffic Sampling (Controlling Judge Costs)
Running an LLM-as-a-Judge on **100% of production queries** doubles or triples your API bill. Instead, configure **Smart Sampling Rules** in LangSmith:
* **Random Statistical Sampling (e.g., 5%–10% of all traces):** Gives a continuous health pulse of overall production quality and tracks drift over weeks.
* **Targeted / Conditional Sampling (100% of risky traces):** Always trigger online judges when:
  * A user clicks **👎 (Thumbs Down)**.
  * Latency spikes above `4.0 seconds`.
  * The retriever returns low similarity scores.

### 4. Capturing Explicit & Implicit User Feedback
* **Explicit Feedback:** Adding **👍 / 👎** buttons (or 1–5 star ratings) in your UI and sending `client.create_feedback(run_id, key="user-score", score=0)` directly to the exact LangSmith trace ID.
* **Implicit Signals:** Tracking behavioral clues—such as a user immediately rephrasing the same question twice, copying the answer, or abandoning the chat session.

---

## 4. The Continuous Data Flywheel (Production $\to$ Offline CI/CD)

The ultimate goal of Online Monitoring is **closing the loop** between production and your offline DeepEval regression suite:

```
  [1. Live User Asks Novel Question]
                 │
                 ▼
  [2. Online Judge / 👎 Flags Failure]
                 │
                 ▼
  [3. Add Trace to LangSmith Annotation Queue]
                 │
                 ▼
  [4. Human Expert Writes Ideal Answer]
                 │
                 ▼
  [5. Export to `golden_dataset_v2.json` & Fix Bug]
                 │
                 ▼
  [6. Offline CI/CD Regression Locks In Fix Forever]
```

---

## 5. Offline vs. Online RAG Evaluation Comparison

| Dimension | Offline Evaluation (DeepEval + CI/CD) | Online Evaluation (LangSmith Monitoring) |
| :--- | :--- | :--- |
| **When it runs** | Pre-deployment (on every PR & Nightly) | Post-deployment (continuously on live traffic) |
| **Data source** | Curated, static Golden Dataset | Real, unpredictable production user queries |
| **Ground Truth?** | **Yes** (`expected_output` available) | **No** (must use **Reference-Free** metrics) |
| **Coverage** | 100% of Golden Test Cases | Sampled traffic (e.g., 5% random + 100% of 👎) |
| **Primary Goal** | Prevent regressions & benchmark changes | Detect drift, silent hallucinations & real edge cases |

---

## 6. Top GenAI Interview Questions & Model Answers

### Q1: What is the difference between Offline RAG Evaluation and Online RAG Evaluation, and why do you need both?
> **Answer:**
> "**Offline Evaluation** happens before deployment using a curated Golden Dataset inside CI/CD—it tells us whether a prompt, chunking, or model change improved accuracy without causing regressions. However, offline datasets can never predict every messy or novel query real users will ask in production.
>
> **Online Evaluation** monitors live production traffic asynchronously using tools like **LangSmith**. Because ground-truth answers don't exist in production, it uses **reference-free judges** (like Faithfulness and Answer Relevance) on sampled traffic alongside user feedback (👍/👎) to catch real-world drift and feed newly discovered failure cases back into our offline Golden Dataset."

### Q2: How do you run LLM-as-a-Judge in production without exploding your API costs or slowing down user responses?
> **Answer:**
> "I use two architectural patterns:
> 1. **Asynchronous Decoupling:** Online evaluation never runs in the synchronous request-response path. Traces are logged asynchronously to LangSmith, so user latency (`TTFT` and total response time) is completely unaffected.
> 2. **Smart Stratified Sampling:** Instead of judging 100% of traffic, I run automated LLM judges on a **5% random sample** to track overall quality trends, plus **100% of high-risk traces** (such as queries that received a user thumbs-down, high latency, or low retriever similarity scores)."

### Q3: Which metrics can you run in Online Production Monitoring, and which ones can you NOT run?
> **Answer:**
> "In production, we can only run **Reference-Free metrics** and **Telemetry checks** because we don't have human-written ideal answers for incoming user queries. So we run:
> - **Faithfulness / Groundedness** (comparing live output to retrieved context)
> - **Answer Relevance** (comparing live output to user query)
> - **Toxicity & PII Guardrails**
> - **Operational Telemetry** (P95 latency, TTFT, token cost, empty retrieval checks)
>
> We **cannot** directly compute reference-based metrics like **Contextual Recall** or **Reference-Based Answer Correctness** on live traffic unless a human annotator later labels that trace in an annotation queue."

### Q4: How do you turn production failures into permanent improvements? (The Data Flywheel)
> **Answer:**
> "We build a **Continuous Data Flywheel**: whenever our online Faithfulness judge flags a hallucination or a user clicks thumbs-down in the UI, that exact trace is routed to a **LangSmith Annotation Queue**. A domain expert reviews the trace, writes the ideal expected answer, and exports it into our version-controlled **Golden Dataset**. Once we fix the prompt or retrieval bug, our offline CI/CD regression pipeline ensures that exact failure mode can never slip back into production."

---

## 7. Complete 7-Video Series Master Summary

| Stage | Focus Area | Key Metrics / Checks | Primary Tools |
| :--- | :--- | :--- | :--- |
| **1. Strategy** | Decoupled 3-Tier Evaluation | Component $\to$ Pipeline $\to$ Application | Framework Design |
| **2. Retriever** | Isolated Search & Ranking | Contextual Recall, Contextual Precision | DeepEval, ChromaDB |
| **3. Generator & Triad** | Grounding & Alignment | Faithfulness, Context & Answer Relevance | DeepEval (RAG Triad) |
| **4. App Quality** | Nuanced Rubric Grading | Answer Correctness, Completeness, Tone | **G-Eval** (`logprobs`) |
| **5. Safety & Security** | Guardrails & Red Teaming | Toxicity, PII/Prompt Leakage, Scope Drift | DeepEval, XML Tags |
| **6. Operational Evals** | Speed, Cost & Stability | P95 Latency, TTFT, Token Cost, 429 Retries | Telemetry Benchmarks |
| **7. CI/CD & Online** | Regression Gates & Live Ops | Row-Level Flips, Async Sampling, 👎 Flywheel | GitHub Actions, **LangSmith** |