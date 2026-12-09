import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from database import Base, get_db
from main import app

# داتا بيز مؤقتة في الذاكرة للاختبار بس
test_engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSession = sessionmaker(bind=test_engine, autocommit=False, autoflush=False)


def override_get_db():
    db = TestingSession()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


@pytest.fixture(autouse=True)
def fresh_db():
    Base.metadata.drop_all(bind=test_engine)
    Base.metadata.create_all(bind=test_engine)
    yield


client = TestClient(app)

SAMPLE = """Requirement: Rated power shall be 50 MVA.
Status: Covered
Evidence: BOM line 12
Source: Section 2.1
Confidence: 0.9
---
Requirement: Cooling type shall be ONAN.
Status: Missing
Evidence:
Source: Section 3.4
---
Requirement: Impedance shall be 12 percent.
Status: Potentially Non-Compliant
Evidence: Design says 10 percent
Source: Section 4.1
"""


def setup_project_and_document():
    p = client.post("/projects", json={"name": "P"}).json()
    d = client.post(f"/projects/{p['id']}/documents", json={"file_name": "s.pdf"}).json()
    return p["id"], d["id"]


def post_text(pid, did, text):
    return client.post(
        f"/projects/{pid}/documents/{did}/results",
        content=text,
        headers={"Content-Type": "text/plain"},
    )


def test_home():
    assert client.get("/").status_code == 200


def test_save_valid_results():
    pid, did = setup_project_and_document()
    r = post_text(pid, did, SAMPLE)
    assert r.status_code == 200
    assert r.json()["saved"] == 3
    assert r.json()["rejected"] == 0


def test_invalid_status_is_rejected():
    pid, did = setup_project_and_document()
    r = post_text(pid, did, "Requirement: Test\nStatus: Done\n")
    assert r.status_code == 200
    assert r.json()["saved"] == 0
    assert r.json()["rejected"] == 1


def test_missing_requirement_is_rejected():
    pid, did = setup_project_and_document()
    r = post_text(pid, did, "Status: Covered\nEvidence: x\n")
    assert r.json()["saved"] == 0
    assert r.json()["rejected"] == 1


def test_invalid_confidence_is_rejected():
    pid, did = setup_project_and_document()
    r = post_text(pid, did, "Requirement: T\nStatus: Covered\nConfidence: 5\n")
    assert r.json()["rejected"] == 1


def test_empty_text_returns_400():
    pid, did = setup_project_and_document()
    r = post_text(pid, did, "   ")
    assert r.status_code == 400


def test_unknown_project_returns_404():
    r = post_text(999, 1, SAMPLE)
    assert r.status_code == 404


def test_document_from_other_project_returns_404():
    pid, did = setup_project_and_document()
    p2 = client.post("/projects", json={"name": "P2"}).json()["id"]
    r = post_text(p2, did, SAMPLE)
    assert r.status_code == 404


def test_get_project_results_and_filter():
    pid, did = setup_project_and_document()
    post_text(pid, did, SAMPLE)

    all_results = client.get(f"/projects/{pid}/results").json()
    assert len(all_results) == 3

    missing = client.get(f"/projects/{pid}/results", params={"status": "Missing"}).json()
    assert len(missing) == 1
    assert missing[0]["status"] == "Missing"
    assert missing[0]["evidence_text"] is None


def test_invalid_status_filter_returns_422():
    pid, _ = setup_project_and_document()
    r = client.get(f"/projects/{pid}/results", params={"status": "Done"})
    assert r.status_code == 422


def test_get_document_results():
    pid, did = setup_project_and_document()
    post_text(pid, did, SAMPLE)
    r = client.get(f"/projects/{pid}/documents/{did}/results")
    assert r.status_code == 200
    assert len(r.json()) == 3


def test_get_result_by_id():
    pid, did = setup_project_and_document()
    post_text(pid, did, SAMPLE)
    first = client.get(f"/projects/{pid}/results").json()[0]
    r = client.get(f"/results/{first['id']}")
    assert r.status_code == 200
    assert r.json()["id"] == first["id"]


def test_get_unknown_result_returns_404():
    assert client.get("/results/9999").status_code == 404