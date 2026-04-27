from pydantic_settings import BaseSettings
from pathlib import Path

BASE_DIR = Path(__file__).parent


class Settings(BaseSettings):
    OPENAI_API_BASE: str
    OPENAI_API_KEY: str
    OPENAI_MODEL: str
    EMBED_MODEL: str = "text-embedding-3-small"

    NEO4J_URI: str = "bolt://localhost:7687"
    NEO4J_USER: str = "neo4j"
    NEO4J_PASSWORD: str = "password"

    PDF_DIR: Path = BASE_DIR / "pdfs"
    MEM_DIR: Path = BASE_DIR / "mem"
    MEM_CONV_DIR: Path = BASE_DIR / "mem" / "conversations"
    MEM_OUT_DIR: Path = BASE_DIR / "mem" / "output"

    class Config:
        env_file = ".env"

    def ensure_dirs(self):
        for d in [self.PDF_DIR, self.MEM_CONV_DIR, self.MEM_OUT_DIR]:
            d.mkdir(parents=True, exist_ok=True)


settings = Settings()
settings.ensure_dirs()
