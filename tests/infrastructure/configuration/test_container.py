# MIT License
# Copyright (c) 2026 Noda Hiroyuki.
"""アプリケーションコンテナのテスト."""

from typing import TYPE_CHECKING
from unittest.mock import Mock
from uuid import UUID

import pytest

from todo_app.application.dtos.task_dto import CreateTaskRequest
from todo_app.domain.entities.project import Project
from todo_app.domain.entities.task import Task
from todo_app.infrastructure.configuration import container
from todo_app.infrastructure.notifications.recorder import NotificationRecorder
from todo_app.interfaces.presenters.base import ProjectPresenter, TaskPresenter

if TYPE_CHECKING:
    from todo_app.infrastructure.configuration.container import Application


@pytest.fixture
def recorder(monkeypatch: pytest.MonkeyPatch) -> NotificationRecorder:
    """ファクトリが返す通知記録サービスを用意する."""
    service = NotificationRecorder()
    monkeypatch.setattr(container, "create_notification_service", lambda: service)
    return service


@pytest.fixture
def application(
    monkeypatch: pytest.MonkeyPatch, recorder: NotificationRecorder
) -> Application:
    """インメモリリポジトリを使用するアプリケーションを生成する."""
    monkeypatch.setenv("TODO_REPOSITORY_TYPE", "memory")
    return container.create_application(
        recorder, Mock(spec=TaskPresenter), Mock(spec=ProjectPresenter)
    )


class TestCreateApplication:
    """アプリケーションの組み立てを検証する."""

    def test_project未指定のタスクはINBOXで取得できる(
        self, application: Application
    ) -> None:
        """作成したタスクを共有リポジトリ経由でINBOXから取得する."""
        application.create_task_use_case.execute(
            CreateTaskRequest(title="INBOXタスク", description="")
        )

        inbox = application.project_repository.get_inbox()
        assert [task.title for task in inbox.tasks] == ["INBOXタスク"]

    @pytest.mark.parametrize(
        ("controller", "attribute", "use_case"),
        [
            ("task_controller", "create_use_case", "create_task_use_case"),
            ("task_controller", "get_use_case", "get_task_use_case"),
            ("task_controller", "complete_use_case", "complete_task_use_case"),
            ("task_controller", "update_use_case", "update_task_use_case"),
            ("task_controller", "delete_use_case", "delete_task_use_case"),
            ("project_controller", "create_use_case", "create_project_use_case"),
            ("project_controller", "get_use_case", "get_project_use_case"),
            ("project_controller", "complete_use_case", "complete_project_use_case"),
            ("project_controller", "list_use_case", "list_projects_use_case"),
            ("project_controller", "update_use_case", "update_project_use_case"),
        ],
    )
    def testコントローラーに各ユースケースを接続する(
        self, application: Application, controller: str, attribute: str, use_case: str
    ) -> None:
        """各コントローラーに対応するユースケースを接続する."""
        assert getattr(getattr(application, controller), attribute) is getattr(
            application, use_case
        )

    @pytest.mark.parametrize(
        ("controller", "presenter"),
        [
            ("task_controller", "task_presenter"),
            ("project_controller", "project_presenter"),
        ],
    )
    def testコントローラーにプレゼンターを接続する(
        self, application: Application, controller: str, presenter: str
    ) -> None:
        """各コントローラーに指定されたプレゼンターを接続する."""
        assert getattr(application, controller).presenter is getattr(
            application, presenter
        )

    @pytest.mark.parametrize(
        ("use_case", "dependency"),
        [
            ("create_task_use_case", "task_repository"),
            ("create_task_use_case", "project_repository"),
            ("complete_task_use_case", "task_repository"),
            ("complete_task_use_case", "notification_service"),
            ("get_task_use_case", "task_repository"),
            ("delete_task_use_case", "task_repository"),
            ("update_task_use_case", "task_repository"),
            ("update_task_use_case", "notification_service"),
            ("create_project_use_case", "project_repository"),
            ("get_project_use_case", "project_repository"),
            ("complete_project_use_case", "project_repository"),
            ("complete_project_use_case", "task_repository"),
            ("complete_project_use_case", "notification_service"),
            ("list_projects_use_case", "project_repository"),
            ("update_project_use_case", "project_repository"),
        ],
    )
    def testユースケースに依存関係を接続する(
        self, application: Application, use_case: str, dependency: str
    ) -> None:
        """各ユースケースに共有のリポジトリと通知サービスを接続する."""
        assert getattr(getattr(application, use_case), dependency) is getattr(
            application, dependency
        )

    def testタスク完了時に通知する(
        self, application: Application, recorder: NotificationRecorder
    ) -> None:
        """コントローラー経由のタスク完了を通知サービスに伝える."""
        task = Task(project_id=UUID(int=0), title="Task", description="Description")
        application.task_repository.save(task)

        application.task_controller.handle_complete(str(task.id))

        assert recorder.completed_tasks == [task.id]

    def testプロジェクト完了時に関連タスクを通知する(
        self, application: Application, recorder: NotificationRecorder
    ) -> None:
        """プロジェクトの完了時に共有リポジトリの関連タスクを通知する."""
        project = Project(name="Project")
        task = Task(project_id=UUID(int=0), title="Task", description="Description")
        task.project_id = project.id
        application.project_repository.save(project)
        application.task_repository.save(task)

        application.project_controller.handle_complete(str(project.id))

        assert recorder.completed_tasks == [task.id]

    def testリポジトリ生成時のエラーを伝播する(
        self, monkeypatch: pytest.MonkeyPatch, recorder: NotificationRecorder
    ) -> None:
        """未実装リポジトリの指定時にエラーを呼び出し元に伝える."""
        monkeypatch.setenv("TODO_REPOSITORY_TYPE", "file")

        with pytest.raises(NotImplementedError) as exc_info:
            container.create_application(
                recorder, Mock(spec=TaskPresenter), Mock(spec=ProjectPresenter)
            )

        assert str(exc_info.value) == "File repository is not implemented yet."
