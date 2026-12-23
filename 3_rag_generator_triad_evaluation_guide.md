# Evaluating RAG: Testing the Generator & Full Pipeline with the RAG Triad (Hands-On Guide)

> **Video Reference:** *Evaluating RAG: Testing the Generator & Full Pipeline with the RAG Triad* by **CampusX (Nitish Singh)**
>
> **GitHub Repository:** `campusx-official/rag-eval-deepeval`

## 1. The Core Philosophy: From Retriever to Generator & Full Pipeline

Once your **Retriever** is audited and passing quality thresholds (High Contextual Recall & Precision), the next step in the RAG Evaluation Roadmap is testing:

1. **Generator Evaluation (In Isolation):** Does the LLM follow instructions, respect boundaries, and avoid hallucinations when given clean, reliable context?
2. **Full Pipeline Evaluation (The RAG Triad):** When the real Retriever and Generator run together end-to-end, how well do **User Query**, **Retrieved Context**, and **Generated Answer** align with one another?

## 2. Project & Evaluation Architecture

### A. Updated Modular Project Structure

Building upon the previous retriever setup, we now add `generator.py`, `pipeline.py`, and dedicated evaluation scripts:

```text
rag-eval-deepeval/
├── pyproject.toml              # Dependencies managed via 'uv'
├── .env                        # API Keys (OpenAI / Judge LLM)
├── src/                        # Production RAG Code
│   ├── retriever.py            # Chunking & ChromaDB retrieval
│   ├── generator.py            # Prompt template + LLM generation
│   └── pipeline.py             # End-to-end RAG flow (Retriever -> Generator)
├── evals/                      # Automated Evaluation Scripts
│   ├── eval_retriever.py       # Contextual Recall & Precision
│   ├── eval_generator.py       # Isolated Generator tests (Faithfulness & Tone)
│   └── eval_pipeline.py        # Full RAG Triad + Answer Correctness
└── goldens/                    # Ground-Truth Test Cases
    └── golden_dataset.json     # Questions, Ideal Contexts & Expected Answers
```

### B. Full Pipeline & RAG Triad Architecture

```text
                                 [User Query]
                                 /          \
                                /            \
     1. Context Relevance      /              \      3. Answer Relevance
    (Is context on-topic?)    /                \    (Does answer solve query?)
                             v                  v
                  [Retrieved Context] -----> [Generated Answer]
                             2. Faithfulness (Groundedness)
                        (Is answer 100% supported by context?)
                                     │
                                     ▼
                       [Reference-Based Check (G-Eval)]
                       Compare Generated Answer vs. Golden Expected Answer
                       ├── Answer Correctness
                       └── Completeness
```

## 3. Stage 1: Evaluating the Generator in Isolation

Before connecting the live retriever, test `generator.py` by passing **Golden (Oracle) Context** directly into the prompt. This isolates LLM behavior from retrieval noise.

### What We Test in the Generator:
1. **Strict Grounding (Zero Outside Knowledge):** If the answer is *not* in the provided context, the LLM must say *"I don't have enough information in the provided context"* rather than using its pre-trained parametric memory.
2. **Faithfulness (No Hallucinations):** Every single claim made by the LLM must be directly traceable to the given context.
3. **Formatting & Instruction Following:** Does it follow system prompt rules (e.g., bullet points, tone, citation format `[Chunk 1]`)?

## 4. Stage 2: Full Pipeline Evaluation (The RAG Triad)

When `retriever.py` and `generator.py` are connected in `pipeline.py`, we evaluate the end-to-end system using **DeepEval's LLM-as-a-Judge** across three core relationships (**The RAG Triad**) plus end-to-end correctness:

### 1. Context Relevance (Query $\leftrightarrow$ Retrieved Context)
* **What it checks:** Is the retrieved context focused, clean, and directly useful for answering the user's query?
* **How DeepEval calculates it:** Extracts sentences from the retrieved chunks and checks what fraction of them are actually relevant to the input query.
  $$\text{Context Relevance} = \frac{\text{Number of Relevant Sentences in Context}}{\text{Total Sentences in Retrieved Context}}$$

### 2. Faithfulness / Groundedness (Retrieved Context $\leftrightarrow$ Generated Answer)
* **What it checks:** Did the LLM hallucinate or add extra facts not present in the retrieved chunks?
* **How DeepEval calculates it:**
  1. Breaks the **Generated Answer** into individual factual claims.
  2. Verifies each claim against the **Retrieved Context** (assigning `yes`, `no`, or `idk`).
  $$\text{Faithfulness} = \frac{\text{Number of Truthful Claims Supported by Context}}{\text{Total Claims in Generated Answer}}$$
* **Target Score:** $> 0.90$ **(90%+)**. Even one unsupported claim can be dangerous in enterprise apps.

### 3. Answer Relevance (User Query $\leftrightarrow$ Generated Answer)
* **What it checks:** Does the final response actually answer what the user asked—concisely and without dodging the question?
* **How DeepEval calculates it:**
  1. Breaks the **Generated Answer** into statements.
  2. Judges whether each statement directly addresses the **User Query** (penalizing irrelevant tangents or partial answers).
  $$\text{Answer Relevance} = \frac{\text{Number of Relevant Statements in Answer}}{\text{Total Statements in Generated Answer}}$$

### 4. Answer Correctness via G-Eval (Generated Answer $\leftrightarrow$ Golden Expected Answer)
* **What it checks:** While the RAG Triad is **reference-free** (works without ground-truth answers), **Answer Correctness** is **reference-based**. It uses **G-Eval** (Chain-of-Thought LLM judging) to compare the final output against your human-verified `expected_output` in the Golden Dataset for factual accuracy and completeness.

## 5. Diagnostic Matrix: How to Debug Using the RAG Triad

When an end-to-end test fails, look at which Triad metric dropped to pinpoint the exact root cause:

| Context Relevance | Faithfulness | Answer Relevance | Root Cause & Fix |
| :--- | :--- | :--- | :--- |
| **Low** | **High** | **Low** | **Retriever Failure:** The LLM stayed faithful to bad chunks, so it couldn't answer the query. *Fix chunking, embeddings, or add Hybrid Search.* |
| **High** | **Low** | **High/Low** | **LLM Hallucination:** The retriever found the right facts, but the LLM made things up. *Tighten system prompt, set `temperature=0`, or upgrade LLM.* |
| **High** | **High** | **Low** | **Prompt / Generation Issue:** The LLM used valid facts from the context, but answered the wrong part of the user's question. *Improve prompt instructions.* |
| **High** | **High** | **High** | **Healthy RAG Pipeline:** Ready for safety guardrails and CI/CD deployment! |

## 6. Top GenAI Interview Questions & Model Answers

### Q1: What is the RAG Triad, and why is it so popular in production RAG evaluation?
> **Answer:**
> "The **RAG Triad** evaluates the three core links in an end-to-end RAG pipeline:
> 1. **Context Relevance** (Query $\to$ Context): Did we retrieve relevant information without bloat?
> 2. **Faithfulness** (Context $\to$ Answer): Is the answer 100% grounded in the retrieved context with zero hallucinations?
> 3. **Answer Relevance** (Query $\to$ Answer): Does the final response directly address the user's question?
>
> Its biggest advantage is that all three metrics are **reference-free**—they don't require human-written ground-truth answers. That means we can run the RAG Triad not just in CI/CD, but also on live production traffic to catch hallucinations in real time."

### Q2: How do you test the Generator separately from the Retriever?
> **Answer:**
> "I evaluate the Generator in isolation by feeding it **Golden (Oracle) Context** directly from our test set—completely bypassing the vector database. This lets me verify two things cleanly:
> 1. **Instruction Following & Grounding:** Does the LLM stick strictly to the provided text and refuse to answer out-of-scope questions?
> 2. **Formatting & Citations:** Does it structure the response properly?
>
> If the Generator fails here, I know the issue is in my prompt template, model choice, or temperature—not my vector search."

### Q3: Can a RAG response have 100% Faithfulness and still be completely wrong?
> **Answer:**
> "Yes, easily! **Faithfulness** only checks whether the LLM stuck to the *retrieved context*—it does not verify whether that context is factually true or relevant to the user's question. For example, if the retriever fetches an outdated 2021 pricing policy and the LLM accurately summarizes it, Faithfulness will be 1.0 (100%), even though the answer is wrong for a 2026 query. That is why we pair Faithfulness with **Answer Relevance** and **Reference-Based Answer Correctness (G-Eval)**."

### Q4: How does DeepEval compute Faithfulness under the hood?
> **Answer:**
> "DeepEval uses a two-step LLM-as-a-Judge decomposition approach rather than asking an LLM for a vague 1-to-5 score:
> 1. First, an LLM extracts every atomic factual claim made in the **Generated Answer**.
> 2. Second, it checks each claim against the **Retrieved Context** to see if it is supported (`yes`), contradicted (`no`), or missing (`idk`).
>
> Finally, it calculates the exact ratio of supported claims to total claims, making the score explainable and debuggable."

## 7. Quick Summary Cheat Sheet

| Evaluation Level | Component Tested | Key Metrics | Reference Needed? | How to Fix Low Scores |
| :--- | :--- | :--- | :--- | :--- |
| **Isolated Generator** | LLM + System Prompt | Faithfulness, Refusal Accuracy | Golden Context | Lower `temperature` to `0`, add strict grounding rules in prompt |
| **Pipeline (Triad)** | Retriever + Generator | Context Relevance, Faithfulness, Answer Relevance | **No** (Reference-Free) | Use the Diagnostic Matrix (Section 5) to isolate Retriever vs. LLM |
| **End-to-End Quality** | Complete App | Answer Correctness (G-Eval) | **Yes** (Golden Answer) | Upgrade base LLM (e.g., GPT-4o / Claude) or refine few-shot examples |