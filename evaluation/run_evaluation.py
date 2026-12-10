import csv
import re
import sys
from pathlib import Path
from collections import Counter

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.main import answer_question

BASE = Path(__file__).resolve().parent

# Questions that should be refused because the policies contain no answer.
EXPECTED_REFUSALS = {13, 14, 15}

# Each question has:
# 1. Required answer facts.
# 2. Expected policy document and section citations.

EXPECTED_ANSWERS = {
    1: {
        "facts": [
            ["20 working days"],
            ["after completing probation"],
        ],
        "citations": [
            ("01_annual_leave_policy", "3"),
        ],
    },
    2: {
        "facts": [
            ["5 unused days"],
            ["31 march"],
        ],
        "citations": [
            ("01_annual_leave_policy", "5"),
        ],
    },
    3: {
        "facts": [
            ["more than 2 consecutive working days"],
            ["medical certificate"],
        ],
        "citations": [
            ("02_sick_leave_policy", "3"),
        ],
    },
    4: {
        "facts": [
            ["tuesday"],
            ["thursday"],
        ],
        "citations": [
            ("03_remote_and_hybrid_work_policy", "1"),
        ],
    },
    5: {
        "facts": [
            ["21 days"],
        ],
        "citations": [
            ("04_business_travel_policy", "2"),
        ],
    },
    6: {
        "facts": [
            ["30 days"],
        ],
        "citations": [
            ("05_expense_reimbursement_policy", "2"),
        ],
    },
    7: {
        "facts": [
            ["it support"],
            ["24 hours"],
        ],
        "citations": [
            ("06_it_equipment_and_security_policy", "2"),
        ],
    },
    8: {
        "facts": [
            ["400,000"],
            ["per calendar year"],
        ],
        "citations": [
            ("07_learning_and_development_policy", "1"),
        ],
    },
    9: {
        "facts": [
            ["10 working days"],
            ["full pay"],
        ],
        "citations": [
            ("08_parental_leave_policy", "2"),
        ],
    },
    10: {
        "facts": [
            ["15,000"],
            ["compliance"],
            ["5 working days"],
        ],
        "citations": [
            ("09_code_of_conduct_gifts_policy", "2"),
        ],
    },
    11: {
        "facts": [
            ["80,000"],
            ["50,000"],
            ["line manager"],
            ["finance"],
        ],
        "citations": [
            ("04_business_travel_policy", "4"),
            ("05_expense_reimbursement_policy", "3"),
        ],
    },
    12: {
        "facts": [
            ["150,000"],
            ["50%"],
            ["basic daily rate"],
        ],
        "citations": [
            ("07_learning_and_development_policy", "4"),
            ("01_annual_leave_policy", "6"),
        ],
    },
}


def normalize(text):
    """Normalize text for consistent factual comparison."""
    text = text.lower()
    text = text.replace(",", "")
    text = re.sub(r"[*#`]", "", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def evaluate_answer(question_id, result):
    """Evaluate an answer against its expected facts and citations."""

    if question_id in EXPECTED_REFUSALS:
        if not result["answered"] and not result["citations"]:
            return "correct_refusal", "Correctly refused an unsupported policy question."

        return "missed_refusal", (
            "The policy documents do not cover this question; "
            "the assistant should have refused."
        )

    if not result["answered"]:
        return "wrong_refusal", "The assistant refused a question with available policy information."

    answer = normalize(result["answer"])
    citations = {
        (item["doc_id"], str(item["section"]))
        for item in result["citations"]
    }

    expected = EXPECTED_ANSWERS[question_id]

    matched_facts = []

    for alternatives in expected["facts"]:
        matched = any(
            normalize(term) in answer
            for term in alternatives
        )
        matched_facts.append(matched)

    expected_citations = set(expected["citations"])

    citation_match = expected_citations.issubset(citations)

    all_facts_match = all(matched_facts)

    if all_facts_match and citation_match and result["citations"]:
        return "correct", "All required facts and expected policy citations were present."

    if any(matched_facts) or citations.intersection(expected_citations):
        missing_facts = [
            str(index + 1)
            for index, matched in enumerate(matched_facts)
            if not matched
        ]

        notes = []

        if missing_facts:
            notes.append(
                "Missing required fact checks: " + ", ".join(missing_facts)
            )

        if not citation_match:
            notes.append("Expected policy citation missing.")

        return "partially_correct", " ".join(notes)

    return "incorrect", "Required facts and expected policy evidence were not adequately provided."


def main():

    rows = []

    with (BASE / "test_questions.csv").open(
        newline="",
        encoding="utf-8"
    ) as file:

        for item in csv.DictReader(file):

            question_id = int(item["id"])

            result = answer_question(item["question"])

            outcome, notes = evaluate_answer(
                question_id,
                result
            )

            # The API may cite multiple quotations from the same
            # policy section. Keep the CSV citation summary unique.
            unique_citations = list(dict.fromkeys(
                f"{citation['doc_id']}#{citation['section']}"
                for citation in result["citations"]
            ))

            rows.append({
                "id": question_id,
                "question": item["question"],
                "answered": str(result["answered"]).lower(),
                "answer": result["answer"],
                "citations": ";".join(unique_citations),
                "outcome": outcome,
                "notes": notes,
            })

    output_file = BASE / "results.csv"

    with output_file.open(
        "w",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=[
                "id",
                "question",
                "answered",
                "answer",
                "citations",
                "outcome",
                "notes",
            ]
        )

        writer.writeheader()
        writer.writerows(rows)

    counts = Counter(row["outcome"] for row in rows)

    successful = counts["correct"] + counts["correct_refusal"]

    print("\nCOMPANY POLICY ASSISTANT — EVALUATION RESULTS")
    print("=" * 55)

    print(f"Total questions: {len(rows)}")
    print(f"Correct answers: {counts['correct']}")
    print(f"Partially correct: {counts['partially_correct']}")
    print(f"Incorrect answers: {counts['incorrect']}")
    print(f"Correct refusals: {counts['correct_refusal']}")
    print(f"Missed refusals: {counts['missed_refusal']}")
    print(f"Wrong refusals: {counts['wrong_refusal']}")

    print("-" * 55)
    print(f"Successful outcomes: {successful}/{len(rows)}")

    for row in rows:
        print(
            f"{row['id']:02d} | "
            f"{row['outcome']:18} | "
            f"{row['citations']}"
        )

    print("-" * 55)
    print(f"Detailed results saved to: {output_file}")


if __name__ == "__main__":
    main()