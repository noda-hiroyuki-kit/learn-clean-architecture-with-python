#!/usr/bin/env python
# https://github.com/PacktPublishing/Clean-Architecture-with-Python
# SPDX-License-Identifier: MIT
# MIT License
# Copyright (c) 2024 Packt
# Copyright (c) 2026 Noda Hiroyuki.
"""Todoアプリケーションのエントリーポイント."""

import datetime as dt
import logging
import sys
from pathlib import Path

from todo_app.infrastructure.cli.click_cli_app import ClickCli
from todo_app.infrastructure.configuration.container import create_application
from todo_app.infrastructure.notifications.recorder import (
    NotificationRecorder,
)
from todo_app.interfaces.presenters.cli import (
    CliProjectPresenter,
    CliTaskPresenter,
)

Path("logs").mkdir(exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler(
            f"logs/todo_app_{dt.datetime.now(tz=dt.UTC).strftime('%Y%m%d')}.log"
        )
    ],
)

logger = logging.getLogger(__name__)


def main() -> int:
    """Todoアプリケーションのエントリーポイント."""
    try:
        app = create_application(
            notification_service=NotificationRecorder(),
            task_presenter=CliTaskPresenter(),
            project_presenter=CliProjectPresenter(),
        )

        cli = ClickCli(app)
        return cli.run()
    except KeyboardInterrupt:
        msg = "\nGoodbye!"
        logger.info(msg)
        return 0
    except Exception as e:
        error_msg = f"Error: {e!s}"
        logger.exception(error_msg)
        return 1


if __name__ == "__main__":
    sys.exit(main())
