# https://github.com/PacktPublishing/Clean-Architecture-with-Python
# SPDX-License-Identifier: MIT
# MIT License
# Copyright (c) 2024 Packt
# Copyright (c) 2026 Noda Hiroyuki.
"""Taskに関連するユースケースを定義するモジュール."""

from copy import deepcopy
from dataclasses import dataclass
from typing import TYPE_CHECKING

from todo_app.application.common.result import Error, Result
from todo_app.application.dtos.operations import DeletionOutcome
from todo_app.application.dtos.task_dto import (
    CompleteTaskRequest,
    CreateTaskRequest,
    TaskResponse,
    UpdateTaskRequest,
)
from todo_app.domain.entities.task import Task
from todo_app.domain.exceptions import (
    BusinessRuleViolationError,
    ProjectNotFoundError,
    TaskNotFoundError,
    ValidationError,
)
from todo_app.domain.value_object import Priority

if TYPE_CHECKING:
    import datetime as dt
    from uuid import UUID

    from todo_app.application.dtos.task_dto import SetTaskPriorityRequest
    from todo_app.application.repositories.project_repository import ProjectRepository
    from todo_app.application.repositories.task_repository import TaskRepository
    from todo_app.application.service_ports.notifications import NotificationPort


def _get_completed_at(task: Task) -> dt.datetime:
    """完了済みTaskの完了時刻を取得する.

    Parameters
    ----------
    task : Task
        完了時刻を取得するTaskエンティティ.

    Returns
    -------
    dt.datetime
        Taskの完了時刻.

    Raises
    ------
    ValueError
        completed_atがNoneの場合.

    """
    if task.completed_at is None:
        msg = "完了したTaskにcompleted_atが設定されていません。"
        raise ValueError(msg)
    return task.completed_at


@dataclass
class CompleteTaskUseCase:
    """Taskを完了にし、関係者に通知するユースケース."""

    task_repository: TaskRepository
    notification_service: NotificationPort

    def execute(
        self,
        request: CompleteTaskRequest,
    ) -> Result:
        """taskを完了するユースケースを実行する."""
        try:
            params = request.to_execution_params()
            task = self.task_repository.get(params["task_id"])

            # 初期状態をスナップショットする
            task_snapshot = deepcopy(task)

            try:
                task.complete(notes=request.completion_notes)
                self.task_repository.save(task)
                self.notification_service.notify_task_completed(task)

                return Result.success(TaskResponse.from_entity(task))

            except ValidationError, BusinessRuleViolationError:
                # taskの状態を元に戻す
                self.task_repository.save(task_snapshot)
                raise  # 外のtryブロックで補足するために例外を再度あげる

        except TaskNotFoundError:
            return Result.failure(Error.not_found("Task", str(params["task_id"])))
        except ValidationError as e:
            return Result.failure(Error.validation_error(str(e)))
        except BusinessRuleViolationError as e:
            return Result.failure(Error.business_rule_violation(str(e)))


@dataclass
class CreateTaskUseCase:
    """新規Taskを作成するユースケース."""

    task_repository: TaskRepository
    project_repository: ProjectRepository

    def execute(self, request: CreateTaskRequest) -> Result:
        """Taskを作成するユースケースを実行する."""
        try:
            params = request.to_execution_params()
            project_id = params.get("project_id")
            if not project_id:
                project_id = self.project_repository.get_inbox().id
            else:
                self.project_repository.get(project_id)

            task = Task(
                title=params["title"],
                description=params["description"],
                project_id=project_id,
                due_date=params.get("due_date"),
                priority=params.get("priority", Priority.MEDIUM),
            )
            self.task_repository.save(task)
            return Result.success(TaskResponse.from_entity(task))

        except ProjectNotFoundError:
            return Result.failure(Error.not_found("Project", str(project_id)))
        except ValidationError as e:
            return Result.failure(Error.validation_error(str(e)))
        except BusinessRuleViolationError as e:
            return Result.failure(Error.business_rule_violation(str(e)))


@dataclass
class SetTaskPriorityUseCase:
    """Taskの優先度を設定するユースケース."""

    task_repository: TaskRepository
    notification_service: NotificationPort  # Depends on capability interface

    def execute(self, request: SetTaskPriorityRequest) -> Result:
        """Taskの優先度を設定するユースケースを実行する."""
        try:
            params = request.to_execution_params()

            task = self.task_repository.get(params["task_id"])
            task.priority = params["priority"]

            self.task_repository.save(task)

            if task.priority == Priority.HIGH:
                self.notification_service.notify_task_high_priority(task)

            return Result.success(TaskResponse.from_entity(task))
        except TaskNotFoundError:
            return Result.failure(Error.not_found("Task", str(params["task_id"])))
        except ValidationError as e:
            return Result.failure(Error.validation_error(str(e)))


@dataclass
class GetTaskUseCase:
    """Taskを取得するユースケース."""

    task_repository: TaskRepository

    def execute(self, task_id: UUID) -> Result[TaskResponse]:
        """Taskを取得するユースケースを実行する.

        Parameters
        ----------
        task_id : UUID
            取得するTaskのID.

        Returns
        -------
        Result[TaskResponse]
            取得結果を含むResultオブジェクト.

        """
        try:
            task = self.task_repository.get(task_id)
            return Result.success(TaskResponse.from_entity(task))
        except TaskNotFoundError:
            return Result.failure(Error.not_found("Task", str(task_id)))


@dataclass
class UpdateTaskUseCase:
    """Taskを更新するユースケース."""

    task_repository: TaskRepository
    notification_service: NotificationPort

    def execute(self, request: UpdateTaskRequest) -> Result[TaskResponse]:
        """Taskを更新するユースケースを実行する.

        Parameters
        ----------
        request : UpdateTaskRequest
            更新内容を含むリクエストデータ.

        Returns
        -------
        Result[TaskResponse]
            更新結果を含むResultオブジェクト.

        """
        try:
            params = request.to_execution_params()
            task = self.task_repository.get(params["task_id"])

            if params.get("title") is not None:
                task.title = params["title"]
            if params.get("description") is not None:
                task.description = params["description"]
            if params.get("status") is not None:
                task.status = params["status"]
            if params.get("priority") is not None:
                task.priority = params["priority"]
                if task.priority == Priority.HIGH:
                    self.notification_service.notify_task_high_priority(task)
            if "deadline" in params:
                task.due_date = params["deadline"]

            self.task_repository.save(task)
            return Result.success(TaskResponse.from_entity(task))

        except TaskNotFoundError:
            return Result.failure(Error.not_found("Task", str(params["task_id"])))
        except ValidationError as e:
            return Result.failure(Error.validation_error(str(e)))
        except BusinessRuleViolationError as e:
            return Result.failure(Error.business_rule_violation(str(e)))


@dataclass
class DeleteTaskUseCase:
    """Taskを削除するユースケース."""

    task_repository: TaskRepository

    def execute(self, task_id: UUID) -> Result[DeletionOutcome]:
        """Taskを削除するユースケースを実行する.

        Parameters
        ----------
        task_id : UUID
            削除するTaskのID.

        Returns
        -------
        Result[DeletionOutcome]
            削除結果を含むResultオブジェクト.

        """
        try:
            self.task_repository.get(task_id)
            self.task_repository.delete(task_id)
            return Result.success(DeletionOutcome(task_id))
        except TaskNotFoundError:
            return Result.failure(Error.not_found("Task", str(task_id)))
