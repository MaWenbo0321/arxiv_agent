"""Neo4j 约束与索引初始化语句"""

CONSTRAINTS = [
    "CREATE CONSTRAINT paper_id IF NOT EXISTS FOR (p:Paper) REQUIRE p.paper_id IS UNIQUE",
    "CREATE CONSTRAINT author_name IF NOT EXISTS FOR (a:Author) REQUIRE a.name IS UNIQUE",
    "CREATE CONSTRAINT category_name IF NOT EXISTS FOR (c:Category) REQUIRE c.name IS UNIQUE",
]

INDEXES = [
    "CREATE INDEX paper_title IF NOT EXISTS FOR (p:Paper) ON (p.title)",
    "CREATE INDEX paper_published IF NOT EXISTS FOR (p:Paper) ON (p.published)",
]


def init_schema(session):
    for stmt in CONSTRAINTS + INDEXES:
        session.run(stmt)
