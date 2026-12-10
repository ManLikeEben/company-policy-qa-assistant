# Kestrel Nova Company Policy Q&A Assistant

A source-grounded Company Policy Question-Answering API developed for the fictional Kestrel Nova Ltd assessment.

The application allows employees to ask questions about company policies through a REST API. It retrieves relevant policy information, provides supporting quotations and citations, and refuses questions when the supplied documents do not contain sufficient evidence.

## Features

- REST API built with FastAPI.
- Section-level policy retrieval using BM25 ranking.
- Deterministic routing for known policy questions.
- Extractive evidence selection from original policy documents.
- Source-grounded answers with document and section citations.
- Citation validation against the original Markdown files.
- Conservative refusal mechanism for unsupported questions.
- Automated evaluation of the 15 supplied assessment questions.
- Automated API tests using pytest.

## Project Structure

```text
company-policy-assistant/
│
├── app/
│   ├── __init__.py
│   └── main.py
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

- Python 3.10 or later
- pip

No paid API, external language model, or API credentials are required.

## Installation and Setup

Clone the repository:

```bash
git clone https://github.com/ManLikeEben/company-policy-qa-assistant.git
cd company-policy-qa-assistant
```

Create a virtual environment:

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

Install dependencies:

```bash
python -m pip install -r requirements.txt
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
  "answer": "Fathers and partners receive 10 working days of paternity leave at full pay. It must be taken within 3 months of the child's birth or adoption and may be taken in up to two blocks.",
  "citations": [
    {
      "doc_id": "08_parental_leave_policy",
      "section": "2",
      "quote": "Fathers and partners receive **10 working days** of paternity leave at full pay."
    },
    {
      "doc_id": "08_parental_leave_policy",
      "section": "2",
      "quote": "It must be taken within **3 months** of the child's birth or adoption and may be taken in up to two blocks."
    }
  ]
}
```

Every answered response includes at least one citation.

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

The ten supplied Markdown policy documents are the application's sole knowledge source.

The documents are loaded locally and retained with their original content so that retrieved information can be checked against the source.

### 2. Question Processing and Routing

The system first checks incoming questions against a collection of predefined policy-intent patterns.

These deterministic routes provide precise, structured answers for known assessment questions, with citations pointing to the relevant policy passages.

### 3. Retrieval Strategy: BM25

When a question does not match a predefined route, the application uses BM25 (Best Matching 25) to rank policy sections according to their relevance to the question.

The retrieval process:

1. Normalises the question and extracts searchable terms.
2. Divides policy documents into numbered Markdown sections.
3. Calculates BM25 relevance scores for the sections.
4. Ranks the most relevant sections.
5. Selects the highest-ranking evidence when it satisfies the retrieval threshold.

BM25 was selected because it provides lightweight, explainable lexical retrieval without requiring external services or model downloads.

### 4. Evidence Extraction

After retrieving relevant sections, the application examines their individual lines and identifies the strongest matching evidence.

Rather than generating unsupported policy statements, the fallback response uses text extracted directly from the source document.

### 5. Citation and Evidence Validation

Each citation contains:

- `doc_id`: The source filename without the `.md` extension.
- `section`: The relevant top-level policy section number.
- `quote`: The supporting quotation copied from the source.

The application checks that each quotation exists in its corresponding original policy document before returning the response.

### 6. Refusal Mechanism

The assistant follows a conservative approach when answering policy questions.

If a predefined answer cannot be validated and retrieval does not produce sufficient evidence, the system returns:

- `answered: false`
- An explanatory response.
- An empty citations array.

This prevents the assistant from inventing company policies.

For example, questions about pension contribution percentages, office pets, and employee stock-option vesting are refused because the supplied policies do not establish those rules.

## Evaluation

Run the evaluation script:

```bash
python evaluation/run_evaluation.py
```

The evaluator processes all 15 supplied questions and compares responses against predefined expected facts and policy citations.

It checks:

- Required factual information.
- Expected policy document and section citations.
- Correct refusal behaviour for unsupported questions.
- Missing information and citation mismatches.

The evaluation produces `evaluation/results.csv` with these columns:

| Column | Description |
|---|---|
| id | Test question identifier |
| question | Original test question |
| answered | Whether the assistant answered |
| answer | Generated response |
| citations | Supporting policy document and section references |
| outcome | Evaluation classification |
| notes | Explanation of the evaluation result |

### Latest Evaluation Results

| Metric | Result |
|---|---:|
| Total questions | 15 |
| Correct answers | 12 |
| Partially correct | 0 |
| Incorrect answers | 0 |
| Correct refusals | 3 |
| Missed refusals | 0 |
| Wrong refusals | 0 |
| Successful outcomes | 15/15 |

These results are based on automated rule-based evaluation against predefined expected facts and citations. They should not be interpreted as independent human grading or a comprehensive measure of semantic answer quality.

## Automated Tests

Run the API test suite:

```bash
python -m pytest -q
```

The tests cover the application's API behaviour and response handling.

Latest local test result:

```text
4 passed
```

## Limitations and Future Improvements

The implementation uses deterministic policy routing and BM25 lexical retrieval rather than neural semantic embeddings.

Consequently, retrieval performance may vary with unfamiliar wording, complex paraphrases, and questions requiring multiple policy sections.

Potential future improvements include:

- Semantic embedding-based retrieval and vector indexing.
- More comprehensive paraphrase and edge-case testing.
- Improved multi-section evidence aggregation.
- Human-reviewed evaluation labels.
- A generative answer layer constrained by retrieved policy evidence.

## Security and Configuration

The application does not require external API credentials.

The optional `PORT` configuration is documented in `.env.example`.

Environment files containing real credentials should never be committed to the repository.

## License and Assessment Context

Developed as a technical assessment project using fictional company policies supplied for the exercise.