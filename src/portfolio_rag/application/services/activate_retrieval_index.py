"""Activate a complete retrieval index or restore a previous one."""

from datetime import datetime

from portfolio_rag.application.retrieval import RetrievalRepository


class ActivateRetrievalIndexService:
    """Switch the active pointer to an operator-selected build."""

    def __init__(self, repository: RetrievalRepository) -> None:
        """Bind the repository that owns the active index pointer.

        Args:
            repository:
                Store for complete builds and the active pointer.
        """
        self._repository: RetrievalRepository = repository

    async def execute(self, index_id: str) -> datetime:
        """Activate the given build.

        Args:
            index_id:
                Identifier of a complete index verified by the operator.

        Returns:
            Activation time in UTC.

        Raises:
            ValueError:
                The requested build does not exist.
        """
        return await self._repository.activate(index_id)
