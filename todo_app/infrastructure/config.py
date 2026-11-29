# https://github.com/PacktPublishing/Clean-Architecture-with-Python
# SPDX-License-Identifier: MIT
# MIT License
# Copyright (c) 2024 Packt
# Copyright (c) 2026 Noda Hiroyuki
"""アプリの設定を管理するモジュール."""

import os
from enum import Enum
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


class RepositoryType(Enum):
    """アプリで使用するリポジトリの種類を表す列挙型."""

    MEMORY = "memory"
    FILE = "file"


class Config:
    """アプリの設定を管理するクラス."""

    DEFAULT_REPOSITORY_TYPE: RepositoryType = RepositoryType.MEMORY
    DEFAULT_DATA_DIR = "repo_data"

    @classmethod
    def get_repository_type(cls) -> RepositoryType:
        """設定されているリポジトリの種類を取得する.

        Returns:
            RepositoryType: 設定されているリポジトリの種類.

        Raises:
            ValueError: 無効なリポジトリタイプが設定されている場合.

        """
        repo_type_str = os.getenv(
            "TODO_REPOSITORY_TYPE", cls.DEFAULT_REPOSITORY_TYPE.value
        )
        try:
            return RepositoryType(repo_type_str.lower())
        except ValueError as e:
            msg = f"無効なリポジトリタイプです: {repo_type_str}"
            raise ValueError(msg) from e

    @classmethod
    def get_data_directory(cls) -> Path:
        """データディレクトリのパスを取得する.

        Returns:
            Path: データディレクトリのパス.

        """
        data_dir = os.getenv("TODO_DATA_DIR", cls.DEFAULT_DATA_DIR)
        path = Path(data_dir)
        path.mkdir(parents=True, exist_ok=True)
        return path
