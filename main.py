# Copyright 2025 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#      http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
import argparse
import os
import threading
import time
import json

from agent import BrowserAgent
from computers import PlaywrightComputer
from config import load_config, save_config, apply_env, CONFIG_PATH


PLAYWRIGHT_SCREEN_SIZE = (1920, 1080)


def _prompt_choice(prompt: str, options: list[str], default: str) -> str:
    print(f"{prompt} [{'/'.join(options)}] (default: {default})")
    while True:
        choice = input("> ").strip().lower()
        if not choice:
            return default
        if choice in options:
            return choice
        print(f"Please choose one of: {', '.join(options)}")


def _prompt_bool(prompt: str, default: bool) -> bool:
    default_str = "Y/n" if default else "y/N"
    print(f"{prompt} ({default_str})")
    while True:
        s = input("> ").strip().lower()
        if not s:
            return default
        if s in ("y", "yes"):  # noqa: SIM103
            return True
        if s in ("n", "no"):  # noqa: SIM103
            return False
        print("Please answer y or n.")


def _prompt_str(prompt: str, default: str | None = None, secret: bool = False) -> str:
    suffix = f" (default: {default})" if default else ""
    print(f"{prompt}{suffix}")
    value = input("> ") if not secret else input("> ")
    value = value.strip()
    if not value and default is not None:
        return default
    return value


def _interactive_wizard(config: dict) -> dict:
    print("\nInteractive setup — configure your defaults. Press Enter to accept defaults.\n")

    provider = _prompt_choice(
        "Select provider: developer (API key) or vertexai",
        ["developer", "vertexai"],
        "vertexai" if config.get("use_vertexai") else "developer",
    )
    if provider == "developer":
        api_key = _prompt_str("Enter Gemini API key (GEMINI_API_KEY)", config.get("gemini_api_key") or "")
        use_vertexai = False
        vertexai_project = None
        vertexai_location = None
    else:
        api_key = None
        use_vertexai = True
        vertexai_project = _prompt_str("Enter Vertex AI project (VERTEXAI_PROJECT)", config.get("vertexai_project") or "")
        vertexai_location = _prompt_str("Enter Vertex AI location (VERTEXAI_LOCATION)", config.get("vertexai_location") or "us-central1")

    model = _prompt_str("Default model", config.get("default_model") or "gemini-2.5-computer-use-preview-10-2025")
    initial_url = _prompt_str("Default initial URL", config.get("initial_url") or "https://www.google.com")
    highlight_mouse = _prompt_bool("Highlight mouse in screenshots?", bool(config.get("highlight_mouse", False)))
    headless = _prompt_bool("Run Playwright headless?", bool(config.get("playwright_headless", False)))

    excluded_current = ",".join(config.get("excluded_predefined_functions", []))
    excluded_input = _prompt_str(
        "Exclude built-in functions (comma-separated, optional)\n  options: open_web_browser, click_at, hover_at, type_text_at, scroll_document, scroll_at, wait_5_seconds, go_back, go_forward, search, navigate, key_combination, drag_and_drop",
        excluded_current,
    )
    excluded_list = [s.strip() for s in excluded_input.split(",") if s.strip()] if excluded_input else []

    new_config = config.copy()
    new_config.update(
        {
            "provider": provider,
            "gemini_api_key": api_key,
            "use_vertexai": use_vertexai,
            "vertexai_project": vertexai_project,
            "vertexai_location": vertexai_location,
            "default_model": model,
            "initial_url": initial_url,
            "highlight_mouse": highlight_mouse,
            "playwright_headless": headless,
            "excluded_predefined_functions": excluded_list,
        }
    )
    return new_config


def main() -> int:
    parser = argparse.ArgumentParser(description="Run the browser agent with a query.")
    parser.add_argument(
        "--query",
        type=str,
        required=False,
        help="The query for the browser agent to execute.",
    )

    parser.add_argument(
        "--env",
        type=str,
        choices=("playwright", "browserbase"),
        default="playwright",
        help="The computer use environment to use.",
    )
    parser.add_argument(
        "--initial_url",
        type=str,
        default="https://www.google.com",
        help="The inital URL loaded for the computer.",
    )
    parser.add_argument(
        "--highlight_mouse",
        action="store_true",
        default=False,
        help="If possible, highlight the location of the mouse.",
    )
    parser.add_argument(
        "--model",
        default='gemini-2.5-computer-use-preview-10-2025',
        help="Set which main model to use.",
    )
    parser.add_argument(
        "--interactive",
        action="store_true",
        help="Launch interactive setup and run.",
    )
    parser.add_argument(
        "--configure",
        action="store_true",
        help="Launch interactive setup, save config, and exit.",
    )
    parser.add_argument(
        "--ui",
        action="store_true",
        help="Launch a simple Tkinter UI.",
    )
    parser.add_argument(
        "--api_key",
        type=str,
        help="Gemini API key to use for this run (overrides config).",
    )
    parser.add_argument(
        "--use_vertexai",
        action="store_true",
        help="Use Vertex AI instead of the Gemini Developer API.",
    )
    parser.add_argument(
        "--vertex_project",
        type=str,
        help="Vertex AI project ID (when --use_vertexai).",
    )
    parser.add_argument(
        "--vertex_location",
        type=str,
        help="Vertex AI location (e.g., us-central1) (when --use_vertexai).",
    )
    parser.add_argument(
        "--headless",
        dest="headless",
        action="store_true",
        help="Run Playwright headless (overrides config).",
    )
    parser.add_argument(
        "--no-headless",
        dest="headless",
        action="store_false",
        help="Run Playwright headed (overrides config).",
    )
    parser.set_defaults(headless=None)
    parser.add_argument(
        "--exclude",
        action="append",
        help="Exclude a built-in computer-use function (repeatable).",
    )
    args = parser.parse_args()

    # Load existing config and optionally run interactive setup
    cfg = load_config()
    if args.configure or args.interactive:
        cfg = _interactive_wizard(cfg)
        save_config(cfg)
        if args.configure:
            print(f"Saved configuration to {os.fspath(CONFIG_PATH)}")
            return 0

    # Merge CLI overrides into config
    if args.api_key is not None:
        cfg["gemini_api_key"] = args.api_key
        cfg["use_vertexai"] = False
    if args.use_vertexai:
        cfg["use_vertexai"] = True
    if args.vertex_project is not None:
        cfg["vertexai_project"] = args.vertex_project
    if args.vertex_location is not None:
        cfg["vertexai_location"] = args.vertex_location
    if args.headless is not None:
        cfg["playwright_headless"] = bool(args.headless)
    if args.highlight_mouse:
        cfg["highlight_mouse"] = True
    if args.model:
        cfg["default_model"] = args.model
    if args.initial_url:
        cfg["initial_url"] = args.initial_url
    if args.exclude:
        cfg["excluded_predefined_functions"] = args.exclude

    # Apply environment variables for downstream components
    apply_env(cfg)

    # UI mode
    if args.ui:
        return _launch_ui(cfg)

    # Fill query if missing and we're interactive
    query = args.query
    if not query:
        if args.interactive:
            query = _prompt_str("Enter your query", "Go to Google and type 'Hello World'")
        else:
            raise SystemExit("--query is required (or use --interactive)")

    # Initialize Playwright environment only
    env = PlaywrightComputer(
        screen_size=PLAYWRIGHT_SCREEN_SIZE,
        initial_url=cfg.get("initial_url", "https://www.google.com"),
        highlight_mouse=bool(cfg.get("highlight_mouse", False)),
    )

    with env as browser_computer:
        agent = BrowserAgent(
            browser_computer=browser_computer,
            query=query,
            model_name=cfg.get("default_model", 'gemini-2.5-computer-use-preview-10-2025'),
            excluded_predefined_functions=cfg.get("excluded_predefined_functions", []),
        )
        agent.agent_loop()
    return 0


def _launch_ui(cfg: dict) -> int:
    # Import Tkinter lazily so CLI-only usage has no GUI dependency
    import tkinter as tk
    from tkinter import ttk, messagebox

    apply_env(cfg)

    def _load_presets_list() -> list[dict]:
        try:
            preset_path = os.path.join(os.path.dirname(__file__), "presets.json")
            with open(preset_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, list):
                return [p for p in data if isinstance(p, dict) and "name" in p and "query" in p]
        except Exception:
            pass
        return [
            {"name": "Google: Hello World", "query": "Go to Google and type 'Hello World' into the search bar"},
        ]

    def _load_system_prompts() -> dict:
        try:
            sp_path = os.path.join(os.path.dirname(__file__), "system_prompts.json")
            with open(sp_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict):
                return data
        except Exception:
            pass
        return {"general": [], "playwright": [], "screen": []}

    class SimpleUI:
        def __init__(self, root: tk.Tk):
            self.root = root
            self.root.title("Computer Use Preview")
            self.root.geometry("420x240")
            self.running_thread = None
            self.stop_event = threading.Event()

            notebook = ttk.Notebook(root)
            notebook.pack(fill=tk.BOTH, expand=True)

            # Playwright tab
            self.run_frame = ttk.Frame(notebook)
            notebook.add(self.run_frame, text="Playwright")

            # Presets row
            presets = _load_presets_list()
            self.preset_names = [p["name"] for p in presets]
            self.presets = {p["name"]: p["query"] for p in presets}
            preset_row = ttk.Frame(self.run_frame)
            preset_row.pack(fill=tk.X, padx=8, pady=(8, 2))
            ttk.Label(preset_row, text="Preset:").pack(side=tk.LEFT)
            self.preset_var = tk.StringVar()
            self.preset_combo = ttk.Combobox(preset_row, textvariable=self.preset_var, values=self.preset_names, state="readonly", height=6)
            self.preset_combo.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(6, 0))
            self.preset_combo.bind("<<ComboboxSelected>>", self.on_preset_selected)

            ttk.Label(self.run_frame, text="Query:").pack(anchor=tk.W, padx=8, pady=(4, 2))
            self.query_text = tk.Text(self.run_frame, height=3)
            self.query_text.pack(fill=tk.BOTH, expand=True, padx=8)

            btn_row = ttk.Frame(self.run_frame)
            btn_row.pack(fill=tk.X, padx=8, pady=8)
            self.run_btn = ttk.Button(btn_row, text="Run", command=self.on_run)
            self.run_btn.pack(side=tk.LEFT)
            self.cancel_btn = ttk.Button(btn_row, text="Cancel", command=self.on_cancel)
            self.cancel_btn.pack(side=tk.LEFT, padx=(8, 0))
            self.status_var = tk.StringVar(value="Idle")
            ttk.Label(self.run_frame, textvariable=self.status_var).pack(anchor=tk.W, padx=8, pady=(0, 8))

            # Screen tab
            self.screen_frame = ttk.Frame(notebook)
            notebook.add(self.screen_frame, text="Screen")

            # Screen presets row
            s_preset_row = ttk.Frame(self.screen_frame)
            s_preset_row.pack(fill=tk.X, padx=8, pady=(8, 2))
            ttk.Label(s_preset_row, text="Preset:").pack(side=tk.LEFT)
            self.screen_presets = self._load_screen_presets()
            self.screen_preset_names = [p["name"] for p in self.screen_presets]
            self.screen_presets_map = {p["name"]: p["query"] for p in self.screen_presets}
            self.screen_preset_var = tk.StringVar()
            self.screen_preset_combo = ttk.Combobox(s_preset_row, textvariable=self.screen_preset_var, values=self.screen_preset_names, state="readonly", height=6)
            self.screen_preset_combo.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(6, 0))
            self.screen_preset_combo.bind("<<ComboboxSelected>>", self.on_screen_preset_selected)

            ttk.Label(self.screen_frame, text="Query:").pack(anchor=tk.W, padx=8, pady=(4, 2))
            self.screen_query_text = tk.Text(self.screen_frame, height=3)
            self.screen_query_text.pack(fill=tk.BOTH, expand=True, padx=8)

            s_btn_row = ttk.Frame(self.screen_frame)
            s_btn_row.pack(fill=tk.X, padx=8, pady=8)
            self.screen_run_btn = ttk.Button(s_btn_row, text="Run", command=self.on_run_screen)
            self.screen_run_btn.pack(side=tk.LEFT)
            self.screen_cancel_btn = ttk.Button(s_btn_row, text="Cancel", command=self.on_cancel)
            self.screen_cancel_btn.pack(side=tk.LEFT, padx=(8, 0))
            self.screen_status_var = tk.StringVar(value="Idle")
            ttk.Label(self.screen_frame, textvariable=self.screen_status_var).pack(anchor=tk.W, padx=8, pady=(0, 8))

            # Options tab
            self.opt_frame = ttk.Frame(notebook)
            notebook.add(self.opt_frame, text="Options")

            grid = ttk.Frame(self.opt_frame)
            grid.pack(fill=tk.BOTH, expand=True, padx=8, pady=8)

            ttk.Label(grid, text="API Key:").grid(row=0, column=0, sticky=tk.W, pady=4)
            self.api_key_var = tk.StringVar(value=cfg.get("gemini_api_key") or "")
            ttk.Entry(grid, textvariable=self.api_key_var, width=40).grid(row=0, column=1, sticky=tk.EW, pady=4)

            ttk.Label(grid, text="Model:").grid(row=1, column=0, sticky=tk.W, pady=4)
            self.model_var = tk.StringVar(value=cfg.get("default_model") or "gemini-2.5-computer-use-preview-10-2025")
            ttk.Entry(grid, textvariable=self.model_var, width=40).grid(row=1, column=1, sticky=tk.EW, pady=4)

            ttk.Label(grid, text="Initial URL:").grid(row=2, column=0, sticky=tk.W, pady=4)
            self.initial_url_var = tk.StringVar(value=cfg.get("initial_url") or "https://www.google.com")
            ttk.Entry(grid, textvariable=self.initial_url_var, width=40).grid(row=2, column=1, sticky=tk.EW, pady=4)

            self.highlight_var = tk.BooleanVar(value=bool(cfg.get("highlight_mouse", False)))
            ttk.Checkbutton(grid, text="Highlight mouse", variable=self.highlight_var).grid(row=3, column=1, sticky=tk.W, pady=4)

            self.headless_var = tk.BooleanVar(value=bool(cfg.get("playwright_headless", False)))
            ttk.Checkbutton(grid, text="Run headless", variable=self.headless_var).grid(row=4, column=1, sticky=tk.W, pady=4)

            # Window options
            self.always_on_top_var = tk.BooleanVar(value=bool(cfg.get("always_on_top", False)))
            ttk.Checkbutton(grid, text="Always on top", variable=self.always_on_top_var, command=self.apply_window_flags).grid(row=5, column=1, sticky=tk.W, pady=2)

            self.borderless_var = tk.BooleanVar(value=bool(cfg.get("borderless_window", False)))
            ttk.Checkbutton(grid, text="Borderless window", variable=self.borderless_var, command=self.apply_window_flags).grid(row=6, column=1, sticky=tk.W, pady=2)

            # Browser launch options
            self.maximized_var = tk.BooleanVar(value=bool(cfg.get("browser_maximized", False)))
            ttk.Checkbutton(grid, text="Launch maximized", variable=self.maximized_var).grid(row=7, column=1, sticky=tk.W, pady=2)

            self.fullscreen_var = tk.BooleanVar(value=bool(cfg.get("browser_fullscreen", False)))
            ttk.Checkbutton(grid, text="Launch fullscreen", variable=self.fullscreen_var).grid(row=8, column=1, sticky=tk.W, pady=2)

            grid.columnconfigure(1, weight=1)

            ttk.Button(self.opt_frame, text="Save Options", command=self.on_save).pack(anchor=tk.E, padx=8, pady=8)

            self.root.protocol("WM_DELETE_WINDOW", self.on_close)
            # apply initial flags
            self.apply_window_flags()

        def _load_screen_presets(self) -> list[dict]:
            try:
                preset_path = os.path.join(os.path.dirname(__file__), "presets_screen.json")
                with open(preset_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                if isinstance(data, list):
                    return [p for p in data if isinstance(p, dict) and "name" in p and "query" in p]
            except Exception:
                pass
            return [
                {"name": "Open Notepad and type Hello World", "query": "Open Notepad and type 'Hello World'"},
            ]

        def on_save(self):
            cfg.update({
                "gemini_api_key": self.api_key_var.get().strip() or None,
                "default_model": self.model_var.get().strip() or cfg.get("default_model"),
                "initial_url": self.initial_url_var.get().strip() or cfg.get("initial_url"),
                "highlight_mouse": bool(self.highlight_var.get()),
                "playwright_headless": bool(self.headless_var.get()),
                "always_on_top": bool(self.always_on_top_var.get()),
                "borderless_window": bool(self.borderless_var.get()),
                "browser_maximized": bool(self.maximized_var.get()),
                "browser_fullscreen": bool(self.fullscreen_var.get()),
            })
            save_config(cfg)
            apply_env(cfg)
            self.status_var.set("Options saved.")

        def apply_window_flags(self):
            try:
                self.root.attributes("-topmost", bool(self.always_on_top_var.get()))
            except Exception:
                pass
            try:
                self.root.overrideredirect(bool(self.borderless_var.get()))
            except Exception:
                pass
            self.root.update_idletasks()

        def on_preset_selected(self, _evt=None):
            name = self.preset_var.get()
            if not name:
                return
            q = self.presets.get(name)
            if q:
                self.query_text.delete("1.0", tk.END)
                self.query_text.insert("1.0", q)

        def on_screen_preset_selected(self, _evt=None):
            name = self.screen_preset_var.get()
            if not name:
                return
            q = self.screen_presets_map.get(name)
            if q:
                self.screen_query_text.delete("1.0", tk.END)
                self.screen_query_text.insert("1.0", q)

        def on_cancel(self):
            self.stop_event.set()
            self.status_var.set("Cancelling...")

        def safety_handler(self, safety: dict) -> str:
            result = {"ans": None}

            def ask():
                ans = messagebox.askyesno("Safety confirmation", str(safety.get("explanation", "Proceed?")))
                result["ans"] = ans

            self.root.after(0, ask)
            while result["ans"] is None:
                time.sleep(0.05)
            return "CONTINUE" if result["ans"] else "TERMINATE"

        def on_run(self):
            if self.running_thread and self.running_thread.is_alive():
                messagebox.showinfo("Running", "Agent is already running.")
                return

            self.on_save()  # ensure env is applied
            query = self.query_text.get("1.0", tk.END).strip()
            if not query:
                messagebox.showerror("Missing query", "Please enter a query.")
                return
            self.stop_event.clear()
            self.status_var.set("Starting...")
            self.run_btn.config(state=tk.DISABLED)

            def worker():
                apply_env(cfg)
                env = PlaywrightComputer(
                    screen_size=PLAYWRIGHT_SCREEN_SIZE,
                    initial_url=cfg.get("initial_url", "https://www.google.com"),
                    highlight_mouse=bool(cfg.get("highlight_mouse", False)),
                )
                try:
                    with env as browser_computer:
                        sp = _load_system_prompts()
                        system_text = "\n".join(sp.get("general", []) + sp.get("playwright", []))
                        agent = BrowserAgent(
                            browser_computer=browser_computer,
                            query=query,
                            model_name=cfg.get("default_model", 'gemini-2.5-computer-use-preview-10-2025'),
                            excluded_predefined_functions=cfg.get("excluded_predefined_functions", []),
                            safety_confirmation_handler=self.safety_handler,
                            stop_event=self.stop_event,
                            system_instruction_text=system_text,
                        )
                        agent.agent_loop()
                finally:
                    self.root.after(0, self._on_worker_done)

            self.running_thread = threading.Thread(target=worker, daemon=True)
            self.running_thread.start()
            self.status_var.set("Running... (see terminal for details)")

        def _on_worker_done(self):
            self.run_btn.config(state=tk.NORMAL)
            self.status_var.set("Idle")

        def on_close(self):
            try:
                self.stop_event.set()
            finally:
                self.root.destroy()

        def on_run_screen(self):
            if self.running_thread and self.running_thread.is_alive():
                messagebox.showinfo("Running", "Agent is already running.")
                return

            self.on_save()
            query = self.screen_query_text.get("1.0", tk.END).strip()
            if not query:
                messagebox.showerror("Missing query", "Please enter a query.")
                return
            self.stop_event.clear()
            self.screen_status_var.set("Starting...")
            self.screen_run_btn.config(state=tk.DISABLED)

            def worker():
                from computers import ScreenComputer
                apply_env(cfg)
                env = ScreenComputer()
                try:
                    with env as comp:
                        sp = _load_system_prompts()
                        system_text = "\n".join(sp.get("general", []) + sp.get("screen", []))
                        agent = BrowserAgent(
                            browser_computer=comp,
                            query=query,
                            model_name=cfg.get("default_model", 'gemini-2.5-computer-use-preview-10-2025'),
                            excluded_predefined_functions=list(set(cfg.get("excluded_predefined_functions", [])) | {"navigate", "search"}),
                            safety_confirmation_handler=self.safety_handler,
                            stop_event=self.stop_event,
                            system_instruction_text=system_text,
                        )
                        agent.agent_loop()
                finally:
                    self.root.after(0, self._on_screen_worker_done)

            self.running_thread = threading.Thread(target=worker, daemon=True)
            self.running_thread.start()
            self.screen_status_var.set("Running... (see terminal for details)")

        def _on_screen_worker_done(self):
            self.screen_run_btn.config(state=tk.NORMAL)
            self.screen_status_var.set("Idle")

    root = tk.Tk()
    SimpleUI(root)
    root.mainloop()
    return 0


if __name__ == "__main__":
    main()
