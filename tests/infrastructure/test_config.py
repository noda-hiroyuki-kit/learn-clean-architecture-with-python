# MIT License
# Copyright (c) 2026 Noda Hiroyuki.
"""アプリの設定のテスト."""

import pytest

from todo_app.infrastructure.config import Config, RepositoryType


class TestConfig:
    """アプリの設定を検証する."""

    class TestGetRepositoryType:
        """リポジトリ種類の取得を検証する."""

        def test環境変数が未設定の場合はメモリを返す(
            self, monkeypatch: pytest.MonkeyPatch
        ) -> None:
            """環境変数が未設定の場合は既定のリポジトリ種類を返す."""
            monkeypatch.delenv("TODO_REPOSITORY_TYPE", raising=False)

            assert Config.get_repository_type() is RepositoryType.MEMORY

        @pytest.mark.parametrize(
            ("value", "expected"),
            [
                ("memory", RepositoryType.MEMORY),
                ("MeMoRy", RepositoryType.MEMORY),
                ("file", RepositoryType.FILE),
                ("FILE", RepositoryType.FILE),
            ],
        )
        def test有効な環境変数からリポジトリ種類を取得する(
            self, monkeypatch: pytest.MonkeyPatch, value: str, expected: RepositoryType
        ) -> None:
            """環境変数の大文字と小文字を区別せずに種類を取得する."""
            monkeypatch.setenv("TODO_REPOSITORY_TYPE", value)

            assert Config.get_repository_type() is expected

        @pytest.mark.parametrize("value", ["UNKNOWN", "", " file "])
        def test無効な環境変数は元の値を含むエラーになる(
            self, monkeypatch: pytest.MonkeyPatch, value: str
        ) -> None:
            """無効な設定値を含むValueErrorを送出する."""
            monkeypatch.setenv("TODO_REPOSITORY_TYPE", value)

            with pytest.raises(
                ValueError, match="無効なリポジトリタイプです"
            ) as exc_info:
                Config.get_repository_type()

            assert str(exc_info.value) == f"無効なリポジトリタイプです: {value}"

        def test無効な環境変数のエラーは元の例外を保持する(
            self, monkeypatch: pytest.MonkeyPatch
        ) -> None:
            """変換時のValueErrorを原因として保持する."""
            monkeypatch.setenv("TODO_REPOSITORY_TYPE", "invalid")

            with pytest.raises(
                ValueError, match="無効なリポジトリタイプです"
            ) as exc_info:
                Config.get_repository_type()

            assert isinstance(exc_info.value.__cause__, ValueError)
