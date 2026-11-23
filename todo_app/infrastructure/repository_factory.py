# https://github.com/PacktPublishing/Clean-Architecture-with-Python
# SPDX-License-Identifier: MIT
# MIT License
# Copyright (c) 2024 Packt
# Copyright (c) 2026 Noda Hiroyuki
"""リポジトリファクトリ."""

from typing import TYPE_CHECKING

from todo_app.infrastructure.config import Config, RepositoryType
from todo_app.infrastructure.persistence.memory import (
    InMemoryProjectRepository,
    InMemoryTaskRepository,
)

if TYPE_CHECKING:
    from todo_app.application.repositories.project_repository import ProjectRepository
    from todo_app.application.repositories.task_repository import TaskRepository


def create_repositories() -> tuple[TaskRepository, ProjectRepository]:
    """Task and project repository を作成.

    Returns:
        tuple[TaskRepository, ProjectRepository]:
            作成されたタスクとプロジェクトのリポジトリ

    Raises:
        NotImplementedError: ファイルリポジトリが未実装の場合
        ValueError: 無効なリポジトリタイプの場合

    """
    repo_type = Config.get_repository_type()

    if repo_type == RepositoryType.FILE:
        msg = "File repository is not implemented yet."
        raise NotImplementedError(msg)
    if repo_type == RepositoryType.MEMORY:
        task_repo = InMemoryTaskRepository()
        project_repo = InMemoryProjectRepository()
        project_repo.set_task_repository(task_repo)
        return task_repo, project_repo
    value_error_msg = f"Invalid repository type: {repo_type}"
    raise ValueError(value_error_msg)
