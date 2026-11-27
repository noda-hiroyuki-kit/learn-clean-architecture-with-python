# MIT License
# Copyright (c) 2026 Noda Hiroyuki
"""ファイルベースのタスクリポジトリのテスト."""

import datetime as dt
import json
from typing import TYPE_CHECKING
from uuid import UUID

import pytest

from todo_app.domain.entities.task import Task
from todo_app.domain.exceptions import TaskNotFoundError
from todo_app.domain.value_object import Deadline, Priority, ProjectStatus, TaskStatus
from todo_app.infrastructure.persistence.file import FileTaskRepository, JsonEncoder

if TYPE_CHECKING:
    from pathlib import Path


@pytest.fixture
def repository(tmp_path: Path) -> FileTaskRepository:
    """空のファイルを用意したリポジトリを返す."""
    (tmp_path / "tasks.json").write_text("[]")
    return FileTaskRepository(tmp_path)


@pytest.fixture
def task() -> Task:
    """期限と優先度を指定したタスクを返す."""
    return Task(
        title="Task",
        description="Description",
        project_id=UUID(int=1),
        due_date=Deadline(dt.datetime.now(tz=dt.UTC) + dt.timedelta(days=30)),
        priority=Priority.HIGH,
    )


class TestJsonEncoder:
    """JSONエンコーダのテスト."""

    @pytest.mark.parametrize(
        ("value", "expected"),
        [
            (UUID(int=1), str(UUID(int=1))),
            (dt.datetime(2030, 1, 1, tzinfo=dt.UTC), "2030-01-01T00:00:00+00:00"),
            (TaskStatus.IN_PROGRESS, "IN_PROGRESS"),
            (ProjectStatus.COMPLETED, "COMPLETED"),
            (Priority.HIGH, "HIGH"),
        ],
    )
    def test_対応する値を文字列に変換する(self, value: object, expected: str) -> None:
        """UUID、日時、列挙型をJSON文字列に変換する."""
        assert json.loads(json.dumps(value, cls=JsonEncoder)) == expected

    def test_未対応の値は例外になる(self) -> None:
        """未対応の型は標準エンコーダと同様に拒否する."""
        with pytest.raises(TypeError):
            json.dumps(object(), cls=JsonEncoder)


class TestFileTaskRepository:
    """ファイルベースのタスクリポジトリのテスト."""

    def test_ファイルが存在しない場合は空の配列を作成する(self, tmp_path: Path) -> None:
        """ファイルが存在しない場合に初期化する."""
        repository = FileTaskRepository(tmp_path)
        repository._ensure_file_exists()  # noqa: SLF001

        assert json.loads((tmp_path / "tasks.json").read_text()) == []

    def test_既存ファイルの初期化では内容を保持する(self, tmp_path: Path) -> None:
        """既存ファイルの内容を上書きしない."""
        task_file = tmp_path / "tasks.json"
        task_file.write_text('[{"title": "existing"}]')
        repository = FileTaskRepository(tmp_path)
        repository._ensure_file_exists()  # noqa: SLF001

        assert json.loads(task_file.read_text()) == [{"title": "existing"}]

    def test_ファイルが存在しない場合の取得はエラーになる(self, tmp_path: Path) -> None:
        """存在しないファイルの読み込みエラーを通知する."""
        repository = FileTaskRepository(tmp_path)

        with pytest.raises(FileNotFoundError):
            repository.get(UUID(int=1))

    def test_タスクをJSON形式で保存する(
        self, repository: FileTaskRepository, task: Task
    ) -> None:
        """タスクの各フィールドをJSON形式で保存する."""
        repository.save(task)

        assert json.loads(repository.task_file.read_text()) == [
            {
                "id": str(task.id),
                "title": task.title,
                "description": task.description,
                "project_id": str(task.project_id),
                "due_date": (
                    task.due_date.due_date.isoformat() if task.due_date else None
                ),
                "priority": "HIGH",
                "status": "TODO",
                "completed_at": None,
                "completion_notes": None,
            }
        ]

    def test_保存したタスクを別インスタンスから取得する(
        self, repository: FileTaskRepository, task: Task, tmp_path: Path
    ) -> None:
        """保存したタスクの属性を別インスタンスから復元する."""
        repository.save(task)

        assert FileTaskRepository(tmp_path).get(task.id) == task

    def test_同じIDの保存は既存タスクを更新する(
        self, repository: FileTaskRepository, task: Task
    ) -> None:
        """同じIDのタスクを重複させずに更新する."""
        other = Task(title="Other", description="", project_id=UUID(int=1))
        repository.save(task)
        repository.save(other)
        task.title = "Updated"
        repository.save(task)

        assert [
            (item["id"], item["title"])
            for item in json.loads(repository.task_file.read_text())
        ] == [(str(task.id), "Updated"), (str(other.id), "Other")]

    def test_存在しないタスクの取得ではID付きの例外になる(
        self, repository: FileTaskRepository, task: Task
    ) -> None:
        """存在しないIDを例外に含める."""
        with pytest.raises(TaskNotFoundError) as exc_info:
            repository.get(task.id)

        assert exc_info.value.task_id == task.id

    def test_指定したタスクだけを削除する(
        self, repository: FileTaskRepository, task: Task
    ) -> None:
        """削除対象以外のタスクを保持する."""
        other = Task(title="Other", description="", project_id=UUID(int=1))
        repository.save(task)
        repository.save(other)
        repository.delete(task.id)

        assert [item.id for item in repository.find_by_project(task.project_id)] == [
            other.id
        ]

    def test_存在しないIDの削除では既存タスクを保持する(
        self, repository: FileTaskRepository, task: Task
    ) -> None:
        """存在しないIDの削除は既存タスクに影響しない."""
        repository.save(task)
        repository.delete(UUID(int=0))

        assert repository.get(task.id).id == task.id

    def test_プロジェクトに属するタスクだけを取得する(
        self, repository: FileTaskRepository, task: Task
    ) -> None:
        """指定されたプロジェクトのタスクだけを返す."""
        other = Task(title="Other", description="", project_id=UUID(int=2))
        repository.save(task)
        repository.save(other)

        assert [item.id for item in repository.find_by_project(task.project_id)] == [
            task.id
        ]

    def test_該当するプロジェクトがない場合は空の一覧を返す(
        self, repository: FileTaskRepository, task: Task
    ) -> None:
        """該当タスクがなければ空の一覧を返す."""
        repository.save(task)

        assert repository.find_by_project(UUID(int=2)) == []

    def test_未完了のタスクだけを取得する(
        self, repository: FileTaskRepository, task: Task
    ) -> None:
        """未着手と進行中のタスクを返し完了タスクを除外する."""
        in_progress = Task(title="Started", description="", project_id=UUID(int=1))
        in_progress.start()
        completed = Task(title="Done", description="", project_id=UUID(int=1))
        completed.complete("Finished")
        for item in (task, in_progress, completed):
            repository.save(item)

        assert [item.id for item in repository.get_active_tasks()] == [
            task.id,
            in_progress.id,
        ]

    def test_完了日時と完了メモを復元する(
        self, repository: FileTaskRepository, task: Task
    ) -> None:
        """完了日時と完了メモを保存して復元する."""
        task.complete("Finished")
        repository.save(task)
        loaded = repository.get(task.id)

        assert (loaded.completed_at, loaded.completion_notes) == (
            task.completed_at,
            task.completion_notes,
        )

    @pytest.mark.xfail(
        strict=True,
        raises=AssertionError,
        reason="保存されたstatusが_dict_to_taskで復元されない",
    )
    @pytest.mark.parametrize("status", [TaskStatus.IN_PROGRESS, TaskStatus.DONE])
    def test_保存した状態を復元する(
        self, repository: FileTaskRepository, task: Task, status: TaskStatus
    ) -> None:
        """進行中または完了の状態を保存して復元する."""
        if status == TaskStatus.IN_PROGRESS:
            task.start()
        else:
            task.complete()
        repository.save(task)

        assert repository.get(task.id).status == status

    @pytest.mark.xfail(
        strict=True,
        raises=ValueError,
        reason="期限切れの日時をDeadlineとして復元できない",
    )
    def test_期限切れのタスクを取得する(
        self, repository: FileTaskRepository, task: Task
    ) -> None:
        """保存後に期限が過ぎたタスクも取得する."""
        repository.save(task)
        data = json.loads(repository.task_file.read_text())
        data[0]["due_date"] = "2000-01-01T00:00:00+00:00"
        repository.task_file.write_text(json.dumps(data))

        assert repository.get(task.id).id == task.id
