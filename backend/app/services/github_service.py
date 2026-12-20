import base64
import binascii
import json
import re

from urllib.error import HTTPError, URLError
from urllib.parse import urlparse, quote
from urllib.request import Request, urlopen

from app.services.github_file_filter import (
    filter_repository_files,
    should_include_file,
    MAX_FILE_SIZE,
)

from app.config.settings import get_settings
from app.services.secret_scanner import SecretScanner

class SensitiveFileError(ValueError):
    """Raised when a file contains potential secrets."""
    pass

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
        settings = get_settings()

        headers = {
            "Accept": "application/vnd.github+json",
            "User-Agent": "AI-Engineering-Copilot",
            "X-GitHub-Api-Version": "2022-11-28",
        }

        # Authenticate only when a token is configured
        if settings.github_token:
            token = settings.github_token.get_secret_value().strip()

            if token:
                headers["Authorization"] = f"Bearer {token}"

        request = Request(
            api_url,
            headers=headers,
        )

        try:
            with urlopen(request, timeout=10) as response:
                return json.loads(
                    response.read().decode("utf-8")
                )

        except HTTPError as exc:
            if exc.code == 404:
                raise ValueError(
                    "Repository or file not found or not publicly accessible."
                ) from exc

            if exc.code == 401:
                raise RuntimeError(
                    "GitHub authentication failed. Check the configured token."
                ) from exc

            if exc.code in (403, 429):
                remaining = exc.headers.get("X-RateLimit-Remaining")
                reset = exc.headers.get("X-RateLimit-Reset")

                raise RuntimeError(
                    f"GitHub API access restricted or rate-limited. "
                    f"Remaining requests: {remaining or 'unknown'}. "
                    f"Reset timestamp: {reset or 'unknown'}."
                ) from exc

            raise RuntimeError(
                f"GitHub API request failed (HTTP {exc.code})."
            ) from exc

        except URLError as exc:
            raise RuntimeError(
                "Unable to connect to GitHub."
            ) from exc

    def get_repository(self, repo_url: str) -> dict:
        owner, repo = self.validate_repository_url(repo_url)

        api_url = f"https://api.github.com/repos/{owner}/{repo}"

        repository = self._github_request(api_url)

        if repository.get("private", True):
            raise ValueError(
                "Only public GitHub repositories are supported."
            )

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

    def get_file_content(
        self,
        repo_url: str,
        file_path: str,
    ) -> dict:

        self.validate_repository_url(repo_url)

        if (
            not file_path
            or file_path.startswith("/")
            or "\\" in file_path
            or any(
                part in {"", ".", ".."}
                for part in file_path.split("/")
            )
        ):
            raise ValueError("Invalid file path.")

        tree = self.get_repository_tree(repo_url)

        file_info = next(
            (
                file
                for file in tree["files"]
                if file["path"] == file_path
            ),
            None,
        )

        if file_info is None:
            raise ValueError("File not found in repository.")

        file_content = self._extract_file_content(
            repo_url=repo_url,
            tree=tree,
            file_info=file_info,
        )

        # Scan content before returning it
        scanner = SecretScanner()

        findings = scanner.scan(
            file_content["content"]
        )

        # Never return potentially sensitive content
        if findings:
            raise SensitiveFileError(
                "File blocked because potential secrets "
                "were detected."
            )

        return file_content

    def _extract_file_content(
        self,
        repo_url: str,
        tree: dict,
        file_info: dict,
    ) -> dict:

        owner, repo = self.validate_repository_url(repo_url)

        file_path = file_info["path"]
        branch = tree["branch"]
        file_size = file_info["size"]

        if not should_include_file(file_path, file_size):
            raise ValueError(
                "File is excluded by repository filtering rules."
            )

        encoded_path = quote(file_path, safe="/")
        encoded_branch = quote(branch, safe="")

        api_url = (
            f"https://api.github.com/repos/{owner}/{repo}"
            f"/contents/{encoded_path}?ref={encoded_branch}"
        )

        result = self._github_request(api_url)

        if not isinstance(result, dict):
            raise ValueError("Requested path is not a file.")

        if result.get("type") != "file":
            raise ValueError("Requested path is not a file.")

        actual_size = result.get("size", 0)

        if actual_size > MAX_FILE_SIZE:
            raise ValueError("File exceeds maximum allowed size.")

        if result.get("encoding") != "base64":
            raise ValueError("Unsupported file encoding.")

        encoded_content = result.get("content")

        if encoded_content is None:
            raise ValueError("File content is unavailable.")

        try:
            decoded_bytes = base64.b64decode(encoded_content)

            if len(decoded_bytes) > MAX_FILE_SIZE:
                raise ValueError(
                    "File exceeds maximum allowed size."
                )

            content = decoded_bytes.decode("utf-8")

        except (binascii.Error, UnicodeDecodeError) as exc:
            raise ValueError(
                "File does not contain valid UTF-8 text."
            ) from exc

        return {
            "repository": tree["repository"],
            "branch": branch,
            "file_path": file_path,
            "file_name": result.get("name"),
            "size": actual_size,
            "sha": result.get("sha"),
            "content": content,
        }

    def ingest_repository(
        self,
        repo_url: str,
    ) -> dict:

        # Fetch repository tree only once
        tree = self.get_repository_tree(repo_url)

        # Do not silently ingest an incomplete tree
        if tree["truncated"]:
            raise ValueError(
                "Repository tree is truncated. "
                "Complete ingestion is not supported yet."
            )

        # Apply existing filtering rules
        filtered = filter_repository_files(
            tree["files"]
        )

        eligible_files = filtered["included_files"]

        ingested_files = []
        failed_files = []
        skipped_sensitive_files = []

        scanner = SecretScanner()

        for file_info in eligible_files:

            try:
                file_content = self._extract_file_content(
                    repo_url=repo_url,
                    tree=tree,
                    file_info=file_info,
                )

                # Scan content before accepting the file
                findings = scanner.scan(
                    file_content["content"]
                )

                # Skip the entire file if a secret is found
                if findings:
                    skipped_sensitive_files.append({
                        "file_path": file_info["path"],
                        "reason": "Potential secret detected.",
                        "findings": [
                            {
                                "secret_type": finding.secret_type,
                                "line_number": finding.line_number,
                            }
                            for finding in findings
                        ],
                    })

                    continue

                # Only clean files are accepted
                ingested_files.append(file_content)

            except (ValueError, RuntimeError) as exc:

                failed_files.append({
                    "file_path": file_info["path"],
                    "reason": str(exc),
                })

                # Stop on upstream failures, such as rate limiting
                if isinstance(exc, RuntimeError):
                    break

        processed_count = (
            len(ingested_files)
            + len(failed_files)
            + len(skipped_sensitive_files)
        )

        return {
            "repository": tree["repository"],
            "branch": tree["branch"],
            "total_files": filtered["total_files"],
            "eligible_files": filtered["included_count"],
            "excluded_files": filtered["excluded_count"],
            "successful_count": len(ingested_files),
            "failed_count": len(failed_files),
            "sensitive_count": len(skipped_sensitive_files),
            "remaining_count": (
                len(eligible_files) - processed_count
            ),
            "complete": (
                len(ingested_files) == len(eligible_files)
            ),
            "documents": ingested_files,
            "failures": failed_files,
            "sensitive_files": skipped_sensitive_files,
        }