# GitHubAdd

A single-file Python script to initialize a git repository in the current directory and add it to your GitHub account.

## Features

- Initializes a git repository with `main` branch if not already present
- Adds all files and creates an initial commit
- Creates a new GitHub repository using the current directory name
- Configures SSH remote and pushes to GitHub
- Automatically uses `gh` CLI authentication if available

## Requirements

- Python 3.12 or higher
- [uv](https://docs.astral.sh/uv/) - Python package manager
- Git
- SSH key configured with GitHub
- GitHub authentication (via `gh` CLI, personal access token, or environment variable)

## Installation

1. Ensure you have `uv` installed:
```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

2. Authenticate with GitHub using the `gh` CLI (recommended):
```bash
gh auth login
```

Alternatively, set up a personal access token with `repo` scope.

## Usage

Navigate to the directory you want to add to GitHub and run:

```bash
uv run github_add.py -v <public|private>
```

### Examples

Create a private repository:
```bash
uv run github_add.py -v private
```

Create a public repository:
```bash
uv run github_add.py -v public
```

With explicit token:
```bash
uv run github_add.py -v private -t ghp_yourtoken
```

## Command-Line Arguments

- `-v, --visibility` (required): Repository visibility - `public` or `private`
- `-t, --token` (optional): GitHub personal access token

## Authentication

The script tries to authenticate in the following order:

1. `--token` / `-t` command-line argument
2. `GITHUB_TOKEN` environment variable
3. `gh auth token` (from GitHub CLI)

If none are available, the script will exit with an error.

### Using Environment Variable

```bash
export GITHUB_TOKEN="ghp_yourtoken"
uv run github_add.py -v private
```

## What It Does

1. Checks if the current directory is a git repository; initializes one if not
2. Adds all files in the current directory to git
3. Creates an initial commit (if there are changes)
4. Creates a GitHub repository with the current directory name
5. Adds the GitHub repository as the `origin` remote (using SSH)
6. Pushes the commits to GitHub

## Notes

- The repository name is automatically determined from the current directory name
- SSH protocol is used for git operations (ensure your SSH key is added to GitHub)
- If a repository with the same name already exists on GitHub, the script will use the existing one
- The script will not overwrite existing commits or force push

## License

This project is provided as-is for personal use.
