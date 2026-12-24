import pytest

from app.models.chunk import CodeChunk
from app.storage.local import LocalRepositoryStorage

@pytest.fixture
def storage(tmp_path):
    return LocalRepositoryStorage(
        tmp_path / "repositories"
    )

@pytest.fixture
def chunk():
    return CodeChunk(
        chunk_id="chunk-001",
        repository="test/repo",
        branch="main",
        file_path="src/main.py",
        language="python",
        file_type="py",
        chunk_type="function",
        symbol_name="hello",
        parent_symbol=None,
        start_line=1,
        end_line=2,
        content="def hello():\n    return 'Hello'\n",
    )

def test_save_and_get_chunk(storage, chunk):

    storage.save_chunk("repo-123", chunk)

    result = storage.get_chunk(
        "repo-123",
        chunk.chunk_id,
    )

    assert result == chunk

def test_missing_chunk(storage):

    assert storage.get_chunk(
        "repo-123",
        "missing-chunk",
    ) is None

def test_list_chunks(storage, chunk):

    second_chunk = chunk.model_copy(
        update={
            "chunk_id": "chunk-002",
            "file_path": "src/utils.py",
        }
    )

    storage.save_chunk("repo-123", chunk)
    storage.save_chunk("repo-123", second_chunk)

    chunks = storage.list_chunks("repo-123")

    assert len(chunks) == 2
    assert chunks[0].file_path == "src/main.py"
    assert chunks[1].file_path == "src/utils.py"

def test_list_missing_chunks(storage):

    assert storage.list_chunks("missing") == []

def test_chunk_repository_isolation(storage, chunk):

    storage.save_chunk("repo-one", chunk)

    assert storage.get_chunk(
        "repo-two",
        chunk.chunk_id,
    ) is None

    assert storage.list_chunks("repo-two") == []

def test_chunk_update(storage, chunk):

    storage.save_chunk("repo-123", chunk)

    updated_chunk = chunk.model_copy(
        update={"content": "updated content"}
    )

    storage.save_chunk("repo-123", updated_chunk)

    result = storage.get_chunk(
        "repo-123",
        chunk.chunk_id,
    )

    assert result == updated_chunk
    assert len(storage.list_chunks("repo-123")) == 1

def test_delete_repository_removes_chunks(
    storage,
    chunk,
):

    storage.save_chunk("repo-123", chunk)

    storage.delete_repository("repo-123")

    assert storage.get_chunk(
        "repo-123",
        chunk.chunk_id,
    ) is None

    assert storage.list_chunks("repo-123") == []

def test_chunk_persists_after_restart(
    tmp_path,
    chunk,
):

    root = tmp_path / "repositories"

    first_storage = LocalRepositoryStorage(root)
    first_storage.save_chunk("repo-123", chunk)

    second_storage = LocalRepositoryStorage(root)

    assert second_storage.get_chunk(
        "repo-123",
        chunk.chunk_id,
    ) == chunk

def test_empty_chunk_key_rejected(storage):

    with pytest.raises(ValueError):
        storage.get_chunk("repo-123", "")