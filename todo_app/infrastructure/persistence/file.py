# https://github.com/PacktPublishing/Clean-Architecture-with-Python
# SPDX-License-Identifier: MIT
# MIT License
# Copyright (c) 2024 Packt
# Copyright (c) 2026 Noda Hiroyuki
"""ファイルベースのタスクリポジトリ実装."""

import json
from datetime import datetime
from typing import TYPE_CHECKING, Any
from uuid import UUID

from todo_app.application.repositories.task_repository import TaskRepository
from todo_app.domain.entities.task import Task
from todo_app.domain.exceptions import TaskNotFoundError
from todo_app.domain.value_object import Deadline, Priority, ProjectStatus, TaskStatus

if TYPE_CHECKING:
    from collections.abc import Sequence
    from pathlib import Path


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

    def __init__(self, data_dir: Path) -> None:
        """コンストラクタ."""
        self.task_file = data_dir / "tasks.json"
        self.tasks = []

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
