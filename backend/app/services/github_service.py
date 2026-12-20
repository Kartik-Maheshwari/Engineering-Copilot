
import json
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen


class GitHubRepositoryService:

    @staticmethod
    def validate_repository_url(repo_url: str) -> tuple[str, str]:
        parsed_url = urlparse(repo_url.strip())

        if (
            parsed_url.scheme != "https"
            or parsed_url.hostname != "github.com"
            or parsed_url.username
            or parsed_url.password
            or parsed_url.port is not None
            or parsed_url.query
            or parsed_url.fragment
        ):
            raise ValueError("Please provide a valid public GitHub repository URL.")

        parts = parsed_url.path.strip("/").split("/")

        if len(parts) != 2:
            raise ValueError("URL must point directly to a GitHub repository.")

        owner, repo = parts

        if repo.endswith(".git"):
            repo = repo[:-4]

        if not owner or not repo:
            raise ValueError("Invalid GitHub repository URL.")

        return owner, repo

    def get_repository(self, repo_url: str) -> dict:
        owner, repo = self.validate_repository_url(repo_url)

        api_url = f"https://api.github.com/repos/{owner}/{repo}"

        request = Request(
            api_url,
            headers={
                "Accept": "application/vnd.github+json",
                "User-Agent": "AI-Engineering-Copilot",
                "X-GitHub-Api-Version": "2022-11-28",
            },
        )

        try:
            with urlopen(request, timeout=10) as response:
                repository = json.loads(response.read().decode("utf-8"))

            return {
                "name": repository.get("name"),
                "full_name": repository.get("full_name"),
                "description": repository.get("description"),
                "html_url": repository.get("html_url"),
                "default_branch": repository.get("default_branch"),
                "language": repository.get("language"),
                "stars": repository.get("stargazers_count"),
            }

        except HTTPError as exc:
            if exc.code == 404:
                raise ValueError("Repository not found or not publicly accessible.")

            if exc.code == 403:
                raise RuntimeError(
                    "GitHub API access is temporarily restricted or rate-limited."
                )

            raise RuntimeError("GitHub API request failed.") from exc

        except URLError as exc:
            raise RuntimeError("Unable to connect to GitHub.") from exc
