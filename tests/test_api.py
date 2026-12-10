from fastapi.testclient import TestClient
from app.main import app
client=TestClient(app)
def test_health():
    assert client.get('/health').json()=={'status':'ok'}
def test_answer_and_citation():
    r=client.post('/ask',json={'question':'How much paternity leave do I get?'})
    assert r.status_code==200
    data=r.json(); assert data['answered'] is True and data['citations']
def test_refusal():
    data=client.post('/ask',json={'question':'What is the vesting schedule for employee stock options?'}).json()
    assert data['answered'] is False and data['citations']==[]
def test_invalid():
    assert client.post('/ask',json={'question':'  '}).status_code==422
