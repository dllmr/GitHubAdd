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
import shutil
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


def get_file_statistics() -> dict:
    """Get statistics about files to be added to git."""
    result = run_command(
        ["git", "ls-files", "--others", "--cached", "--exclude-standard"],
        check=False
    )
    if result.returncode != 0:
        return {"count": 0, "size": 0, "files": []}

    files = [f for f in result.stdout.strip().split("\n") if f]
    total_size = 0

    for file in files:
        file_path = Path(file)
        if file_path.exists() and file_path.is_file():
            total_size += file_path.stat().st_size

    return {"count": len(files), "size": total_size, "files": files}


def format_size(size_bytes: int) -> str:
    """Format bytes into human-readable size."""
    for unit in ["B", "KB", "MB", "GB"]:
        if size_bytes < 1024.0 or unit == "GB":
            return f"{size_bytes:.2f} {unit}"
        size_bytes /= 1024.0
    return f"{size_bytes:.2f} GB"


def check_sensitive_files(files: list[str]) -> list[str]:
    """Check for common sensitive files."""
    sensitive_patterns = {
        ".env", ".env.local", ".env.production", ".env.development",
        "credentials.json", "secrets.json", "config.json",
        "id_rsa", "id_dsa", "id_ed25519", "id_ecdsa",
        "*.pem", "*.key", "*.pfx", "*.p12",
        "*.sqlite", "*.db",
        "npm-debug.log", "yarn-error.log",
        ".aws/credentials", ".ssh/id_rsa",
        "password", "passwords.txt", "secret",
    }

    found_sensitive = []
    for file in files:
        file_lower = file.lower()
        for pattern in sensitive_patterns:
            if pattern.startswith("*"):
                if file_lower.endswith(pattern[1:]):
                    found_sensitive.append(file)
                    break
            elif pattern in file_lower or file_lower.endswith(pattern):
                found_sensitive.append(file)
                break

    return found_sensitive


def check_directory_safety() -> tuple[bool, str]:
    """Check if current directory is safe to use."""
    cwd = Path.cwd().resolve()
    home = Path.home().resolve()

    # Check if running in home directory
    if cwd == home:
        return False, "Running in home directory. This would add all your personal files to GitHub!"

    # Check if running in root or system directories
    dangerous_paths = [Path("/"), Path("/etc"), Path("/usr"), Path("/var"), Path("/sys"), Path("/boot")]
    for dangerous in dangerous_paths:
        if cwd == dangerous or str(cwd).startswith(str(dangerous) + "/"):
            if str(cwd).startswith("/var/home/") or str(cwd).startswith("/home/"):
                # Allow subdirectories of /var/home and /home
                continue
            return False, f"Running in system directory ({cwd}). This is not safe!"

    return True, ""


def show_summary_and_confirm(stats: dict, sensitive_files: list[str], dry_run: bool = False) -> bool:
    """Show summary of what will be added and ask for confirmation."""
    print("\n" + "="*60)
    print("SUMMARY")
    print("="*60)
    print(f"Files to be added: {stats['count']}")
    print(f"Total size: {format_size(stats['size'])}")

    # Check limits
    warnings = []
    if stats['count'] > 1000:
        warnings.append(f"⚠️  WARNING: Large number of files ({stats['count']})")
    if stats['size'] > 100 * 1024 * 1024:  # 100MB
        warnings.append(f"⚠️  WARNING: Large total size ({format_size(stats['size'])})")

    # Check for .gitignore
    if not Path(".gitignore").exists():
        warnings.append("⚠️  WARNING: No .gitignore file found")

    # Show sensitive files
    if sensitive_files:
        warnings.append(f"⚠️  WARNING: Found {len(sensitive_files)} potentially sensitive file(s):")
        for sf in sensitive_files[:10]:  # Show first 10
            warnings.append(f"    - {sf}")
        if len(sensitive_files) > 10:
            warnings.append(f"    ... and {len(sensitive_files) - 10} more")

    if warnings:
        print()
        for warning in warnings:
            print(warning)

    # Show some example files
    if stats['files']:
        print(f"\nFirst 10 files:")
        for file in stats['files'][:10]:
            file_path = Path(file)
            size = file_path.stat().st_size if file_path.exists() else 0
            print(f"  - {file} ({format_size(size)})")
        if len(stats['files']) > 10:
            print(f"  ... and {len(stats['files']) - 10} more")

    print("="*60)

    if dry_run:
        print("\n[DRY RUN] No changes will be made.")
        return False

    # Ask for confirmation
    print()
    response = input("Do you want to proceed? (yes/no): ").strip().lower()
    return response in ["yes", "y"]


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
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show what would be added without actually doing it",
    )
    parser.add_argument(
        "-y",
        "--yes",
        action="store_true",
        help="Skip confirmation prompt and proceed automatically",
    )

    args = parser.parse_args()

    # Safety check: verify directory is safe to use
    is_safe, error_msg = check_directory_safety()
    if not is_safe:
        print(f"Error: {error_msg}", file=sys.stderr)
        sys.exit(1)

    # Get GitHub token - try in order: --token, GITHUB_TOKEN env var, gh auth token
    if not args.dry_run:
        token = args.token or os.environ.get("GITHUB_TOKEN") or get_gh_token()
        if not token:
            print(
                "Error: GitHub token required. Provide via --token, GITHUB_TOKEN environment variable, "
                "or authenticate with 'gh auth login'.",
                file=sys.stderr,
            )
            sys.exit(1)
    else:
        token = "dry-run-token"

    private = args.visibility == "private"
    repo_name = get_repo_name()

    print(f"Current directory: {Path.cwd()}")
    print(f"Repository name: {repo_name}")
    print(f"Visibility: {args.visibility}")

    # Track if we need to clean up git repo after dry-run
    temp_git_for_dry_run = False

    # Initialize git repo if needed (to get accurate file list)
    had_git_repo = is_git_repo()
    if not had_git_repo:
        if args.dry_run:
            print("\n[DRY RUN] Temporarily initializing git to analyze files...")
            run_command(["git", "init", "-b", "main"])
            temp_git_for_dry_run = True
        else:
            print("\nInitializing git repository...")
            run_command(["git", "init", "-b", "main"])

    # Get file statistics
    stats = get_file_statistics()

    # Check for sensitive files
    sensitive_files = check_sensitive_files(stats['files'])

    # Show summary and get confirmation
    if args.yes and not args.dry_run:
        print(f"\nProceeding without confirmation (-y flag set)")
        print(f"Files: {stats['count']}, Size: {format_size(stats['size'])}")
        confirmed = True
    else:
        confirmed = show_summary_and_confirm(stats, sensitive_files, args.dry_run)

    if not confirmed:
        print("\nAborted.")
        # Clean up temporary git repo if we created it for dry-run
        if temp_git_for_dry_run:
            shutil.rmtree(".git")
            print("[DRY RUN] Cleaned up temporary git repository")
        sys.exit(0)

    if args.dry_run:
        # Clean up temporary git repo if we created it
        if temp_git_for_dry_run:
            shutil.rmtree(".git")
            print("\n[DRY RUN] Cleaned up temporary git repository")
        sys.exit(0)

    # Proceed with actual operations
    print("\nProceeding with git operations...")

    # Complete git initialization and commit
    init_git_repo()

    # Create GitHub repo
    ssh_url = create_github_repo(token, repo_name, private)

    # Add remote and push
    add_remote_and_push(ssh_url)

    print("\nDone! Your repository is now on GitHub.")


if __name__ == "__main__":
    main()
