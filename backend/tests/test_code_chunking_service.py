import pytest

from app.models.repository import RepositoryDocument
from app.services.code_chunking_service import CodeChunkingService

@pytest.fixture
def service():
    return CodeChunkingService()

@pytest.fixture
def make_document():
    def factory(content, file_path="src/example.py"):
        return RepositoryDocument(
            repository="test-repo",
            branch="main",
            file_path=file_path,
            file_name=file_path.split("/")[-1],
            size=len(content.encode("utf-8")),
            content=content,
        )

    return factory

def test_standalone_function(service, make_document):
    document = make_document(
        "def add(a, b):\n"
        "    return a + b\n"
    )

    chunks = service.chunk_document(
        document, "python", "source"
    )

    assert len(chunks) == 1
    assert chunks[0].chunk_type == "function"
    assert chunks[0].symbol_name == "add"
    assert chunks[0].start_line == 1
    assert chunks[0].end_line == 2

def test_class_and_methods(service, make_document):
    document = make_document(
        "class Calculator:\n"
        "    def add(self, a, b):\n"
        "        return a + b\n"
        "\n"
        "    def subtract(self, a, b):\n"
        "        return a - b\n"
    )

    chunks = service.chunk_document(
        document, "python", "source"
    )

    assert len(chunks) == 3

    assert chunks[0].chunk_type == "class"
    assert chunks[0].symbol_name == "Calculator"

    assert chunks[1].chunk_type == "method"
    assert chunks[1].symbol_name == "add"
    assert chunks[1].parent_symbol == "Calculator"

    assert chunks[2].chunk_type == "method"
    assert chunks[2].symbol_name == "subtract"
    assert chunks[2].parent_symbol == "Calculator"

def test_async_function(service, make_document):
    document = make_document(
        "async def fetch_data():\n"
        "    return 42\n"
    )

    chunks = service.chunk_document(
        document, "python", "source"
    )

    assert len(chunks) == 1
    assert chunks[0].chunk_type == "function"
    assert chunks[0].symbol_name == "fetch_data"

def test_async_method(service, make_document):
    document = make_document(
        "class Client:\n"
        "    async def fetch(self):\n"
        "        return 42\n"
    )

    chunks = service.chunk_document(
        document, "python", "source"
    )

    assert len(chunks) == 2
    assert chunks[1].chunk_type == "method"
    assert chunks[1].symbol_name == "fetch"
    assert chunks[1].parent_symbol == "Client"

def test_decorated_function(service, make_document):
    document = make_document(
        "@my_decorator\n"
        "def greet():\n"
        "    return 'hello'\n"
    )

    chunks = service.chunk_document(
        document, "python", "source"
    )

    assert len(chunks) == 1
    assert chunks[0].start_line == 1
    assert chunks[0].end_line == 3
    assert "@my_decorator" in chunks[0].content

def test_decorated_class(service, make_document):
    document = make_document(
        "@register\n"
        "class Example:\n"
        "    pass\n"
    )

    chunks = service.chunk_document(
        document, "python", "source"
    )

    assert len(chunks) == 1
    assert chunks[0].chunk_type == "class"
    assert chunks[0].start_line == 1
    assert "@register" in chunks[0].content

def test_invalid_python_syntax(service, make_document):
    document = make_document(
        "def broken(:\n"
        "    pass\n"
    )

    chunks = service.chunk_document(
        document, "python", "source"
    )

    assert len(chunks) == 1
    assert chunks[0].chunk_type == "text"
    assert chunks[0].content == document.content

def test_non_python_fallback(service, make_document):
    document = make_document(
        "const add = (a, b) => a + b;\n",
        file_path="src/example.js",
    )

    chunks = service.chunk_document(
        document, "javascript", "source"
    )

    assert len(chunks) == 1
    assert chunks[0].chunk_type == "text"
    assert chunks[0].language == "javascript"

def test_empty_document(service, make_document):
    document = make_document("")

    chunks = service.chunk_document(
        document, "python", "source"
    )

    assert chunks == []

def test_whitespace_document(service, make_document):
    document = make_document("  \n\n  ")

    chunks = service.chunk_document(
        document, "python", "source"
    )

    assert chunks == []

def test_chunk_splitting(make_document):
    service = CodeChunkingService(max_chunk_chars=25)

    document = make_document(
        "line_one\n"
        "line_two\n"
        "line_three\n"
        "line_four\n"
    )

    chunks = service.chunk_document(
        document, "text", "documentation"
    )

    assert len(chunks) > 1
    assert chunks[0].start_line == 1
    assert chunks[-1].end_line == 4

    assert "".join(
        chunk.content for chunk in chunks
    ) == document.content

def test_deterministic_chunk_ids(service, make_document):
    document = make_document(
        "def greet():\n"
        "    return 'hello'\n"
    )

    first = service.chunk_document(
        document, "python", "source"
    )

    second = service.chunk_document(
        document, "python", "source"
    )

    assert first[0].chunk_id == second[0].chunk_id

def test_different_content_changes_id(service, make_document):
    first_document = make_document(
        "def greet():\n"
        "    return 'hello'\n"
    )

    second_document = make_document(
        "def greet():\n"
        "    return 'goodbye'\n"
    )

    first = service.chunk_document(
        first_document, "python", "source"
    )

    second = service.chunk_document(
        second_document, "python", "source"
    )

    assert first[0].chunk_id != second[0].chunk_id

def test_repository_metadata_preserved(service, make_document):
    document = make_document(
        "def example():\n"
        "    pass\n"
    )

    chunks = service.chunk_document(
        document, "python", "source"
    )

    chunk = chunks[0]

    assert chunk.repository == "test-repo"
    assert chunk.branch == "main"
    assert chunk.file_path == "src/example.py"
    assert chunk.language == "python"
    assert chunk.file_type == "source"

@pytest.mark.parametrize("size", [0, -1, -100])
def test_invalid_chunk_size(size):
    with pytest.raises(ValueError):
        CodeChunkingService(max_chunk_chars=size)

def test_python_without_symbols(service, make_document):
    document = make_document(
        "import os\n"
        "VERSION = '1.0'\n"
    )

    chunks = service.chunk_document(
        document, "python", "source"
    )

    assert len(chunks) == 1
    assert chunks[0].chunk_type == "text"

def test_module_imports_and_constants(service, make_document):
    document = make_document(
        "import os\n"
        "MAX_RETRIES = 3\n"
        "\n"
        "def connect():\n"
        "    return os.getcwd()\n"
    )

    chunks = service.chunk_document(
        document, "python", "source"
    )

    assert len(chunks) == 2

    assert chunks[0].chunk_type == "module"
    assert chunks[0].start_line == 1
    assert chunks[0].end_line == 3
    assert "import os" in chunks[0].content
    assert "MAX_RETRIES = 3" in chunks[0].content

    assert chunks[1].chunk_type == "function"
    assert chunks[1].symbol_name == "connect"
    assert chunks[1].start_line == 4

def test_module_code_between_functions(service, make_document):
    document = make_document(
        "def first():\n"
        "    pass\n"
        "\n"
        "VALUE = 42\n"
        "\n"
        "def second():\n"
        "    pass\n"
    )

    chunks = service.chunk_document(
        document, "python", "source"
    )

    assert len(chunks) == 3
    assert chunks[0].symbol_name == "first"
    assert chunks[1].chunk_type == "module"
    assert "VALUE = 42" in chunks[1].content
    assert chunks[2].symbol_name == "second"

def test_module_code_after_function(service, make_document):
    document = make_document(
        "def main():\n"
        "    pass\n"
        "\n"
        "main()\n"
    )

    chunks = service.chunk_document(
        document, "python", "source"
    )

    assert len(chunks) == 2
    assert chunks[1].chunk_type == "module"
    assert chunks[1].start_line == 3
    assert chunks[1].end_line == 4
    assert "main()" in chunks[1].content

def test_module_before_decorated_class(service, make_document):
    document = make_document(
        "import os\n"
        "\n"
        "@register\n"
        "class Client:\n"
        "    def fetch(self):\n"
        "        pass\n"
    )

    chunks = service.chunk_document(
        document, "python", "source"
    )

    assert len(chunks) == 3
    assert chunks[0].chunk_type == "module"
    assert chunks[1].chunk_type == "class"
    assert chunks[1].start_line == 3
    assert chunks[2].chunk_type == "method"
    assert chunks[2].parent_symbol == "Client"