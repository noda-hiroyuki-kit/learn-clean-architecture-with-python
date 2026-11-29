# MIT License
# Copyright (c) 2026 Noda Hiroyuki.
"""インメモリリポジトリのテスト."""

from uuid import UUID

import pytest

from todo_app.domain.entities.project import Project
from todo_app.domain.entities.task import Task
from todo_app.domain.exceptions import ProjectNotFoundError, TaskNotFoundError
from todo_app.domain.value_object import ProjectType
from todo_app.infrastructure.persistence.memory import (
    InMemoryProjectRepository,
    InMemoryTaskRepository,
)


class TestInMemoryTaskRepository:
    """インメモリのTaskリポジトリのテスト."""

    def test_saveしたタスクをgetで取得できる(self) -> None:
        """saveしたタスクをgetで取得できることを確認する."""
        task = Task(project_id=UUID(int=0), title="Task", description="Description")
        repository = InMemoryTaskRepository()
        repository.save(task)

        loaded_task = repository.get(task.id)

        assert loaded_task is task

    def test存在しないタスクは取得できない(self) -> None:
        """存在しないタスクを取得するとTaskNotFoundErrorになることを確認する."""
        task = Task(project_id=UUID(int=0), title="Task", description="Description")
        repository = InMemoryTaskRepository()

        with pytest.raises(TaskNotFoundError) as exc_info:
            repository.get(task.id)

        assert exc_info.value.task_id == task.id

    def test_deleteしたタスクは取得できない(self) -> None:
        """deleteしたタスクを取得するとTaskNotFoundErrorになることを確認する."""
        task = Task(project_id=UUID(int=0), title="Task", description="Description")
        repository = InMemoryTaskRepository()
        repository.save(task)
        repository.delete(task.id)

        with pytest.raises(TaskNotFoundError) as exc_info:
            repository.get(task.id)

        assert exc_info.value.task_id == task.id

    def test_find_by_projectでプロジェクトのタスクだけを取得できる(self) -> None:
        """指定したプロジェクトのタスクだけを取得できることを確認する."""
        project = Project(name="Project")
        matching_task = Task(
            project_id=UUID(int=0), title="Matching", description="Description"
        )
        other_task = Task(
            project_id=UUID(int=1), title="Other", description="Description"
        )
        matching_task.project_id = project.id
        repository = InMemoryTaskRepository()
        repository.save(matching_task)
        repository.save(other_task)

        tasks = repository.find_by_project(project.id)

        assert tasks == [matching_task]

    def test_get_active_tasksで未完了タスクだけを取得できる(self) -> None:
        """完了タスクを除外して未完了タスクだけを取得できることを確認する."""
        active_task = Task(
            project_id=UUID(int=0), title="Active", description="Description"
        )
        completed_task = Task(
            project_id=UUID(int=0), title="Completed", description="Description"
        )
        completed_task.complete()
        repository = InMemoryTaskRepository()
        repository.save(active_task)
        repository.save(completed_task)

        tasks = repository.get_active_tasks()

        assert tasks == [active_task]


class TestInMemoryProjectRepository:
    """インメモリのProjectリポジトリのテスト."""

    def test_初期化時にINBOXが作成され取得できる(self) -> None:
        """初期化時に作成されたINBOXが一覧とget_inboxで取得できる."""
        task_repository = InMemoryTaskRepository()
        repository = InMemoryProjectRepository(task_repository)
        (inbox,) = repository.get_all()

        assert (inbox.project_type, repository.get_inbox() is inbox) == (
            ProjectType.INBOX,
            True,
        )

    def test_get_inboxは関連タスクを再読み込みする(self) -> None:
        """INBOX取得時に関連タスクをリポジトリから読み込む."""
        task_repository = InMemoryTaskRepository()
        repository = InMemoryProjectRepository(task_repository)
        inbox = repository.get_inbox()
        task = Task(title="Task", description="", project_id=inbox.id)
        task_repository.save(task)

        assert repository.get_inbox().tasks == [task]

    def test_INBOXが存在しない場合はget_inboxで作成する(self) -> None:
        """INBOXが存在しない場合にget_inboxで新しく作成して保存する."""
        task_repository = InMemoryTaskRepository()
        repository = InMemoryProjectRepository(task_repository)
        repository.delete(repository.get_inbox().id)

        inbox = repository.get_inbox()

        assert repository.get_all() == [inbox]

    def test_saveしたプロジェクトをgetで取得できる(self) -> None:
        """saveしたプロジェクトをgetで取得できることを確認する."""
        task_repository = InMemoryTaskRepository()
        project = Project(name="Project")
        repository = InMemoryProjectRepository(task_repository)
        repository.save(project)

        loaded_project = repository.get(project.id)

        assert loaded_project is project

    def test存在しないプロジェクトは取得できない(self) -> None:
        """存在しないプロジェクトを取得するとProjectNotFoundErrorになることを確認する."""
        task_repository = InMemoryTaskRepository()
        project = Project(name="Project")
        repository = InMemoryProjectRepository(task_repository)

        with pytest.raises(ProjectNotFoundError) as exc_info:
            repository.get(project.id)

        assert exc_info.value.project_id == project.id

    def test_getでリポジトリ内のタスクに置き換わる(self) -> None:
        """getで関連タスクがリポジトリの内容に置き換わることを確認する."""
        project = Project(name="Test Project")
        stale_task = Task(
            project_id=UUID(int=0), title="Stale Task", description="Stale Description"
        )
        repository_task = Task(
            project_id=UUID(int=0),
            title="Repository Task",
            description="Repository Description",
        )
        project.add_task(stale_task)
        project.add_task(repository_task)
        project.mark_completed()

        task_repository = InMemoryTaskRepository()
        task_repository.save(repository_task)
        project_repository = InMemoryProjectRepository(task_repository)
        project_repository.save(project)

        loaded_project = project_repository.get(project.id)

        assert loaded_project.tasks == [repository_task]

    def test_get_allで全プロジェクトを取得できる(self) -> None:
        """get_allですべてのプロジェクトを取得できることを確認する."""
        task_repository = InMemoryTaskRepository()
        first_project = Project(name="First")
        second_project = Project(name="Second")
        repository = InMemoryProjectRepository(task_repository)
        repository.save(first_project)
        repository.save(second_project)

        projects = repository.get_all()

        assert projects == [repository.get_inbox(), first_project, second_project]

    def test_get_allで各プロジェクトのタスクを置き換える(self) -> None:
        """get_allで関連タスクを各プロジェクトにロードできることを確認する."""
        project = Project(name="Project")
        task = Task(project_id=UUID(int=0), title="Task", description="Description")
        project.add_task(
            Task(project_id=UUID(int=0), title="Stale", description="Description")
        )
        task_repository = InMemoryTaskRepository()
        task_repository.save(task)
        task.project_id = project.id
        repository = InMemoryProjectRepository(task_repository)
        repository.save(project)

        projects = {loaded.id: loaded for loaded in repository.get_all()}

        assert projects[project.id].tasks == [task]

    def test_deleteしたプロジェクトは取得できない(self) -> None:
        """deleteしたプロジェクトを取得するとProjectNotFoundErrorになることを確認する."""
        task_repository = InMemoryTaskRepository()
        project = Project(name="Project")
        repository = InMemoryProjectRepository(task_repository)
        repository.save(project)
        repository.delete(project.id)

        with pytest.raises(ProjectNotFoundError) as exc_info:
            repository.get(project.id)

        assert exc_info.value.project_id == project.id
