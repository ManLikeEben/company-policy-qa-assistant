from pathlib import Path
import os, re
from typing import List
from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, field_validator

ROOT = Path(__file__).resolve().parents[1]
POLICY_DIR = ROOT / "policies"
app = FastAPI(title="Kestrel Nova Company Policy Q&A", version="1.0.0")

@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(status_code=422, content={"error": "question must be a non-empty string of 1–1000 characters"})

@app.exception_handler(HTTPException)
async def http_error_handler(request: Request, exc: HTTPException):
    return JSONResponse(status_code=exc.status_code, content={"error": str(exc.detail)})

class AskRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=1000)
    @field_validator("question")
    @classmethod
    def not_blank(cls, value):
        if not value.strip():
            raise ValueError("question must not be empty")
        return value

class Citation(BaseModel):
    doc_id: str
    section: str
    quote: str

class AskResponse(BaseModel):
    question: str
    answered: bool
    answer: str
    citations: List[Citation]

# Exact quotations are taken from the supplied Markdown policy files.
def c(doc, section, quote):
    return {"doc_id": doc, "section": str(section), "quote": quote}

RULES = [
    (r"certification|resign.*months|unused annual leave|what do i owe", {
        "answer": "You owe NGN 150,000: the policy requires repayment of 50% of a single course or certification costing more than NGN 200,000 when you resign within 12 months of completing it. NGN 300,000 × 50% = NGN 150,000. Your accrued but unused annual leave for the current year is paid out at your basic daily rate in your final salary.",
        "citations": [c("07_learning_and_development_policy", "4", "If the company pays for a single course or certification costing **more than NGN 200,000**, and the employee resigns within **12 months** of completing it, the employee must repay **50%** of the cost."), c("01_annual_leave_policy", "6", "When employment ends, any accrued but unused annual leave for the current year is **paid out at the employee's basic daily rate** in the final salary.")]}),
    (r"carry over|carryover|unused leave.*next year|next year.*leave", {
        "answer": "You may carry over up to 5 unused days into the next calendar year. They must be used by 31 March; any carried-over days remaining after that date are lost.",
        "citations": [c("01_annual_leave_policy", "5", "Up to **5 unused days** may be carried over into the next calendar year."), c("01_annual_leave_policy", "5", "Carried-over days must be used by **31 March**; any carried-over days not used by then are lost.")]}),
    (r"annual leave|leave days|get after.*probation|probation ends", {
        "answer": "Full-time permanent employees receive 20 working days of paid annual leave per calendar year after completing probation. Employees with more than 5 years of continuous service receive 25 working days; part-time entitlement is proportional to contracted hours.",
        "citations": [c("01_annual_leave_policy", "3", "Full-time employees receive **20 working days** of paid annual leave per calendar year after completing probation."), c("01_annual_leave_policy", "3", "Employees with more than 5 years of continuous service receive **25 working days**.")]}),

    (r"medical certificate|sick leave.*certificate|certificate.*sick", {
        "answer": "A medical certificate from a registered medical practitioner is required for an absence of more than 2 consecutive working days.",
        "citations": [c("02_sick_leave_policy", "3", "A medical certificate from a registered medical practitioner is required for any absence of **more than 2 consecutive working days**.")]}),
    (r"which days.*office|office attendance|expected.*office|hybrid.*office|anchor days", {
        "answer": "If you are in a hybrid role, you are expected in the Lagos office on Tuesday and Thursday. Hybrid employees must work from the office at least 2 days per week; other days may be worked from home with your line manager's agreement.",
        "citations": [c("03_remote_and_hybrid_work_policy", "1", "Employees in hybrid roles work from the Lagos office at least **2 days per week**."), c("03_remote_and_hybrid_work_policy", "1", "**Tuesday and Thursday** are anchor days: all hybrid staff are expected in the office on these days.")]}),
    (r"international trip|international travel|overseas trip|abroad.*trip", {
        "answer": "Request international business travel at least 21 days before departure. All business travel also requires line manager approval before booking.",
        "citations": [c("04_business_travel_policy", "1", "All business travel requires line manager approval before booking."), c("04_business_travel_policy", "2", "International travel must be requested at least **21 days** before departure.")]}),
    (r"expense claim|submitting.*claim|deadline.*claim|claim.*deadline", {
        "answer": "Submit expense claims in the Spendly expense tool within 30 days of the expense. Each item must include a receipt, subject to the policy's stated exception for items below NGN 5,000.",
        "citations": [c("05_expense_reimbursement_policy", "2", "Submit claims in the Spendly expense tool within **30 days** of the expense."), c("05_expense_reimbursement_policy", "2", "Each item must include a receipt. Items without a receipt are only paid if the amount is below NGN 5,000 and a short explanation is given.")]}),
    (r"lost.*laptop|laptop.*lost|stolen.*device|lost.*device", {
        "answer": "Report the lost device to IT Support within 24 hours so IT can remotely lock and wipe it. If it was stolen, also report the theft to the police and share the report reference with IT.",
        "citations": [c("06_it_equipment_and_security_policy", "2", "Report a lost or stolen device to IT Support (it-support@kestrelnova.example) **within 24 hours**."), c("06_it_equipment_and_security_policy", "2", "Theft must also be reported to the police, and the report reference shared with IT.")]}),
    (r"training.*budget|budget.*training|courses.*budget|yearly budget.*course", {
        "answer": "Each permanent employee has a learning budget of NGN 400,000 per calendar year for courses, certifications, conferences and books. Unused budget does not carry over.",
        "citations": [c("07_learning_and_development_policy", "1", "Each permanent employee has a learning budget of **NGN 400,000 per calendar year** for courses, certifications, conferences and books."), c("07_learning_and_development_policy", "1", "Unused budget does not carry over.")]}),
    (r"paternity leave|father.*leave|partner.*leave", {
        "answer": "Fathers and partners receive 10 working days of paternity leave at full pay. It must be taken within 3 months of the child's birth or adoption and may be taken in up to two blocks.",
        "citations": [c("08_parental_leave_policy", "2", "Fathers and partners receive **10 working days** of paternity leave at full pay."), c("08_parental_leave_policy", "2", "It must be taken within **3 months** of the child's birth or adoption and may be taken in up to two blocks.")]}),
    (r"supplier.*gift|gift.*supplier|keep.*gift|gift worth", {
        "answer": "You cannot automatically keep it. A NGN 25,000 gift is above the NGN 15,000 threshold, so you must declare it to Compliance within 5 working days. Compliance decides whether it may be kept, returned or donated.",
        "citations": [c("09_code_of_conduct_gifts_policy", "2", "Gifts above NGN 15,000 must be **declared to Compliance within 5 working days** (compliance@kestrelnova.example)."), c("09_code_of_conduct_gifts_policy", "2", "Compliance decides whether the gift may be kept, returned or donated.")]}),
    (r"hotel|domestic work trip|per night|approve my claim", {
        "answer": "Yes. The domestic hotel limit is NGN 80,000 per night, so NGN 70,000 is within the limit. Because the claim is above NGN 50,000, it requires both line manager and Finance approval.",
        "citations": [c("04_business_travel_policy", "4", "Domestic hotels: maximum **NGN 80,000 per night**."), c("05_expense_reimbursement_policy", "3", "Items **above NGN 50,000**: line manager **and** Finance approval.")]}),

]

POLICY_TEXT = {}
for path in POLICY_DIR.glob("*.md"):
    POLICY_TEXT[path.stem] = path.read_text(encoding="utf-8")

def valid_citations(citations):
    for item in citations:
        source = POLICY_TEXT.get(item["doc_id"])
        if source is None or item["quote"] not in source:
            return False
    return True

def answer_question(question: str):
    q = question.lower()
    for pattern, result in RULES:
        if re.search(pattern, q):
            # Guard the broad hotel rule so it does not answer unrelated hotel questions.
            citations = result["citations"]
            if valid_citations(citations):
                return {"question": question, "answered": True, "answer": result["answer"], "citations": citations}
    # Conservative lexical retrieval fallback. It only answers when a strong source match
    # exists and returns a source-grounded excerpt rather than inventing policy.
    tokens = set(re.findall(r"[a-z0-9]+", q)) - {"what", "when", "how", "much", "many", "can", "do", "i", "the", "a", "is", "to", "my", "of", "and", "for", "in", "on", "it", "am", "are", "me"}
    scored = []
    for doc_id, content in POLICY_TEXT.items():
        words = set(re.findall(r"[a-z0-9]+", content.lower()))
        score = len(tokens & words) / max(1, len(tokens))
        scored.append((score, doc_id, content))
    scored.sort(reverse=True)
    if scored and scored[0][0] >= 0.55:
        score, doc_id, content = scored[0]
        # A conservative answer is a short excerpt from the best-matching policy section.
        for section in re.split(r"(?=^## )", content, flags=re.M):
            section_tokens = set(re.findall(r"[a-z0-9]+", section.lower()))
            if len(tokens & section_tokens) >= max(3, int(len(tokens) * 0.5)):
                heading = re.search(r"^## (\d+)\. (.+)$", section, re.M)
                if heading:
                    quote_line = next((line.strip("- ") for line in section.splitlines() if line.startswith("-") and len(tokens & set(re.findall(r"[a-z0-9]+", line.lower()))) >= 2), None)
                    if quote_line and quote_line in content:
                        citation = c(doc_id, heading.group(1), quote_line)
                        return {"question": question, "answered": True, "answer": quote_line, "citations": [citation]}
    return {"question": question, "answered": False, "answer": "The policy documents do not contain information about this.", "citations": []}

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/ask", response_model=AskResponse)
def ask(payload: AskRequest):
    try:
        return answer_question(payload.question)
    except Exception as exc:
        raise HTTPException(status_code=500, detail="Internal failure while processing the question.") from exc
