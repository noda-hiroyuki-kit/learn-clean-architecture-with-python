# https://github.com/PacktPublishing/Clean-Architecture-with-Python
# SPDX-License-Identifier: MIT
# MIT License
# Copyright (c) 2024 Packt
# Copyright (c) 2026 Noda Hiroyuki.
"""CLI用のプレゼンター."""

import datetime as dt
from typing import TYPE_CHECKING

from todo_app.domain.value_object import Priority, TaskStatus
from todo_app.interfaces.presenters.base import ProjectPresenter, TaskPresenter
from todo_app.interfaces.view_models.base import ErrorViewModel
from todo_app.interfaces.view_models.project_vm import (
    ProjectCompletionViewModel,
    ProjectViewModel,
)
from todo_app.interfaces.view_models.task_vm import TaskViewModel

if TYPE_CHECKING:
    from todo_app.application.dtos.project_dto import (
        CompleteProjectResponse,
        ProjectResponse,
    )
    from todo_app.application.dtos.task_dto import TaskResponse


class CliTaskPresenter(TaskPresenter):
    """CLI用実装タスクプレゼンタークラス."""

    def present_task(self, task_response: TaskResponse) -> TaskViewModel:
        """CLI用にタスクをフォーマット."""
        return TaskViewModel(
            id=task_response.id,
            title=task_response.title,
            description=task_response.description,
            status_display=f"[{task_response.status.value}]",
            priority_display=self._format_priority(task_response.priority),
            due_date_display=self._format_due_date(task_response.due_date),
            project_display=(
                f"プロジェクト: {task_response.project_id}"
                if task_response.project_id
                else ""
            ),
            completion_info=self._format_completion_info(
                task_response.completion_date, task_response.completion_notes
            ),
        )

    def _format_due_date(self, due_date: dt.datetime | None) -> str:
        """CLI用に期限日をフォーマット, 期限切れの場合は表示."""
        if not due_date:
            return "期限なし"

        is_overdue = due_date < dt.datetime.now(dt.UTC)
        date_str = due_date.strftime("%Y-%m-%d")
        return f"期限切れ - 締切: {date_str}" if is_overdue else f"締切: {date_str}"

    def _format_completion_info(
        self, completion_date: dt.datetime | None, completion_notes: str | None
    ) -> str:
        """CLI用に完了情報をフォーマット, メモがあれば含める."""
        if not completion_date:
            return "未完了"

        base_info = f"完了日: {completion_date.strftime('%Y-%m-%d %H:%M')}"
        if completion_notes:
            return f"{base_info} - {completion_notes}"
        return base_info

    def _format_priority(self, priority: Priority) -> str:
        """CLI用に優先度をフォーマット."""
        display_map = {
            Priority.LOW: "低",
            Priority.MEDIUM: "中",
            Priority.HIGH: "高",
        }
        return display_map[priority]

    def present_error(self, error_msg: str, code: str | None = None) -> ErrorViewModel:
        """CLI表示用にエラーをフォーマット."""
        return ErrorViewModel(message=error_msg, code=code)


class CliProjectPresenter(ProjectPresenter):
    """CLI用実装プロジェクトプレゼンタークラス."""

    def __init__(self) -> None:
        """CLI project presenterの初期化."""
        self.task_presenter = CliTaskPresenter()

    def present_project(self, project_response: ProjectResponse) -> ProjectViewModel:
        """CLI用にプロジェクトをフォーマットする."""
        # Convert tasks to view models
        task_vms = [
            self.task_presenter.present_task(task) for task in project_response.tasks
        ]

        # Count completed tasks
        completed = sum(
            1 for task in project_response.tasks if task.status == TaskStatus.DONE
        )

        return ProjectViewModel(
            id=str(project_response.id),
            name=project_response.name,
            description=project_response.description,
            project_type=project_response.project_type.value,
            status_display=f"[{project_response.status.name}]",
            task_count=len(project_response.tasks),
            completed_task_count=completed,
            completion_info=self._format_completion_info(
                project_response.completion_date
            ),
            tasks=task_vms,
        )

    def present_completion(
        self, completion_response: CompleteProjectResponse
    ) -> ProjectCompletionViewModel:
        """CLI用にプロジェクト完了をフォーマットする."""
        return ProjectCompletionViewModel(
            project_id=str(completion_response.id),
            completion_notes=completion_response.completion_notes,
        )

    def present_error(self, error_msg: str, code: str | None = None) -> ErrorViewModel:
        """CLI用にエラーをフォーマットする."""
        return ErrorViewModel(message=error_msg, code=code)

    def _format_completion_info(self, completion_date: dt.datetime | None) -> str:
        """CLI用に完了情報をフォーマットする."""
        if completion_date:
            return f"完了日: {completion_date.strftime('%Y-%m-%d %H:%M')}"
        return "未完了"
