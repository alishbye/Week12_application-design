# Execution evidence

- Python runtime: 3.13.5
- Unit tests: 12 passed, 0 failed (`python -m unittest discover -s tests -v`).
- Evaluation: passed (`python -m app.evaluate`); eight cases run in baseline and agentic modes.
- Stage 1 demo: five journeys executed and saved with per-agent trace in `stage1_demo.json`.
- LangChain Core: not installed in the execution environment. A pip install was attempted but the environment had no network/DNS access. `app/langchain_flow.py` contains the LCEL `RunnableLambda` path and an offline `invoke()` fallback; the local fallback was the path executed here. To activate actual LCEL, install the pinned-compatible `langchain-core` from an approved package index/cache then rerun tests and CLI.
- No runtime LLM or embedding model was available/required. Retrieval is deterministic lexical top-k; do not claim vector/embedding retrieval.
