from pydantic import BaseModel, Field
from langchain_core.tools import tool
from graph.client import get_client


class Neo4jStoreInput(BaseModel):
    papers: list[dict] = Field(description="论文列表，每项为 arxiv_search 或 arxiv_fetch 返回的 dict")


@tool(args_schema=Neo4jStoreInput)
def neo4j_store(papers: list[dict]) -> dict:
    """将论文批量写入 Neo4j 数据库，自动去重，返回写入摘要"""
    client = get_client()
    created, merged = 0, 0

    with client.session() as session:
        for p in papers:
            result = session.run(
                """
                MERGE (paper:Paper {paper_id: $paper_id})
                ON CREATE SET
                    paper.title     = $title,
                    paper.abstract  = $abstract,
                    paper.published = $published,
                    paper.updated   = $updated,
                    paper.pdf_url   = $pdf_url,
                    paper.pdf_path  = $pdf_path
                ON MATCH SET
                    paper.updated   = $updated,
                    paper.pdf_path  = COALESCE($pdf_path, paper.pdf_path)
                RETURN paper, (paper.__created__ IS NULL) AS is_new
                """,
                paper_id=p["paper_id"],
                title=p["title"],
                abstract=p["abstract"],
                published=p["published"],
                updated=p["updated"],
                pdf_url=p["pdf_url"],
                pdf_path=p.get("pdf_path"),
            )
            record = result.single()
            if record and record["is_new"]:
                created += 1
            else:
                merged += 1

            # 作者关系
            for author in p.get("authors", []):
                session.run(
                    """
                    MERGE (a:Author {name: $name})
                    WITH a
                    MATCH (paper:Paper {paper_id: $paper_id})
                    MERGE (a)-[:AUTHORED]->(paper)
                    """,
                    name=author["name"],
                    paper_id=p["paper_id"],
                )

            # 分类关系
            for cat in p.get("categories", []):
                session.run(
                    """
                    MERGE (c:Category {name: $name})
                    WITH c
                    MATCH (paper:Paper {paper_id: $paper_id})
                    MERGE (paper)-[:BELONGS_TO]->(c)
                    """,
                    name=cat,
                    paper_id=p["paper_id"],
                )

    return {
        "total": len(papers),
        "created": created,
        "merged_existing": merged,
    }
