import json
import re
from app.services.github_file_filter import filter_repository_files
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse, quote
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

        if (
            not re.fullmatch(r"[A-Za-z0-9-]+", owner)
            or not re.fullmatch(r"[A-Za-z0-9_.-]+", repo)
            or repo in {".", ".."}
        ):
            raise ValueError("Invalid GitHub repository URL.")

        return owner, repo

    def _github_request(self, api_url: str) -> dict:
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
                return json.loads(response.read().decode("utf-8"))

        except HTTPError as exc:
            if exc.code == 404:
                raise ValueError(
                    "Repository not found or not publicly accessible."
                ) from exc

            if exc.code == 403:
                raise RuntimeError(
                    "GitHub API access is temporarily restricted or rate-limited."
                ) from exc

            raise RuntimeError("GitHub API request failed.") from exc

        except URLError as exc:
            raise RuntimeError("Unable to connect to GitHub.") from exc

    def get_repository(self, repo_url: str) -> dict:
        owner, repo = self.validate_repository_url(repo_url)

        api_url = f"https://api.github.com/repos/{owner}/{repo}"

        repository = self._github_request(api_url)

        return {
            "name": repository.get("name"),
            "full_name": repository.get("full_name"),
            "description": repository.get("description"),
            "html_url": repository.get("html_url"),
            "default_branch": repository.get("default_branch"),
            "language": repository.get("language"),
            "stars": repository.get("stargazers_count"),
        }

    def get_repository_tree(self, repo_url: str) -> dict:
        owner, repo = self.validate_repository_url(repo_url)

        repository = self.get_repository(repo_url)

        branch = repository.get("default_branch")

        if not branch:
            raise ValueError("Repository does not have a default branch.")

        encoded_branch = quote(branch, safe="")

        api_url = (
            f"https://api.github.com/repos/{owner}/{repo}"
            f"/git/trees/{encoded_branch}?recursive=1"
        )

        result = self._github_request(api_url)

        files = []
        directories = []

        for item in result.get("tree", []):
            if item.get("type") == "blob":
                files.append({
                    "path": item.get("path"),
                    "size": item.get("size", 0),
                })

            elif item.get("type") == "tree":
                directories.append(item.get("path"))

        return {
            "repository": repository["full_name"],
            "branch": branch,
            "total_files": len(files),
            "total_directories": len(directories),
            "truncated": result.get("truncated", False),
            "files": files,
            "directories": directories,
        }

    def get_filtered_repository(self, repo_url: str) -> dict:
        tree = self.get_repository_tree(repo_url)

        filtered = filter_repository_files(tree["files"])

        return {
            "repository": tree["repository"],
            "branch": tree["branch"],
            "truncated": tree["truncated"],
            **filtered,
        }