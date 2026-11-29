# https://github.com/PacktPublishing/Clean-Architecture-with-Python
# SPDX-License-Identifier: MIT
# MIT License
# Copyright (c) 2024 Packt
# Copyright (c) 2026 Noda Hiroyuki
"""ファイルベースのタスクリポジトリ実装."""

import json
import logging
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING, Any
from uuid import UUID

from todo_app.application.repositories.project_repository import ProjectRepository
from todo_app.application.repositories.task_repository import TaskRepository
from todo_app.domain.entities.project import Project
from todo_app.domain.entities.task import Task
from todo_app.domain.exceptions import (
    InboxNotFoundError,
    ProjectNotFoundError,
    TaskNotFoundError,
)
from todo_app.domain.value_object import (
    Deadline,
    Priority,
    ProjectStatus,
    ProjectType,
    TaskStatus,
)

if TYPE_CHECKING:
    from collections.abc import Sequence
    from pathlib import Path

logger = logging.getLogger(__name__)


class JsonEncoder(json.JSONEncoder):
    """JSONエンコーダクラス."""

    def default(self, o: object) -> object:
        """オブジェクトをJSONに変換可能な形式に変換する."""
        if isinstance(o, UUID):
            return str(o)
        if isinstance(o, datetime):
            return o.isoformat()
        if isinstance(o, (TaskStatus, ProjectStatus, Priority)):
            return o.name
        return super().default(o)


class FileTaskRepository(TaskRepository):
    """ファイルベースのタスクリポジトリクラス."""

    def __init__(self, data_directory: Path) -> None:
        """コンストラクタ."""
        self.task_file = data_directory / "tasks.json"
        self._ensure_file_exists()

    def _ensure_file_exists(self) -> None:
        if not self.task_file.exists():
            self.task_file.write_text("[]")

    def _load_tasks(self) -> list[dict[str, Any]]:
        return json.loads(self.task_file.read_text())

    def _save_tasks(self, tasks: list[dict[str, Any]]) -> None:
        self.task_file.write_text(json.dumps(tasks, indent=2, cls=JsonEncoder))

    def _task_to_dict(self, task: Task) -> dict[str, Any]:
        return {
            "id": task.id,
            "title": task.title,
            "description": task.description,
            "project_id": task.project_id,
            "due_date": task.due_date.due_date if task.due_date else None,
            "priority": task.priority.name,
            "status": task.status.name,
            "completed_at": task.completed_at,
            "completion_notes": task.completion_notes,
        }

    def _dict_to_task(self, data: dict[str, Any]) -> Task:
        task = Task(
            title=data["title"],
            description=data["description"],
            project_id=UUID(data["project_id"]),
            priority=Priority[data["priority"]],
        )

        if data["due_date"]:
            task.due_date = Deadline(datetime.fromisoformat(data["due_date"]))
        if data["completed_at"]:
            task.completed_at = datetime.fromisoformat(data["completed_at"])
        task.completion_notes = data["completion_notes"]
        task.id = UUID(data["id"])

        return task

    def get(self, task_id: UUID) -> Task:
        """指定されたIDのタスクを取得する.

        Args:
            task_id (UUID): 取得するタスクのID.

        Returns:
            Task: 指定されたIDのタスク.

        Raises:
            TaskNotFoundError: 指定されたIDのタスクが存在しない場合.

        """
        tasks = self._load_tasks()
        for task_data in tasks:
            if UUID(task_data["id"]) == task_id:
                return self._dict_to_task(task_data)
        raise TaskNotFoundError(task_id)

    def save(self, task: Task) -> None:
        """タスクを保存する.

        Args:
            task (Task): 保存するタスク.

        """
        tasks = self._load_tasks()
        update = False
        for i, task_data in enumerate(tasks):
            if UUID(task_data["id"]) == task.id:
                tasks[i] = self._task_to_dict(task)
                update = True
                break

        if not update:
            tasks.append(self._task_to_dict(task))

        self._save_tasks(tasks)

    def delete(self, task_id: UUID) -> None:
        """指定されたIDのタスクを削除する.

        Args:
            task_id (UUID): 削除するタスクのID.

        """
        tasks = self._load_tasks()
        tasks = [task for task in tasks if UUID(task["id"]) != task_id]
        self._save_tasks(tasks)

    def find_by_project(self, project_id: UUID) -> Sequence[Task]:
        """指定されたプロジェクトIDのタスクを取得する.

        Args:
            project_id (UUID): 取得するタスクのプロジェクトID.

        Returns:
            Sequence[Task]: 指定されたプロジェクトIDのタスク一覧.

        """
        tasks = self._load_tasks()
        return [
            self._dict_to_task(task_data)
            for task_data in tasks
            if UUID(task_data["project_id"]) == project_id
        ]

    def get_active_tasks(self) -> Sequence[Task]:
        """完了していないタスクを取得する.

        Returns:
            Sequence[Task]: 完了していないタスク一覧.

        """
        tasks = self._load_tasks()
        return [
            self._dict_to_task(task_data)
            for task_data in tasks
            if task_data["status"] != TaskStatus.DONE.name
        ]


class FileProjectRepository(ProjectRepository):
    """JSONファイルベースのプロジェクトリポジトリ."""

    def __init__(self, data_directory: Path, task_repository: TaskRepository) -> None:
        """初期化処理.

        Args:
            data_directory (Path): データディレクトリのパス.
            task_repository (TaskRepository): タスクリポジトリ.

        """
        self.projects_file = data_directory / "projects.json"
        self._ensure_file_exists()
        self._task_repository = task_repository
        inbox = self._fetch_inbox()
        if not inbox:
            inbox = Project.create_inbox()
            self.save(inbox)

    def _ensure_file_exists(self) -> None:
        if not self.projects_file.exists():
            self.projects_file.write_text("[]")

    def _load_projects(self) -> list[dict[str, Any]]:
        return json.loads(self.projects_file.read_text())

    def _save_projects(self, projects: list[dict[str, Any]]) -> None:
        self.projects_file.write_text(json.dumps(projects, indent=2, cls=JsonEncoder))

    def _project_to_dict(self, project: Project) -> dict[str, Any]:
        return {
            "id": project.id,
            "name": project.name,
            "description": project.description,
            "project_type": project.project_type.name,
            "status": project.status.name,
            "completed_at": project.completed_at,
            "completion_notes": project.completion_notes,
        }

    def _dict_to_project(self, data: dict[str, Any]) -> Project:
        if data.get("project_type") == ProjectType.INBOX.name:
            project = Project.create_inbox()
        else:
            project = Project(name=data["name"], description=data["description"])

        project.status = ProjectStatus[data["status"]]
        if data["completed_at"]:
            project.completed_at = datetime.fromisoformat(data["completed_at"])
        project.completion_notes = data["completion_notes"]

        project.id = UUID(data["id"])

        return project

    def get(self, project_id: UUID) -> Project:
        """指定されたIDのプロジェクトを取得する.

        Args:
            project_id (UUID): プロジェクトID.

        Returns:
            Project: 取得したプロジェクト.

        Raises:
            ProjectNotFoundError: プロジェクトが存在しない場合.

        """
        projects = self._load_projects()
        for project_data in projects:
            if UUID(project_data["id"]) == project_id:
                project = self._dict_to_project(project_data)

                if self._task_repository:
                    self._load_project_tasks(project)
                return project
        raise ProjectNotFoundError(project_id)

    def get_all(self) -> list[Project]:
        """すべてのプロジェクトを取得する.

        Returns:
            list[Project]: 取得したプロジェクトのリスト.

        """
        projects = [self._dict_to_project(p) for p in self._load_projects()]
        if self._task_repository:
            for project in projects:
                self._load_project_tasks(project)
        return projects

    def save(self, project: Project) -> None:
        """プロジェクトを保存する.

        Args:
            project (Project): 保存するプロジェクト.

        """
        projects = self._load_projects()

        updated = False
        for i, project_data in enumerate(projects):
            if UUID(project_data["id"]) == project.id:
                projects[i] = self._project_to_dict(project)
                updated = True
                break

        if not updated:
            projects.append(self._project_to_dict(project))

        self._save_projects(projects)

        for task in project.tasks:
            self._task_repository.save(task)

    def delete(self, project_id: UUID) -> None:
        """プロジェクトを削除する.

        Args:
            project_id (UUID): 削除するプロジェクトのID.

        """
        for task in self._task_repository.find_by_project(project_id):
            self._task_repository.delete(task.id)

        projects = self._load_projects()
        projects = [
            project for project in projects if UUID(project["id"]) != project_id
        ]
        self._save_projects(projects)

    def _fetch_inbox(self) -> Project | None:
        projects = self._load_projects()
        for project_data in projects:
            if project_data.get("project_type") == ProjectType.INBOX.name:
                return self._dict_to_project(project_data)
        return None

    def get_inbox(self) -> Project:
        """INBOXプロジェクトを取得する.

        Returns:
            Project: 取得したINBOXプロジェクト.

        Raises:
            InboxNotFoundError: INBOXプロジェクトが存在しない場合.

        """
        inbox = self._fetch_inbox()
        if not inbox:
            msg = "Inboxプロジェクトが見つかりません"
            raise InboxNotFoundError(msg)
        return inbox

    def _load_project_tasks(self, project: Project) -> None:
        try:
            project._tasks.clear()  # noqa: SLF001 #あとで修正する

            tasks = self._task_repository.find_by_project(project.id)

            for task in tasks:
                project._tasks[task.id] = task  # noqa: SLF001 #あとで修正する
        except Exception:
            logger.exception("Error loading tasks for project %s", project.id)
