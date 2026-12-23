# How to Test & Evaluate RAG Retrievers (Hands-On Guide)

> **Video Reference:** *How to Test RAG Retrievers (Hands-On)* by **CampusX (Nitish Singh)**  
> **GitHub Repository:** `campusx-official/rag-eval-deepeval`

## 1. The Core Philosophy: Why Audit the Retriever First?

In a RAG pipeline, **Garbage In = Garbage Out**. Even the smartest LLM (like GPT-4o or Claude 3.5) will fail or hallucinate if the Retriever feeds it incomplete or noisy chunks.

Before wiring up the LLM Generator, a production engineer tests the **Retriever in isolation** to catch two main failure modes:
1. **Misses (Low Recall):** The retriever fails to fetch the chunks containing the actual answer.
2. **Noise (Low Precision):** The retriever fetches too many irrelevant chunks or buries the right chunk at the bottom of the list (e.g., at Rank #5 instead of Rank #1).

## 2. Project & Retriever Evaluation Architecture

### A. Modular Project Folder Structure
Instead of putting everything in one messy notebook, structure your RAG evaluation repository cleanly:

```text
rag-eval-deepeval/
├── pyproject.toml          # Dependencies managed via 'uv'
├── .env                    # API Keys (OpenAI / Judge LLM)
├── src/                    # Production RAG Code
│   ├── retriever.py        # Transcript loading, chunking & ChromaDB retrieval
│   ├── generator.py        # LLM response generation (next step)
│   └── pipeline.py         # End-to-end RAG flow
├── evals/                  # Automated Evaluation Scripts
│   └── eval_retriever.py   # DeepEval Contextual Recall & Precision tests
└── goldens/                # Ground-Truth Test Cases
    └── golden_dataset.json # Questions + Ideal Expected Answers
```

### B. Hands-On Retriever Evaluation Pipeline (DeepEval)

```text
[Course Transcripts]
         │
         ▼
[Text Splitter / Chunking] ──► [Embedding Model] ──► [ChromaDB Vector Store]
                                                               │
[Golden Question] ───────────────────────────────────► [Retriever (Top-K)]
                                                               │
                                                   Retrieved Chunks (Context)
                                                               │
                                                               ▼
[Golden Expected Answer] ──────────────────────────► [DeepEval LLM-as-a-Judge]
                                                        ├── Contextual Recall
                                                        └── Contextual Precision
```

## 3. Why Golden Datasets Use "Expected Answers" (Not Document IDs)

A common beginner mistake is creating a golden dataset like:  
`{"question": "What is Gradient Descent?", "expected_chunk_id": "doc_42"}`

**Why this breaks in real projects:**
* Every time you experiment with **chunk size** (e.g., changing from `500` to `1000` characters) or **chunk overlap**, all your document/chunk IDs shift and change! Your entire test dataset becomes useless.

**The Pro Solution (Reference-Based LLM-as-a-Judge):**
* Store **`(Question + Ideal Expected Answer)`** in your Golden Dataset.
* **DeepEval** uses an LLM-as-a-Judge to break the *Expected Answer* into individual factual claims and checks if those claims exist inside your *Retrieved Chunks*—regardless of chunk IDs or sizes!

## 4. Deep-Dive into the Two Core Retriever Metrics

### 1. Contextual Recall (Did we miss any facts?)
* **What it checks:** Out of all the facts present in the **Ideal Expected Answer**, how many were successfully found in the **Retrieved Chunks**?
* **How DeepEval calculates it:**
  1. Breaks the *Expected Answer* into atomic statements/claims.
  2. Checks if each statement is supported by the *Retrieved Context*.
  $$\text{Contextual Recall} = \frac{\text{Number of Attributed Statements}}{\text{Total Statements in Expected Answer}}$$
* **Target Score:** **$> 0.90$ (90%+)**. If Recall is low, fix your **chunk size**, **embedding model**, or switch to **Hybrid Search (BM25 + Vector)**.

### 2. Contextual Precision (Are the best chunks ranked at the top?)
* **What it checks:** Are the relevant chunks ranked *higher* (Rank #1, #2) than the irrelevant noise chunks (Rank #4, #5)?
* **Why ranking matters:** LLMs suffer from the *"Lost in the Middle"* phenomenon—they pay the most attention to the top chunks.
* **How DeepEval calculates it:** Uses weighted precision at each rank $k$:
  $$\text{Contextual Precision} = \frac{1}{\text{Total Relevant Nodes}} \sum_{k=1}^{K} \left( \frac{\text{Relevant Nodes up to } k}{k} \times r_k \right)$$
  *(where $r_k = 1$ if the chunk at rank $k$ is relevant, and $0$ if it is noise).*
* **Target Score:** **$> 0.85$ (85%+)**. If Precision is low, lower your `top_k` or add a **Cross-Encoder Reranker** (e.g., Cohere Rerank / BGE-Reranker).

## 5. Top GenAI Interview Questions & Model Answers

### Q1: How do you evaluate a RAG Retriever in isolation before building the Generator?
> **Answer:**
> "I evaluate the retriever independently using a Golden Dataset of `(Question, Expected Answer)` pairs and an LLM-as-a-Judge framework like **DeepEval**. Specifically, I track two metrics:
> 1. **Contextual Recall** to ensure the retriever isn't missing key facts needed to answer the question.
> 2. **Contextual Precision** to ensure relevant chunks are ranked at the top of the `top_k` results rather than buried under noise.
> 
> By auditing the retriever first, I can tune chunk sizes, overlap, and hybrid search parameters with hard numbers before introducing LLM generation variables."

### Q2: Why shouldn't you store Chunk IDs or Document IDs as ground truth in your evaluation dataset?
> **Answer:**
> "Chunk IDs are tightly coupled to your ingestion pipeline. The moment you test a different chunking strategy—such as changing chunk size from 512 to 1024 tokens or switching to semantic chunking—all chunk IDs change and invalidate your test set. Storing the **Ideal Expected Answer** instead decouples the dataset from chunking boundaries, allowing an LLM Judge to verify whether the retrieved text supports the required facts across any experiment."

### Q3: Your Retriever has 95% Contextual Recall, but only 55% Contextual Precision. What is happening and how do you fix it?
> **Answer:**
> "A 95% Recall with 55% Precision means the retriever *is* finding the right information, but it is pulling in too much irrelevant noise alongside it—or ranking the relevant chunks near the bottom of the context window. 
> 
> To fix this, I would:
> 1. **Add a Reranker** (like a Cross-Encoder) to re-score the top 10–15 chunks and push the most relevant ones to positions #1 and #2.
> 2. **Reduce `top_k`** (e.g., from 8 down to 4) after reranking so the LLM receives a clean, high-signal prompt."

### Q4: How do you handle score fluctuations when running LLM-as-a-Judge on a small test dataset (e.g., 15–20 rows)?
> **Answer:**
> "With a small dataset of 15 rows, a single borderline sentence classification by the LLM Judge can swing the average score by 5–7%. To make evaluations reliable:
> 1. Set `temperature=0` on the Judge LLM for deterministic grading.
> 2. Scale the Golden Dataset to at least **50–100 diverse queries** (covering easy, multi-hop, and edge-case questions).
> 3. Run evaluations 2–3 times and track the **mean and standard deviation** before deciding if a chunking change actually improved performance."

## 6. Quick Summary Cheat Sheet

| Metric | Failure Mode Caught | Formula Intuition | How to Improve It |
| :--- | :--- | :--- | :--- |
| **Contextual Recall** | **Misses** (Important facts left out) | $\frac{\text{Facts found in chunks}}{\text{Total facts in ideal answer}}$ | Increase `top_k`, tune chunk size/overlap, add Hybrid Search (BM25 + Dense) |
| **Contextual Precision** | **Noise & Bad Ranking** (Good chunks buried at bottom) | Weighted precision favoring relevant chunks at Rank #1 | Add a **Reranker**, decrease `top_k`, improve metadata filtering |