import arxiv
from pathlib import Path
from pydantic import BaseModel, Field
from langchain_core.tools import tool
from models.paper import Paper, Author
from config import settings


class ArxivFetchInput(BaseModel):
    paper_id: str = Field(description="arXiv 论文 ID，如 '2301.00001' 或 '2301.00001v2'")
    download_pdf: bool = Field(default=False, description="是否下载 PDF 到本地")


@tool(args_schema=ArxivFetchInput)
def arxiv_fetch(paper_id: str, download_pdf: bool = False) -> dict:
    """按 paper_id 精确获取单篇 arXiv 论文的详细信息，可选下载 PDF"""
    search = arxiv.Search(id_list=[paper_id])
    result = next(arxiv.Client().results(search))

    pdf_path = None
    if download_pdf:
        pdf_file = settings.PDF_DIR / f"{result.get_short_id()}.pdf"
        if not pdf_file.exists():
            result.download_pdf(dirpath=str(settings.PDF_DIR), filename=f"{result.get_short_id()}.pdf")
        pdf_path = str(pdf_file)

    paper = Paper(
        paper_id=result.get_short_id(),
        title=result.title,
        abstract=result.summary,
        published=result.published,
        updated=result.updated,
        pdf_url=result.pdf_url,
        pdf_path=pdf_path,
        authors=[Author(name=a.name) for a in result.authors],
        categories=result.categories,
    )
    return paper.model_dump(mode="json")
