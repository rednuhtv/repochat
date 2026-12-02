import pytest

from app.core.errors import InvalidRepoURLError
from app.utils.github import parse_github_url


@pytest.mark.parametrize(
    "url,expected_owner,expected_repo",
    [
        ("https://github.com/octocat/Hello-World", "octocat", "Hello-World"),
        ("https://github.com/octocat/Hello-World.git", "octocat", "Hello-World"),
        ("https://github.com/octocat/Hello-World/", "octocat", "Hello-World"),
    ],
)
def test_parses_valid_github_urls(url, expected_owner, expected_repo):
    ref = parse_github_url(url)
    assert ref.owner == expected_owner
    assert ref.repo == expected_repo
    assert ref.clone_url == f"https://github.com/{expected_owner}/{expected_repo}.git"


@pytest.mark.parametrize(
    "url",
    [
        "not a url",
        "https://gitlab.com/octocat/Hello-World",
        "ftp://github.com/octocat/Hello-World",
        "https://github.com/octocat",
        "",
    ],
)
def test_rejects_invalid_urls(url):
    with pytest.raises(InvalidRepoURLError):
        parse_github_url(url)
