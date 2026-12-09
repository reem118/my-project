from database import Base, SessionLocal, engine
import models
from parser import parse_ai_text

Base.metadata.create_all(bind=engine)

SAMPLE_TEXT = """Requirement: The transformer rated power shall be 50 MVA.
Status: Covered
Evidence: BOM line 12: Transformer 50 MVA
Source: Section 2.1 Rated Power
Confidence: 0.95
---
Requirement: The rated primary voltage shall be 132 kV.
Status: Covered
Evidence: BOM line 14: HV winding 132 kV
Source: Section 2.2 Voltage Ratings
Confidence: 0.91
---
Requirement: Cooling type shall be ONAN.
Status: Missing
Evidence:
Source: Section 3.4 Cooling
Confidence: 0.88
---
Requirement: The transformer shall include an on-load tap changer.
Status: Missing
Evidence:
Source: Section 3.6 Tap Changer
Confidence: 0.84
---
Requirement: Impedance voltage shall be 12 percent.
Status: Potentially Non-Compliant
Evidence: Design sheet states impedance 10 percent
Source: Section 4.1 Impedance
Confidence: 0.79
---
Requirement: Winding material shall be copper.
Status: Covered
Evidence: BOM line 20: Copper winding wire
Source: Section 4.3 Materials
Confidence: 0.93
---
Requirement: No-load loss shall not exceed 25 kW.
Status: Potentially Non-Compliant
Evidence: Design estimate is 28 kW
Source: Section 5.2 Losses
Confidence: 0.72
"""


def main():
    db = SessionLocal()
    try:
        project = models.Project(name="Demo Transformer Project")
        db.add(project)
        db.commit()
        db.refresh(project)

        document = models.Document(project_id=project.id, file_name="demo_spec.pdf")
        db.add(document)
        db.commit()
        db.refresh(document)

        parsed = parse_ai_text(SAMPLE_TEXT)
        for item in parsed.items:
            db.add(
                models.RequirementResult(
                    project_id=project.id,
                    document_id=document.id,
                    requirement_text=item.requirement_text,
                    status=item.status.value,
                    evidence_text=item.evidence_text,
                    source_text=item.source_text,
                    confidence=item.confidence,
                )
            )
        db.commit()

        print(f"Created project id={project.id}, document id={document.id}")
        print(f"Saved {len(parsed.items)} results, rejected {len(parsed.errors)}")
    finally:
        db.close()


if __name__ == "__main__":
    main()