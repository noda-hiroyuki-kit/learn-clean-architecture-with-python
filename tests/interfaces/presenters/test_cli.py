# MIT License
# Copyright (c) 2026 Noda Hiroyuki.
"""CLIプレゼンターのテスト."""

import datetime as dt
from dataclasses import replace

import pytest

from todo_app.application.dtos.project_dto import (
    CompleteProjectResponse,
    ProjectResponse,
)
from todo_app.application.dtos.task_dto import TaskResponse
from todo_app.domain.entities.project import Project
from todo_app.domain.value_object import (
    Priority,
    ProjectStatus,
    ProjectType,
    TaskStatus,
)
from todo_app.interfaces.presenters.cli import CliProjectPresenter, CliTaskPresenter
from todo_app.interfaces.view_models.base import ErrorViewModel
from todo_app.interfaces.view_models.project_vm import (
    ProjectCompletionViewModel,
    ProjectViewModel,
)
from todo_app.interfaces.view_models.task_vm import TaskViewModel


@pytest.fixture
def task_response() -> TaskResponse:
    """基本的なタスクレスポンスを生成する."""
    return TaskResponse(
        id="task-id",
        title="タスク",
        description="説明",
        status=TaskStatus.TODO,
        priority=Priority.MEDIUM,
        project_id="project-id",
    )


class TestCliTaskPresenter:
    """タスクの表示内容を検証する."""

    def test基本情報と未設定項目を表示する(self, task_response: TaskResponse) -> None:
        """未設定項目を含むタスクの表示モデルを作成する."""
        result = CliTaskPresenter().present_task(task_response)

        assert result == TaskViewModel(
            id="task-id",
            title="タスク",
            description="説明",
            status_display="[TODO]",
            priority_display="中",
            due_date_display="期限なし",
            project_display="プロジェクト: project-id",
            completion_info="未完了",
        )

    @pytest.mark.parametrize(
        ("priority", "expected"),
        [(Priority.LOW, "低"), (Priority.MEDIUM, "中"), (Priority.HIGH, "高")],
    )
    def test優先度を表示する(
        self, task_response: TaskResponse, priority: Priority, expected: str
    ) -> None:
        """各優先度を日本語で表示する."""
        response = replace(task_response, priority=priority)

        assert CliTaskPresenter().present_task(response).priority_display == expected

    @pytest.mark.parametrize(
        ("days", "prefix"),
        [(-2, "期限切れ - 締切: "), (2, "締切: ")],
    )
    def test期限を表示する(
        self, task_response: TaskResponse, days: int, prefix: str
    ) -> None:
        """期限切れかどうかに応じた期限表示を作成する."""
        due_date = dt.datetime.now(dt.UTC) + dt.timedelta(days=days)
        response = replace(task_response, due_date=due_date)

        assert CliTaskPresenter().present_task(response).due_date_display == (
            f"{prefix}{due_date:%Y-%m-%d}"
        )

    def testプロジェクトidを表示する(self, task_response: TaskResponse) -> None:
        """関連するプロジェクトのIDを表示する."""
        response = replace(task_response, project_id="project-id")

        assert CliTaskPresenter().present_task(response).project_display == (
            "プロジェクト: project-id"
        )

    def test進行状態を表示する(self, task_response: TaskResponse) -> None:
        """タスクの進行状態を表示する."""
        response = replace(task_response, status=TaskStatus.IN_PROGRESS)

        assert CliTaskPresenter().present_task(response).status_display == (
            "[IN_PROGRESS]"
        )

    @pytest.mark.parametrize(
        ("notes", "expected"),
        [
            (None, "完了日: 2026-03-04 05:06"),
            ("", "完了日: 2026-03-04 05:06"),
            ("確認済み", "完了日: 2026-03-04 05:06 - 確認済み"),
        ],
    )
    def test完了日時とメモを表示する(
        self, task_response: TaskResponse, notes: str | None, expected: str
    ) -> None:
        """完了日時とメモの有無に応じた表示を作成する."""
        response = replace(
            task_response,
            status=TaskStatus.DONE,
            completion_date=dt.datetime(2026, 3, 4, 5, 6, tzinfo=dt.UTC),
            completion_notes=notes,
        )

        assert CliTaskPresenter().present_task(response).completion_info == expected

    def test完了日時がない場合はメモがあっても未完了と表示する(
        self, task_response: TaskResponse
    ) -> None:
        """完了日時がないタスクは未完了として表示する."""
        response = replace(task_response, completion_notes="メモ")

        assert CliTaskPresenter().present_task(response).completion_info == "未完了"


class TestCliProjectPresenter:
    """プロジェクトの表示内容を検証する."""

    @pytest.mark.parametrize("project_type", list(ProjectType))
    def testプロジェクト種別を表示モデルに引き継ぐ(
        self, project_type: ProjectType
    ) -> None:
        """エンティティのプロジェクト種別を文字列として引き継ぐ."""
        project = Project(name="プロジェクト", project_type=project_type)
        response = ProjectResponse.from_entity(project)

        assert CliProjectPresenter().present_project(response).project_type == (
            project_type.value
        )

    def testタスクを含むプロジェクトを表示する(
        self, task_response: TaskResponse
    ) -> None:
        """関連タスクを変換し、完了数を含む表示モデルを作成する."""
        done_task = replace(task_response, id="done-id", status=TaskStatus.DONE)
        response = ProjectResponse(
            id="project-id",
            name="プロジェクト",
            description="説明",
            project_type=ProjectType.REGULAR,
            status=ProjectStatus.ACTIVE,
            completion_date=None,
            tasks=[task_response, done_task],
        )
        task_view = TaskViewModel(
            id="task-id",
            title="タスク",
            description="説明",
            status_display="[TODO]",
            priority_display="中",
            due_date_display="期限なし",
            project_display="プロジェクト: project-id",
            completion_info="未完了",
        )
        expected = ProjectViewModel(
            id="project-id",
            name="プロジェクト",
            description="説明",
            project_type="REGULAR",
            status_display="[ACTIVE]",
            task_count=2,
            completed_task_count=1,
            completion_info="未完了",
            tasks=[
                task_view,
                replace(task_view, id="done-id", status_display="[DONE]"),
            ],
        )

        assert CliProjectPresenter().present_project(response) == expected

    def test完了したプロジェクトの日時を表示する(self) -> None:
        """完了日時を持つプロジェクトの表示を作成する."""
        response = ProjectResponse(
            id="project-id",
            name="プロジェクト",
            description="説明",
            project_type=ProjectType.REGULAR,
            status=ProjectStatus.COMPLETED,
            completion_date=dt.datetime(2026, 3, 4, 5, 6, tzinfo=dt.UTC),
            tasks=[],
        )

        assert CliProjectPresenter().present_project(response) == ProjectViewModel(
            id="project-id",
            name="プロジェクト",
            description="説明",
            project_type="REGULAR",
            status_display="[COMPLETED]",
            task_count=0,
            completed_task_count=0,
            completion_info="完了日: 2026-03-04 05:06",
            tasks=[],
        )

    @pytest.mark.parametrize("notes", [None, "完了メモ"])
    def test完了結果を表示する(self, notes: str | None) -> None:
        """完了レスポンスからIDとメモを表示モデルに変換する."""
        response = CompleteProjectResponse(
            id="project-id",
            status=ProjectStatus.COMPLETED,
            completion_date=dt.datetime(2026, 3, 4, tzinfo=dt.UTC),
            task_count=2,
            completion_notes=notes,
        )

        assert CliProjectPresenter().present_completion(response) == (
            ProjectCompletionViewModel(project_id="project-id", completion_notes=notes)
        )


class TestPresentError:
    """各プレゼンターのエラー表示を検証する."""

    @pytest.mark.parametrize("presenter_type", [CliTaskPresenter, CliProjectPresenter])
    @pytest.mark.parametrize("code", [None, "VALIDATION_ERROR"])
    def testエラーメッセージとコードを表示する(
        self,
        presenter_type: type[CliTaskPresenter | CliProjectPresenter],
        code: str | None,
    ) -> None:
        """エラーメッセージと任意のコードを表示モデルに変換する."""
        result = presenter_type().present_error("エラー", code)

        assert result == ErrorViewModel(message="エラー", code=code)
