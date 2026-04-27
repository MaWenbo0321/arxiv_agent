from neo4j import GraphDatabase
from .schema import init_schema
from config import settings


class Neo4jClient:
    def __init__(self):
        self._driver = GraphDatabase.driver(
            settings.NEO4J_URI,
            auth=(settings.NEO4J_USER, settings.NEO4J_PASSWORD),
        )
        with self._driver.session() as session:
            init_schema(session)

    def session(self):
        return self._driver.session()

    def close(self):
        self._driver.close()


# 单例
_client: Neo4jClient | None = None


def get_client() -> Neo4jClient:
    global _client
    if _client is None:
        _client = Neo4jClient()
    return _client
