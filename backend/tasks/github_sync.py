"""
Feature 18: GitHub commit tracking — polls GitHub API for latest commit
"""
import os
from datetime import datetime

import requests
from django.utils import timezone


def fetch_latest_commit(repo_full_name):
    """
    repo_full_name: e.g. "octocat/Hello-World"
    Returns: {message, sha, date} or None if error
    """
    url = f"https://api.github.com/repos/{repo_full_name}/commits"
    headers = {"Accept": "application/vnd.github+json"}

    # GitHub personal access token (optional, increases rate limit)
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"

    try:
        r = requests.get(url, headers=headers, params={"per_page": 1}, timeout=10)
        if r.status_code != 200:
            return None
        data = r.json()
        if not data:
            return None
        latest = data[0]
        return {
            "message": latest["commit"]["message"][:500],
            "sha": latest["sha"][:40],
            "date": latest["commit"]["committer"]["date"],  # ISO format
        }
    except Exception:
        return None


def sync_github_for_task(task):
    """
    Called periodically. Updates task.last_commit, task.last_commit_at if new commit found.
    Returns True if updated, False otherwise.
    """
    if not task.github_repo:
        return False

    commit = fetch_latest_commit(task.github_repo)
    if not commit:
        return False

    # already seen this commit?
    if commit["sha"] == task.last_commit:
        return False

    task.last_commit = commit["message"]
    task.last_commit_at = datetime.fromisoformat(commit["date"].replace("Z", "+00:00"))
    task.save(update_fields=["last_commit", "last_commit_at"])
    return True
