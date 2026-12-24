import ast
import hashlib
from pathlib import PurePosixPath

from app.models.chunk import CodeChunk
from app.models.repository import RepositoryDocument


class CodeChunkingService:

    def __init__(self, max_chunk_chars: int = 4000):
        if max_chunk_chars < 1:
            raise ValueError("max_chunk_chars must be positive")

        self.max_chunk_chars = max_chunk_chars

    def chunk_document(
        self,
        document: RepositoryDocument,
        language: str,
        file_type: str,
    ) -> list[CodeChunk]:

        if not document.content.strip():
            return []

        lines = document.content.splitlines(keepends=True)

        if language.lower() != "python":
            return self._fallback_chunks(
                document, language, file_type, lines
            )

        try:
            tree = ast.parse(document.content)
        except SyntaxError:
            return self._fallback_chunks(
                document, language, file_type, lines
            )

        chunks = []
        cursor = 0

        for node in tree.body:

            if not isinstance(
                node,
                (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef),
            ):
                continue

            start_line = node.lineno

            if node.decorator_list:
                start_line = min(
                    decorator.lineno
                    for decorator in node.decorator_list
                )

            # Capture module-level code before this symbol.
            module_lines = lines[cursor:start_line - 1]

            if any(line.strip() for line in module_lines):
                chunks.extend(
                    self._split_lines(
                        document,
                        language,
                        file_type,
                        module_lines,
                        cursor + 1,
                        "module",
                    )
                )

            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                chunks.extend(
                    self._symbol_chunks(
                        document,
                        language,
                        file_type,
                        lines,
                        node,
                        "function",
                        node.name,
                    )
                )

            elif isinstance(node, ast.ClassDef):
                chunks.extend(
                    self._symbol_chunks(
                        document,
                        language,
                        file_type,
                        lines,
                        node,
                        "class",
                        node.name,
                    )
                )

                for child in node.body:
                    if isinstance(
                        child,
                        (ast.FunctionDef, ast.AsyncFunctionDef),
                    ):
                        chunks.extend(
                            self._symbol_chunks(
                                document,
                                language,
                                file_type,
                                lines,
                                child,
                                "method",
                                child.name,
                                node.name,
                            )
                        )

            cursor = node.end_lineno or node.lineno

        # Capture module-level code after the last symbol.
        if cursor == 0:
            return self._fallback_chunks(
                document, language, file_type, lines
            )

        remaining_lines = lines[cursor:]

        if any(line.strip() for line in remaining_lines):
            chunks.extend(
                self._split_lines(
                    document,
                    language,
                    file_type,
                    remaining_lines,
                    cursor + 1,
                    "module",
                )
            )

        return chunks

    def _symbol_chunks(
        self,
        document,
        language,
        file_type,
        lines,
        node,
        chunk_type,
        symbol_name,
        parent_symbol=None,
    ):

        start_line = node.lineno

        if node.decorator_list:
            start_line = min(
                decorator.lineno
                for decorator in node.decorator_list
            )

        end_line = node.end_lineno or node.lineno

        return self._split_lines(
            document,
            language,
            file_type,
            lines[start_line - 1:end_line],
            start_line,
            chunk_type,
            symbol_name,
            parent_symbol,
        )

    def _fallback_chunks(
        self,
        document,
        language,
        file_type,
        lines,
    ):

        return self._split_lines(
            document,
            language,
            file_type,
            lines,
            1,
            "text",
        )

    def _split_lines(
        self,
        document,
        language,
        file_type,
        lines,
        start_line,
        chunk_type,
        symbol_name=None,
        parent_symbol=None,
    ):

        chunks = []
        buffer = []
        buffer_size = 0
        buffer_start = start_line

        for offset, line in enumerate(lines):

            current_line = start_line + offset

            if buffer and (
                buffer_size + len(line) > self.max_chunk_chars
            ):
                content = "".join(buffer)

                if content.strip():
                    chunks.append(
                        self._create_chunk(
                            document,
                            language,
                            file_type,
                            chunk_type,
                            symbol_name,
                            parent_symbol,
                            buffer_start,
                            current_line - 1,
                            content,
                        )
                    )

                buffer = []
                buffer_size = 0
                buffer_start = current_line

            buffer.append(line)
            buffer_size += len(line)

        if buffer:
            content = "".join(buffer)

            if content.strip():
                chunks.append(
                    self._create_chunk(
                        document,
                        language,
                        file_type,
                        chunk_type,
                        symbol_name,
                        parent_symbol,
                        buffer_start,
                        buffer_start + len(buffer) - 1,
                        content,
                    )
                )

        return chunks

    def _create_chunk(
        self,
        document,
        language,
        file_type,
        chunk_type,
        symbol_name,
        parent_symbol,
        start_line,
        end_line,
        content,
    ):

        identity = "|".join(
            [
                document.repository or "",
                document.branch or "",
                document.file_path,
                chunk_type,
                symbol_name or "",
                parent_symbol or "",
                str(start_line),
                str(end_line),
                content,
            ]
        )

        chunk_id = hashlib.sha256(
            identity.encode("utf-8")
        ).hexdigest()

        return CodeChunk(
            chunk_id=chunk_id,
            repository=document.repository,
            branch=document.branch,
            file_path=document.file_path,
            language=language,
            file_type=file_type,
            chunk_type=chunk_type,
            symbol_name=symbol_name,
            parent_symbol=parent_symbol,
            start_line=start_line,
            end_line=end_line,
            content=content,
        )