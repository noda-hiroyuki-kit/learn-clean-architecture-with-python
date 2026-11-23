# MIT License
# Copyright (c) 2026 Noda Hiroyuki.
"""通知サービスのファクトリのテスト."""

from todo_app.infrastructure.notifications.factory import create_notification_service
from todo_app.infrastructure.notifications.recorder import NotificationRecorder


class TestCreateNotificationService:
    """通知サービスの生成を検証する."""

    def test_notification_recorderを生成する(self) -> None:
        """通知記録サービスが生成されることを確認する."""
        service = create_notification_service()

        assert isinstance(service, NotificationRecorder)

    def test呼び出すたびに別のサービスを生成する(self) -> None:
        """呼び出しごとに独立したサービスが生成されることを確認する."""
        first = create_notification_service()
        second = create_notification_service()

        assert first is not second
