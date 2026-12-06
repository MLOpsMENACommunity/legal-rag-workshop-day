# Workshop 3 · RAG Evaluation: free scorers, RAGAS, MLflow, the CI gate

WORKSHOP := 3

# make eval: the 20 labelled AR/EN questions (every metric the gate needs).
# make eval-benchmark: the reference repo's 86 Q&A pairs (answers, no article labels).
GOLDEN ?= evaluation/golden/golden_set.seed.jsonl
BENCHMARK := evaluation/data/civil_code_rag_qa_benchmark.json
LIMIT ?= 20
RUN_NAME ?= baseline
MLFLOW_PORT ?= 5000
export MLFLOW_DISABLE_AGENT_HINT := 1

EVAL = $(RUN) python -m src.evaluation

CHECKS += evalfree mlflow
CI += eval-mock
HELP += eval-free eval eval-benchmark gate mlflow eval-mock

HELP_eval-free := retrieval, citation, repeal and bilingual scores on the running API (no judge tokens)
HELP_eval := + RAGAS with an LLM judge (JUDGE_* or LLM_* in .env), LIMIT=$(LIMIT) questions
HELP_eval-benchmark := RAGAS on the 86-question reference benchmark (LIMIT=86 for all of it)
HELP_gate := the CI quality gate on the last report: exit 1 = blocked
HELP_mlflow := MLflow UI on http://localhost:$(MLFLOW_PORT) (SQLite backend, mlflow.db)
HELP_eval-mock := the evaluator against a mock API with 5 planted mistakes: the gate must block it

.PHONY: eval-free eval eval-benchmark gate mlflow eval-mock chk-evalfree chk-mlflow

eval-free:
	$(EVAL) run --golden $(GOLDEN) --limit $(LIMIT) --skip-ragas --run-name $(RUN_NAME)-free

eval:
	$(EVAL) run --golden $(GOLDEN) --limit $(LIMIT) --run-name $(RUN_NAME)

eval-benchmark:
	$(EVAL) run --golden $(BENCHMARK) --limit $(LIMIT) --run-name $(RUN_NAME)-benchmark --out reports/eval-benchmark

gate:
	$(EVAL) gate reports/eval/report.json

mlflow:
	$(RUN) mlflow ui --backend-store-uri $${MLFLOW_TRACKING_URI:-sqlite:///mlflow.db} --port $(MLFLOW_PORT)

eval-mock:
	$(RUN) python scripts/eval_mock.py

chk-evalfree:
	@$(RUN) python scripts/checks/w3.py evalfree

chk-mlflow:
	@$(RUN) python scripts/checks/w3.py mlflow
