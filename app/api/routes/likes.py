import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db.session import get_db
from app.models import Like, Post, User
from app.schemas.common import Message

router = APIRouter(prefix="/posts", tags=["likes"])


@router.post("/{post_id}/like", response_model=Message, status_code=status.HTTP_201_CREATED)
def like_post(
    post_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Message:
    post = db.get(Post, post_id)
    if post is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Post not found")
    if post.author_id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot like your own post"
        )

    existing = db.scalar(
        select(Like).where(Like.user_id == current_user.id, Like.post_id == post_id)
    )
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Post already liked"
        )

    db.add(Like(user_id=current_user.id, post_id=post_id))
    db.commit()
    return Message(detail="Post liked")


@router.delete("/{post_id}/like", status_code=status.HTTP_204_NO_CONTENT)
def unlike_post(
    post_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    like = db.scalar(
        select(Like).where(Like.user_id == current_user.id, Like.post_id == post_id)
    )
    if like is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Like not found")
    db.delete(like)
    db.commit()
