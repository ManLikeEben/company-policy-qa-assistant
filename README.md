# Kestrel Nova Company Policy Q&A Assistant

An embedding-based Retrieval-Augmented Generation (RAG) application developed as a technical assessment project for the fictional Kestrel Nova Ltd.

The application allows employees to ask questions about company policies through a REST API. It retrieves relevant passages from the supplied policy documents, generates evidence-grounded answers, and provides citations to the original sources. When sufficient supporting evidence is unavailable, the assistant refuses to answer.

## Features

- REST API built with FastAPI.
- Embedding-based semantic retrieval.
- Section-level indexing of ten Markdown policy documents.
- Local embeddings using Ollama and `all-minilm`.
- Local answer generation using `qwen2.5:1.5b`.
- Cosine similarity for ranking retrieved policy sections.
- Evidence-grounded answers with document and section citations.
- Exact quotation extraction from source documents.
- Conservative refusal mechanism for unsupported questions.
- Automated evaluation against 15 assessment questions.
- API tests using pytest.

## Project Structure

```text
company-policy-assistant/
│
├── app/
│   ├── __init__.py
│   ├── main.py
│   └── rag.py
│
├── policies/
│   ├── 01_annual_leave_policy.md
│   ├── 02_sick_leave_policy.md
│   ├── 03_remote_and_hybrid_work_policy.md
│   ├── 04_business_travel_policy.md
│   ├── 05_expense_reimbursement_policy.md
│   ├── 06_it_equipment_and_security_policy.md
│   ├── 07_learning_and_development_policy.md
│   ├── 08_parental_leave_policy.md
│   ├── 09_code_of_conduct_gifts_policy.md
│   └── 10_working_hours_and_overtime_policy.md
│
├── evaluation/
│   ├── test_questions.csv
│   ├── run_evaluation.py
│   └── results.csv
│
├── tests/
│   ├── conftest.py
│   └── test_api.py
│
├── .env.example
├── .gitignore
├── requirements.txt
├── run.py
└── README.md
```

## Requirements

- Python 3.10 or later.
- pip.
- [Ollama](https://ollama.com/) installed and running.
- The following local Ollama models:
  - `all-minilm` — text embeddings.
  - `qwen2.5:1.5b` — answer generation.

The project uses locally hosted models and does not require paid API access or external AI API credentials.

## Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/ManLikeEben/company-policy-qa-assistant.git
cd company-policy-qa-assistant
```

### 2. Create a virtual environment

```bash
python -m venv .venv
```

Activate it.

Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

macOS/Linux:

```bash
source .venv/bin/activate
```

### 3. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 4. Download the Ollama models

```bash
ollama pull all-minilm
ollama pull qwen2.5:1.5b
```

Ensure Ollama is running and accessible at its default local address:

```text
http://localhost:11434
```

## Running the Application

Start the API:

```bash
python run.py
```

The application runs on port 8000 by default.

To change the port:

Windows PowerShell:

```powershell
$env:PORT=8080
python run.py
```

macOS/Linux:

```bash
PORT=8080 python run.py
```

Interactive API documentation:

```text
http://127.0.0.1:8000/docs
```

## API Endpoints

### 1. Health Check

**GET /health**

Checks whether the application is running.

Example response:

```json
{
  "status": "ok"
}
```

### 2. Ask a Policy Question

**POST /ask**

Request:

```json
{
  "question": "How much paternity leave do I get?"
}
```

Example response:

```json
{
  "question": "How much paternity leave do I get?",
  "answered": true,
  "answer": "Fathers and partners receive 10 working days of paternity leave at full pay.",
  "citations": [
    {
      "doc_id": "08_parental_leave_policy",
      "section": "2",
      "quote": "Fathers and partners receive **10 working days** of paternity leave at full pay."
    }
  ]
}
```

Every answered response includes at least one supporting citation.

When sufficient evidence is unavailable, the API returns:

```json
{
  "question": "What percentage of my salary does the company contribute to my pension?",
  "answered": false,
  "answer": "The policy documents do not contain sufficient information to answer this question.",
  "citations": []
}
```

## Technical Architecture and Design Decisions

### 1. Knowledge Source

The assistant uses ten Markdown policy documents as its knowledge base.

These documents cover areas including annual leave, sick leave, remote work, business travel, expenses, IT security, learning and development, parental leave, gifts, and working hours.

The supplied documents are the application's source of truth.

### 2. Document Processing and Chunking

The policy documents are loaded and divided into numbered sections.

This section-level approach preserves the relationship between each passage and its original document, allowing the application to return traceable citations.

The current knowledge base contains 48 indexed policy sections.

### 3. Embedding-Based Retrieval

The application uses Ollama's `all-minilm` embedding model to convert policy sections and incoming questions into numerical vector representations.

Retrieval works by:

1. Loading and processing the policy documents.
2. Generating embeddings for the indexed policy sections.
3. Generating an embedding for the incoming question.
4. Comparing the question embedding with policy-section embeddings using cosine similarity.
5. Ranking sections according to semantic relevance.
6. Selecting the top three relevant sections for evidence extraction.

This approach helps retrieve relevant policy passages even when a question uses wording different from the original document.

### 4. Answer Generation

The retrieved policy evidence is passed to the local `qwen2.5:1.5b` language model.

The model generates responses using the retrieved context, with instructions to avoid unsupported claims.

The application is designed to ground answers in the supplied company policies rather than rely on the model's general knowledge.

### 5. Citation and Evidence Validation

Citations identify the exact source of the information used in an answer.

Each citation contains:

- `doc_id`: Source filename without the `.md` extension.
- `section`: Relevant top-level policy section number.
- `quote`: Supporting quotation extracted from the original policy document.

This makes answers traceable and allows users to verify the information against the source material.

### 6. Refusal Mechanism

The assistant uses a conservative refusal strategy.

When the retrieved documents do not provide sufficient evidence, the application returns:

- `answered: false`
- A brief explanatory answer.
- An empty citations array.

This is intended to reduce hallucinations and prevent the assistant from inventing company policies.

## Evaluation

Run the evaluation script:

```bash
python evaluation/run_evaluation.py
```

The evaluator processes all 15 assessment questions and records the assistant's responses, citations, and evaluation outcomes.

It checks:

- Expected factual information.
- Relevant policy document and section citations.
- Correct refusal behaviour for unsupported questions.
- Missing information and citation mismatches.

The results are saved in `evaluation/results.csv`.

### Latest Evaluation Results

| Metric | Result |
|---|---:|
| Total questions | 15 |
| Fully correct answers | 10 |
| Partially correct answers | 1 |
| Incorrect answers | 0 |
| Correct refusals | 3 |
| Wrong refusals | 1 |
| Missed refusals | 0 |
| Fully successful outcomes | 13/15 |

The evaluation results are based on automated checks against predefined expected facts and citations. They should not be interpreted as independent human grading or a comprehensive measure of semantic answer quality.

## Automated Tests

Run the API test suite:

```bash
python -m pytest -q
```

Latest local test result:

```text
4 passed
```

The tests cover the application's API behaviour and response handling.

## Limitations and Future Improvements

Although the application uses embedding-based retrieval and local language models, there are opportunities for further improvement:

- Improve retrieval accuracy for complex paraphrased questions.
- Expand multi-section evidence aggregation.
- Improve answer consistency and citation coverage.
- Introduce human-reviewed evaluation labels.
- Expand testing across ambiguous and adversarial questions.
- Explore more advanced retrieval and reranking techniques.

## Security and Configuration

The application uses locally hosted models and does not require external API credentials.

The optional `PORT` configuration is documented in `.env.example`.

Environment files containing sensitive credentials should never be committed to the repository.

## License and Assessment Context

Developed as a technical assessment project using fictional company policy documents supplied for the exercise.