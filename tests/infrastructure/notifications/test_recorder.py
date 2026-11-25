# MIT License
# Copyright (c) 2026 Noda Hiroyuki.
"""通知記録サービスのテスト."""

import logging
from uuid import UUID

import pytest

from todo_app.domain.entities.task import Task
from todo_app.infrastructure.notifications.recorder import NotificationRecorder


@pytest.fixture
def recorder() -> NotificationRecorder:
    """通知記録サービスを生成する."""
    return NotificationRecorder()


@pytest.fixture
def task() -> Task:
    """通知対象のタスクを生成する."""
    return Task(project_id=UUID(int=0), title="Task", description="Description")


class TestNotificationRecorder:
    """通知記録サービスの動作を検証する."""

    class TestNotifyTaskCompleted:
        """タスク完了通知を検証する."""

        def testタスクidを記録に追加する(
            self, recorder: NotificationRecorder, task: Task
        ) -> None:
            """繰り返し通知したタスクのIDを順に記録する."""
            other_task = Task(
                project_id=UUID(int=0), title="Other", description="Description"
            )
            recorder.notify_task_completed(task)
            recorder.notify_task_completed(other_task)

            assert recorder.completed_tasks == [task.id, other_task.id]

        def test完了通知をログに出力する(
            self,
            recorder: NotificationRecorder,
            task: Task,
            caplog: pytest.LogCaptureFixture,
        ) -> None:
            """タスクIDを含む完了通知をINFOログに出力する."""
            caplog.set_level(logging.INFO, logger=NotificationRecorder.__module__)
            recorder.notify_task_completed(task)

            assert caplog.record_tuples == [
                (
                    NotificationRecorder.__module__,
                    logging.INFO,
                    f"通知: {task.id}のタスクが完了しました",
                )
            ]

    class TestNotifyTaskHighPriority:
        """高優先度通知を検証する."""

        def testタスクidを記録に追加する(
            self, recorder: NotificationRecorder, task: Task
        ) -> None:
            """繰り返し通知したタスクのIDを順に記録する."""
            other_task = Task(
                project_id=UUID(int=0), title="Other", description="Description"
            )
            recorder.notify_task_high_priority(task)
            recorder.notify_task_high_priority(other_task)

            assert recorder.high_priority_tasks == [task.id, other_task.id]

        def test高優先度通知をログに出力する(
            self,
            recorder: NotificationRecorder,
            task: Task,
            caplog: pytest.LogCaptureFixture,
        ) -> None:
            """タスクIDを含む高優先度通知をINFOログに出力する."""
            caplog.set_level(logging.INFO, logger=NotificationRecorder.__module__)
            recorder.notify_task_high_priority(task)

            assert caplog.record_tuples == [
                (
                    NotificationRecorder.__module__,
                    logging.INFO,
                    f"通知: {task.id}のタスクが高優先度に設定されました",
                )
            ]

    class TestNotifyTaskDeadlineApproaching:
        """期限通知を検証する."""

        def testタスクidと残り日数を記録に追加する(
            self, recorder: NotificationRecorder, task: Task
        ) -> None:
            """タスクIDと残り日数の組を通知順に記録する."""
            other_task = Task(
                project_id=UUID(int=0), title="Other", description="Description"
            )
            recorder.notify_task_deadline_approaching(task, 0)
            recorder.notify_task_deadline_approaching(other_task, 3)

            assert recorder.deadline_warnings == [(task.id, 0), (other_task.id, 3)]

        def test期限通知をログに出力する(
            self,
            recorder: NotificationRecorder,
            task: Task,
            caplog: pytest.LogCaptureFixture,
        ) -> None:
            """タスクIDと残り日数を含む期限通知をINFOログに出力する."""
            caplog.set_level(logging.INFO, logger=NotificationRecorder.__module__)
            recorder.notify_task_deadline_approaching(task, 3)

            assert caplog.record_tuples == [
                (
                    NotificationRecorder.__module__,
                    logging.INFO,
                    f"通知: {task.id}のタスクの期限が3日後に迫っています",
                )
            ]
