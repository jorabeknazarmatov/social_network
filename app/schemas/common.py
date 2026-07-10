from pydantic import BaseModel, Field


class Page(BaseModel):
    """Pagination query parameters."""

    page: int = Field(1, ge=1, description="Page number, starting at 1")
    page_size: int = Field(20, ge=1, le=100, description="Items per page")

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.page_size

    @property
    def limit(self) -> int:
        return self.page_size


class Message(BaseModel):
    detail: str
