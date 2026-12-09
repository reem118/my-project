# Requirements & Compliance Results Management

Backend service for receiving, storing, and retrieving requirements
analysis results produced by the AI team.
Part of the project: *AI Powered Design-to-Procurement Platform for
Engineered-to-Order Manufacturing*.

Built with **FastAPI**, **SQLAlchemy**, and **Pydantic**.

## What it does

1. Receives analysis results from the AI component as plain text.
2. Parses the text into structured fields.
3. Validates the data and rejects invalid entries with a clear reason.
4. Stores each result linked to its project and document.
5. Retrieves results by project, by document, by status, or by ID.

Supported statuses: `Covered`, `Missing`, `Potentially Non-Compliant`.

## Project structure

| File | Purpose |
|---|---|
| `main.py` | FastAPI app and all API endpoints |
| `database.py` | Database connection and session |
| `models.py` | Database tables (Project, Document, RequirementResult) |
| `schemas.py` | Validation rules and response shapes |
| `parser.py` | Converts the AI team's text into structured results |
| `seed.py` | Fills the database with demo data |
| `test_api.py` | Automated API tests |
| `requirements.txt` | Python dependencies |

## Setup

```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

## Run

```bash
uvicorn main:app --reload
```

Interactive API docs: http://127.0.0.1:8000/docs

## Demo data

```bash
python seed.py
```

Run it once only. It creates a demo project with 7 sample results.

## Input format (from the AI team)

Plain text. One block per requirement, blocks separated by `---`:

```
Requirement: Cooling type shall be ONAN.
Status: Missing
Evidence:
Source: Section 3.4
Confidence: 0.88
---
Requirement: Rated power shall be 50 MVA.
Status: Covered
Evidence: BOM line 12: Transformer 50 MVA
Source: Section 2.1
```

| Field | Required | Notes |
|---|---|---|
| `Requirement` | Yes | Requirement text |
| `Status` | Yes | One of the 3 allowed statuses |
| `Evidence` | No | Can be empty |
| `Source` | No | Can be empty |
| `Confidence` | No | Number from 0 to 1 |

## API endpoints

| Method | Endpoint | Description |
|---|---|---|
| POST | `/projects/{project_id}/documents/{document_id}/results` | Receive AI results (plain text body) |
| GET | `/projects/{project_id}/results?status=Missing` | All results of a project, optional status filter |
| GET | `/projects/{project_id}/documents/{document_id}/results` | Results of one document, optional status filter |
| GET | `/results/{result_id}` | One result by ID |
| POST | `/projects` | Create a project (temporary, for testing) |
| POST | `/projects/{project_id}/documents` | Create a document (temporary, for testing) |

### Example response (POST results)

```json
{
  "saved": 2,
  "rejected": 1,
  "errors": [
    {"block": 3, "error": "status: Input should be 'Covered', 'Missing' or 'Potentially Non-Compliant'"}
  ]
}
```

## Error handling

| Case | Response |
|---|---|
| Project or document not found | 404 |
| Document does not belong to the project | 404 |
| Empty text body | 400 |
| Invalid status filter | 422 |
| Invalid block inside the text (bad status, missing requirement, confidence outside 0 to 1) | Block rejected and reported in `errors`; valid blocks are still saved |

## Testing

```bash
pytest -v
```

Result: **13 passed**. Tests use an in-memory database and do not touch
`results.db`.

## Integration notes

- The database is SQLite (`results.db`) for development. To connect the
  real database, change `DATABASE_URL` in `database.py`. Table or column
  names may need adjusting in `models.py`.
- The text format is based on an agreed proposal. If the AI team's real
  output differs, only `parser.py` needs to change.
- `POST /projects` and `POST /projects/{id}/documents` are temporary and
  should be removed once the real project and document management exists.