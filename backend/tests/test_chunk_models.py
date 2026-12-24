import pytest

from pydantic import ValidationError

from app.models.chunk import CodeChunk


def test_create_code_chunk():

    chunk = CodeChunk(
        chunk_id="chunk-001",
        repository="user/project",
        branch="main",
        file_path="app/services/user.py",
        language="python",
        file_type=".py",
        chunk_type="function",
        symbol_name="create_user",
        start_line=10,
        end_line=20,
        content="def create_user():\n    pass",
    )

    assert chunk.chunk_id == "chunk-001"
    assert chunk.symbol_name == "create_user"
    assert chunk.start_line == 10
    assert chunk.end_line == 20


def test_chunk_with_parent_class():

    chunk = CodeChunk(
        chunk_id="chunk-002",
        file_path="user_service.py",
        language="python",
        file_type=".py",
        chunk_type="method",
        symbol_name="create_user",
        parent_symbol="UserService",
        start_line=5,
        end_line=10,
        content="def create_user(self):\n    pass",
    )

    assert chunk.parent_symbol == "UserService"


def test_chunk_rejects_invalid_line_range():

    with pytest.raises(ValidationError):

        CodeChunk(
            chunk_id="chunk-003",
            file_path="main.py",
            language="python",
            file_type=".py",
            chunk_type="function",
            start_line=20,
            end_line=10,
            content="def main():\n    pass",
        )


def test_chunk_rejects_empty_content():

    with pytest.raises(ValidationError):

        CodeChunk(
            chunk_id="chunk-004",
            file_path="main.py",
            language="python",
            file_type=".py",
            chunk_type="function",
            start_line=1,
            end_line=2,
            content="",
        )