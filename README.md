# Computer Use Preview

## Quick Start

This section will guide you through setting up and running the Computer Use Preview model, either the Gemini Developer API or Vertex AI. Follow these steps to get started.

### 1. Installation

**Clone the Repository**

```bash
git clone https://github.com/google/computer-use-preview.git
cd computer-use-preview
```

**Set up Python Virtual Environment and Install Dependencies**

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

**Install Playwright and Browser Dependencies**

```bash
# Install system dependencies required by Playwright for Chrome
playwright install-deps chrome

# Install the Chrome browser for Playwright
playwright install chrome
```

### 2. Configuration
You can get started using either the Gemini Developer API or Vertex AI.

#### A. If using the Gemini Developer API:

You need a Gemini API key to use the agent:

```bash
export GEMINI_API_KEY="YOUR_GEMINI_API_KEY"
```

Or to add this to your virtual environment:

```bash
echo 'export GEMINI_API_KEY="YOUR_GEMINI_API_KEY"' >> .venv/bin/activate
# After editing, you'll need to deactivate and reactivate your virtual
# environment if it's already active:
deactivate
source .venv/bin/activate
```

Replace `YOUR_GEMINI_API_KEY` with your actual key.

#### B. If using the Vertex AI Client:

You need to explicitly use Vertex AI, then provide project and location to use the agent:

```bash
export USE_VERTEXAI=true
export VERTEXAI_PROJECT="YOUR_PROJECT_ID"
export VERTEXAI_LOCATION="YOUR_LOCATION"
```

Or to add this to your virtual environment:

```bash
echo 'export USE_VERTEXAI=true' >> .venv/bin/activate
echo 'export VERTEXAI_PROJECT="your-project-id"' >> .venv/bin/activate
echo 'export VERTEXAI_LOCATION="your-location"' >> .venv/bin/activate
# After editing, you'll need to deactivate and reactivate your virtual
# environment if it's already active:
deactivate
source .venv/bin/activate
```

Replace `YOUR_PROJECT_ID` and `YOUR_LOCATION` with your actual project and location.

### 2b. Interactive CLI (recommended)

You can use the interactive CLI to set your API keys and defaults. It stores settings in `~/.computer_use_preview/config.json` and applies them automatically on each run.

```bash
python main.py --configure   # guides you through setup and saves config
python main.py --interactive # setup (if needed) and run an agent session
```

During setup, you can:

- Select provider (Developer API or Vertex AI)
- Enter `GEMINI_API_KEY` or Vertex project/location
- Playwright is the only environment
- Choose default model and initial URL
- Toggle headless mode and mouse highlighting
- Exclude any built-in computer-use functions

### 3. Running the Tool

The primary way to use the tool is via the `main.py` script.

**General Command Structure:**

```bash
python main.py --query "Go to Google and type 'Hello World' into the search bar"
```

**Available Environments:**

Runs the browser locally using Playwright.

**Local Playwright**

Runs the agent using a Chrome browser instance controlled locally by Playwright.

```bash
python main.py --query="Go to Google and type 'Hello World' into the search bar" --env="playwright"
```

You can also specify an initial URL for the Playwright environment:

```bash
python main.py --query="Go to Google and type 'Hello World' into the search bar" --env="playwright" --initial_url="https://www.google.com/search?q=latest+AI+news"
```

**Small GUI**

You can launch a simple Tkinter UI:

```bash
python main.py --ui
```

### 3b. Interactive Run

If you omit `--query` and use `--interactive`, you'll be prompted for it at runtime:

```bash
python main.py --interactive
```

## Agent CLI

The `main.py` script is the command-line interface (CLI) for running the browser agent.

### Command-Line Arguments

| Argument | Description | Required | Default | Supported Environment(s) |
|-|-|-|-|-|
| `--query` | The natural language query for the browser agent to execute. | No (required unless `--interactive`) | N/A | All |
| `--env` | Deprecated; Playwright is the only environment now. | No | N/A | All |
| `--initial_url` | The initial URL to load when the browser starts. | No | https://www.google.com | All |
| `--highlight_mouse` | If specified, the agent will attempt to highlight the mouse cursor's position in the screenshots. This is useful for visual debugging. | No | False (not highlighted) | `playwright` |
| `--model` | The model to use. | No | gemini-2.5-computer-use-preview-10-2025 | All |
| `--interactive` | Launch interactive setup and run. | No | N/A | All |
| `--configure` | Launch interactive setup, save config, and exit. | No | N/A | All |
| `--ui` | Launch a small Tkinter GUI. | No | N/A | All |
| `--api_key` | Gemini API key (overrides saved config). | No | N/A | Developer |
| `--use_vertexai` | Use Vertex AI instead of Gemini Developer API. | No | False | Vertex |
| `--vertex_project` | Vertex project ID. | No | N/A | Vertex |
| `--vertex_location` | Vertex location (e.g., us-central1). | No | N/A | Vertex |
| `--headless`/`--no-headless` | Force Playwright headless/headed (overrides config). | No | N/A | Playwright |
| `--exclude` | Exclude a built-in computer-use function (repeatable). | No | [] | All |

### Environment Variables

| Variable | Description | Required |
|-|-|-|
| GEMINI_API_KEY | Your API key for the Gemini model. | Yes |
 

The interactive CLI will set these for the current process and persist defaults to `~/.computer_use_preview/config.json`.
