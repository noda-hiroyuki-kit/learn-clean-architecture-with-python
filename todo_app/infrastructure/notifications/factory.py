# https://github.com/PacktPublishing/Clean-Architecture-with-Python
# SPDX-License-Identifier: MIT
# MIT License
# Copyright (c) 2024 Packt
# Copyright (c) 2026 Noda Hiroyuki
"""通知サービスのファクトリ."""

from typing import TYPE_CHECKING

from todo_app.infrastructure.notifications.recorder import NotificationRecorder

if TYPE_CHECKING:
    from todo_app.application.service_ports.notifications import NotificationPort


def create_notification_service() -> NotificationPort:
    """通知サービスを作成するファクトリ関数.

    Returns:
        NotificationPort: 作成された通知サービス

    """
    return NotificationRecorder()
