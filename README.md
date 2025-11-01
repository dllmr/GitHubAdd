# GitHubAdd

A single-file Python script to initialize a git repository in the current directory and add it to your GitHub account, with built-in safety features to prevent accidentally adding sensitive data.

## Features

- Initializes a git repository with `main` branch if not already present
- Adds all files and creates an initial commit
- Creates a new GitHub repository using the current directory name
- Configures SSH remote and pushes to GitHub
- Automatically uses `gh` CLI authentication if available

### Safety Features

- **Directory Safety Checks**: Prevents running in home directory or system directories
- **`.gitignore` Respect**: Automatically respects `.gitignore` rules when analyzing and adding files
- **File Statistics**: Shows count and total size of files before proceeding
- **Sensitive File Detection**: Warns about common sensitive files (.env, credentials, SSH keys, etc.)
- **Size Warnings**: Alerts when adding >1000 files or >100MB
- **Confirmation Prompt**: Requires explicit confirmation before pushing to GitHub
- **Dry Run Mode**: Preview what would be added without making changes (temporarily creates git repo if needed, then cleans up)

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

The script will show you a summary of files to be added and ask for confirmation before proceeding.

### Examples

**Preview what would be added (recommended first step):**
```bash
uv run github_add.py -v private --dry-run
```

**Create a private repository with confirmation:**
```bash
uv run github_add.py -v private
```

**Create a public repository:**
```bash
uv run github_add.py -v public
```

**Skip confirmation (for automation/scripting):**
```bash
uv run github_add.py -v private -y
```

**With explicit token:**
```bash
uv run github_add.py -v private -t ghp_yourtoken
```

**Run directly from GitHub (no need to clone):**
```bash
uv run https://raw.githubusercontent.com/<username>/GitHubAdd/main/github_add.py -v private
```

## Command-Line Arguments

- `-v, --visibility` (required): Repository visibility - `public` or `private`
- `-t, --token` (optional): GitHub personal access token
- `--dry-run` (optional): Show what would be added without making any changes. If no git repo exists, temporarily initializes one for accurate analysis, then removes it. Respects `.gitignore` rules.
- `-y, --yes` (optional): Skip confirmation prompt and proceed automatically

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

1. **Safety Checks**: Verifies you're not in home directory or system directories
2. **Git Initialization**: Checks if the current directory is a git repository; initializes one if not
3. **File Analysis**: Scans all files to be added and calculates statistics
4. **Sensitive File Detection**: Checks for common sensitive files and patterns
5. **Summary Display**: Shows file count, total size, and warnings (if any)
6. **Confirmation**: Asks for explicit confirmation (unless `--dry-run` or `-y` is used)
7. **Git Operations**: Adds all files and creates an initial commit (if there are changes)
8. **GitHub Repository**: Creates a GitHub repository with the current directory name
9. **Remote Configuration**: Adds the GitHub repository as the `origin` remote (using SSH)
10. **Push**: Pushes the commits to GitHub

## Safety Checks Explained

### Directory Safety
The script will **abort** if you try to run it in:
- Your home directory (`~`)
- System directories (`/`, `/etc`, `/usr`, `/var`, `/sys`, `/boot`)

This prevents accidentally adding thousands of personal or system files to GitHub.

### Sensitive File Detection
The script checks for common sensitive files and warns you if found:
- Environment files: `.env`, `.env.local`, `.env.production`
- Credentials: `credentials.json`, `secrets.json`, `config.json`
- SSH keys: `id_rsa`, `id_dsa`, `id_ed25519`
- Private keys: `*.pem`, `*.key`, `*.pfx`, `*.p12`
- Database files: `*.sqlite`, `*.db`
- Any file containing "password" or "secret" in the name

### Size Warnings
You'll get warnings if:
- More than 1,000 files will be added
- Total size exceeds 100MB
- No `.gitignore` file is present

### `.gitignore` Respect
The script automatically respects all `.gitignore` rules when:
- Analyzing files for the summary display
- Adding files with `git add .`
- Checking for sensitive files

This includes:
- `.gitignore` files in the current and parent directories
- `.git/info/exclude` patterns
- Global git ignore configuration

### Dry Run Mode
When using `--dry-run`:
- Shows exactly what would be added without making any permanent changes
- If no git repository exists, temporarily creates one to provide accurate file analysis
- Automatically cleans up the temporary `.git` directory afterwards
- Perfect for testing in new directories before committing

### Best Practices
1. **Always run with `--dry-run` first** to see what will be added
2. Create a `.gitignore` file before running the script
3. Review the file list in the summary carefully
4. If you see sensitive files, add them to `.gitignore` first

## Notes

- The repository name is automatically determined from the current directory name
- SSH protocol is used for git operations (ensure your SSH key is added to GitHub)
- If a repository with the same name already exists on GitHub, the script will use the existing one
- The script will not overwrite existing commits or force push
- Use `--dry-run` to safely preview what would be added before committing

## License

This project is provided as-is for personal use.
