# https://github.com/PacktPublishing/Clean-Architecture-with-Python
# SPDX-License-Identifier: MIT
# MIT License
# Copyright (c) 2024 Packt
# Copyright (c) 2026 Noda Hiroyuki
"""プロジェクトおよびタスクのin-memoryリポジトリ実装."""

from logging import getLogger
from typing import TYPE_CHECKING

from todo_app.application.repositories.project_repository import ProjectRepository
from todo_app.application.repositories.task_repository import TaskRepository
from todo_app.domain.entities.project import Project
from todo_app.domain.exceptions import ProjectNotFoundError, TaskNotFoundError
from todo_app.domain.value_object import ProjectType, TaskStatus

if TYPE_CHECKING:
    from collections.abc import Sequence
    from uuid import UUID

    from todo_app.domain.entities.task import Task

logger = getLogger(__name__)


class InMemoryTaskRepository(TaskRepository):
    """Task repositoryのin-memory実装."""

    def __init__(self) -> None:
        """InMemoryTaskRepositoryの初期化."""
        self._tasks: dict[UUID, Task] = {}

    def get(self, task_id: UUID) -> Task:
        """指定されたIDのタスクを取得.

        Args:
            task_id (UUID): 取得するタスクのID.

        Returns:
            Task: 取得したタスク.

        Raises:
            TaskNotFoundError: 指定されたIDのタスクが存在しない場合.

        """
        if task := self._tasks.get(task_id):
            return task
        raise TaskNotFoundError(task_id)

    def save(self, task: Task) -> None:
        """タスクを保存.

        Args:
            task (Task): 保存するタスク.

        """
        msg = f"Saving task {task.id} for project {task.project_id}"
        logger.debug(msg)
        self._tasks[task.id] = task

    def delete(self, task_id: UUID) -> None:
        """タスクを削除.

        Args:
            task_id (UUID): 削除するタスクのID.

        """
        self._tasks.pop(task_id, None)

    def find_by_project(self, project_id: UUID) -> Sequence[Task]:
        """指定されたプロジェクトに属するタスクを取得.

        Args:
            project_id (UUID): プロジェクトのID.

        Returns:
            Sequence[Task]: 取得したタスクのリスト.

        """
        return [task for task in self._tasks.values() if task.project_id == project_id]

    def get_active_tasks(self) -> Sequence[Task]:
        """未完了のタスクを取得.

        Returns:
            Sequence[Task]: 取得した未完了のタスクのリスト.

        """
        return [task for task in self._tasks.values() if task.status != TaskStatus.DONE]


class InMemoryProjectRepository(ProjectRepository):
    """Project repositoryのin-memory実装."""

    def __init__(self) -> None:
        """InMemoryProjectRepositoryの初期化."""
        self._projects: dict[UUID, Project] = {}
        self._task_repo: TaskRepository | None = None
        self._initialize_inbox()

    def _initialize_inbox(self) -> None:
        """INBOXプロジェクトを初期化."""
        inbox = self._fetch_inbox()
        if not inbox:
            inbox = Project.create_inbox()
            self.save(inbox)

    def _fetch_inbox(self) -> Project | None:
        """INBOXプロジェクトを取得.

        Returns:
            Project | None: INBOXプロジェクトが存在すれば返す、存在しなければNone.

        """
        return next(
            (
                project
                for project in self._projects.values()
                if project.project_type == ProjectType.INBOX
            ),
            None,
        )

    def set_task_repository(self, task_repo: TaskRepository) -> None:
        """Task repositoryを設定.

        Args:
            task_repo (TaskRepository): 設定するタスクリポジトリ.

        """
        self._task_repo = task_repo

    def _load_project_tasks(self, project: Project) -> None:
        """プロジェクトに関連するタスクをロード.

        Args:
            project (Project): タスクをロードするプロジェクト.

        """
        if not self._task_repo:
            return
        project.replace_tasks(self._task_repo.find_by_project(project.id))

    def get(self, project_id: UUID) -> Project:
        """指定されたIDのプロジェクトを取得.

        Args:
            project_id (UUID): プロジェクトのID.

        Returns:
            Project: 取得したプロジェクト.

        Raises:
            ProjectNotFoundError: 指定されたIDのプロジェクトが存在しない場合.

        """
        if project := self._projects.get(project_id):
            self._load_project_tasks(project)
            return project
        raise ProjectNotFoundError(project_id)

    def get_inbox(self) -> Project:
        """保存済みのINBOXを取得し、存在しなければ作成する.

        Returns
        -------
        Project
            INBOXプロジェクト.

        """
        for project in self._projects.values():
            if project.project_type is ProjectType.INBOX:
                return self.get(project.id)
        inbox = Project.create_inbox()
        self.save(inbox)
        return inbox

    def get_all(self) -> list[Project]:
        """全てのプロジェクトを取得.

        Returns:
            list[Project]: 取得したプロジェクトのリスト.

        """
        projects = list(self._projects.values())
        for project in projects:
            self._load_project_tasks(project)
        return projects

    def save(self, project: Project) -> None:
        """プロジェクトを保存.

        Args:
            project (Project): 保存するプロジェクト.

        """
        self._projects[project.id] = project

    def delete(self, project_id: UUID) -> None:
        """指定されたIDのプロジェクトを削除.

        Args:
            project_id (UUID): 削除するプロジェクトのID.

        """
        self._projects.pop(project_id, None)
