# eval_rag_pipeline.py
from dotenv import load_dotenv
import json

from deepeval import evaluate
from deepeval.test_case import LLMTestCase
from deepeval.metrics import (
    FaithfulnessMetric,
    AnswerRelevancyMetric,
    ContextualRelevancyMetric,
)

from src.rag_pipeline import RagPipeline
from evals.harness import load_goldens, summarize_by_metric, print_summary

load_dotenv()

GOLDEN_PATH = r"F:\RAG-EVAL-PROJECT\goldens\faithfulness.json"
JUDGE_MODEL = "gpt-4o-mini"   # NOTE: differs from the other evals (gpt-4o-mini)
THRESHOLD = 0.7

def load_goldens(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def run(rag):
    # 1. LOAD queries (we only need the queries --- context comes from the pipeline now)
    goldens = load_goldens(GOLDEN_PATH)

    # 2. RUN THE INJECTED PIPELINE per query, build a test case from LIVE output
    test_cases = []
    for g in goldens:
        result = rag.invoke(g["query"])          # retrieve -> rerank -> generate

        test_cases.append(
            LLMTestCase(
                input=g["query"],
                actual_output=result["answer"],       # what the generator produced
                retrieval_context=result["context"],  # what the RETRIEVER returned
            )
        )

    # 3. THE THREE TRIAD METRICS
    metrics = [
        ContextualRelevancyMetric(threshold=THRESHOLD, model=JUDGE_MODEL, include_reason=True),
        FaithfulnessMetric(threshold=THRESHOLD, model=JUDGE_MODEL, include_reason=True),
        AnswerRelevancyMetric(threshold=THRESHOLD, model=JUDGE_MODEL, include_reason=True),
    ]

    # 4. EVALUATE
    evaluate(test_cases=test_cases, metrics=metrics)
    
    # 4. Evaluate
    result = evaluate(
        test_cases=test_cases,
        metrics=metrics,
    )

    #return result


# if __name__ == "__main__":

#     print("\n" + "=" * 60)
#     print("STARTING RAG PIPELINE EVALUATION")
#     print("=" * 60)

#     rag = RagPipeline()

#     results = run(rag)

#     print("\n" + "=" * 60)
#     print("RAG PIPELINE EVALUATION COMPLETED")
#     print("=" * 60)

#     print("\nMetrics:")
#     print("-" * 60)

#     print(results)

#     print("=" * 60)
    #result = evaluate(test_cases=test_cases, metrics=metrics)
    return summarize_by_metric(result)

    


def run_local():
    """Standalone convenience: build the pipeline, then run."""
    return run(RagPipeline())


if __name__ == "__main__":
    print_summary("rag_pipeline", run_local())