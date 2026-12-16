import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import current_user
from app.database.session import get_db
from app.models import Category, Collection, CollectionPaper, Paper, PaperCategory, User
from app.schemas.collections import CategoryCreate, CollectionCreate, CollectionUpdate

router = APIRouter(tags=["library organization"])


def get_owned_paper(paper_id: uuid.UUID, user: User, db: Session) -> Paper:
    paper = db.scalar(select(Paper).where(Paper.id == paper_id, Paper.user_id == user.id))
    if paper is None:
        raise HTTPException(404, "Paper not found")
    return paper


@router.get("/categories")
def list_categories(db: Session = Depends(get_db), user: User = Depends(current_user)):
    categories = list(db.scalars(select(Category).where(Category.owner_id == user.id).order_by(Category.name)))
    output = []
    for category in categories:
        paper_ids = list(db.scalars(select(PaperCategory.paper_id).join(Paper, Paper.id == PaperCategory.paper_id)
                                    .where(Paper.user_id == user.id, PaperCategory.category_id == category.id)))
        output.append({"id": category.id, "name": category.name, "paper_ids": paper_ids})
    return output


@router.post("/categories", status_code=201)
def create_category(data: CategoryCreate, db: Session = Depends(get_db), user: User = Depends(current_user)):
    name = data.name.strip()
    if not name:
        raise HTTPException(422, "Category name cannot be blank")
    category = db.scalar(select(Category).where(Category.owner_id == user.id, Category.name.ilike(name)))
    if category is None:
        category = Category(name=name, owner_id=user.id)
        db.add(category)
        try:
            db.flush()
        except Exception:
            db.rollback()
            raise HTTPException(409, "A category with this name already exists")
    return {"id": category.id, "name": category.name, "paper_ids": []}


@router.put("/papers/{paper_id}/categories/{category_id}", status_code=204)
def assign_category(paper_id: uuid.UUID, category_id: uuid.UUID, db: Session = Depends(get_db), user: User = Depends(current_user)):
    get_owned_paper(paper_id, user, db)
    category = db.get(Category, category_id)
    if category is None or category.owner_id != user.id:
        raise HTTPException(404, "Category not found")
    existing = db.get(PaperCategory, (paper_id, category_id))
    if existing is None:
        db.add(PaperCategory(paper_id=paper_id, category_id=category_id, is_manual=True))
        db.commit()


@router.delete("/papers/{paper_id}/categories/{category_id}", status_code=204)
def unassign_category(paper_id: uuid.UUID, category_id: uuid.UUID, db: Session = Depends(get_db), user: User = Depends(current_user)):
    get_owned_paper(paper_id, user, db)
    association = db.get(PaperCategory, (paper_id, category_id))
    if association:
        db.delete(association)
        db.commit()


@router.get("/papers/{paper_id}/categories")
def paper_categories(paper_id: uuid.UUID, db: Session = Depends(get_db), user: User = Depends(current_user)):
    get_owned_paper(paper_id, user, db)
    rows = db.scalars(select(Category).join(PaperCategory).where(PaperCategory.paper_id == paper_id).order_by(Category.name))
    return [{"id": item.id, "name": item.name} for item in rows]


@router.get("/collections")
def list_collections(db: Session = Depends(get_db), user: User = Depends(current_user)):
    collections = list(db.scalars(select(Collection).where(Collection.user_id == user.id).order_by(Collection.name)))
    return [{"id": item.id, "name": item.name,
             "paper_ids": list(db.scalars(select(CollectionPaper.paper_id).where(CollectionPaper.collection_id == item.id)))}
            for item in collections]


@router.post("/collections", status_code=201)
def create_collection(data: CollectionCreate, db: Session = Depends(get_db), user: User = Depends(current_user)):
    name = data.name.strip()
    if not name:
        raise HTTPException(422, "Collection name cannot be blank")
    collection = Collection(user_id=user.id, name=name)
    db.add(collection)
    db.commit()
    db.refresh(collection)
    return {"id": collection.id, "name": collection.name, "paper_ids": []}


def get_collection(collection_id: uuid.UUID, user: User, db: Session) -> Collection:
    collection = db.scalar(select(Collection).where(Collection.id == collection_id, Collection.user_id == user.id))
    if collection is None:
        raise HTTPException(404, "Collection not found")
    return collection


@router.patch("/collections/{collection_id}")
def update_collection(collection_id: uuid.UUID, data: CollectionUpdate, db: Session = Depends(get_db), user: User = Depends(current_user)):
    collection = get_collection(collection_id, user, db)
    name = data.name.strip()
    if not name:
        raise HTTPException(422, "Collection name cannot be blank")
    collection.name = name
    db.commit()
    return {"id": collection.id, "name": collection.name}


@router.delete("/collections/{collection_id}", status_code=204)
def delete_collection(collection_id: uuid.UUID, db: Session = Depends(get_db), user: User = Depends(current_user)):
    collection = get_collection(collection_id, user, db)
    db.delete(collection)
    db.commit()


@router.put("/collections/{collection_id}/papers/{paper_id}", status_code=204)
def add_paper(collection_id: uuid.UUID, paper_id: uuid.UUID, db: Session = Depends(get_db), user: User = Depends(current_user)):
    collection = get_collection(collection_id, user, db)
    get_owned_paper(paper_id, user, db)
    if db.get(CollectionPaper, (collection.id, paper_id)) is None:
        db.add(CollectionPaper(collection_id=collection.id, paper_id=paper_id))
        db.commit()


@router.delete("/collections/{collection_id}/papers/{paper_id}", status_code=204)
def remove_paper(collection_id: uuid.UUID, paper_id: uuid.UUID, db: Session = Depends(get_db), user: User = Depends(current_user)):
    collection = get_collection(collection_id, user, db)
    association = db.get(CollectionPaper, (collection.id, paper_id))
    if association:
        db.delete(association)
        db.commit()
