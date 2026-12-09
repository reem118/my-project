from fastapi import Body, Depends, FastAPI, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

import models
import schemas
from database import Base, engine, get_db
from parser import parse_ai_text

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Requirements Results API")


@app.get("/")
def home():
    return {"message": "API is working"}


# ---------- مؤقت: لإضافة مشروع ومستند للتجربة ----------

@app.post("/projects", response_model=schemas.ProjectOut)
def create_project(data: schemas.ProjectCreate, db: Session = Depends(get_db)):
    project = models.Project(name=data.name)
    db.add(project)
    db.commit()
    db.refresh(project)
    return project


@app.post("/projects/{project_id}/documents", response_model=schemas.DocumentOut)
def create_document(
    project_id: int, data: schemas.DocumentCreate, db: Session = Depends(get_db)
):
    project = db.get(models.Project, project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")
    document = models.Document(project_id=project_id, file_name=data.file_name)
    db.add(document)
    db.commit()
    db.refresh(document)
    return document


# ---------- التاسك الأساسي: استقبال نتايج الـ AI ----------

@app.post(
    "/projects/{project_id}/documents/{document_id}/results",
    response_model=schemas.UploadSummary,
)
def receive_results(
    project_id: int,
    document_id: int,
    text: str = Body(..., media_type="text/plain"),
    db: Session = Depends(get_db),
):
    project = db.get(models.Project, project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")

    document = db.get(models.Document, document_id)
    if document is None or document.project_id != project_id:
        raise HTTPException(
            status_code=404, detail="Document not found in this project"
        )

    if not text.strip():
        raise HTTPException(status_code=400, detail="Empty text")

    parsed = parse_ai_text(text)

    for item in parsed.items:
        db.add(
            models.RequirementResult(
                project_id=project_id,
                document_id=document_id,
                requirement_text=item.requirement_text,
                status=item.status.value,
                evidence_text=item.evidence_text,
                source_text=item.source_text,
                confidence=item.confidence,
            )
        )
    db.commit()

    return schemas.UploadSummary(
        saved=len(parsed.items),
        rejected=len(parsed.errors),
        errors=parsed.errors,
    )


# ---------- استرجاع النتايج (GET) ----------

@app.get(
    "/projects/{project_id}/results",
    response_model=list[schemas.RequirementResultOut],
)
def get_project_results(
    project_id: int,
    status: schemas.RequirementStatus | None = None,
    db: Session = Depends(get_db),
):
    project = db.get(models.Project, project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found")

    query = select(models.RequirementResult).where(
        models.RequirementResult.project_id == project_id
    )
    if status is not None:
        query = query.where(models.RequirementResult.status == status.value)

    return db.scalars(query.order_by(models.RequirementResult.id)).all()


@app.get(
    "/projects/{project_id}/documents/{document_id}/results",
    response_model=list[schemas.RequirementResultOut],
)
def get_document_results(
    project_id: int,
    document_id: int,
    status: schemas.RequirementStatus | None = None,
    db: Session = Depends(get_db),
):
    document = db.get(models.Document, document_id)
    if document is None or document.project_id != project_id:
        raise HTTPException(
            status_code=404, detail="Document not found in this project"
        )

    query = select(models.RequirementResult).where(
        models.RequirementResult.document_id == document_id
    )
    if status is not None:
        query = query.where(models.RequirementResult.status == status.value)

    return db.scalars(query.order_by(models.RequirementResult.id)).all()


@app.get("/results/{result_id}", response_model=schemas.RequirementResultOut)
def get_result(result_id: int, db: Session = Depends(get_db)):
    result = db.get(models.RequirementResult, result_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Result not found")
    return result