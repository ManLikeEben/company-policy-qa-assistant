import csv, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.main import answer_question
BASE = Path(__file__).resolve().parent
EXPECTED_REFUSALS = {13, 14, 15}
rows=[]
with (BASE/'test_questions.csv').open(newline='', encoding='utf-8') as f:
    for item in csv.DictReader(f):
        qid=int(item['id']); result=answer_question(item['question'])
        if qid in EXPECTED_REFUSALS:
            outcome='correct_refusal' if not result['answered'] else 'missed_refusal'
        else:
            outcome='correct' if result['answered'] and result['citations'] else ('wrong_refusal' if not result['answered'] else 'incorrect')
        citations=';'.join(f"{c['doc_id']}#{c['section']}" for c in result['citations'])
        notes='' if outcome in ('correct','correct_refusal') else 'Review answer coverage and supporting policy evidence.'
        rows.append({'id':qid,'question':item['question'],'answered':str(result['answered']).lower(),'answer':result['answer'],'citations':citations,'outcome':outcome,'notes':notes})
with (BASE/'results.csv').open('w',newline='',encoding='utf-8') as f:
    writer=csv.DictWriter(f, fieldnames=['id','question','answered','answer','citations','outcome','notes'])
    writer.writeheader(); writer.writerows(rows)
from collections import Counter
counts=Counter(r['outcome'] for r in rows)
print(f"correct answers: {counts['correct']}")
print(f"correct refusals: {counts['correct_refusal']}")
print(f"failures: {sum(v for k,v in counts.items() if k not in ('correct','correct_refusal'))}")
for r in rows:
    print(r['id'], r['outcome'], r['citations'])
