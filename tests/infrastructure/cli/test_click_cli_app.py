# MIT License
# Copyright (c) 2026 Noda Hiroyuki.
# ruff: noqa: SLF001
"""Click CLIのテスト."""

from dataclasses import replace
from unittest.mock import Mock, call

import click
import pytest
from click.testing import CliRunner

from todo_app.infrastructure.cli.click_cli_app import ClickCli
from todo_app.infrastructure.configuration.container import Application
from todo_app.interfaces.controllers.project_controller import ProjectController
from todo_app.interfaces.controllers.task_controller import TaskController
from todo_app.interfaces.view_models.base import OperationResult
from todo_app.interfaces.view_models.project_vm import ProjectViewModel
from todo_app.interfaces.view_models.task_vm import TaskViewModel


@pytest.fixture
def task() -> TaskViewModel:
    """テスト用タスクを生成する."""
    return TaskViewModel(
        id="task-id",
        title="タスク",
        description="タスクの説明",
        status_display="[TODO]",
        priority_display="中",
        due_date_display="期限なし",
        project_display="",
        completion_info="未完了",
    )


@pytest.fixture
def project(task: TaskViewModel) -> ProjectViewModel:
    """テスト用プロジェクトを生成する."""
    return ProjectViewModel(
        id="project-id",
        name="プロジェクト",
        description="プロジェクトの説明",
        project_type="REGULAR",
        status_display="[ACTIVE]",
        task_count=1,
        completed_task_count=0,
        completion_info="未完了",
        tasks=[task],
    )


@pytest.fixture
def cli(
    monkeypatch: pytest.MonkeyPatch, project: ProjectViewModel, task: TaskViewModel
) -> ClickCli:
    """コントローラーを置き換えたCLIを生成する."""
    monkeypatch.setattr(click, "clear", Mock())
    monkeypatch.setattr(click, "pause", Mock())
    app = Mock(spec=Application)
    app.project_controller = Mock(spec=ProjectController)
    app.task_controller = Mock(spec=TaskController)
    app.project_controller.handle_list.return_value = OperationResult.succeed([project])
    app.project_controller.handle_get.return_value = OperationResult.succeed(project)
    app.project_controller.handle_create.return_value = OperationResult.succeed(project)
    app.project_controller.handle_update.return_value = OperationResult.succeed(project)
    app.task_controller.handle_create.return_value = OperationResult.succeed(task)
    app.task_controller.handle_get.return_value = OperationResult.succeed(task)
    app.task_controller.handle_update.return_value = OperationResult.succeed(task)
    app.task_controller.handle_complete.return_value = OperationResult.succeed(task)
    instance = ClickCli(app)
    instance.current_projects = [project]
    return instance


class TestRun:
    """CLIの実行を検証する."""

    def test中断時に終了コードを返す(
        self, cli: ClickCli, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """キーボード割り込み時に正常終了する."""
        monkeypatch.setattr(
            cli, "_display_projects", Mock(side_effect=KeyboardInterrupt)
        )

        assert cli.run() == 0

    def test中断時に終了メッセージを表示する(
        self,
        cli: ClickCli,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        """実行中断時に終了メッセージをエラー出力する."""
        monkeypatch.setattr(
            cli, "_display_projects", Mock(side_effect=[None, KeyboardInterrupt])
        )
        selection = Mock()
        monkeypatch.setattr(cli, "_handle_selection", selection)
        cli.run()

        assert capsys.readouterr().out == "\nGoodbye!\n"


class TestDisplayProjects:
    """プロジェクト一覧の表示を検証する."""

    def testプロジェクトとタスクを表示する(
        self, cli: ClickCli, capsys: pytest.CaptureFixture[str]
    ) -> None:
        """取得したプロジェクトと関連タスクを番号付きで表示する."""
        cli._display_projects()

        assert "[1] プロジェクト: プロジェクト\n  [a] タスク [TODO] 中\n" in (
            capsys.readouterr().out
        )

    def test取得結果を選択用に保存する(
        self, cli: ClickCli, project: ProjectViewModel
    ) -> None:
        """取得したプロジェクト一覧を選択用に保存する."""
        cli.current_projects = []
        cli._display_projects()

        assert cli.current_projects == [project]

    def test取得失敗を表示する(
        self, cli: ClickCli, capsys: pytest.CaptureFixture[str]
    ) -> None:
        """一覧取得失敗時にエラーを表示する."""
        cli.app.project_controller.handle_list.return_value = OperationResult.fail(
            "一覧エラー"
        )
        cli._display_projects()

        assert "一覧エラー" in capsys.readouterr().err


class TestProjectMenu:
    """プロジェクトメニューを検証する."""

    def testINBOXではプロジェクトを編集を表示しない(
        self,
        cli: ClickCli,
        project: ProjectViewModel,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        """INBOXのメニューにプロジェクト編集を表示しない."""
        inbox = replace(project, project_type="INBOX")
        cli.app.project_controller.handle_get.return_value = OperationResult.succeed(
            inbox
        )
        monkeypatch.setattr(click, "prompt", Mock(return_value="2"))
        cli._handle_project_menu(inbox)

        assert "プロジェクトを編集" not in capsys.readouterr().out

    def testINBOXでタスク追加を選ぶとCLIの追加処理を呼び出す(
        self,
        cli: ClickCli,
        project: ProjectViewModel,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """INBOXメニューからCLIのタスク追加処理を呼び出す."""
        inbox = replace(project, project_type="INBOX")
        menu = ClickCli._InboxProjectMenu(cli)
        menu.project = inbox
        add_task = Mock()
        monkeypatch.setattr(cli, "_add_task_to_project", add_task)
        monkeypatch.setattr(click, "prompt", Mock(return_value="1"))

        menu.handle(inbox)

        assert add_task.call_args == call(inbox)

    @pytest.fixture
    def actions(
        self, cli: ClickCli, project: ProjectViewModel, monkeypatch: pytest.MonkeyPatch
    ) -> tuple[Mock, Mock]:
        """編集とタスク追加を選択してからメニューを終了する."""
        edit = Mock()
        add = Mock()
        monkeypatch.setattr(cli, "_edit_project", edit)
        monkeypatch.setattr(cli, "_add_task_to_project", add)
        monkeypatch.setattr(click, "prompt", Mock(side_effect=["1", "2", "3"]))
        cli._handle_project_menu(project)
        return edit, add

    def test編集を選択する(
        self, actions: tuple[Mock, Mock], project: ProjectViewModel
    ) -> None:
        """編集操作に取得したプロジェクトを渡す."""
        assert actions[0].call_args == call(project)

    def testタスク追加を選択する(
        self, actions: tuple[Mock, Mock], project: ProjectViewModel
    ) -> None:
        """タスク追加操作に取得したプロジェクトを渡す."""
        assert actions[1].call_args == call(project)

    def testプロジェクトの詳細を表示する(
        self,
        cli: ClickCli,
        project: ProjectViewModel,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        """プロジェクト詳細とタスク件数を表示する."""
        monkeypatch.setattr(click, "prompt", Mock(return_value="3"))
        cli._handle_project_menu(project)

        assert "タスク: 1 件中、0 件完了" in capsys.readouterr().out

    def test取得失敗を表示して戻る(
        self,
        cli: ClickCli,
        project: ProjectViewModel,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        """プロジェクト取得失敗時にエラーを表示する."""
        cli.app.project_controller.handle_get.return_value = OperationResult.fail(
            "取得エラー"
        )
        cli._handle_project_menu(project)

        assert "取得エラー" in capsys.readouterr().err

    def test無効な選択後もメニューを表示する(
        self, cli: ClickCli, project: ProjectViewModel, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """無効な選択では終了せず再度プロジェクトを取得する."""
        monkeypatch.setattr(click, "prompt", Mock(side_effect=["invalid", "3"]))
        cli._handle_project_menu(project)

        assert cli.app.project_controller.handle_get.call_args_list == [
            call(project.id),
            call(project.id),
        ]


class TestCreateTask:
    """タスク作成を検証する."""

    def test実際のプロンプトで空欄の既定値を使用する(self, cli: ClickCli) -> None:
        """Clickのプロンプトに空欄を入力した場合の既定値を確認する."""

        @click.command()
        def command() -> None:
            cli._create_task("project-id")

        result = CliRunner().invoke(command, input="名前\n\n\n")
        if result.exception is not None:
            raise result.exception

        assert cli.app.task_controller.handle_create.call_args == call(
            title="名前", description="", project_id="project-id", priority="MEDIUM"
        )

    @pytest.mark.parametrize(
        ("choice", "priority"),
        [("1", "LOW"), ("2", "MEDIUM"), ("3", "HIGH"), ("invalid", "MEDIUM")],
    )
    def test入力をコントローラーに渡す(
        self, cli: ClickCli, monkeypatch: pytest.MonkeyPatch, choice: str, priority: str
    ) -> None:
        """優先度の選択とプロジェクトIDをタスク作成に渡す."""
        monkeypatch.setattr(click, "prompt", Mock(side_effect=["名前", "説明", choice]))
        cli._create_task("project-id")

        assert cli.app.task_controller.handle_create.call_args == call(
            title="名前", description="説明", project_id="project-id", priority=priority
        )

    def test作成結果を返す(
        self, cli: ClickCli, task: TaskViewModel, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """成功時に作成したタスクを返す."""
        monkeypatch.setattr(click, "prompt", Mock(side_effect=["名前", "", "2"]))

        assert cli._create_task("project-id") is task

    def test作成失敗時は結果を返さない(
        self, cli: ClickCli, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """失敗時にNoneを返す."""
        monkeypatch.setattr(click, "prompt", Mock(side_effect=["名前", "", "2"]))
        cli.app.task_controller.handle_create.return_value = OperationResult.fail(
            "作成エラー"
        )

        assert cli._create_task("project-id") is None

    def test作成失敗を表示する(
        self,
        cli: ClickCli,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        """失敗時にエラーを表示する."""
        monkeypatch.setattr(click, "prompt", Mock(side_effect=["名前", "", "2"]))
        cli.app.task_controller.handle_create.return_value = OperationResult.fail(
            "作成エラー"
        )
        cli._create_task("project-id")

        assert "作成エラー" in capsys.readouterr().err


class TestAddTask:
    """プロジェクトへのタスク追加を検証する."""

    def test作成成功時に一覧を更新する(
        self,
        cli: ClickCli,
        project: ProjectViewModel,
        task: TaskViewModel,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """作成成功時に再取得した一覧を保存する."""
        cli.current_projects = []
        monkeypatch.setattr(cli, "_create_task", Mock(return_value=task))
        cli._add_task_to_project(project)

        assert cli.current_projects == [project]

    def test一覧取得に失敗した場合は既存の一覧を維持する(
        self,
        cli: ClickCli,
        project: ProjectViewModel,
        task: TaskViewModel,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """再取得に失敗しても現在の一覧を変更しない."""
        monkeypatch.setattr(cli, "_create_task", Mock(return_value=task))
        cli.app.project_controller.handle_list.return_value = OperationResult.fail(
            "一覧エラー"
        )
        cli._add_task_to_project(project)

        assert cli.current_projects == [project]

    def test作成失敗時に一覧を再取得しない(
        self, cli: ClickCli, project: ProjectViewModel, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """作成に失敗した場合は一覧を再取得しない."""
        monkeypatch.setattr(cli, "_create_task", Mock(return_value=None))
        cli._add_task_to_project(project)

        assert cli.app.project_controller.handle_list.call_count == 0


class TestEditProject:
    """プロジェクト編集を検証する."""

    @pytest.mark.parametrize(
        "case",
        [
            (("", ""), (None, None)),
            (("新名前", "新説明"), ("新名前", "新説明")),
        ],
    )
    def test変更内容を渡す(
        self,
        cli: ClickCli,
        project: ProjectViewModel,
        monkeypatch: pytest.MonkeyPatch,
        case: tuple[tuple[str, str], tuple[str | None, str | None]],
    ) -> None:
        """空欄をNoneに変換して変更内容を渡す."""
        (name, description), (expected_name, expected_description) = case
        monkeypatch.setattr(click, "prompt", Mock(side_effect=[name, description]))
        cli._edit_project(project)

        assert cli.app.project_controller.handle_update.call_args == call(
            project_id="project-id",
            name=expected_name,
            description=expected_description,
        )

    @pytest.mark.parametrize(
        "case",
        [("success", "プロジェクトが正常に更新されました!"), ("error", "更新エラー")],
    )
    def test更新結果を表示する(
        self,
        cli: ClickCli,
        project: ProjectViewModel,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
        case: tuple[str, str],
    ) -> None:
        """更新の成功または失敗を表示する."""
        status, message = case
        monkeypatch.setattr(click, "prompt", Mock(side_effect=["", ""]))
        if status == "error":
            cli.app.project_controller.handle_update.return_value = (
                OperationResult.fail(message)
            )
        cli._edit_project(project)
        output = capsys.readouterr()

        assert message in (output.out if status == "success" else output.err)


class TestSelection:
    """メインメニューの選択を検証する."""

    @pytest.mark.parametrize(
        ("selection", "method", "expected"),
        [
            (" NP ", "_create_new_project", call()),
            ("1", "_handle_project_selection", call(1)),
            (" 1.A ", "_handle_task_selection", call(1, "a")),
        ],
    )
    def test入力に対応する操作を呼び出す(
        self,
        cli: ClickCli,
        monkeypatch: pytest.MonkeyPatch,
        selection: str,
        method: str,
        expected: object,
    ) -> None:
        """入力を正規化して対応する操作を呼び出す."""
        handler = Mock()
        monkeypatch.setattr(cli, method, handler)
        monkeypatch.setattr(click, "prompt", Mock(return_value=selection))
        cli._handle_selection()

        assert handler.call_args == expected

    @pytest.mark.parametrize("selection", ["abc", "1.a.b"])
    def test不正な入力を表示する(
        self,
        cli: ClickCli,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
        selection: str,
    ) -> None:
        """形式が不正な入力にエラーを表示する."""
        monkeypatch.setattr(click, "prompt", Mock(return_value=selection))
        cli._handle_selection()

        assert "無効な選択です。" in capsys.readouterr().err

    @pytest.mark.parametrize("number", [0, 2])
    def test範囲外のプロジェクト番号を表示する(
        self, cli: ClickCli, capsys: pytest.CaptureFixture[str], number: int
    ) -> None:
        """範囲外のプロジェクト番号を拒否する."""
        cli._handle_project_selection(number)

        assert "無効なプロジェクト番号です。" in capsys.readouterr().err

    def test有効なプロジェクトを開く(
        self, cli: ClickCli, project: ProjectViewModel, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """番号に対応するプロジェクトメニューを開く."""
        menu = Mock()
        monkeypatch.setattr(cli, "_handle_project_menu", menu)
        cli._handle_project_selection(1)

        assert menu.call_args == call(project)

    def test範囲外のタスク用プロジェクト番号を表示する(
        self, cli: ClickCli, capsys: pytest.CaptureFixture[str]
    ) -> None:
        """タスク選択時に範囲外のプロジェクト番号を拒否する."""
        cli._handle_task_selection(2, "a")

        assert "無効なプロジェクト番号です。" in capsys.readouterr().err

    @pytest.mark.parametrize("letter", ["b", "0"])
    def test範囲外のタスク文字を表示する(
        self, cli: ClickCli, capsys: pytest.CaptureFixture[str], letter: str
    ) -> None:
        """範囲外のタスク文字を拒否する."""
        cli._handle_task_selection(1, letter)

        assert "無効なタスク文字です。" in capsys.readouterr().err

    def test有効なタスクを開く(
        self, cli: ClickCli, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """文字に対応するタスクの詳細を開く."""
        menu = Mock()
        monkeypatch.setattr(cli, "_display_task_menu", menu)
        cli._handle_task_selection(1, "a")

        assert menu.call_args == call("task-id")


class TestCreateProject:
    """プロジェクト作成を検証する."""

    def test入力をコントローラーに渡す(
        self, cli: ClickCli, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """入力された名前と説明を作成処理に渡す."""
        monkeypatch.setattr(click, "prompt", Mock(side_effect=["名前", "説明"]))
        cli._create_new_project()

        assert cli.app.project_controller.handle_create.call_args == call(
            "名前", "説明"
        )

    @pytest.mark.parametrize(
        "case",
        [("success", "プロジェクトが正常に作成されました!"), ("error", "作成エラー")],
    )
    def test作成結果を表示する(
        self,
        cli: ClickCli,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
        case: tuple[str, str],
    ) -> None:
        """作成の成功または失敗を表示する."""
        status, message = case
        monkeypatch.setattr(click, "prompt", Mock(side_effect=["名前", "説明"]))
        if status == "error":
            cli.app.project_controller.handle_create.return_value = (
                OperationResult.fail(message)
            )
        cli._create_new_project()
        output = capsys.readouterr()

        assert message in (output.out if status == "success" else output.err)


class TestTaskMenu:
    """タスク詳細の表示を検証する."""

    def testタスク詳細を表示する(
        self,
        cli: ClickCli,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        """取得したタスクの詳細と操作を表示する."""
        monkeypatch.setattr(click, "prompt", Mock(return_value=""))
        cli._display_task_menu("task-id")

        output = capsys.readouterr().out

        assert all(
            text in output
            for text in (
                (
                    "タイトル:  タスク\n説明:      タスクの説明\n"
                    "状態:      [TODO]\n優先度:    中"
                ),
                "[1] タイトルを編集",
                "[2] 説明を編集",
                "[3] 優先度を編集",
                "[4] タスクを完了",
                "[5] タスクを削除",
                "[Enter] メインメニューに戻る",
            )
        )

    def test取得失敗を表示する(
        self, cli: ClickCli, capsys: pytest.CaptureFixture[str]
    ) -> None:
        """タスク取得失敗時にエラーを表示する."""
        cli.app.task_controller.handle_get.return_value = OperationResult.fail(
            "取得エラー"
        )
        cli._display_task_menu("task-id")

        assert "取得エラー" in capsys.readouterr().err


class TestTaskMenuChoice:
    """タスクメニューの選択を検証する."""

    @pytest.mark.parametrize(
        ("choice", "expected"),
        [
            ("1", ("_update_task_field", ("task-id", "title", "新しいタイトル"))),
            (
                "2",
                ("_update_task_field", ("task-id", "description", "新しい説明")),
            ),
            ("3", ("_update_task_priority", ("task-id",))),
            ("4", ("_complete_task", ("task-id",))),
            ("5", ("_delete_task", ("task-id",))),
            ("", None),
            ("invalid", None),
        ],
    )
    def test選択に対応する操作を呼び出す(
        self,
        cli: ClickCli,
        monkeypatch: pytest.MonkeyPatch,
        choice: str,
        expected: tuple[str, tuple[str, ...]] | None,
    ) -> None:
        """選択した操作だけを実行する."""
        calls: list[tuple[str, tuple[str, ...]]] = []
        methods = (
            "_update_task_field",
            "_update_task_priority",
            "_complete_task",
            "_delete_task",
        )
        for method in methods:
            monkeypatch.setattr(
                cli,
                method,
                lambda *args, method=method: calls.append((method, args)),
            )

        cli._handle_task_menu_choice("task-id", choice)

        assert calls == ([expected] if expected is not None else [])


class TestUpdateTaskField:
    """タスクの項目更新を検証する."""

    @pytest.mark.parametrize(
        ("field", "prompt"),
        [("title", "新しいタイトル"), ("description", "新しい説明")],
    )
    def test入力を指定項目として更新する(
        self,
        cli: ClickCli,
        monkeypatch: pytest.MonkeyPatch,
        field: str,
        prompt: str,
    ) -> None:
        """入力された値を指定したタスク項目の更新に渡す."""
        monkeypatch.setattr(click, "prompt", Mock(return_value="更新値"))

        cli._update_task_field("task-id", field, prompt)

        assert cli.app.task_controller.handle_update.call_args == call(
            "task-id", **{field: "更新値"}
        )

    def test更新失敗を表示して一時停止する(
        self,
        cli: ClickCli,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        """更新失敗時にエラーを表示して一時停止する."""
        monkeypatch.setattr(click, "prompt", Mock(return_value="更新値"))
        cli.app.task_controller.handle_update.return_value = OperationResult.fail(
            "更新エラー"
        )

        cli._update_task_field("task-id", "title", "新しいタイトル")
        output = capsys.readouterr()

        assert ("更新エラー" in output.err, click.pause.call_count) == (True, 1)


class TestDeleteTask:
    """タスク削除を検証する."""

    def test確認をキャンセルすると削除しない(
        self, cli: ClickCli, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """確認をキャンセルした場合は削除処理を呼び出さない."""
        monkeypatch.setattr(click, "confirm", Mock(return_value=False))

        cli._delete_task("task-id")

        assert cli.app.task_controller.handle_delete.call_count == 0

    def test削除成功を表示する(
        self,
        cli: ClickCli,
        task: TaskViewModel,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        """削除成功時に完了メッセージを表示する."""
        monkeypatch.setattr(click, "confirm", Mock(return_value=True))
        cli.app.task_controller.handle_delete.return_value = OperationResult.succeed(
            task
        )

        cli._delete_task("task-id")
        output = capsys.readouterr().out

        assert (
            cli.app.task_controller.handle_delete.call_args,
            "タスクが正常に削除されました" in output,
        ) == (call("task-id"), True)

    def test削除失敗を表示して一時停止する(
        self,
        cli: ClickCli,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        """削除失敗時にエラーを表示して一時停止する."""
        monkeypatch.setattr(click, "confirm", Mock(return_value=True))
        cli.app.task_controller.handle_delete.return_value = OperationResult.fail(
            "削除エラー"
        )

        cli._delete_task("task-id")
        output = capsys.readouterr()

        assert (
            cli.app.task_controller.handle_delete.call_args,
            "削除エラー" in output.err,
            click.pause.call_count,
        ) == (call("task-id"), True, 1)


class TestUpdateTaskPriority:
    """優先度の更新を検証する."""

    @pytest.mark.parametrize(
        ("choice", "expected"),
        [
            ("1", call(task_id="task-id", priority="LOW")),
            ("2", call(task_id="task-id", priority="MEDIUM")),
            ("3", call(task_id="task-id", priority="HIGH")),
            ("invalid", None),
        ],
    )
    def test選択した優先度を更新する(
        self,
        cli: ClickCli,
        monkeypatch: pytest.MonkeyPatch,
        choice: str,
        expected: object,
    ) -> None:
        """有効な選択だけを更新処理に渡す."""
        monkeypatch.setattr(click, "prompt", Mock(return_value=choice))
        cli._update_task_priority("task-id")

        assert cli.app.task_controller.handle_update.call_args == expected

    def test更新失敗を表示する(
        self,
        cli: ClickCli,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        """優先度の更新失敗時にエラーを表示する."""
        monkeypatch.setattr(click, "prompt", Mock(return_value="1"))
        cli.app.task_controller.handle_update.return_value = OperationResult.fail(
            "更新エラー"
        )
        cli._update_task_priority("task-id")

        assert "更新エラー" in capsys.readouterr().err


class TestCompleteTask:
    """タスクの完了を検証する."""

    @pytest.mark.parametrize(("notes", "expected"), [("", None), ("メモ", "メモ")])
    def test完了メモを渡す(
        self,
        cli: ClickCli,
        monkeypatch: pytest.MonkeyPatch,
        notes: str,
        expected: str | None,
    ) -> None:
        """空欄をNoneに変換して完了処理に渡す."""
        monkeypatch.setattr(click, "prompt", Mock(return_value=notes))
        cli._complete_task("task-id")

        assert cli.app.task_controller.handle_complete.call_args == call(
            task_id="task-id", notes=expected
        )

    def test完了失敗を表示する(
        self,
        cli: ClickCli,
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        """完了失敗時にエラーを表示する."""
        monkeypatch.setattr(click, "prompt", Mock(return_value=""))
        cli.app.task_controller.handle_complete.return_value = OperationResult.fail(
            "完了エラー"
        )
        cli._complete_task("task-id")

        assert "完了エラー" in capsys.readouterr().err
