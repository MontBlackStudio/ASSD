from pathlib import Path
from pydantic import BaseModel

class Settings(BaseModel):
    repo_root: Path = Path(__file__).resolve().parents[1]
    db_path: Path = Path(__file__).resolve().parents[1] / "data" / "assd.sqlite"
    render_root: Path = Path(__file__).resolve().parents[1] / "data" / "renders"
    corpus_root: Path = Path(__file__).resolve().parents[1] / "data" / "corpus"

settings = Settings()
