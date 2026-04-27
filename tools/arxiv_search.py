import arxiv
from datetime import datetime
from pydantic import BaseModel, Field
from langchain_core.tools import tool
from models.paper import Paper, Author


class ArxivSearchInput(BaseModel):
    query: str = Field(description="搜索关键词，支持 arXiv 查询语法，如 'ti:transformer AND cat:cs.AI'")
    max_results: int = Field(default=10, description="最多返回论文数量，默认 10")
    date_from: str = Field(default="", description="发布日期起点，格式 YYYY-MM-DD，留空不限")
    date_to: str = Field(default="", description="发布日期终点，格式 YYYY-MM-DD，留空不限")
    sort_by: str = Field(default="submitted", description="排序方式：submitted（发布时间）或 relevance（相关性）")


@tool(args_schema=ArxivSearchInput)
def arxiv_search(
    query: str,
    max_results: int = 10,
    date_from: str = "",
    date_to: str = "",
    sort_by: str = "submitted",
) -> list[dict]:
    """在 arXiv 上搜索论文，返回论文列表（含标题、作者、摘要、分类等）"""
    # 将日期过滤拼入查询语句（arXiv API 的日期格式为 YYYYMMDD）
    full_query = query
    if date_from or date_to:
        d_from = date_from.replace("-", "") if date_from else "00000000"
        d_to = date_to.replace("-", "") if date_to else "99999999"
        full_query = f"({query}) AND submittedDate:[{d_from}0000 TO {d_to}2359]"

    criterion = (
        arxiv.SortCriterion.SubmittedDate
        if sort_by == "submitted"
        else arxiv.SortCriterion.Relevance
    )

    search = arxiv.Search(
        query=full_query,
        max_results=max_results,
        sort_by=criterion,
        sort_order=arxiv.SortOrder.Descending,
    )

    papers = []
    for result in arxiv.Client().results(search):
        paper = Paper(
            paper_id=result.get_short_id(),
            title=result.title,
            abstract=result.summary,
            published=result.published,
            updated=result.updated,
            pdf_url=result.pdf_url,
            authors=[Author(name=a.name) for a in result.authors],
            categories=result.categories,
        )
        papers.append(paper.model_dump(mode="json"))

    return papers
