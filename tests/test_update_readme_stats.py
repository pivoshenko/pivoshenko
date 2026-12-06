"""Module that contains tests for the README stats script."""

from __future__ import annotations

import re
import pathlib

from typing import TYPE_CHECKING

import pytest
import update_readme_stats


if TYPE_CHECKING:
    from pathlib import Path

    from pytest_mock import MockerFixture


def _pr(owner: str, name: str, stars: int) -> dict:
    return {
        "repository": {
            "nameWithOwner": f"{owner}/{name}",
            "url": f"https://github.com/{owner}/{name}",
            "stargazerCount": stars,
            "owner": {"login": owner},
        },
    }


def _card(stars: str, commits: str, pull_requests: str, issues: str) -> str:
    return (
        '<svg><text x="60">stars</text>\n'
        f'<text id="stat-stars" x="122" font-weight="700">{stars}</text>\n'
        f'<text id="stat-commits" x="428">{commits}</text>\n'
        f'<text id="stat-pull-requests" x="734">{pull_requests}</text>\n'
        f'<text id="stat-issues" x="1040">{issues}</text></svg>\n'
    )


def _page(nodes: list[dict], *, has_next: bool) -> dict:
    return {
        "user": {
            "pullRequests": {
                "pageInfo": {"hasNextPage": has_next, "endCursor": "cursor"},
                "nodes": nodes,
            },
        },
    }


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (0, "0"),
        (999, "999"),
        (1_000, "1.0k"),
        (1_550, "1.6k"),
        (999_999, "1000.0k"),
        (1_000_000, "1.0M"),
        (2_340_000, "2.3M"),
    ],
)
def test_fmt(value: int, expected: str) -> None:
    assert update_readme_stats.fmt(value) == expected


def test_render_stats_formats_every_counter() -> None:
    stats = update_readme_stats.Stats(stars=1_500, commits=42, pull_requests=7, issues=2_000_000)
    rendered = update_readme_stats.render_stats(stats)
    assert rendered.startswith("## Stats\n\n")
    for value in ("**1.5k**", "**42**", "**7**", "**2.0M**"):
        assert value in rendered


def test_render_notable_empty() -> None:
    rendered = update_readme_stats.render_notable([])
    assert rendered == "## Notable Contributions\n\n*No notable contributions found.*"


def test_render_notable_lists_links() -> None:
    contributions = [
        {"repo": "astral-sh/uv", "repo_url": "https://github.com/astral-sh/uv", "stars": 80_000},
    ]
    rendered = update_readme_stats.render_notable(contributions)
    assert "- [astral-sh/uv](https://github.com/astral-sh/uv)" in rendered
    assert rendered.endswith("80.0k")


def test_render_updated_is_a_date() -> None:
    assert re.fullmatch(r"\*Updated: \d{4}-\d{2}-\d{2}\*", update_readme_stats.render_updated())


def test_update_readme_replaces_marker_regions(tmp_path: Path) -> None:
    readme = tmp_path / "README.md"
    readme.write_text(
        "# Intro\n"
        "<!-- STATS:START -->\nold stats\n<!-- STATS:END -->\n"
        "middle\n"
        "<!-- NOTABLE:START -->\nold notable\n<!-- NOTABLE:END -->\n"
        "<!-- UPDATED:START -->\nold date\n<!-- UPDATED:END -->\n"
        "footer\n",
    )
    update_readme_stats.update_readme(str(readme), "new stats", "new notable", "new date")
    assert readme.read_text() == (
        "# Intro\n"
        "<!-- STATS:START -->\nnew stats\n<!-- STATS:END -->\n"
        "middle\n"
        "<!-- NOTABLE:START -->\nnew notable\n<!-- NOTABLE:END -->\n"
        "<!-- UPDATED:START -->\nnew date\n<!-- UPDATED:END -->\n"
        "footer\n"
    )


def test_update_readme_skips_missing_marker(tmp_path: Path) -> None:
    readme = tmp_path / "README.md"
    original = "<!-- STATS:START -->\nold\n<!-- STATS:END -->\nno other markers\n"
    readme.write_text(original)
    update_readme_stats.update_readme(str(readme), "new", "notable", "date")
    assert readme.read_text() == original.replace("old", "new")


def test_graphql_raises_on_errors(mocker: MockerFixture) -> None:
    client = mocker.Mock()
    client.post.return_value.json.return_value = {"errors": [{"message": "boom"}]}
    with pytest.raises(RuntimeError, match="boom"):
        update_readme_stats.graphql(client, "query {}")


def test_fetch_notable_contributions_filters_dedupes_and_sorts(mocker: MockerFixture) -> None:
    pages = [
        _page(
            [
                _pr("pivoshenko", "own", 10_000),
                _pr("small", "repo", update_readme_stats.NOTABLE_MIN_STARS - 1),
                _pr("pallets", "click", 15_000),
                _pr("astral-sh", "uv", 80_000),
            ],
            has_next=True,
        ),
        _page(
            [_pr("astral-sh", "uv", 80_000), _pr("pydantic", "pydantic", 25_000)],
            has_next=False,
        ),
    ]
    graphql = mocker.patch.object(update_readme_stats, "graphql", side_effect=pages)

    result = update_readme_stats.fetch_notable_contributions(mocker.Mock(), "PivoShenko")

    assert [c["repo"] for c in result] == ["astral-sh/uv", "pydantic/pydantic", "pallets/click"]
    assert graphql.call_count == 2


def test_fetch_notable_contributions_caps_results(mocker: MockerFixture) -> None:
    count = update_readme_stats.NOTABLE_LIMIT + 5
    nodes = [_pr("org", f"repo-{i}", 1_000 + i) for i in range(count)]
    mocker.patch.object(update_readme_stats, "graphql", return_value=_page(nodes, has_next=False))

    result = update_readme_stats.fetch_notable_contributions(mocker.Mock(), "pivoshenko")

    assert len(result) == update_readme_stats.NOTABLE_LIMIT
    assert result[0]["stars"] == 1_000 + count - 1


def test_render_social_preview_rewrites_every_stat() -> None:
    stats = update_readme_stats.Stats(stars=1_500, commits=42, pull_requests=7, issues=99_949)
    rendered = update_readme_stats.render_social_preview(_card("0", "0", "0", "0"), stats)
    assert rendered == _card("1.5k", "42", "7", "99.9k")


def test_render_social_preview_is_byte_identical_for_unchanged_values() -> None:
    card = _card("694", "18.8k", "117", "31")
    stats = update_readme_stats.Stats(stars=694, commits=18_800, pull_requests=117, issues=31)
    assert update_readme_stats.render_social_preview(card, stats) == card


@pytest.mark.parametrize(
    "card",
    [
        _card("0", "0", "0", "0").replace('id="stat-issues" ', ""),
        _card("0", "0", "0", "0").replace("</svg>", '<text id="stat-stars">0</text></svg>'),
    ],
    ids=["missing", "duplicate"],
)
def test_render_social_preview_raises_without_exactly_one_node(card: str) -> None:
    stats = update_readme_stats.Stats(stars=1, commits=1, pull_requests=1, issues=1)
    with pytest.raises(ValueError, match="stat-"):
        update_readme_stats.render_social_preview(card, stats)


def test_render_social_preview_addresses_the_real_card() -> None:
    repo = pathlib.Path(__file__).resolve().parents[1]
    card = (repo / update_readme_stats.SOCIAL_PREVIEW_SVG).read_text()
    stats = update_readme_stats.Stats(stars=1, commits=2, pull_requests=3, issues=4)
    rendered = update_readme_stats.render_social_preview(card, stats)
    for stat_id, value in (("stars", 1), ("commits", 2), ("pull-requests", 3), ("issues", 4)):
        assert re.search(rf'<text id="stat-{stat_id}"[^>]*>{value}</text>', rendered)
    assert update_readme_stats.render_social_preview(rendered, stats) == rendered


def test_update_social_preview_skips_unchanged(tmp_path: Path, mocker: MockerFixture) -> None:
    svg = tmp_path / "card.svg"
    svg.write_text(_card("694", "18.8k", "117", "31"))
    run = mocker.patch.object(update_readme_stats.subprocess, "run")
    stats = update_readme_stats.Stats(stars=694, commits=18_800, pull_requests=117, issues=31)

    changed = update_readme_stats.update_social_preview(str(svg), str(tmp_path / "card.png"), stats)

    assert not changed
    assert svg.read_text() == _card("694", "18.8k", "117", "31")
    run.assert_not_called()


def test_update_social_preview_renders_changes(tmp_path: Path, mocker: MockerFixture) -> None:
    svg = tmp_path / "card.svg"
    png = tmp_path / "card.png"
    svg.write_text(_card("694", "18.8k", "117", "31"))
    mocker.patch.object(update_readme_stats.shutil, "which", return_value="/usr/bin/rsvg-convert")
    run = mocker.patch.object(update_readme_stats.subprocess, "run")
    stats = update_readme_stats.Stats(stars=700, commits=18_800, pull_requests=117, issues=31)

    changed = update_readme_stats.update_social_preview(str(svg), str(png), stats)

    assert changed
    assert svg.read_text() == _card("700", "18.8k", "117", "31")
    run.assert_called_once_with(
        ["/usr/bin/rsvg-convert", "-w", "1280", "-h", "640", str(svg), "-o", str(png)],
        check=True,
    )


def test_update_social_preview_skips_missing_card(tmp_path: Path, mocker: MockerFixture) -> None:
    run = mocker.patch.object(update_readme_stats.subprocess, "run")
    stats = update_readme_stats.Stats(stars=1, commits=1, pull_requests=1, issues=1)

    changed = update_readme_stats.update_social_preview(
        str(tmp_path / "missing.svg"), str(tmp_path / "missing.png"), stats
    )

    assert not changed
    run.assert_not_called()
