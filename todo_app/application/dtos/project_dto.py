# https://github.com/PacktPublishing/Clean-Architecture-with-Python
# SPDX-License-Identifier: MIT
# MIT License
# Copyright (c) 2024 Packt
# Copyright (c) 2026 Noda Hiroyuki.
"""アプリケーション層のための Project データ転送オブジェクト."""

from dataclasses import dataclass
from typing import TYPE_CHECKING, Self
from uuid import UUID

from todo_app.application.dtos.task_dto import TaskResponse
from todo_app.domain.exceptions import BusinessRuleViolationError, ValidationError

if TYPE_CHECKING:
    from collections.abc import Sequence
    from datetime import datetime

    from todo_app.domain.entities.project import Project
    from todo_app.domain.value_object import ProjectStatus, ProjectType


@dataclass(frozen=True)
class CreateProjectRequest:
    """プロジェクト作成リクエスト用のデータ構造."""

    name: str
    description: str = ""

    def to_execution_params(self) -> dict:
        """検証済みのリクエストデータをユースケース用のパラメータに変換."""
        return {
            "name": self.name.strip(),
            "description": self.description.strip(),
        }


@dataclass(frozen=True)
class CompleteProjectRequest:
    """プロジェクト完了リクエスト用のデータ構造."""

    project_id: str  # APIからの入力 (UUIDに変換される)
    completion_notes: str | None = None

    def __post_init__(self) -> None:
        """リクエストデータを検証."""
        if not self.project_id.strip():
            msg = "プロジェクト ID が必要です"
            raise ValidationError(msg)

    def to_execution_params(self) -> dict:
        """検証済みのリクエストデータをユースケース用のパラメータに変換."""
        return {
            "project_id": UUID(self.project_id),
            "completion_notes": self.completion_notes,
        }


@dataclass(frozen=True)
class ProjectResponse:
    """プロジェクトのレスポンス用のデータ構造."""

    id: str
    name: str
    description: str
    project_type: ProjectType
    status: ProjectStatus
    completion_date: datetime | None
    tasks: Sequence[TaskResponse]

    @classmethod
    def from_entity(cls, project: Project) -> Self:
        """ドメインエンティティからレスポンスを生成."""
        return cls(
            id=str(project.id),
            name=project.name,
            description=project.description,
            project_type=project.project_type,
            status=project.status,
            completion_date=project.completed_at or None,
            tasks=[TaskResponse.from_entity(t) for t in project.tasks],
        )


@dataclass(frozen=True)
class CompleteProjectResponse:
    """プロジェクト完了のレスポンス用のデータ構造."""

    id: str
    status: ProjectStatus
    completion_date: datetime
    task_count: int
    completion_notes: str | None

    @classmethod
    def from_entity(cls, project: Project) -> Self:
        """ドメインエンティティからレスポンスを生成."""
        if project.completed_at is None:
            msg = "プロジェクトの完了日が設定されていません"
            raise BusinessRuleViolationError(msg)
        return cls(
            id=str(project.id),
            status=project.status,
            completion_date=project.completed_at,
            task_count=len(project.tasks),
            completion_notes=project.completion_notes,
        )


@dataclass
class UpdateProjectRequest:
    """プロジェクト更新リクエスト用のデータ構造."""

    project_id: str
    name: str | None = None
    description: str | None = None

    def to_execution_params(self) -> dict:
        """検証済みのリクエストデータをユースケース用のパラメータに変換.

        Returns
        -------
        dict
            ユースケース用の実行パラメータ.

        """
        return {
            "project_id": UUID(self.project_id),
            "name": self.name,
            "description": self.description,
        }
