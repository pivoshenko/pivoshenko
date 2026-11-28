"""Module that contains tests for the repository policies script."""

from __future__ import annotations

import importlib

from typing import TYPE_CHECKING

import pytest


if TYPE_CHECKING:
    from types import ModuleType

    from pytest_mock import MockerFixture


@pytest.fixture
def policies(monkeypatch: pytest.MonkeyPatch) -> ModuleType:
    # The module builds its HTTP client from GH_TOKEN at import time, so fake it before importing
    monkeypatch.setenv("GH_TOKEN", "test-token")
    monkeypatch.setenv("GITHUB_REPOSITORY_OWNER", "octocat")
    return importlib.import_module("set_repository_policies")


def test_set_fork_name_adds_prefix(policies: ModuleType, mocker: MockerFixture) -> None:
    rename = mocker.patch.object(policies, "rename_repository")
    policies.set_fork_name("ruff")
    rename.assert_called_once_with("ruff", "fork-ruff")


def test_set_fork_name_skips_prefixed(policies: ModuleType, mocker: MockerFixture) -> None:
    rename = mocker.patch.object(policies, "rename_repository")
    policies.set_fork_name("fork-ruff")
    rename.assert_not_called()


def test_list_repositories_excludes_forks_and_archived(
    policies: ModuleType, mocker: MockerFixture
) -> None:
    response = mocker.Mock()
    response.json.return_value = [
        {"name": "kept", "fork": False, "archived": False},
        {"name": "forked", "fork": True, "archived": False},
        {"name": "archived", "fork": False, "archived": True},
    ]
    mocker.patch.object(policies.api, "get", return_value=response)
    assert policies.list_repositories() == ["kept"]
    assert policies.list_forked_repositories() == ["forked"]
