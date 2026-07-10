import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.core.deps import get_current_verified_user
from app.db.session import get_db
from app.models import Comment, Like, Post, User
from app.schemas.common import Page
from app.schemas.post import PostCreate, PostDetail, PostOut, PostUpdate

router = APIRouter(prefix="/posts", tags=["posts"])


def _counts(db: Session, post_id: uuid.UUID) -> tuple[int, int]:
    likes = db.scalar(select(func.count()).select_from(Like).where(Like.post_id == post_id))
    comments = db.scalar(
        select(func.count()).select_from(Comment).where(Comment.post_id == post_id)
    )
    return likes or 0, comments or 0


def _to_out(db: Session, post: Post) -> PostOut:
    likes, comments = _counts(db, post.id)
    return PostOut.model_validate(post).model_copy(
        update={"likes_count": likes, "comments_count": comments}
    )


@router.get("", response_model=list[PostOut])
def list_posts(
    db: Session = Depends(get_db),
    page: Page = Depends(),
    q: str | None = Query(None, description="Search in title/content"),
    date_from: datetime | None = Query(None),
    date_to: datetime | None = Query(None),
) -> list[PostOut]:
    stmt = select(Post)
    if q:
        pattern = f"%{q}%"
        stmt = stmt.where(Post.title.ilike(pattern) | Post.content.ilike(pattern))
    if date_from:
        stmt = stmt.where(Post.created_at >= date_from)
    if date_to:
        stmt = stmt.where(Post.created_at <= date_to)

    stmt = stmt.order_by(Post.created_at.desc()).offset(page.offset).limit(page.limit)
    posts = db.scalars(stmt).all()
    return [_to_out(db, p) for p in posts]


@router.post("", response_model=PostOut, status_code=status.HTTP_201_CREATED)
def create_post(
    payload: PostCreate,
    current_user: User = Depends(get_current_verified_user),
    db: Session = Depends(get_db),
) -> PostOut:
    post = Post(author_id=current_user.id, title=payload.title, content=payload.content)
    db.add(post)
    db.commit()
    db.refresh(post)
    return _to_out(db, post)


def _get_post_or_404(db: Session, post_id: uuid.UUID) -> Post:
    post = db.get(Post, post_id)
    if post is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Post not found")
    return post


@router.get("/{post_id}", response_model=PostDetail)
def get_post(post_id: uuid.UUID, db: Session = Depends(get_db)) -> PostDetail:
    post = db.scalar(
        select(Post).where(Post.id == post_id).options(selectinload(Post.comments))
    )
    if post is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Post not found")
    likes, comments = _counts(db, post.id)
    detail = PostDetail.model_validate(post)
    return detail.model_copy(update={"likes_count": likes, "comments_count": comments})


@router.patch("/{post_id}", response_model=PostOut)
def update_post(
    post_id: uuid.UUID,
    payload: PostUpdate,
    current_user: User = Depends(get_current_verified_user),
    db: Session = Depends(get_db),
) -> PostOut:
    post = _get_post_or_404(db, post_id)
    if post.author_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not the author")

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(post, field, value)
    db.commit()
    db.refresh(post)
    return _to_out(db, post)


@router.delete("/{post_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_post(
    post_id: uuid.UUID,
    current_user: User = Depends(get_current_verified_user),
    db: Session = Depends(get_db),
) -> None:
    post = _get_post_or_404(db, post_id)
    if post.author_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not the author")
    db.delete(post)
    db.commit()
