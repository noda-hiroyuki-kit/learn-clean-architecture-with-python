# MIT License
# Copyright (c) 2026 Noda Hiroyuki.
"""Projectデータ転送オブジェクトのテスト."""

import datetime as dt
from dataclasses import FrozenInstanceError
from typing import TYPE_CHECKING
from uuid import UUID

import pytest

from todo_app.application.dtos.project_dto import (
    CompleteProjectRequest,
    CompleteProjectResponse,
    CreateProjectRequest,
    ProjectResponse,
)
from todo_app.application.dtos.task_dto import TaskResponse
from todo_app.domain.entities.project import Project
from todo_app.domain.entities.task import Task
from todo_app.domain.exceptions import BusinessRuleViolationError, ValidationError
from todo_app.domain.value_object import ProjectStatus, ProjectType

if TYPE_CHECKING:
    from typing import Any

PROJECT_ID = "12345678-1234-5678-1234-567812345678"


class TestCreateProjectRequest:
    """CreateProjectRequestのテスト."""

    class Test正しく生成される:
        """CreateProjectRequestが正しく生成される."""

        @pytest.fixture(scope="class")
        @classmethod
        def fixture_request(cls) -> CreateProjectRequest:
            """テスト用のCreateProjectRequestを生成する."""
            return CreateProjectRequest(
                name="プロジェクト名", description="プロジェクトの説明"
            )

        def test_nameが設定される(self, fixture_request: CreateProjectRequest) -> None:
            """nameが設定されることを確認する."""
            assert fixture_request.name == "プロジェクト名"

        def test_descriptionが設定される(
            self, fixture_request: CreateProjectRequest
        ) -> None:
            """descriptionが設定されることを確認する."""
            assert fixture_request.description == "プロジェクトの説明"

        def test_descriptionを省略すると空文字になる(self) -> None:
            """descriptionを省略すると空文字になることを確認する."""
            request = CreateProjectRequest(name="プロジェクト名")
            assert request.description == ""

        @pytest.mark.parametrize("field_name", ["name", "description"])
        def test_フィールドを変更できない(
            self, fixture_request: CreateProjectRequest, field_name: str
        ) -> None:
            """リクエストの各フィールドが変更できないことを確認する."""
            with pytest.raises(FrozenInstanceError, match=field_name):
                setattr(
                    fixture_request, field_name, getattr(fixture_request, field_name)
                )

    class TestToExecutionParamsでユースケース用のパラメータに変換できる:
        """to_execution_paramsで前後の空白を除去したパラメータに変換できる."""

        @pytest.mark.parametrize(
            ("name", "description", "expected"),
            [
                (
                    "プロジェクト名",
                    "プロジェクトの説明",
                    {"name": "プロジェクト名", "description": "プロジェクトの説明"},
                ),
                (
                    " \tプロジェクト 名\u3000",
                    "\n プロジェクトの 説明 \t",
                    {"name": "プロジェクト 名", "description": "プロジェクトの 説明"},
                ),
                ("プロジェクト名", "", {"name": "プロジェクト名", "description": ""}),
                (
                    "プロジェクト名",
                    " \t\n\u3000",
                    {"name": "プロジェクト名", "description": ""},
                ),
            ],
        )
        def test_前後の空白を除去したパラメータが返される(
            self, name: str, description: str, expected: dict[str, str]
        ) -> None:
            """内部の空白を保持し、前後の空白だけを除去して変換する."""
            request = CreateProjectRequest(name=name, description=description)
            assert request.to_execution_params() == expected

        def test_descriptionを省略して変換できる(self) -> None:
            """省略したdescriptionが空文字として変換されることを確認する."""
            request = CreateProjectRequest(name="プロジェクト名")
            assert request.to_execution_params() == {
                "name": "プロジェクト名",
                "description": "",
            }


class TestCompleteProjectRequest:
    """CompleteProjectRequestのテスト."""

    class Test正しく生成される:
        """CompleteProjectRequestが正しく生成される."""

        @pytest.fixture(scope="class")
        @classmethod
        def fixture_request(cls) -> CompleteProjectRequest:
            """テスト用のCompleteProjectRequestを生成するフィクスチャ."""
            return CompleteProjectRequest(
                project_id=PROJECT_ID, completion_notes="完了メモ"
            )

        def test_project_idが設定される(
            self, fixture_request: CompleteProjectRequest
        ) -> None:
            """project_idが設定されることを確認する."""
            assert fixture_request.project_id == PROJECT_ID

        def test_completion_notesが設定される(
            self, fixture_request: CompleteProjectRequest
        ) -> None:
            """completion_notesが設定されることを確認する."""
            assert fixture_request.completion_notes == "完了メモ"

        def test_completion_notesを省略するとnoneになる(self) -> None:
            """completion_notesを省略するとNoneになることを確認する."""
            request = CompleteProjectRequest(project_id=PROJECT_ID)
            assert request.completion_notes is None

    class Test検証エラーになる:
        """不正なリクエストデータの場合はValidationErrorが送出される."""

        def test_project_idが空文字の場合はvalidation_errorになる(self) -> None:
            """project_idが空文字の場合はValidationErrorになることを確認する."""
            with pytest.raises(ValidationError, match="プロジェクト ID が必要です"):
                CompleteProjectRequest(project_id="")

        def test_project_idが空白のみの場合はvalidation_errorになる(self) -> None:
            """project_idが空白のみの場合はValidationErrorになることを確認する."""
            with pytest.raises(ValidationError, match="プロジェクト ID が必要です"):
                CompleteProjectRequest(project_id="   ")

    class TestToExecutionParamsでユースケース用のパラメータに変換できる:
        """to_execution_paramsでユースケース用のパラメータに変換できる."""

        @pytest.fixture(scope="class")
        @classmethod
        def fixture_params(cls) -> dict[str, Any]:
            """to_execution_paramsの変換結果を返すフィクスチャ."""
            request = CompleteProjectRequest(
                project_id=PROJECT_ID, completion_notes="完了メモ"
            )
            return request.to_execution_params()

        def test_project_idがUUIDに変換される(
            self, fixture_params: dict[str, Any]
        ) -> None:
            """project_idがUUIDに変換されることを確認する."""
            assert fixture_params["project_id"] == UUID(PROJECT_ID)

        def test_completion_notesが設定される(
            self, fixture_params: dict[str, Any]
        ) -> None:
            """completion_notesが設定されることを確認する."""
            assert fixture_params["completion_notes"] == "完了メモ"

        def test_不正な形式のproject_idの場合はvalue_errorになる(self) -> None:
            """UUID形式でないproject_idの場合はValueErrorになることを確認する."""
            request = CompleteProjectRequest(project_id="not-a-uuid")
            with pytest.raises(
                ValueError, match="badly formed hexadecimal UUID string"
            ):
                request.to_execution_params()


class TestProjectResponse:
    """ProjectResponseのテスト."""

    class TestFromEntityでレスポンスに変換できる:
        """from_entityでプロジェクトをレスポンスに変換できる."""

        @pytest.fixture(scope="class")
        @classmethod
        def fixture_project(cls) -> Project:
            """タスクと完了日時を設定したプロジェクトを返す."""
            project = Project(
                name="テストプロジェクト", description="プロジェクトの説明"
            )
            project.id = UUID(PROJECT_ID)
            project.add_task(
                Task(project_id=UUID(int=0), title="タスク1", description="説明1")
            )
            project.add_task(
                Task(project_id=UUID(int=0), title="タスク2", description="説明2")
            )
            project.mark_completed(notes="完了メモ")
            project.completed_at = dt.datetime(
                2026, 11, 1, 10, 20, 30, 123456, tzinfo=dt.UTC
            )
            return project

        @pytest.fixture(scope="class")
        @classmethod
        def fixture_response(cls, fixture_project: Project) -> ProjectResponse:
            """テスト用プロジェクトから生成したレスポンスを返す."""
            return ProjectResponse.from_entity(fixture_project)

        def test_idが文字列に変換される(
            self, fixture_response: ProjectResponse
        ) -> None:
            """プロジェクトのUUIDが文字列に変換されることを確認する."""
            assert fixture_response.id == PROJECT_ID

        def test_nameが設定される(self, fixture_response: ProjectResponse) -> None:
            """プロジェクト名が設定されることを確認する."""
            assert fixture_response.name == "テストプロジェクト"

        def test_descriptionが設定される(
            self, fixture_response: ProjectResponse
        ) -> None:
            """プロジェクトの説明が設定されることを確認する."""
            assert fixture_response.description == "プロジェクトの説明"

        @pytest.mark.parametrize("project_type", list(ProjectType))
        def test_project_typeが列挙型のまま保持される(
            self, project_type: ProjectType
        ) -> None:
            """プロジェクト種別がレスポンスに保持されることを確認する."""
            project = Project(name="プロジェクト", project_type=project_type)
            assert ProjectResponse.from_entity(project).project_type is project_type

        def test_statusが列挙型のまま保持される(
            self, fixture_response: ProjectResponse
        ) -> None:
            """プロジェクトのstatusがProjectStatusのまま保持されることを確認する."""
            assert fixture_response.status is ProjectStatus.COMPLETED

        def test_completion_dateが日時のまま保持される(
            self, fixture_response: ProjectResponse
        ) -> None:
            """完了日時がタイムゾーンとマイクロ秒を含めて保持される."""
            assert fixture_response.completion_date == dt.datetime(
                2026, 11, 1, 10, 20, 30, 123456, tzinfo=dt.UTC
            )

        def test_tasksが追加順にtask_responseへ変換される(
            self, fixture_response: ProjectResponse, fixture_project: Project
        ) -> None:
            """全タスクが追加順を保持してTaskResponseに変換される."""
            assert fixture_response.tasks == [
                TaskResponse.from_entity(task) for task in fixture_project.tasks
            ]

        @pytest.mark.parametrize(
            "field_name",
            [
                "id",
                "name",
                "description",
                "project_type",
                "status",
                "completion_date",
                "tasks",
            ],
        )
        def test_フィールドを変更できない(
            self, fixture_response: ProjectResponse, field_name: str
        ) -> None:
            """レスポンスの各フィールドを再代入できないことを確認する."""
            with pytest.raises(FrozenInstanceError, match=field_name):
                setattr(
                    fixture_response, field_name, getattr(fixture_response, field_name)
                )

    class Test未完了でタスクのないプロジェクトを変換できる:
        """未完了で任意データのないプロジェクトも変換できる."""

        @pytest.fixture(scope="class")
        @classmethod
        def fixture_response(cls) -> ProjectResponse:
            """説明を省略した未完了プロジェクトのレスポンスを返す."""
            return ProjectResponse.from_entity(Project(name="未完了プロジェクト"))

        def test_statusがactiveになる(self, fixture_response: ProjectResponse) -> None:
            """未完了プロジェクトのstatusがACTIVEのenumであることを確認する."""
            assert fixture_response.status is ProjectStatus.ACTIVE

        def test_completion_dateがnoneになる(
            self, fixture_response: ProjectResponse
        ) -> None:
            """完了日時が未設定の場合はNoneになることを確認する."""
            assert fixture_response.completion_date is None

        def test_tasksが空リストになる(self, fixture_response: ProjectResponse) -> None:
            """タスクがない場合は空リストになることを確認する."""
            assert fixture_response.tasks == []

        def test_descriptionが空文字になる(
            self, fixture_response: ProjectResponse
        ) -> None:
            """省略した説明が空文字として保持されることを確認する."""
            assert fixture_response.description == ""


class TestCompleteProjectResponse:
    """CompleteProjectResponseのテスト."""

    class TestFromEntityでレスポンスに変換できる:
        """from_entityで完了済みプロジェクトをレスポンスに変換できる."""

        @pytest.fixture(scope="class")
        @classmethod
        def fixture_response(cls) -> CompleteProjectResponse:
            """完了日時とタスクを指定したプロジェクトのレスポンスを返すフィクスチャ."""
            project = Project(name="テストプロジェクト")
            project.id = UUID(PROJECT_ID)
            project.add_task(
                Task(project_id=UUID(int=0), title="タスク1", description="説明1")
            )
            project.add_task(
                Task(project_id=UUID(int=0), title="タスク2", description="説明2")
            )
            project.mark_completed(notes="完了メモ")
            project.completed_at = dt.datetime(
                2026, 1, 2, 3, 4, 5, 123456, tzinfo=dt.UTC
            )
            return CompleteProjectResponse.from_entity(project)

        def test_idが文字列に変換される(
            self, fixture_response: CompleteProjectResponse
        ) -> None:
            """プロジェクトのUUIDが文字列に変換されることを確認する."""
            assert fixture_response.id == PROJECT_ID

        def test_statusが列挙型のまま保持される(
            self, fixture_response: CompleteProjectResponse
        ) -> None:
            """プロジェクトのstatusがProjectStatusのまま保持されることを確認する."""
            assert fixture_response.status is ProjectStatus.COMPLETED

        def test_completion_dateにタイムゾーンとマイクロ秒が設定される(
            self, fixture_response: CompleteProjectResponse
        ) -> None:
            """完了日時にタイムゾーンとマイクロ秒が設定されることを確認する."""
            expected_date = dt.datetime(2026, 1, 2, 3, 4, 5, 123456, tzinfo=dt.UTC)
            assert fixture_response.completion_date == expected_date

        def test_task_countが設定される(
            self, fixture_response: CompleteProjectResponse
        ) -> None:
            """プロジェクトのタスク数が設定されることを確認する."""
            expected_count = 2
            assert fixture_response.task_count == expected_count

        def test_completion_notesが設定される(
            self, fixture_response: CompleteProjectResponse
        ) -> None:
            """プロジェクトの完了メモが設定されることを確認する."""
            assert fixture_response.completion_notes == "完了メモ"

        @pytest.mark.parametrize(
            "field_name",
            ["id", "status", "completion_date", "task_count", "completion_notes"],
        )
        def test_フィールドを変更できない(
            self, fixture_response: CompleteProjectResponse, field_name: str
        ) -> None:
            """レスポンスの各フィールドが変更できないことを確認する."""
            with pytest.raises(FrozenInstanceError, match=field_name):
                setattr(
                    fixture_response, field_name, getattr(fixture_response, field_name)
                )

        def test_タスクがない場合はtask_countがゼロになる(self) -> None:
            """タスクがないプロジェクトのtask_countがゼロになることを確認する."""
            project = Project(name="タスクのないプロジェクト")
            project.mark_completed()
            response = CompleteProjectResponse.from_entity(project)
            assert response.task_count == 0

        @pytest.mark.parametrize("notes", [None, ""])
        def test_完了メモが未指定または空文字でも保持される(
            self, notes: str | None
        ) -> None:
            """完了メモのNoneと空文字が変換後も保持されることを確認する."""
            project = Project(name="テストプロジェクト")
            project.mark_completed(notes=notes)
            response = CompleteProjectResponse.from_entity(project)
            assert response.completion_notes == notes

    class TestFromEntityで検証エラーになる:
        """from_entityで未完了プロジェクトを変換するとエラーになる."""

        def test_未完了の場合はvalue_errorになる(self) -> None:
            """完了日時がないプロジェクトの場合はValueErrorになることを確認する."""
            project = Project(name="未完了プロジェクト")
            with pytest.raises(
                BusinessRuleViolationError,
                match="プロジェクトの完了日が設定されていません",
            ):
                CompleteProjectResponse.from_entity(project)
