from __future__ import annotations

from pathlib import Path


class RepoGuard:
    def __init__(self, repo_path: str) -> None:
        self.repo_path = Path(repo_path)

    def assert_allowed(self) -> None:
        if not self.repo_path:
            raise RuntimeError("Repository path is required")
