import re
from collections import defaultdict
from dataclasses import dataclass, field

from app.models.agent import AnswerType, AgentState


@dataclass
@dataclass
class CitationValidationResult:

    valid: bool

    valid_citations: list[str] = field(
        default_factory=list
    )

    invalid_citations: list[str] = field(
        default_factory=list
    )

    missing_citations: bool = False


class EvidenceValidator:

    CITATION_PATTERN = re.compile(
        r"\[([^\[\]\n]+?):L(\d+)(?:-L?(\d+))?\]"
    )

    SOURCE_TOOLS = {
        "search_repository",
        "find_function",
        "get_file",
        "get_dependencies",
    }

    def validate(
        self,
        answer: str,
        state: AgentState,
        answer_type: AnswerType | None = None,
    ) -> CitationValidationResult:

        evidence = self._collect_evidence(state)

        valid_citations = []
        invalid_citations = []

        for match in self.CITATION_PATTERN.finditer(answer):

            citation = match.group(0)
            file_path = match.group(1)
            start_line = int(match.group(2))
            end_line = int(match.group(3) or start_line)

            if self._is_valid_range(
                file_path,
                start_line,
                end_line,
                evidence,
            ):
                valid_citations.append(citation)

            else:
                invalid_citations.append(citation)

        missing_citations = (
            answer_type == AnswerType.REPOSITORY
            and not valid_citations
            and not invalid_citations
        )

        return CitationValidationResult(
            valid=(
                not invalid_citations
                and not missing_citations
            ),
            valid_citations=valid_citations,
            invalid_citations=invalid_citations,
            missing_citations=missing_citations,
        )

    def _collect_evidence(
        self,
        state: AgentState,
    ) -> dict[str, list[tuple[int, int]]]:

        evidence = defaultdict(list)

        for step in state.steps:

            observation = step.observation

            if observation is None:
                continue

            if not observation.success:
                continue

            if observation.tool_name not in self.SOURCE_TOOLS:
                continue

            result = observation.result

            if isinstance(result, dict):
                documents = [result]

            elif isinstance(result, list):
                documents = result

            else:
                continue

            for document in documents:

                if not isinstance(document, dict):
                    continue

                file_path = document.get("file_path")

                if not isinstance(file_path, str) or not file_path:
                    continue

                content = document.get("content")

                if not isinstance(content, str):
                    continue

                start_line = document.get("start_line")
                end_line = document.get("end_line")

                if (
                    start_line is None
                    and end_line is None
                    and observation.tool_name in {
                        "get_file",
                        "get_dependencies",
                    }
                ):
                    start_line = 1
                    end_line = len(content.splitlines())

                if (
                    type(start_line) is not int
                    or type(end_line) is not int
                    or start_line < 1
                    or end_line < start_line
                ):
                    continue

                evidence[file_path].append(
                    (start_line, end_line)
                )

        return dict(evidence)

    def _is_valid_range(
        self,
        file_path: str,
        start_line: int,
        end_line: int,
        evidence: dict[str, list[tuple[int, int]]],
    ) -> bool:

        if start_line < 1 or end_line < start_line:
            return False

        ranges = sorted(evidence.get(file_path, []))

        next_required = start_line

        for range_start, range_end in ranges:

            if range_end < next_required:
                continue

            if range_start > next_required:
                return False

            next_required = range_end + 1

            if next_required > end_line:
                return True

        return False