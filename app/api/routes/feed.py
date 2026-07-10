from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.db.session import get_db
from app.models import Post, User
from app.schemas.common import Page
from app.schemas.feed import FeedPost, FeedUser

router = APIRouter(tags=["feed"])


@router.get("/all", response_model=list[FeedUser])
@router.get("/feed", response_model=list[FeedUser], include_in_schema=False)
def feed(db: Session = Depends(get_db), page: Page = Depends()) -> list[FeedUser]:
    """Users with their posts and per-post like author ids. Paginated by users."""
    users = db.scalars(
        select(User)
        .order_by(User.created_at.asc())
        .offset(page.offset)
        .limit(page.limit)
        .options(selectinload(User.posts).selectinload(Post.likes))
    ).all()

    return [
        FeedUser(
            username=user.username,
            posts=[
                FeedPost(
                    id=post.id,
                    title=post.title,
                    content=post.content,
                    likes=[like.user_id for like in post.likes],
                )
                for post in user.posts
            ],
        )
        for user in users
    ]
