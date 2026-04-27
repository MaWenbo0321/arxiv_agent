from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional


class Author(BaseModel):
    name: str


class Paper(BaseModel):
    paper_id: str                        # e.g. "2301.00001"
    title: str
    abstract: str
    published: datetime
    updated: datetime
    pdf_url: str
    pdf_path: Optional[str] = None       # 本地下载路径
    authors: list[Author] = Field(default_factory=list)
    categories: list[str] = Field(default_factory=list)

    @property
    def short_id(self) -> str:
        """去掉版本号，如 2301.00001v2 -> 2301.00001"""
        return self.paper_id.split("v")[0]
