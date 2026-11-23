# MIT License
# Copyright (c) 2026 Noda Hiroyuki.
"""アプリケーションのエントリーポイントのテスト."""

import importlib
import logging
import runpy
import subprocess
import sys
from pathlib import Path
from typing import TYPE_CHECKING
from unittest.mock import Mock, call

import pytest

from todo_app.infrastructure.cli import click_cli_app
from todo_app.infrastructure.configuration import container
from todo_app.infrastructure.notifications.recorder import NotificationRecorder
from todo_app.interfaces.presenters.cli import CliProjectPresenter, CliTaskPresenter

if TYPE_CHECKING:
    from types import ModuleType

CLI_EXIT_CODE = 7


@pytest.fixture
def main_module(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> ModuleType:
    """ログファイルを一時ディレクトリに隔離してモジュールを読み込む."""
    monkeypatch.chdir(tmp_path)
    return importlib.import_module("todo_app.main")


@pytest.fixture
def dependencies(
    main_module: ModuleType, monkeypatch: pytest.MonkeyPatch
) -> tuple[Mock, Mock, Mock, Mock]:
    """アプリケーション生成とCLI実行を置き換える."""
    app = Mock()
    create_app = Mock(return_value=app)
    cli = Mock()
    cli.run.return_value = CLI_EXIT_CODE
    create_cli = Mock(return_value=cli)
    monkeypatch.setattr(main_module, "create_application", create_app)
    monkeypatch.setattr(main_module, "ClickCli", create_cli)
    return app, create_app, cli, create_cli


class TestMain:
    """エントリーポイントの動作を検証する."""

    class TestSuccess:
        """正常起動を検証する."""

        @pytest.mark.usefixtures("dependencies")
        def test_cliの終了コードを返す(self, main_module: ModuleType) -> None:
            """CLIの終了コードをそのまま返す."""
            assert main_module.main() == CLI_EXIT_CODE

        @pytest.mark.parametrize(
            ("argument", "expected_type"),
            [
                ("notification_service", NotificationRecorder),
                ("task_presenter", CliTaskPresenter),
                ("project_presenter", CliProjectPresenter),
            ],
        )
        def testアプリケーションに依存関係を渡す(
            self,
            main_module: ModuleType,
            dependencies: tuple[Mock, Mock, Mock, Mock],
            argument: str,
            expected_type: type,
        ) -> None:
            """各依存関係を生成してアプリケーションに渡す."""
            _, create_app, _, _ = dependencies
            main_module.main()

            assert isinstance(create_app.call_args.kwargs[argument], expected_type)

        def test作成したアプリケーションをcliに渡す(
            self, main_module: ModuleType, dependencies: tuple[Mock, Mock, Mock, Mock]
        ) -> None:
            """生成したアプリケーションをCLIに渡す."""
            app, _, _, create_cli = dependencies
            main_module.main()

            assert create_cli.call_args == call(app)

        def test_cliを実行する(
            self, main_module: ModuleType, dependencies: tuple[Mock, Mock, Mock, Mock]
        ) -> None:
            """作成したCLIを実行する."""
            _, _, cli, _ = dependencies
            main_module.main()

            assert cli.run.call_args_list == [call()]

    class TestInterrupted:
        """キーボード割り込みを検証する."""

        @pytest.fixture(params=["create", "run"])
        def interrupted(
            self,
            request: pytest.FixtureRequest,
            main_module: ModuleType,
            dependencies: tuple[Mock, Mock, Mock, Mock],
            caplog: pytest.LogCaptureFixture,
        ) -> int:
            """生成または実行の途中で割り込みを発生させる."""
            _, create_app, cli, _ = dependencies
            (
                create_app if request.param == "create" else cli.run
            ).side_effect = KeyboardInterrupt
            caplog.set_level(logging.INFO, logger="todo_app.main")
            return main_module.main()

        def test正常終了コードを返す(self, interrupted: int) -> None:
            """割り込み時は正常終了コードを返す."""
            assert interrupted == 0

        @pytest.mark.usefixtures("interrupted")
        def test終了メッセージをログに記録する(
            self, caplog: pytest.LogCaptureFixture
        ) -> None:
            """割り込み時の終了メッセージをINFOログに記録する."""
            assert any(
                record.name == "todo_app.main"
                and record.levelno == logging.INFO
                and record.getMessage() == "\nGoodbye!"
                for record in caplog.get_records("setup")
            )

    class TestFailure:
        """起動エラーを検証する."""

        @pytest.fixture(params=["create", "run"])
        def failed(
            self,
            request: pytest.FixtureRequest,
            main_module: ModuleType,
            dependencies: tuple[Mock, Mock, Mock, Mock],
            caplog: pytest.LogCaptureFixture,
        ) -> int:
            """生成または実行の途中でエラーを発生させる."""
            _, create_app, cli, _ = dependencies
            (
                create_app if request.param == "create" else cli.run
            ).side_effect = RuntimeError("起動失敗")
            caplog.set_level(logging.ERROR, logger="todo_app.main")
            return main_module.main()

        def test異常終了コードを返す(self, failed: int) -> None:
            """エラー発生時に異常終了コードを返す."""
            assert failed == 1

        @pytest.mark.usefixtures("failed")
        def test例外情報をログに記録する(
            self, caplog: pytest.LogCaptureFixture
        ) -> None:
            """エラー発生時に例外情報を含むログを記録する."""
            assert any(
                record.name == "todo_app.main"
                and record.levelno == logging.ERROR
                and record.getMessage() == "Error: 起動失敗"
                and record.exc_info is not None
                and isinstance(record.exc_info[1], RuntimeError)
                for record in caplog.get_records("setup")
            )

    class TestModuleExecution:
        """直接実行を検証する."""

        def testスクリプトを直接実行してcliを起動する(
            self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
        ) -> None:
            """検索パスにプロジェクトルートがなくてもCLIを起動できる."""
            monkeypatch.setenv("TODO_REPOSITORY_TYPE", "memory")
            script = Path(__file__).resolve().parents[1] / "todo_app" / "main.py"
            result = subprocess.run(  # noqa: S603
                [sys.executable, "-I", str(script)],
                cwd=tmp_path,
                input="",
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=15,
                check=False,
            )

            assert "プロジェクト:" in result.stdout

        def testメインの結果を終了コードにする(
            self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
        ) -> None:
            """スクリプトとして実行した場合にmainの結果で終了する."""
            monkeypatch.chdir(tmp_path)
            monkeypatch.setattr(container, "create_application", Mock())
            cli = Mock()
            cli.run.return_value = CLI_EXIT_CODE
            monkeypatch.setattr(click_cli_app, "ClickCli", Mock(return_value=cli))
            script = Path(__file__).resolve().parents[1] / "todo_app" / "main.py"

            with pytest.raises(SystemExit) as exc_info:
                runpy.run_path(str(script), run_name="__main__")

            assert exc_info.value.code == CLI_EXIT_CODE
