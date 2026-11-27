# https://github.com/PacktPublishing/Clean-Architecture-with-Python
# SPDX-License-Identifier: MIT
# MIT License
# Copyright (c) 2024 Packt
# Copyright (c) 2026 Noda Hiroyuki.
"""Click CLIアプリケーションモジュール."""

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

import click

from todo_app.domain.value_object import Priority

if TYPE_CHECKING:
    from todo_app.infrastructure.configuration.container import Application
    from todo_app.interfaces.view_models.project_vm import ProjectViewModel
    from todo_app.interfaces.view_models.task_vm import TaskViewModel


class ClickCli:
    """Click CLIアプリケーションクラス."""

    def __init__(self, app: Application) -> None:
        """Click CLIアプリケーションの初期化."""
        self.app = app

    def run(self) -> int:
        """Click CLIアプリケーションを実行する."""
        try:
            while True:
                self._display_projects()
                self._handle_selection()
        except KeyboardInterrupt, click.Abort:
            click.echo("\nGoodbye!")
            return 0

    def _display_projects(self) -> None:
        """プロジェクト一覧を表示する."""
        click.clear()
        click.echo("\nプロジェクト: [ 'np' で新しいプロジェクトを作成]")

        result = self.app.project_controller.handle_list()
        if not result.is_success:
            click.secho(result.error.message, fg="red", err=True)
            return

        self.current_projects = result.success
        for i, project in enumerate(self.current_projects, 1):
            click.echo(f"[{i}] プロジェクト: {project.name}")
            for j, task in enumerate(project.tasks):
                task_letter = chr(97 + j)
                msg = (
                    f"  [{task_letter}] {task.title} "
                    f"{task.status_display} {task.priority_display}"
                )
                click.echo(msg)

    def _handle_project_menu(self, project: ProjectViewModel) -> None:
        """プロジェクトメニューの操作を処理する."""
        while True:
            result = self.app.project_controller.handle_get(project.id)
            if not result.is_success:
                click.secho(result.error.message, fg="red", err=True)
                return
            project = result.success

            click.clear()
            click.echo(f"\nプロジェクト: {project.name}")
            click.echo(f"ステータス: {project.status_display}")
            click.echo(f"説明: {project.description}")
            msg = (
                f"\nタスク: {project.task_count} 件中、"
                f"{project.completed_task_count} 件完了"
            )
            click.echo(msg)
            click.echo("\n操作:")
            should_return_to_main_menu = False
            detail_menu = self._factory_detail_menu(project)
            if detail_menu:
                detail_menu.display()
                should_return_to_main_menu = detail_menu.handle(project)
            if should_return_to_main_menu:
                return

    def _factory_detail_menu(
        self, project: ProjectViewModel
    ) -> _DetailProjectMenu | None:
        for menu in [self._InboxProjectMenu(self), self._RegularProjectMenu(self)]:
            if menu.is_applicable(project):
                return menu
        return None

    class _DetailProjectMenu(ABC):
        """プロジェクト詳細メニューの基底クラス."""

        def __init__(self, cli: ClickCli) -> None:
            """コンストラクタ."""
            self.cli = cli

        @abstractmethod
        def is_applicable(self, project: ProjectViewModel) -> bool:
            """このメニューが適用可能かどうかを判定する.

            Args:
                project (ProjectViewModel): プロジェクトビュー

            Returns:
                bool: 適用可能かどうか

            """
            raise NotImplementedError

        @abstractmethod
        def display(self) -> None:
            """このメニューを表示する."""
            raise NotImplementedError

        @abstractmethod
        def handle(self, project: ProjectViewModel) -> bool:
            """このメニューの操作を処理する.

            Args:
                project (ProjectViewModel): プロジェクトビュー

            Returns:
                bool: メニューを終了するかどうか

            """
            raise NotImplementedError

    class _InboxProjectMenu(_DetailProjectMenu):
        """INBOXプロジェクト用の詳細メニュー."""

        def is_applicable(self, project: ProjectViewModel) -> bool:
            """このメニューが適用可能かどうかを判定する.

            Args:
                project (ProjectViewModel): プロジェクトビュー

            Returns:
                bool: 適用可能かどうか

            """
            return project.project_type == "INBOX"

        def display(self) -> None:
            """このメニューを表示する."""
            click.echo("[1] プロジェクトにタスクを追加")
            click.echo("[2] メインメニューに戻る")

        def handle(self, project: ProjectViewModel) -> bool:
            """このメニューの操作を処理する.

            Args:
                project (ProjectViewModel): プロジェクトビュー

            """
            choice = click.prompt("操作を選択", type=str, default="2")
            if choice == "1":
                self.cli._add_task_to_project(project)  # noqa: SLF001
            elif choice == "2":
                return True
            return False

    class _RegularProjectMenu(_DetailProjectMenu):
        """通常プロジェクト用の詳細メニュー."""

        def is_applicable(self, project: ProjectViewModel) -> bool:
            """このメニューが適用可能かどうかを判定する.

            Args:
                project (ProjectViewModel): プロジェクトビュー

            Returns:
                bool: 適用可能かどうか

            """
            return project.project_type != "INBOX"

        def display(self) -> None:
            """このメニューを表示する."""
            click.echo("[1] プロジェクトを編集")
            click.echo("[2] プロジェクトにタスクを追加")
            click.echo("[3] メインメニューに戻る")

        def handle(self, project: ProjectViewModel) -> bool:
            """このメニューの操作を処理する.

            Args:
                project (ProjectViewModel): プロジェクトビュー

            Returns:
                bool: メニューを終了するかどうか

            """
            choice = click.prompt("操作を選択", type=str, default="3")
            if choice == "1":
                self.cli._edit_project(project)  # noqa: SLF001
            elif choice == "2":
                self.cli._add_task_to_project(project)  # noqa: SLF001
            elif choice == "3":
                return True
            return False

    def _create_task(self, project_id: str) -> TaskViewModel | None:
        """新しいタスクを作成する."""
        click.echo("\n新しいタスクを作成")
        title = click.prompt("タスク名", type=str)
        description = click.prompt("説明", type=str, default="")

        # Priority selection
        click.echo("\n優先度:")
        click.echo("[1] 低")
        click.echo("[2] 中")
        click.echo("[3] 高")
        priority_choice = click.prompt("優先度を選択", type=str, default="2")

        priority_map = {"1": "LOW", "2": "MEDIUM", "3": "HIGH"}
        priority = priority_map.get(priority_choice, "MEDIUM")

        # Create the task
        result = self.app.task_controller.handle_create(
            title=title,
            description=description,
            project_id=project_id,
            priority=priority,
        )

        if not result.is_success:
            click.secho(result.error.message, fg="red", err=True)
            return None

        click.echo("タスクが正常に作成されました!")
        return result.success

    def _add_task_to_project(self, project: ProjectViewModel) -> None:
        """プロジェクトに新しいタスクを追加する."""
        task = self._create_task(project.id)
        if task:
            refresh_result = self.app.project_controller.handle_list()
            if refresh_result.is_success:
                self.current_projects = refresh_result.success
        click.pause()

    def _edit_project(self, project: ProjectViewModel) -> None:
        """プロジェクトの詳細を編集する."""
        click.echo("\nプロジェクトを編集")
        click.echo("空欄のままにすると現在の値が保持されます")

        current_name = project.name
        current_description = project.description

        # Show current values and get new ones
        click.echo(f"\n現在の名前: {current_name}")
        new_name = click.prompt("新しい名前", type=str, default="", show_default=False)

        click.echo(f"\n現在の説明: {current_description}")
        new_description = click.prompt(
            "新しい説明", type=str, default="", show_default=False
        )

        # Only update if new values were provided
        result = self.app.project_controller.handle_update(
            project_id=project.id,
            name=new_name or None,
            description=new_description or None,
        )

        if result.is_success:
            click.echo("プロジェクトが正常に更新されました!")
        else:
            click.secho(result.error.message, fg="red", err=True)

        click.pause()

    def _handle_selection(self) -> None:
        """プロジェクト/タスクの選択を処理する."""
        selection = (
            click.prompt(
                "\nプロジェクト または タスクを選択してください (例, '1' または '1.a')",
                type=str,
                show_default=False,
            )
            .strip()
            .lower()
        )
        if selection == "np":
            self._create_new_project()
            return
        try:
            if "." in selection:
                project_num, task_letter = selection.split(".")
                self._handle_task_selection(int(project_num), task_letter)
            else:  # Project selection
                self._handle_project_selection(int(selection))
        except ValueError, IndexError:
            msg = (
                "無効な選択です。"
                "プロジェクトは '1'、タスクは '1.a' の形式で指定してください。"
            )
            click.secho(
                msg,
                fg="red",
                err=True,
            )

    def _handle_project_selection(self, project_num: int) -> None:
        """プロジェクト選択を処理する."""
        if not 1 <= project_num <= len(self.current_projects):
            click.secho("無効なプロジェクト番号です。", fg="red", err=True)
            return

        project = self.current_projects[project_num - 1]
        self._handle_project_menu(project)

    def _handle_task_selection(self, project_num: int, task_letter: str) -> None:
        """タスク選択を処理する."""
        if not 1 <= project_num <= len(self.current_projects):
            click.secho("無効なプロジェクト番号です。", fg="red", err=True)
            return

        project = self.current_projects[project_num - 1]
        task_index = ord(task_letter) - ord("a")

        if not 0 <= task_index < len(project.tasks):
            click.secho("無効なタスク文字です。", fg="red", err=True)
            return

        task = project.tasks[task_index]
        self._display_task_menu(task.id)

    def _create_new_project(self) -> None:
        """新しいプロジェクトを作成する."""
        name = click.prompt("プロジェクト名", type=str)
        description = click.prompt("説明 (任意)", type=str, default="")

        result = self.app.project_controller.handle_create(name, description)
        if not result.is_success:
            click.secho(result.error.message, fg="red", err=True)
        else:
            click.echo("プロジェクトが正常に作成されました!")

    def _display_task_menu(self, task_id: str) -> None:
        """タスクメニューを表示する."""
        result = self.app.task_controller.handle_get(task_id)
        if not result.is_success:
            click.secho(result.error.message, fg="red", err=True)
            return
        task = result.success
        click.clear()
        click.echo("\nTASKタスクの詳細")
        click.echo("=" * 40)
        click.echo(f"タイトル:  {task.title}")
        click.echo(f"説明:      {task.description}")
        click.echo(f"状態:      {task.status_display}")
        click.echo(f"優先度:    {task.priority_display}")
        if task.completion_info:
            click.echo(f"完了情報:  {task.completion_info}")
        click.echo("=" * 40)

        # Display simplified action menu
        click.echo("\n操作内容:")
        click.echo("[1] タイトルを編集")
        click.echo("[2] 説明を編集")
        click.echo("[3] 優先度を編集")
        click.echo("[4] タスクを完了")
        click.echo("[5] タスクを削除")
        click.echo("[Enter] メインメニューに戻る")

        choice = click.prompt("操作を選択してください", type=str, default="")
        self._handle_task_menu_choice(task_id, choice)

    def _handle_task_menu_choice(self, task_id: str, choice: str) -> None:
        """タスクメニューの選択を処理する."""
        actions = {
            "1": lambda: self._update_task_field(task_id, "title", "新しいタイトル"),
            "2": lambda: self._update_task_field(task_id, "description", "新しい説明"),
            "3": lambda: self._update_task_priority(task_id),
            "4": lambda: self._complete_task(task_id),
            "5": lambda: self._delete_task(task_id),
        }
        action = actions.get(choice)
        if action is not None:
            action()

    def _update_task_field(self, task_id: str, field: str, prompt: str) -> None:
        """タスクの指定された項目を更新する."""
        value = click.prompt(prompt, type=str)
        result = self.app.task_controller.handle_update(task_id, **{field: value})
        if not result.is_success:
            click.secho(result.error.message, fg="red", err=True)
            click.pause()

    def _delete_task(self, task_id: str) -> None:
        """タスクを削除する."""
        if not click.confirm("本当にこのタスクを削除しますか?"):
            return
        result = self.app.task_controller.handle_delete(task_id)
        if result.is_success:
            click.echo("タスクが正常に削除されました")
            return
        click.secho(result.error.message, fg="red", err=True)
        click.pause()

    def _update_task_priority(self, task_id: str) -> None:
        """タスクの優先度を更新する."""
        priorities = {"1": Priority.LOW, "2": Priority.MEDIUM, "3": Priority.HIGH}

        click.echo("\n優先度を選択してください:")
        for key, priority in priorities.items():
            click.echo(f"[{key}] {priority.name}")

        choice = click.prompt("優先度を選択してください", type=str)
        if choice in priorities:
            result = self.app.task_controller.handle_update(
                task_id=str(task_id), priority=priorities[choice].name
            )
            if not result.is_success:
                click.secho(result.error.message, fg="red", err=True)

    def _complete_task(self, task_id: str) -> None:
        """タスクを完了する."""
        notes = click.prompt("完了メモ(任意)", type=str, default="")
        result = self.app.task_controller.handle_complete(
            task_id=str(task_id), notes=notes or None
        )
        if not result.is_success:
            click.secho(result.error.message, fg="red", err=True)
