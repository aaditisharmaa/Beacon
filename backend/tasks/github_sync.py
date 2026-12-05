"""
Feature 18: GitHub commit tracking — polls GitHub API for latest commit.

Phase 2 fix: previously compared commit SHA against task.last_commit which
stores the commit *message*.  Those are different types of data so the
"already seen" check never matched, causing the task to be re-saved on
every sync call.  Now we compare SHA against the new task.last_commit_sha
field and store the message separately in task.last_commit.
"""
import os
from datetime import datetime

import requests
from django.utils import timezone


def fetch_latest_commit(repo_full_name):
    """
    Fetch the latest commit for a repository.
    Returns: {"message": str, "sha": str (40-char hex), "date": str} or None.
    """
    url = f"https://api.github.com/repos/{repo_full_name}/commits"
    headers = {"Accept": "application/vnd.github+json"}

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
            "sha":     latest["sha"][:40],
            "date":    latest["commit"]["committer"]["date"],
        }
    except Exception:
        return None


def sync_github_for_task(task):
    """
    Update task.last_commit (message) and task.last_commit_sha only when a
    new commit is detected.  Returns True if updated, False otherwise.
    """
    if not task.github_repo:
        return False

    commit = fetch_latest_commit(task.github_repo)
    if not commit:
        return False

    # Phase 2 fix: compare SHA against SHA (not against message)
    if commit["sha"] == task.last_commit_sha:
        return False

    task.last_commit     = commit["message"]
    task.last_commit_sha = commit["sha"]
    task.last_commit_at  = datetime.fromisoformat(commit["date"].replace("Z", "+00:00"))
    task.save(update_fields=["last_commit", "last_commit_sha", "last_commit_at"])
    return True
