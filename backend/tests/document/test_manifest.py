import json
from pathlib import Path

import pytest

from app.services.document.hashing import compute_file_sha256
from app.services.document.manifest import (
    ManifestValidationError,
    load_dataset_manifest,
    trusted_metadata_from_manifest,
)


def _entry(file: str = "raw/quy-che.txt", document_id: str = "regulation-1") -> dict:
    return {
        "file": file,
        "document_id": document_id,
        "title": "Quy chế đào tạo",
        "document_type": "academic_regulation",
        "provenance": {
            "provenance_type": "derived_from_official_web",
            "source_url": None,
            "source_domain": "vlu.edu.vn",
            "verified_source": True,
            "original_official_document_available": False,
        },
        "version": None,
        "published_date": None,
        "effective_date": None,
        "status": "unknown",
        "issuing_authority": "Trường Đại học Văn Lang",
        "applicability": {
            "institution": "Trường Đại học Văn Lang",
            "faculty": None,
            "program": None,
            "cohort": None,
        },
        "sha256": None,
        "notes": None,
    }


def _manifest(documents: list[dict] | None = None) -> dict:
    return {
        "schema_version": 1,
        "dataset_id": "vlu-se-k30",
        "dataset_name": "VLU Software Engineering K30",
        "scope": {
            "institution": "Trường Đại học Văn Lang",
            "faculty": "Khoa Kỹ thuật Cơ điện và Máy tính",
            "program": "Kỹ thuật phần mềm",
            "cohort": "K30",
            "language": "vi",
        },
        "documents": documents or [_entry()],
    }


def _write_manifest(tmp_path: Path, data: dict) -> Path:
    manifest_path = tmp_path / "manifest.json"
    manifest_path.write_text(
        json.dumps(data, ensure_ascii=False),
        encoding="utf-8",
    )
    return manifest_path


def _write_referenced_file(tmp_path: Path, relative_path: str = "raw/quy-che.txt") -> Path:
    file_path = tmp_path / relative_path
    file_path.parent.mkdir(parents=True, exist_ok=True)
    file_path.write_text("Quy định học vụ", encoding="utf-8")
    return file_path


def test_valid_manifest_is_loaded(tmp_path: Path) -> None:
    _write_referenced_file(tmp_path)

    loaded = load_dataset_manifest(
        _write_manifest(tmp_path, _manifest()),
        data_root=tmp_path,
    )

    assert loaded.manifest.schema_version == 1
    assert loaded.manifest.documents[0].document_id == "regulation-1"


def test_manifest_missing_required_field_is_rejected(tmp_path: Path) -> None:
    data = _manifest()
    data.pop("dataset_id")

    with pytest.raises(ManifestValidationError, match="dataset_id"):
        load_dataset_manifest(_write_manifest(tmp_path, data), data_root=tmp_path)


def test_duplicate_document_id_is_rejected(tmp_path: Path) -> None:
    data = _manifest([_entry(), _entry("raw/other.txt")])

    with pytest.raises(ManifestValidationError, match="duplicate document_id"):
        load_dataset_manifest(_write_manifest(tmp_path, data), data_root=tmp_path)


def test_duplicate_file_reference_is_rejected(tmp_path: Path) -> None:
    data = _manifest([_entry(), _entry(document_id="regulation-2")])

    with pytest.raises(ManifestValidationError, match="duplicate file references"):
        load_dataset_manifest(_write_manifest(tmp_path, data), data_root=tmp_path)


def test_missing_referenced_file_is_rejected(tmp_path: Path) -> None:
    with pytest.raises(ManifestValidationError, match="does not exist"):
        load_dataset_manifest(
            _write_manifest(tmp_path, _manifest()),
            data_root=tmp_path,
        )


def test_invalid_schema_version_is_rejected(tmp_path: Path) -> None:
    data = _manifest()
    data["schema_version"] = 2

    with pytest.raises(ManifestValidationError, match="schema_version"):
        load_dataset_manifest(_write_manifest(tmp_path, data), data_root=tmp_path)


def test_sha256_match_is_accepted(tmp_path: Path) -> None:
    file_path = _write_referenced_file(tmp_path)
    data = _manifest()
    data["documents"][0]["sha256"] = compute_file_sha256(file_path)

    loaded = load_dataset_manifest(
        _write_manifest(tmp_path, data),
        data_root=tmp_path,
    )

    assert loaded.manifest.documents[0].sha256 == compute_file_sha256(file_path)


def test_sha256_mismatch_is_rejected(tmp_path: Path) -> None:
    _write_referenced_file(tmp_path)
    data = _manifest()
    data["documents"][0]["sha256"] = "0" * 64

    with pytest.raises(ManifestValidationError, match="SHA-256 mismatch"):
        load_dataset_manifest(_write_manifest(tmp_path, data), data_root=tmp_path)


def test_null_sha256_and_unknown_metadata_remain_null(tmp_path: Path) -> None:
    _write_referenced_file(tmp_path)
    loaded = load_dataset_manifest(
        _write_manifest(tmp_path, _manifest()),
        data_root=tmp_path,
    )

    entry = loaded.manifest.documents[0]
    trusted = trusted_metadata_from_manifest(entry)

    assert entry.sha256 is None
    assert trusted.source_url is None
    assert trusted.version is None
    assert trusted.effective_date is None
    assert trusted.program is None


def test_invalid_enum_value_is_rejected(tmp_path: Path) -> None:
    data = _manifest()
    data["documents"][0]["status"] = "probably_active"

    with pytest.raises(ManifestValidationError, match="status"):
        load_dataset_manifest(_write_manifest(tmp_path, data), data_root=tmp_path)
