# Mastering G-Eval: The Deterministic LLM-as-a-Judge Framework Explained

> **Video Reference:** *Mastering G-Eval: The Deterministic LLM-as-a-Judge Framework Explained* by **CampusX (Nitish Singh)**
>
> **GitHub Repository:** `campusx-official/rag-eval-deepeval`

---

## 1. The Core Philosophy: Count-Based vs. Judgment-Based Metrics

In the first two tiers of RAG evaluation (Retriever & RAG Triad), metrics like **Faithfulness** and **Contextual Recall** work using **Claim-Counting** (splitting text into atomic facts and calculating a simple ratio).

However, **Count-Based Metrics fail** when evaluating **Level 3: Application-Level Quality**, such as:
* **Answer Correctness:** What if a generated answer gets 9 out of 10 minor facts right, but misses the *single most critical* fact? A count-based score gives it `0.90` (90%), even though the answer is practically useless!
* **Completeness:** Did the LLM answer *all parts* of a multi-part user query?
* **Tone & Style:** Is the response empathetic, concise, and aligned with brand guidelines?

To solve this, we use **G-Eval**—a **Judgment-Based, Deterministic LLM-as-a-Judge Framework** that uses Chain-of-Thought (CoT) reasoning, explicit scoring rubrics, and **token log-probabilities (`logprobs`)** to produce fine-grained, continuous scores instead of random, noisy guesses.

---

## 2. How G-Eval Works Under the Hood (Architecture)

If you simply ask an LLM: *"Rate this answer from 1 to 5"*, it suffers from **integer bias** (always picking `3` or `4`) and high variance across runs. G-Eval fixes this with a **4-Step Deterministic Pipeline**:

```
[1. Evaluation Criteria] (e.g., "Evaluate factual correctness vs. expected output")
           │
           ▼
[2. Auto-Generated CoT Evaluation Steps] (LLM generates step-by-step checklist)
           │
           ▼
[3. Form-Filling Paradigm + Scoring Rubric]
   Inputs: (User Query + Actual Output + Expected Output + CoT Steps + Rubric 1–5)
           │
           ▼
[4. Token Log-Probability Weighted Scoring]
   Instead of picking a single discrete integer (e.g., 4), G-Eval extracts the
   probability P(1), P(2), P(3), P(4), P(5) of each score token and computes:
   
       Final Score = Σ [ s_i * P(s_i) ]   (Normalized to 0.0 – 1.0)
           │
           ▼
[Deterministic Continuous Score] (e.g., 0.842 instead of a noisy integer)
```

---

## 3. Updated Project Structure & Level 3 Metrics

In our `rag-eval-deepeval` codebase, we now add **Application-Level G-Eval Metrics** inside `evals/`:

```
rag-eval-deepeval/
├── src/
│   ├── retriever.py            # Chunking & ChromaDB retrieval
│   ├── generator.py            # Prompt template + LLM generation
│   └── pipeline.py             # End-to-end RAG flow
├── evals/
│   ├── eval_retriever.py       # Level 1: Contextual Recall & Precision
│   ├── eval_pipeline.py        # Level 2: RAG Triad (Faithfulness & Relevance)
│   └── eval_geval.py           # Level 3: G-Eval (Correctness, Completeness, Tone)
└── goldens/
    └── golden_dataset.json     # Questions + Ideal Expected Answers
```

### The 3 Application-Level Metrics Built with G-Eval

#### 1. Answer Correctness (Reference-Based)
* **What it checks:** Compares `actual_output` against `expected_output` using an **Explicit Scoring Rubric** (e.g., *0–2: Major factual errors; 3–4: Mostly accurate with minor omissions; 5: Completely accurate*).
* **Why G-Eval wins:** It weighs *critical* facts heavier than minor wording differences, avoiding the flaw of simple claim-counting.

#### 2. Completeness (Reference-Based or Query-Based)
* **What it checks:** If a user asks a multi-part question (e.g., *"What is RAG, how does it work, and what are its limitations?"*), did the LLM address **every single sub-question**?
* **How to fix low Completeness:** Use **Systematic Prompt Engineering**—add an explicit instruction in the system prompt: *"Break down multi-part user questions and ensure every sub-question is answered clearly."*

#### 3. Tone & Style (Reference-Free)
* **What it checks:** Evaluates `input` and `actual_output` *without needing a ground-truth reference answer*. Checks if the assistant sounds helpful, professional, clear, and avoids robotic jargon.
* **Beware of Over-Correction in Rubrics:** If your Tone rubric is overly strict (e.g., penalizing every technical term), the evaluator will falsely fail accurate answers. Always calibrate rubrics on 10–15 sample rows to align with human judgment!

---

## 4. Mathematical Intuition: Why `logprobs` Make G-Eval Deterministic

Suppose an LLM is asked to score an answer on a scale of $1$ to $5$. Instead of greedily outputting just `"4"`, G-Eval inspects the probability distribution of the score tokens at the output position:

$$
\text{Score}_{\text{raw}} = \sum_{i=1}^{5} i \times P(i)
$$

For example, if the Judge LLM assigns:
* $P(3) = 0.10$
* $P(4) = 0.70$
* $P(5) = 0.20$

Then:

$$
\text{Score}_{\text{raw}} = (3 \times 0.10) + (4 \times 0.70) + (5 \times 0.20) = 0.30 + 2.80 + 1.00 = 4.10
$$

Normalized to a $0$ to $1$ scale (as DeepEval does):

$$
\text{Normalized Score} = \frac{4.10 - 1}{5 - 1} = \frac{3.10}{4} = 0.775
$$

* **Result:** Even if a slight prompt tweak changes $P(4)$ from `0.70` to `0.65` and $P(5)$ from `0.20` to `0.25`, the score smoothly moves from `0.775` to `0.7875` instead of jumping abruptly from `4` to `5`.

---

## 5. Top GenAI Interview Questions & Model Answers

### Q1: What is G-Eval, and how does it improve upon standard LLM-as-a-Judge prompting?
> **Answer:**
> "Standard LLM-as-a-Judge prompts ask an LLM to directly output an integer score (like 1 to 5), which suffers from integer bias, lack of reasoning, and high variance across runs. **G-Eval** solves this using three core techniques:
> 1. **Chain-of-Thought (CoT) Step Generation:** It first generates explicit step-by-step evaluation criteria before scoring.
> 2. **Form-Filling Paradigm with Explicit Rubrics:** It grades the output strictly against defined rubric levels.
> 3. **Log-Probability (`logprobs`) Weighting:** Instead of taking a single sampled integer token, G-Eval calculates the expected value across the probabilities of all score tokens ($\sum i \cdot P(i)$), producing a smooth, continuous, and far more deterministic score."

### Q2: Why do count-based metrics (like Claim-Counting Faithfulness) fail for Answer Correctness or Completeness?
> **Answer:**
> "Count-based metrics treat every extracted statement as equally important. If an answer contains 9 trivial background facts that are true, and 1 core conclusion that is completely wrong, a count-based metric scores it at 90% (`0.90`). For **Answer Correctness** and **Completeness**, we need **judgment-based evaluation (G-Eval)** so the evaluator can weigh core intent, penalize critical omissions, and check whether all parts of a multi-part query were addressed."

### Q3: What happens if a Judge LLM does not support `logprobs` (e.g., certain reasoning models or third-party APIs)?
> **Answer:**
> "When `logprobs` are unavailable on a Judge model, frameworks like DeepEval fall back to **multi-sampling (or temperature=0 deterministic CoT scoring)**—running the rubric evaluation multiple times or relying heavily on structured Chain-of-Thought reasoning steps before outputting the final score. However, whenever high precision is required in CI/CD regression gates, using a `logprobs`-enabled model (like `gpt-4o` or `gpt-4o-mini`) is preferred for smooth, continuous scoring."

### Q4: What is "Over-Correction" when designing custom G-Eval rubrics, and how do you prevent it?
> **Answer:**
> "Over-correction happens when an engineer writes an overly rigid scoring rubric—for instance, penalizing a technical RAG bot for using standard domain terminology while testing for 'friendly tone.' This causes false failures on great answers. To prevent it, we always **calibrate our G-Eval rubrics against human annotations** on a small validation set (15–20 examples) and refine the rubric boundaries until the LLM judge agrees with human reviewers."

---

## 6. Quick Summary Cheat Sheet

| Feature | Count-Based Metrics (Triad / Recall) | Judgment-Based Metrics (G-Eval) |
| :--- | :--- | :--- |
| **Mechanism** | Splits text into claims & counts ratios | CoT Reasoning + Scoring Rubric + `logprobs` |
| **Best Used For** | Faithfulness, Contextual Recall/Precision | Answer Correctness, Completeness, Tone & Style |
| **Reference Needed?** | Depends (Recall = Yes, Faithfulness = No) | Flexible (Correctness = Yes, Tone = No) |
| **Key Advantage** | Objective fact-checking against context | Captures nuance, severity of errors & multi-part intent |