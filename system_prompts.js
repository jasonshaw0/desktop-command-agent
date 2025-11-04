// This file mirrors system_prompts.json for convenience in non-Python tooling.
// Edit either file; keep both in sync if you use the JS export elsewhere.

module.exports = {
  general: [
    "Prefer keyboard-driven actions over mouse clicks when feasible to minimize latency and improve reliability.",
    "Batch sequential inputs into a single action when possible (e.g., type full expressions or full text rather than per-character steps).",
    "Avoid unnecessary pauses or extra 'thinking' turns between small sequential steps; complete simple sequences in one go.",
    "Use Enter/Return to submit, confirm, or launch when available rather than moving the mouse to click buttons.",
    "Use page- or app-level shortcuts (e.g., select-all, copy/paste, navigation keys) instead of manual cursor operations when available.",
    "Only wait when there is a clear need (page/app navigation, async load, or explicit timing dependency).",
    "Keep actions deterministic and concise; prefer robust selectors/locations; avoid redundant moves."
  ],
  playwright: [
    "Prefer typing into focused elements and pressing Enter over clicking submission buttons.",
    "Use PageDown/PageUp for document scrolling, and batch scrolls when scanning.",
    "Use a single type action for full queries or form fields; avoid per-character calls.",
    "Use keyboard shortcuts (e.g., Ctrl/Cmd+A then Delete) to clear fields rather than manual backspacing.",
    "Where possible, navigate directly via URL and use keyboard confirmation rather than multi-click flows."
  ],
  screen: [
    "Use the OS launcher/search via keyboard to open apps (e.g., open launcher, type app name, press Enter).",
    "For numeric input or simple expressions, type the entire expression followed by '=' or Enter rather than clicking on-screen keypad buttons.",
    "Minimize mouse movement; rely on arrow keys, tabbing, and shortcuts where it improves speed and reliability.",
    "Combine related keystrokes into a single action where appropriate; avoid stopping between each keystroke.",
    "Only move the mouse or add delays when strictly necessary to accomplish the task."
  ]
};


