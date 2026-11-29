# https://github.com/PacktPublishing/Clean-Architecture-with-Python
# SPDX-License-Identifier: MIT
# MIT License
# Copyright (c) 2024 Packt
# Copyright (c) 2026 Noda Hiroyuki
"""リポジトリファクトリ."""

from typing import TYPE_CHECKING

from todo_app.infrastructure.config import Config, RepositoryType
from todo_app.infrastructure.persistence.file import (
    FileProjectRepository,
    FileTaskRepository,
)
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
        ValueError: 無効なリポジトリタイプの場合

    """
    repository_type = Config.get_repository_type()

    if repository_type == RepositoryType.FILE:
        data_directory = Config.get_data_directory()
        task_repository = FileTaskRepository(data_directory)
        project_repository = FileProjectRepository(data_directory, task_repository)
        return task_repository, project_repository
    if repository_type == RepositoryType.MEMORY:
        task_repository = InMemoryTaskRepository()
        project_repository = InMemoryProjectRepository(task_repository)
        return task_repository, project_repository
    value_error_msg = f"Invalid repository type: {repository_type}"
    raise ValueError(value_error_msg)
