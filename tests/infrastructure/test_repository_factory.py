# MIT License
# Copyright (c) 2026 Noda Hiroyuki.
"""リポジトリファクトリのテスト."""

from typing import TYPE_CHECKING
from uuid import UUID

import pytest

from todo_app.domain.entities.project import Project
from todo_app.domain.entities.task import Task
from todo_app.infrastructure.config import Config
from todo_app.infrastructure.persistence.file import (
    FileProjectRepository,
    FileTaskRepository,
)
from todo_app.infrastructure.persistence.memory import (
    InMemoryProjectRepository,
    InMemoryTaskRepository,
)
from todo_app.infrastructure.repository_factory import create_repositories

if TYPE_CHECKING:
    from pathlib import Path

    from todo_app.application.repositories.project_repository import ProjectRepository
    from todo_app.application.repositories.task_repository import TaskRepository


class TestCreateRepositories:
    """リポジトリの生成を検証する."""

    class TestMemory:
        """インメモリリポジトリの生成を検証する."""

        @pytest.fixture
        def repositories(
            self, monkeypatch: pytest.MonkeyPatch
        ) -> tuple[TaskRepository, ProjectRepository]:
            """インメモリリポジトリを生成する."""
            monkeypatch.setenv("TODO_REPOSITORY_TYPE", "memory")
            return create_repositories()

        def testタスクリポジトリを生成する(
            self, repositories: tuple[TaskRepository, ProjectRepository]
        ) -> None:
            """インメモリのタスクリポジトリを返す."""
            task_repository, _ = repositories

            assert isinstance(task_repository, InMemoryTaskRepository)

        def testプロジェクトリポジトリを生成する(
            self, repositories: tuple[TaskRepository, ProjectRepository]
        ) -> None:
            """インメモリのプロジェクトリポジトリを返す."""
            _, project_repository = repositories

            assert isinstance(project_repository, InMemoryProjectRepository)

        def testリポジトリ間でタスクを共有する(
            self, repositories: tuple[TaskRepository, ProjectRepository]
        ) -> None:
            """プロジェクトの取得時に生成されたタスクリポジトリから読み込む."""
            task_repository, project_repository = repositories
            project = Project(name="Project")
            task = Task(project_id=UUID(int=0), title="Task", description="Description")
            task.project_id = project.id
            project_repository.save(project)
            task_repository.save(task)

            assert project_repository.get(project.id).tasks == [task]

    class TestFile:
        """ファイルリポジトリの生成を検証する."""

        @pytest.fixture
        def repositories(
            self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
        ) -> tuple[TaskRepository, ProjectRepository]:
            """設定したディレクトリにファイルリポジトリを生成する."""
            monkeypatch.setenv("TODO_REPOSITORY_TYPE", "file")
            monkeypatch.setenv("TODO_DATA_DIR", str(tmp_path / "data"))
            return create_repositories()

        def testタスクリポジトリを生成する(
            self, repositories: tuple[TaskRepository, ProjectRepository]
        ) -> None:
            """ファイルベースのタスクリポジトリを返す."""
            task_repository, _ = repositories

            assert isinstance(task_repository, FileTaskRepository)

        def testプロジェクトリポジトリを生成する(
            self, repositories: tuple[TaskRepository, ProjectRepository]
        ) -> None:
            """ファイルベースのプロジェクトリポジトリを返す."""
            _, project_repository = repositories

            assert isinstance(project_repository, FileProjectRepository)

        def test設定したディレクトリを使用する(
            self, repositories: tuple[TaskRepository, ProjectRepository], tmp_path: Path
        ) -> None:
            """指定したディレクトリにプロジェクトを保存する."""
            _, project_repository = repositories
            project = Project(name="Project")
            project_repository.save(project)

            assert (tmp_path / "data" / "projects.json").is_file()

        def testリポジトリ間でタスクを共有する(
            self, repositories: tuple[TaskRepository, ProjectRepository], tmp_path: Path
        ) -> None:
            """生成されたタスクリポジトリからプロジェクトのタスクを読み込む."""
            task_repository, project_repository = repositories
            (tmp_path / "data" / "tasks.json").write_text("[]")
            project = Project(name="Project")
            task = Task(project_id=project.id, title="Task", description="Description")
            project_repository.save(project)
            task_repository.save(task)

            assert project_repository.get(project.id).tasks == [task]

        def test再生成後もデータを取得できる(
            self, repositories: tuple[TaskRepository, ProjectRepository], tmp_path: Path
        ) -> None:
            """再生成したリポジトリから保存済みのデータを読み込む."""
            task_repository, project_repository = repositories
            (tmp_path / "data" / "tasks.json").write_text("[]")
            project = Project(name="Project")
            task = Task(project_id=project.id, title="Task", description="Description")
            project_repository.save(project)
            task_repository.save(task)
            _, recreated_project_repository = create_repositories()

            assert recreated_project_repository.get(project.id).tasks == [task]

    class TestUnsupported:
        """未対応のリポジトリ設定を検証する."""

        def test無効な環境変数のエラーを伝播する(
            self, monkeypatch: pytest.MonkeyPatch
        ) -> None:
            """設定の検証エラーを呼び出し元に伝える."""
            monkeypatch.setenv("TODO_REPOSITORY_TYPE", "invalid")

            with pytest.raises(
                ValueError, match="無効なリポジトリタイプです"
            ) as exc_info:
                create_repositories()

            assert str(exc_info.value) == "無効なリポジトリタイプです: invalid"

        def test未対応の設定値はエラーになる(
            self, monkeypatch: pytest.MonkeyPatch
        ) -> None:
            """設定から未対応の種類が返された場合の防御的処理を確認する."""
            monkeypatch.setattr(Config, "get_repository_type", lambda: "unsupported")

            with pytest.raises(ValueError, match="Invalid repository type") as exc_info:
                create_repositories()

            assert str(exc_info.value) == "Invalid repository type: unsupported"
