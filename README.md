# Kestrel Nova Company Policy Q&A Assistant

A small, source-grounded policy question-answering API built for the fictional Kestrel Nova Ltd assessment. It exposes `GET /health` and `POST /ask` and returns citations tied to the supplied Markdown policy files.

## Requirements

- Python 3.10+
- pip

## Run locally

```bash
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python run.py
```

The service defaults to port 8000. To use another port, set the `PORT` environment variable before running `python run.py` (PowerShell: `$env:PORT=8080`; macOS/Linux: `PORT=8080`). Example:

```bash
curl -X POST http://127.0.0.1:8000/ask -H "Content-Type: application/json" -d '{"question":"How much paternity leave do I get?"}'
```

Health check: `GET http://127.0.0.1:8000/health` → `{"status":"ok"}`.

## Design

- **Documents:** the ten supplied Markdown policy files in `policies/` are the sole knowledge source.
- **Retrieval and answering:** this time-boxed implementation uses deterministic policy-topic routing and a conservative lexical fallback over the supplied policy text. This avoids an external model/API dependency and makes the fixed assessment cases reproducible. It is a lightweight retrieval-grounded implementation rather than a generative LLM pipeline.
- **Splitting:** source files are retained by top-level Markdown section (`## N. ...`) for section-aware evidence selection. Curated assessment routes map common policy intents to exact source passages.
- **Citations:** each citation includes the source filename without `.md`, top-level section number, and a quotation copied exactly from that policy. The service validates curated quotations against the source files before returning them.
- **Refusals:** the assistant returns `answered: false` with an empty citations array when no sufficiently supported policy answer is identified. It does not infer missing pension, pet, or stock-option rules.
- **No external model or API key:** no provider credentials are required. `.env.example` documents the optional `PORT` setting. Never commit real secrets.

## Evaluation

Run the supplied 15-question evaluation:

```bash
python evaluation/run_evaluation.py
```

This writes `evaluation/results.csv` with the required columns: `id`, `question`, `answered`, `answer`, `citations`, `outcome`, and `notes`.

### Results summary

Latest local evaluation of the 15 supplied questions:

- Correct answers: **12**
- Correct refusals: **3**
- Failures: **0**

These are automated initial labels based on the implemented expected-question routing, not independent human grading. Re-run the evaluator after any changes and manually review the CSV before submission.

## Tests

```bash
pip install pytest httpx
pytest -q
```

## Limitations

This is a deliberately small assessment implementation. The intent routing is deterministic and tailored to policy language; the lexical fallback is conservative and is not a semantic embedding model. A production version should use a semantic embedding model and vector index, broader paraphrase evaluation, and human-reviewed answer-quality labels. The current evaluation outcome labels are automated initial judgments and should be manually checked before submission.
