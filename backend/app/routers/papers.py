import os, uuid
from pathlib import Path
from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy import or_, select
from sqlalchemy.orm import Session
from app.core.config import settings
from app.core.security import current_user
from app.database.session import get_db
from app.models import Embedding, Paper, PaperChunk, PaperReference, User
from app.schemas.paper import PaperOut, PaperUpdate
from app.services.pdf import extract_pdf
from app.services.embeddings import MODEL_NAME, encode_texts

router = APIRouter(prefix="/papers", tags=["papers"])
MAX_BYTES = 25 * 1024 * 1024

@router.get("", response_model=list[PaperOut])
def list_papers(q: str | None = None, year: int | None = None, db: Session = Depends(get_db), user: User = Depends(current_user)):
    stmt = select(Paper).where(Paper.user_id == user.id)
    if q:
        stmt = stmt.where(or_(Paper.title.ilike(f"%{q}%"), Paper.abstract.ilike(f"%{q}%")))
    if year:
        stmt = stmt.where(Paper.publication_year == year)
    return list(db.scalars(stmt.order_by(Paper.created_at.desc())))

@router.post("", response_model=PaperOut, status_code=201)
async def upload(file: UploadFile = File(...), db: Session = Depends(get_db), user: User = Depends(current_user)):
    if file.content_type != "application/pdf" and not (file.filename or "").lower().endswith(".pdf"):
        raise HTTPException(415, "Please upload a PDF file")
    data = await file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise HTTPException(413, "PDF must be 25 MB or smaller")
    if not data.startswith(b"%PDF"):
        raise HTTPException(415, "The uploaded file is not a valid PDF")
    directory = Path(settings.upload_dir); directory.mkdir(parents=True, exist_ok=True)
    filename = f"{uuid.uuid4()}.pdf"; path = directory / filename
    path.write_bytes(data)
    try:
        extracted = extract_pdf(str(path))
    except Exception as exc:
        path.unlink(missing_ok=True)
        raise HTTPException(422, f"Could not extract PDF text: {exc}")
    paper = Paper(user_id=user.id, title=extracted["title"], authors=extracted["authors"], keywords=extracted["keywords"], abstract=extracted["abstract"], publication_year=extracted["publication_year"], file_key=filename, extraction_status="complete")
    db.add(paper); db.flush()
    chunk_rows = []
    for idx, chunk in enumerate(extracted["chunks"]):
        row = PaperChunk(paper_id=paper.id, chunk_index=idx, page_start=chunk["page"], page_end=chunk["page"], content=chunk["text"])
        db.add(row)
        chunk_rows.append(row)
    db.add_all([PaperReference(paper_id=paper.id, reference_text=reference) for reference in extracted["references"]])
    db.flush()
    if chunk_rows:
        try:
            vectors = encode_texts([row.content for row in chunk_rows])
            db.add_all([Embedding(chunk_id=row.id, vector_data=vector, model_name=MODEL_NAME) for row, vector in zip(chunk_rows, vectors)])
        except Exception:
            # Optional local model; semantic search explicitly reports lexical fallback.
            pass
    db.commit(); db.refresh(paper)
    return paper

@router.get("/{paper_id}", response_model=PaperOut)
def get_paper(paper_id: uuid.UUID, db: Session = Depends(get_db), user: User = Depends(current_user)):
    paper = db.scalar(select(Paper).where(Paper.id == paper_id, Paper.user_id == user.id))
    if not paper: raise HTTPException(404, "Paper not found")
    return paper

@router.patch("/{paper_id}", response_model=PaperOut)
def update_paper(paper_id: uuid.UUID, data: PaperUpdate, db: Session = Depends(get_db), user: User = Depends(current_user)):
    paper = db.scalar(select(Paper).where(Paper.id == paper_id, Paper.user_id == user.id))
    if not paper: raise HTTPException(404, "Paper not found")
    for key, value in data.model_dump(exclude_unset=True).items(): setattr(paper, key, value)
    db.commit(); db.refresh(paper); return paper

@router.delete("/{paper_id}", status_code=204)
def delete_paper(paper_id: uuid.UUID, db: Session = Depends(get_db), user: User = Depends(current_user)):
    paper = db.scalar(select(Paper).where(Paper.id == paper_id, Paper.user_id == user.id))
    if not paper: raise HTTPException(404, "Paper not found")
    (Path(settings.upload_dir) / paper.file_key).unlink(missing_ok=True)
    db.delete(paper); db.commit()

@router.get("/{paper_id}/download")
def download(paper_id: uuid.UUID, db: Session = Depends(get_db), user: User = Depends(current_user)):
    paper = db.scalar(select(Paper).where(Paper.id == paper_id, Paper.user_id == user.id))
    if not paper: raise HTTPException(404, "Paper not found")
    path = Path(settings.upload_dir) / paper.file_key
    if not path.is_file(): raise HTTPException(404, "PDF file is missing")
    return FileResponse(path, media_type="application/pdf", filename=f"{paper.title[:100]}.pdf")
