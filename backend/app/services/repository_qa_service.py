from app.llms.base import LLMProvider
from app.models.repository_qa import RepositoryQAResponse

from app.services.retrieval_service import RetrievalService
from app.services.context_service import (
    ContextConstructionService,
)
from app.services.prompt_service import (
    PromptConstructionService,
)


class RepositoryQAService:

    NO_CONTEXT_ANSWER = (
        "I could not find sufficient repository context "
        "to answer this question."
    )

    def __init__(
        self,
        retrieval_service: RetrievalService,
        context_service: ContextConstructionService,
        prompt_service: PromptConstructionService,
        llm_provider: LLMProvider,
    ):

        self.retrieval_service = retrieval_service
        self.context_service = context_service
        self.prompt_service = prompt_service
        self.llm_provider = llm_provider

    def answer_question(
        self,
        repository_id: str,
        question: str,
        top_k: int = 5,
    ) -> RepositoryQAResponse:

        if not repository_id.strip():
            raise ValueError(
                "Repository ID cannot be empty."
            )

        if not question.strip():
            raise ValueError(
                "Question cannot be empty."
            )

        if top_k < 1:
            raise ValueError(
                "top_k must be greater than zero."
            )

        repository_id = repository_id.strip()
        question = question.strip()

        # Step 1: Retrieve relevant chunks
        results = self.retrieval_service.retrieve(
            repository_id=repository_id,
            query=question,
            top_k=top_k,
        )

        # Step 2: Construct repository context
        context = self.context_service.build_context(
            repository_id=repository_id,
            results=results,
        )

        # Step 3: Avoid unnecessary LLM calls
        if (
            not context.context_text.strip()
            or not context.sources
        ):

            return RepositoryQAResponse(
                repository_id=repository_id,
                question=question,
                answer=self.NO_CONTEXT_ANSWER,
                sources=[],
                llm_response=None,
                retrieved_chunks=len(results),
                included_chunks=context.included_chunks,
                skipped_chunks=context.skipped_chunks,
                context_character_count=(
                    context.character_count
                ),
            )

        # Step 4: Construct the RAG prompt
        prompt = self.prompt_service.build_prompt(
            question=question,
            context=context,
        )

        # Step 5: Generate the answer
        llm_response = self.llm_provider.generate(
            prompt
        )

        # Step 6: Return structured response
        return RepositoryQAResponse(
            repository_id=repository_id,
            question=question,
            answer=llm_response.content,
            sources=context.sources,
            llm_response=llm_response,
            retrieved_chunks=len(results),
            included_chunks=context.included_chunks,
            skipped_chunks=context.skipped_chunks,
            context_character_count=(
                context.character_count
            ),
        )