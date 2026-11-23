# https://github.com/PacktPublishing/Clean-Architecture-with-Python
# SPDX-License-Identifier: MIT
# MIT License
# Copyright (c) 2024 Packt
# Copyright (c) 2026 Noda Hiroyuki
"""NotificationPortの実装例と通知の記録用クラス."""

from dataclasses import dataclass
from typing import TYPE_CHECKING

from todo_app.application.service_ports.notifications import NotificationPort

if TYPE_CHECKING:
    from todo_app.domain.entities.task import Task
import logging

logger = logging.getLogger(__name__)


@dataclass
class NotificationRecorder(NotificationPort):
    """通知の記録用クラス."""

    def __init__(self) -> None:
        """クラス内リストを初期化."""
        self.completed_tasks = []
        self.high_priority_tasks = []
        self.deadline_warnings = []

    def notify_task_completed(self, task: Task) -> None:
        """タスク完了通知を記録."""
        message = f"通知: {task.id}のタスクが完了しました"
        logger.info(message)
        self.completed_tasks.append(task.id)

    def notify_task_high_priority(self, task: Task) -> None:
        """タスク高優先度通知を記録."""
        message = f"通知: {task.id}のタスクが高優先度に設定されました"
        logger.info(message)
        self.high_priority_tasks.append(task.id)

    def notify_task_deadline_approaching(self, task: Task, days_remaining: int) -> None:
        """タスク期限通知を記録."""
        message = f"通知: {task.id}のタスクの期限が{days_remaining}日後に迫っています"
        logger.info(message)
        self.deadline_warnings.append((task.id, days_remaining))
