from app.models.context import (
    ContextSource,
    RepositoryContext,
)
from app.models.vector_search import VectorSearchResult
from app.storage.base import RepositoryStorage
from app.models.chunk import CodeChunk


class ContextConstructionService:

    def __init__(
        self,
        storage: RepositoryStorage,
        max_characters: int = 16000,
    ):

        if max_characters < 1:
            raise ValueError(
                "max_characters must be greater than zero."
            )

        self.storage = storage
        self.max_characters = max_characters

    def build_context(
        self,
        repository_id: str,
        results: list[VectorSearchResult],
    ) -> RepositoryContext:

        if not repository_id.strip():
            raise ValueError(
                "Repository ID cannot be empty."
            )

        if not results:
            return RepositoryContext(
                repository_id=repository_id,
            )

        chunks = self.storage.list_chunks(
            repository_id
        )

        chunk_map = {
            chunk.chunk_id: chunk
            for chunk in chunks
        }

        sources: list[ContextSource] = []

        context_parts: list[str] = []

        seen_ids: set[str] = set()

        seen_content: set[str] = set()

        skipped_chunks = 0

        for result in results:

            chunk_id = result.embedding.chunk_id

            if chunk_id in seen_ids:
                skipped_chunks += 1
                continue

            seen_ids.add(chunk_id)

            chunk = chunk_map.get(chunk_id)

            if chunk is None:
                skipped_chunks += 1
                continue

            normalized_content = chunk.content.strip()

            if not normalized_content:
                skipped_chunks += 1
                continue

            if normalized_content in seen_content:
                skipped_chunks += 1
                continue

            source_id = f"S{len(sources) + 1}"

            section = self._format_chunk(
                source_id=source_id,
                chunk=chunk,
            )

            candidate = "\n\n".join(
                [*context_parts, section]
            )

            if len(candidate) > self.max_characters:
                skipped_chunks += 1
                continue

            context_parts.append(section)

            sources.append(
                ContextSource(
                    source_id=source_id,
                    chunk_id=chunk.chunk_id,
                    file_path=chunk.file_path,
                    start_line=chunk.start_line,
                    end_line=chunk.end_line,
                    language=chunk.language,
                    symbol_name=chunk.symbol_name,
                    score=result.score,
                )
            )

            seen_content.add(normalized_content)

        context_text = "\n\n".join(context_parts)

        return RepositoryContext(
            repository_id=repository_id,
            context_text=context_text,
            sources=sources,
            included_chunks=len(sources),
            skipped_chunks=skipped_chunks,
            character_count=len(context_text),
        )

    def _format_chunk(
        self,
        source_id: str,
        chunk: CodeChunk,
    ) -> str:

        return (
            f"[{source_id}]\n"
            f"File: {chunk.file_path}\n"
            f"Lines: {chunk.start_line}-{chunk.end_line}\n"
            f"Language: {chunk.language}\n"
            f"Symbol: {chunk.symbol_name or 'N/A'}\n"
            f"Content:\n"
            f"{chunk.content}\n"
            f"[/{source_id}]"
        )