#!/usr/bin/env -S uv run
# /// script
# requires-python = ">=3.12"
# dependencies = [
#   "requests",
# ]
# ///

"""
Create a git repo in the current directory and add it to GitHub.
"""

import argparse
import os
import subprocess
import sys
from pathlib import Path

import requests


def run_command(cmd: list[str], check: bool = True) -> subprocess.CompletedProcess:
    """Run a shell command and return the result."""
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            check=check,
        )
        return result
    except subprocess.CalledProcessError as e:
        print(f"Error running command: {' '.join(cmd)}", file=sys.stderr)
        print(f"stderr: {e.stderr}", file=sys.stderr)
        raise


def is_git_repo() -> bool:
    """Check if current directory is a git repository."""
    result = run_command(["git", "rev-parse", "--git-dir"], check=False)
    return result.returncode == 0


def init_git_repo():
    """Initialize a git repository and create initial commit."""
    if not is_git_repo():
        print("Initializing git repository...")
        run_command(["git", "init", "-b", "main"])
        print("Git repository initialized with main branch.")
    else:
        print("Git repository already exists.")

    # Check if there are any commits
    result = run_command(["git", "rev-parse", "HEAD"], check=False)
    has_commits = result.returncode == 0

    # Add all files
    print("Adding files to git...")
    run_command(["git", "add", "."])

    # Check if there are changes to commit
    result = run_command(["git", "diff", "--cached", "--quiet"], check=False)
    has_changes = result.returncode != 0

    if has_changes:
        print("Creating initial commit...")
        run_command(["git", "commit", "-m", "Initial commit"])
        print("Initial commit created.")
    elif not has_commits:
        # No changes but no commits either - need an empty commit
        print("Creating initial empty commit...")
        run_command(["git", "commit", "--allow-empty", "-m", "Initial commit"])
        print("Initial commit created.")
    else:
        print("No changes to commit.")


def get_repo_name() -> str:
    """Get the repository name from current directory."""
    return Path.cwd().name


def get_gh_token() -> str | None:
    """Try to get GitHub token from gh CLI."""
    try:
        result = run_command(["gh", "auth", "token"], check=False)
        if result.returncode == 0:
            token = result.stdout.strip()
            if token:
                return token
    except FileNotFoundError:
        # gh command not found
        pass
    return None


def create_github_repo(token: str, repo_name: str, private: bool) -> str:
    """Create a GitHub repository and return its SSH URL."""
    print(f"Creating GitHub repository '{repo_name}'...")

    headers = {
        "Authorization": f"token {token}",
        "Accept": "application/vnd.github.v3+json",
    }

    data = {
        "name": repo_name,
        "private": private,
        "auto_init": False,
    }

    response = requests.post(
        "https://api.github.com/user/repos",
        headers=headers,
        json=data,
    )

    if response.status_code == 201:
        repo_data = response.json()
        ssh_url = repo_data["ssh_url"]
        print(f"GitHub repository created: {repo_data['html_url']}")
        return ssh_url
    elif response.status_code == 422:
        # Repository might already exist
        error = response.json()
        if "already exists" in error.get("message", "").lower():
            print("Repository already exists on GitHub. Fetching details...")
            # Get user info to construct the SSH URL
            user_response = requests.get(
                "https://api.github.com/user",
                headers=headers,
            )
            if user_response.status_code == 200:
                username = user_response.json()["login"]
                ssh_url = f"git@github.com:{username}/{repo_name}.git"
                return ssh_url
        print(f"Error creating repository: {error.get('message', 'Unknown error')}", file=sys.stderr)
        sys.exit(1)
    else:
        print(f"Error creating repository: {response.status_code}", file=sys.stderr)
        print(f"Response: {response.text}", file=sys.stderr)
        sys.exit(1)


def add_remote_and_push(ssh_url: str):
    """Add GitHub remote and push to it."""
    # Check if origin remote exists
    result = run_command(["git", "remote", "get-url", "origin"], check=False)

    if result.returncode == 0:
        current_url = result.stdout.strip()
        if current_url != ssh_url:
            print(f"Updating origin remote to {ssh_url}...")
            run_command(["git", "remote", "set-url", "origin", ssh_url])
        else:
            print("Origin remote already configured correctly.")
    else:
        print(f"Adding origin remote: {ssh_url}")
        run_command(["git", "remote", "add", "origin", ssh_url])

    print("Pushing to GitHub...")
    run_command(["git", "push", "-u", "origin", "main"])
    print("Successfully pushed to GitHub!")


def main():
    parser = argparse.ArgumentParser(
        description="Initialize a git repo and add it to GitHub"
    )
    parser.add_argument(
        "-v",
        "--visibility",
        choices=["public", "private"],
        required=True,
        help="Repository visibility (public or private)",
    )
    parser.add_argument(
        "-t",
        "--token",
        help="GitHub personal access token (default: uses gh auth token, or GITHUB_TOKEN env var)",
    )

    args = parser.parse_args()

    # Get GitHub token - try in order: --token, GITHUB_TOKEN env var, gh auth token
    token = args.token or os.environ.get("GITHUB_TOKEN") or get_gh_token()
    if not token:
        print(
            "Error: GitHub token required. Provide via --token, GITHUB_TOKEN environment variable, "
            "or authenticate with 'gh auth login'.",
            file=sys.stderr,
        )
        sys.exit(1)

    private = args.visibility == "private"
    repo_name = get_repo_name()

    print(f"Repository name: {repo_name}")
    print(f"Visibility: {args.visibility}")
    print()

    # Initialize git repo and commit
    init_git_repo()

    # Create GitHub repo
    ssh_url = create_github_repo(token, repo_name, private)

    # Add remote and push
    add_remote_and_push(ssh_url)

    print("\nDone! Your repository is now on GitHub.")


if __name__ == "__main__":
    main()
