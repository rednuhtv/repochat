import re
from dataclasses import dataclass

from app.core.errors import InvalidRepoURLError

_GITHUB_URL_RE = re.compile(
    r"^https://github\.com/(?P<owner>[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?)"
    r"/(?P<repo>[A-Za-z0-9._-]+?)(?:\.git)?/?$"
)


@dataclass(frozen=True)
class GitHubRepoRef:
    owner: str
    repo: str
    clone_url: str
    slug: str


def parse_github_url(url: str) -> GitHubRepoRef:
    match = _GITHUB_URL_RE.match(url.strip())
    if not match:
        raise InvalidRepoURLError(
            f"'{url}' is not a valid public GitHub repository URL "
            "(expected https://github.com/<owner>/<repo>)"
        )
    owner, repo = match.group("owner"), match.group("repo")
    return GitHubRepoRef(
        owner=owner,
        repo=repo,
        clone_url=f"https://github.com/{owner}/{repo}.git",
        slug=f"{owner}/{repo}",
    )
