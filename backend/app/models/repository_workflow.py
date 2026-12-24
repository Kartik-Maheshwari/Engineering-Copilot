from pydantic import BaseModel

from app.models.indexing import RepositoryIndexingResult
from app.models.repository import RepositoryMetadata


class RepositoryWorkflowResult(BaseModel):

    repository: RepositoryMetadata

    indexing: RepositoryIndexingResult