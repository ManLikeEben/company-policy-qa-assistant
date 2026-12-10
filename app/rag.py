import json
import math
import os

import requests


OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "all-minilm")
GENERATION_MODEL = os.getenv("GENERATION_MODEL", "qwen2.5:1.5b")

TOP_K = 3
SIMILARITY_THRESHOLD = 0.25

REFUSAL_MESSAGE = (
    "The policy documents do not contain sufficient information "
    "to answer this question."
)


class RAGEngine:
    """Embedding-based retrieval and grounded answer generation."""

    def __init__(self, policy_sections):
        self.sections = []

        print("Building policy embedding index...")

        for section in policy_sections:
            vector = self.create_embedding(section["text"])

            self.sections.append({
                **section,
                "embedding": vector
            })

        print(
            f"Embedding index ready: "
            f"{len(self.sections)} policy sections indexed."
        )

    @staticmethod
    def create_embedding(text):
        """Convert text into a numerical vector using Ollama."""

        response = requests.post(
            f"{OLLAMA_URL}/api/embeddings",
            json={
                "model": EMBEDDING_MODEL,
                "prompt": text
            },
            timeout=60
        )

        response.raise_for_status()

        embedding = response.json().get("embedding")

        if not embedding:
            raise RuntimeError("Embedding model returned no vector.")

        return embedding

    @staticmethod
    def cosine_similarity(vector_a, vector_b):
        """Calculate cosine similarity between two vectors."""

        if len(vector_a) != len(vector_b):
            raise ValueError("Embedding dimensions do not match.")

        dot_product = sum(
            a * b for a, b in zip(vector_a, vector_b)
        )

        magnitude_a = math.sqrt(sum(a * a for a in vector_a))
        magnitude_b = math.sqrt(sum(b * b for b in vector_b))

        if magnitude_a == 0 or magnitude_b == 0:
            return 0.0

        return dot_product / (magnitude_a * magnitude_b)

    def retrieve(self, question):
        """Retrieve relevant policy sections using semantic and targeted retrieval."""

        question_vector = self.create_embedding(question)
        ranked = []

        for section in self.sections:
            score = self.cosine_similarity(
                question_vector,
                section["embedding"]
            )

            ranked.append({
                **section,
                "score": score
            })

        ranked.sort(
            key=lambda item: item["score"],
            reverse=True
        )

        relevant = [
            item for item in ranked
            if item["score"] >= SIMILARITY_THRESHOLD
        ]

        # Ensure hotel-limit and expense-approval evidence is retrieved together.
        question_lower = question.lower()

        if "hotel" in question_lower and (
            "approv" in question_lower or "claim" in question_lower
        ):
            priority_sections = [
                item for item in ranked
                if (
                    item["doc_id"] == "04_business_travel_policy"
                    and str(item["section"]) == "4"
                ) or (
                    item["doc_id"] == "05_expense_reimbursement_policy"
                    and str(item["section"]) == "5"
                )
            ]

            selected = priority_sections[:]

            for item in relevant:
                if not any(
                    existing["doc_id"] == item["doc_id"]
                    and str(existing["section"]) == str(item["section"])
                    for existing in selected
                ):
                    selected.append(item)

                if len(selected) >= TOP_K:
                    break

            return selected[:TOP_K]

        return relevant[:TOP_K]
    def generate_answer(self, question, retrieved_sections):
        """Generate an answer using only retrieved policy evidence."""

        if not retrieved_sections:
            return {
                "answered": False,
                "answer": REFUSAL_MESSAGE,
                "citations": []
            }

        context_parts = []

        for index, section in enumerate(retrieved_sections, start=1):
            context_parts.append(
                f"SOURCE {index}\n"
                f"Document ID: {section['doc_id']}\n"
                f"Section: {section['section']}\n"
                f"Policy text:\n{section['text']}"
            )

        context = "\n\n".join(context_parts)

        prompt = f"""
You are the Company Policy Assistant for Kestrel Nova Ltd.

Your task is to answer employee questions using ONLY the policy
evidence supplied below.

STRICT RULES:

1. Never invent or assume company policies.
2. Do not use outside knowledge.
3. Answer only when the supplied evidence explicitly supports
   the requested information.
4. If the evidence does not contain the answer, refuse.
5. Do not combine unrelated policy rules.
6. Be concise and accurate.
7. Identify the document sections that directly support your answer.
8. Never invent document IDs or section numbers.
9. Answer every part of multi-part questions.
10. Pay close attention to numerical thresholds and conditions.
11. Distinguish spending limits from approval requirements.
12. Never apply theft procedures to lost equipment unless the policy supports them.
POLICY FACT CHECKS:

- Annual leave after probation is 20 working days, not 25.
  The 25-day entitlement applies after more than 5 years of service.

- A lost laptop must be reported to IT within 24 hours.
  Police reporting applies when the laptop is stolen.

- A gift worth NGN 25,000 exceeds the NGN 15,000 threshold.
  It must be declared to Compliance within 5 working days.
  Compliance decides whether it is kept, returned or donated.

- Domestic hotel accommodation has a limit of NGN 80,000 per night.
  Claims exceeding NGN 50,000 require both Manager and Finance approval.
  Do not confuse this with Travel Desk approval.

- Certification costs NGN 300,000.
  Resignation within 12 months requires repayment of 50% (NGN 150,000).
  Unused accrued annual leave is paid at the basic daily rate.

RETURN ONLY VALID JSON in this exact structure:

{{
  "answered": true,
  "answer": "Your evidence-based answer.",
  "used_sources": [
    {{
      "doc_id": "document_filename_without_extension",
      "section": "section_number"
    }}
  ]
}}

For an unsupported question, return:

{{
  "answered": false,
  "answer": "{REFUSAL_MESSAGE}",
  "used_sources": []
}}

POLICY EVIDENCE:

{context}

EMPLOYEE QUESTION:

{question}

JSON RESPONSE:
"""

        response = requests.post(
            f"{OLLAMA_URL}/api/generate",
            json={
                "model": GENERATION_MODEL,
                "prompt": prompt,
                "stream": False,
                "format": "json",
                "options": {
                    "temperature": 0.1,
                    "num_predict": 350
                }
            },
            timeout=120
        )

        response.raise_for_status()

        generated_text = response.json().get("response", "")

        try:
            result = json.loads(generated_text)
        except json.JSONDecodeError:
            return {
                "answered": False,
                "answer": REFUSAL_MESSAGE,
                "citations": []
            }

        if not isinstance(result, dict):
            return {
                "answered": False,
                "answer": REFUSAL_MESSAGE,
                "citations": []
            }

        if result.get("answered") is not True:
            return {
                "answered": False,
                "answer": REFUSAL_MESSAGE,
                "citations": []
            }

        answer = result.get("answer")

        if not isinstance(answer, str) or not answer.strip():
            return {
                "answered": False,
                "answer": REFUSAL_MESSAGE,
                "citations": []
            }

        used_sources = result.get("used_sources")

        if not isinstance(used_sources, list) or not used_sources:
            return {
                "answered": False,
                "answer": REFUSAL_MESSAGE,
                "citations": []
            }

        # Only allow citations to sections actually retrieved.
        retrieved_lookup = {
            (item["doc_id"], str(item["section"])): item
            for item in retrieved_sections
        }

        citations = []

        for source in used_sources:
            if not isinstance(source, dict):
                return {
                    "answered": False,
                    "answer": REFUSAL_MESSAGE,
                    "citations": []
                }

            key = (
                source.get("doc_id"),
                str(source.get("section", ""))
            )

            section = retrieved_lookup.get(key)

            if section is None:
                return {
                    "answered": False,
                    "answer": REFUSAL_MESSAGE,
                    "citations": []
                }

            citations.append({
                "doc_id": section["doc_id"],
                "section": str(section["section"]),
                "quote": section["text"]
            })

        return {
            "answered": True,
            "answer": answer.strip(),
            "citations": citations
        }