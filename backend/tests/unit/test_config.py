from pathlib import Path

import pytest
from pydantic import ValidationError

from app.core.config import Settings


def test_default_settings_match_mvp_scope() -> None:
    settings = Settings(_env_file=None)

    assert settings.institution_name == "Van Lang University"
    assert settings.program_name == "Software Engineering"
    assert settings.cohort_name == "K30"
    assert settings.llm_provider == "ollama"
    assert settings.llm_model == "qwen3:4b"
    assert settings.llm_temperature == 0
    assert settings.llm_max_output_tokens == 768
    assert settings.embedding_provider == "ollama"
    assert settings.embedding_model == "qwen3-embedding:0.6b"
    assert settings.vector_db == "chroma"
    assert settings.chroma_collection_name == "vlu_software_engineering"
    assert settings.retrieval_score_threshold is None
    assert settings.evaluation_dataset_path == Path(
        "data/evaluation/retrieval_questions.json"
    )


def test_chunk_overlap_must_be_smaller_than_chunk_size() -> None:
    with pytest.raises(ValidationError, match="chunk_overlap must be smaller"):
        Settings(chunk_size=100, chunk_overlap=100, _env_file=None)
