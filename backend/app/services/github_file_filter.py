from pathlib import PurePosixPath


ALLOWED_EXTENSIONS = {
    ".py", ".js", ".jsx", ".ts", ".tsx",
    ".md", ".txt", ".rst",
    ".html", ".css",
    ".tf", ".tfvars",
    ".yaml", ".yml", ".json", ".toml",
    ".sh",
}

EXCLUDED_DIRECTORIES = {
    ".git", ".github", ".claude",
    ".vscode", ".idea",
    "node_modules", "__pycache__",
    ".venv", "venv", "dist", "build",
    "vendor", ".terraform",
}

EXCLUDED_FILES = {
    "package-lock.json",
    "yarn.lock",
    "poetry.lock",
    "pnpm-lock.yaml",
    "terraform.tfstate",
    "terraform.tfstate.backup",
    "credentials.json",
    "secrets.json",
    "settings.local.json",
}

MAX_FILE_SIZE = 200_000  # 200 KB


def should_include_file(path: str, size: int) -> bool:
    file_path = PurePosixPath(path.lower())

    if any(
        part in EXCLUDED_DIRECTORIES
        for part in file_path.parts[:-1]
    ):
        return False

    if file_path.name in EXCLUDED_FILES:
        return False

    if file_path.name.startswith(".env"):
        return False

    if size > MAX_FILE_SIZE:
        return False

    return file_path.suffix in ALLOWED_EXTENSIONS


def filter_repository_files(files: list[dict]) -> dict:
    included = []
    excluded = []

    for file in files:
        if should_include_file(
            file["path"], file.get("size", 0)
        ):
            included.append(file)
        else:
            excluded.append(file)

    return {
        "total_files": len(files),
        "included_count": len(included),
        "excluded_count": len(excluded),
        "included_files": included,
        "excluded_files": excluded,
    }