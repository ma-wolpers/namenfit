#!/usr/bin/env python3
from __future__ import annotations

import ast
import os
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

GUARDRAIL_RELEVANT_PATHS = {
    "AGENTS.md",
    ".github/copilot-instructions.md",
    ".github/pull_request_template.md",
    ".github/workflows/repo-path-guardrails.yml",
    "app/ARCHITEKTUR.md",
    "docs/DEVELOPMENT_LOG.md",
    "docs/GUI_MIGRATION_BACKLOG.md",
    "CHANGELOG.md",
    "bw_libs/ui_contract/keybinding.py",
    "bw_libs/ui_contract/hsm.py",
    "bw_libs/ui_contract/laufkern.py",
    "tools/ci/check_ai_guardrails.py",
    "app/ui/ui.py",
}
PROCESS_GUIDANCE_RULES = {
    "feature_commit": "Feature-Aenderungen werden in eigenstaendigen Commits",
    "manual_push": "Push erfolgt manuell",
}
SHORTCUT_COVERAGE_SOFT_CHECKS = (
    {
        "label": "quiz-enter",
        "intent_paths": ("app/ui/ui_intents.py",),
        "intent_markers": ("QUIZ_ENTER", "quiz.enter"),
        "shortcut_paths": ("app/ui/ui.py",),
        "shortcut_markers": ("intent=UiIntent.QUIZ_ENTER",),
    },
    {
        "label": "quiz-space",
        "intent_paths": ("app/ui/ui_intents.py",),
        "intent_markers": ("QUIZ_SPACE", "quiz.space"),
        "shortcut_paths": ("app/ui/ui.py",),
        "shortcut_markers": ("intent=UiIntent.QUIZ_SPACE",),
    },
    {
        "label": "quiz-typo",
        "intent_paths": ("app/ui/ui_intents.py",),
        "intent_markers": ("QUIZ_TYPO", "quiz.typo"),
        "shortcut_paths": ("app/ui/ui.py",),
        "shortcut_markers": ("intent=UiIntent.QUIZ_TYPO",),
    },
    {
        "label": "settings-toggle-group-gate",
        "intent_paths": ("app/ui/ui_intents.py",),
        "intent_markers": ("SETTINGS_TOGGLE_GROUP_GATE", "settings.toggle_group_gate"),
        "shortcut_paths": ("app/ui/ui.py",),
        "shortcut_markers": ("intent=UiIntent.SETTINGS_TOGGLE_GROUP_GATE",),
    },
    {
        "label": "debug-runtime-overlay",
        "intent_paths": ("app/ui/ui_intents.py",),
        "intent_markers": ("DEBUG_RUNTIME_OVERLAY", "debug.runtime.overlay"),
        "shortcut_paths": ("app/ui/ui.py",),
        "shortcut_markers": ("intent=UiIntent.DEBUG_RUNTIME_OVERLAY",),
    },
    {
        "label": "debug-runtime-offline",
        "intent_paths": ("app/ui/ui_intents.py",),
        "intent_markers": ("DEBUG_RUNTIME_OFFLINE", "debug.runtime.offline"),
        "shortcut_paths": ("app/ui/ui.py",),
        "shortcut_markers": ("intent=UiIntent.DEBUG_RUNTIME_OFFLINE",),
    },
    {
        "label": "global-escape",
        "intent_paths": ("app/ui/ui_intents.py",),
        "intent_markers": ("GLOBAL_ESCAPE", "global.escape"),
        "shortcut_paths": ("app/ui/ui.py",),
        "shortcut_markers": ("intent=UiIntent.GLOBAL_ESCAPE",),
    },
)
# Rein interne Commits (Refactor, Tooling, Tests) brauchen keinen CHANGELOG-Eintrag, wenn ihr
# neu gestagter Eintrag in docs/DEVELOPMENT_LOG.md diesen Satz enthaelt. Gleiche Regel in allen
# Programmen der Familie (Vorbild Blattwerk); der CHANGELOG enthaelt nur Nutzerrelevantes.
CHANGELOG_OPT_OUT_MARKER = "Kein CHANGELOG-Eintrag"

CHANGELOG_RELEVANT_PREFIXES = (
    "app/ui/",
    "bw_libs/",
)
CHANGELOG_CODEV_RELEVANT_PATHS = {
    "AGENTS.md",
    ".github/copilot-instructions.md",
    ".github/pull_request_template.md",
    "tools/ci/check_ai_guardrails.py",
    "docs/GUI_MIGRATION_BACKLOG.md",
    "bw_libs/ui_contract/keybinding.py",
    "bw_libs/ui_contract/hsm.py",
    "bw_libs/ui_contract/laufkern.py",
}
LAUFKERN_BRIDGE_PATH = "bw_libs/ui_contract/laufkern.py"
LAUFKERN_FALLBACK_SCAN_ROOTS = ("app", "bw_libs")
FUTURE_GUI_SEARCH_ROOTS = (
    "app/ui",
    "app/adapters/gui",
)
FUTURE_GUI_ENTRY_FILE_NAMES = {
    "main_window.py",
    "ui.py",
    "blatt_ui.py",
    "screen_builder.py",
}
FUTURE_GUI_ENTRY_BASELINES: set[str] = set()
FUTURE_GUI_REQUIRED_SHARED_SNIPPETS = (
    "ensure_bw_gui_on_path()",
    "from bw_gui.runtime import",
    "from bw_gui.menu import",
    "SettingsDialogOrchestrator",
    "compose_hover_text",
    "HoverTooltip",
)
GUI_CONTRACT_SCAN_ROOTS = (*FUTURE_GUI_SEARCH_ROOTS, "bw_libs")
UI_BASECLASS_MODULE_ALIASES = {"ui", "widgets", "tui"}
LEGACY_UI_BASECLASS_ALLOWLIST: set[str] = set()
SHARED_PRIMITIVE_CLASS_NAMES = {"TkRootHost", "ScrollablePopupWindow", "WrappedTextField"}
SHARED_PRIMITIVE_CLASS_ALLOWLIST: set[str] = set()
GUI_MIGRATION_BACKLOG_PATH = "docs/GUI_MIGRATION_BACKLOG.md"


def _repo_root() -> Path:
    try:
        result = subprocess.run(
            ["git", "rev-parse", "--show-toplevel"],
            cwd=str(ROOT),
            check=True,
            capture_output=True,
            text=True,
        )
        return Path(result.stdout.strip())
    except Exception:
        return ROOT


def _staged_added_lines(repo_root: Path, rel_path: str) -> list[str]:
    """Return the lines that the staged diff adds to *rel_path* (without the leading ``+``).

    Used for the changelog opt-out marker in the staged development-log entry. Returns
    ``[]`` if git fails or nothing is staged for the file.

    Args:
        repo_root: Root directory of the git repository to query.
        rel_path: Repository-relative file path.
    """
    try:
        result = subprocess.run(
            ["git", "diff", "--cached", "-U0", "--", rel_path],
            cwd=str(repo_root),
            check=True,
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
    except Exception:
        return []
    return [line[1:] for line in result.stdout.splitlines() if line.startswith("+") and not line.startswith("+++")]


def _staged_files(repo_root: Path) -> set[str]:
    try:
        result = subprocess.run(
            ["git", "diff", "--cached", "--name-only"],
            cwd=str(repo_root),
            check=True,
            capture_output=True,
            text=True,
        )
        return {
            line.strip().replace("\\", "/")
            for line in result.stdout.splitlines()
            if line.strip()
        }
    except Exception:
        return set()


def _read(rel_path: str) -> str:
    path = ROOT / rel_path
    if not path.exists():
        raise RuntimeError(f"Missing required file: {rel_path}")
    return path.read_text(encoding="utf-8")


def _require_substring(text: str, needle: str, source: str, errors: list[str]) -> None:
    if needle not in text:
        errors.append(f"{source}: missing required text -> {needle}")


def _forbid_substring(text: str, needle: str, source: str, errors: list[str]) -> None:
    if needle in text:
        errors.append(f"{source}: forbidden fallback text present -> {needle}")


def _is_future_gui_entry_path(rel_path: str) -> bool:
    normalized = rel_path.replace("\\", "/")
    file_name = normalized.rsplit("/", 1)[-1]
    if file_name not in FUTURE_GUI_ENTRY_FILE_NAMES:
        return False
    return any(normalized.startswith(f"{root}/") for root in FUTURE_GUI_SEARCH_ROOTS)


def _iter_future_gui_entry_candidates() -> list[str]:
    candidates: set[str] = set()
    for rel_root in FUTURE_GUI_SEARCH_ROOTS:
        root_path = ROOT / rel_root
        if not root_path.exists():
            continue
        for file_path in root_path.rglob("*.py"):
            if file_path.name not in FUTURE_GUI_ENTRY_FILE_NAMES:
                continue
            candidates.add(file_path.relative_to(ROOT).as_posix())
    return sorted(candidates)


def _is_repo_gui_python_path(rel_path: str) -> bool:
    normalized = rel_path.replace("\\", "/")
    if not normalized.endswith(".py"):
        return False
    return any(normalized.startswith(f"{root}/") for root in GUI_CONTRACT_SCAN_ROOTS)


def _iter_repo_gui_python_files() -> list[str]:
    files: set[str] = set()
    for rel_root in GUI_CONTRACT_SCAN_ROOTS:
        root_path = ROOT / rel_root
        if not root_path.exists():
            continue
        for file_path in root_path.rglob("*.py"):
            files.add(file_path.relative_to(ROOT).as_posix())
    return sorted(files)


def _iter_python_files_under(rel_roots: tuple[str, ...]) -> list[str]:
    files: set[str] = set()
    for rel_root in rel_roots:
        root_path = ROOT / rel_root
        if not root_path.exists():
            continue
        for file_path in root_path.rglob("*.py"):
            files.add(file_path.relative_to(ROOT).as_posix())
    return sorted(files)


def _contains_direct_tkinter_import(module: ast.Module) -> bool:
    for node in module.body:
        if isinstance(node, ast.Import):
            for alias in node.names:
                name = alias.name
                if name == "tkinter" or name.startswith("tkinter.") or name == "ttk":
                    return True
        if isinstance(node, ast.ImportFrom):
            module_name = node.module or ""
            if (
                module_name == "tkinter"
                or module_name.startswith("tkinter.")
                or module_name == "ttk"
            ):
                return True
    return False


def _local_ui_bases(class_node: ast.ClassDef) -> list[str]:
    bases: list[str] = []
    for base in class_node.bases:
        if isinstance(base, ast.Attribute) and isinstance(base.value, ast.Name):
            if base.value.id in UI_BASECLASS_MODULE_ALIASES:
                bases.append(ast.unparse(base))
    return bases


def _has_relevant_staged_changes(staged: set[str], repo_root: Path) -> bool:
    try:
        root_rel_to_repo = str(ROOT.resolve().relative_to(repo_root.resolve())).replace("\\", "/")
    except ValueError:
        root_rel_to_repo = ""

    normalized_relevant: set[str] = set()
    for rel in GUARDRAIL_RELEVANT_PATHS:
        rel_norm = rel.replace("\\", "/")
        normalized_relevant.add(rel_norm)
        if root_rel_to_repo not in {"", "."}:
            normalized_relevant.add(f"{root_rel_to_repo}/{rel_norm}")

    return any(
        path in normalized_relevant
        or _is_future_gui_entry_path(path)
        or _is_repo_gui_python_path(path)
        for path in staged
    )


def _check_development_log_updated(staged: set[str], errors: list[str]) -> None:
    normalized = {path.replace("\\", "/") for path in staged}
    if not normalized:
        return

    if "docs/DEVELOPMENT_LOG.md" in normalized:
        return

    requires_log = any(
        path.startswith("app/") or path.startswith("bw_libs/") or path == "app/ARCHITEKTUR.md"
        for path in normalized
    )
    if requires_log:
        errors.append(
            "docs/DEVELOPMENT_LOG.md missing update: relevant feature/architecture changes require a same-cycle log entry"
        )


def _check_changelog_updated(
    staged: set[str], errors: list[str], dev_log_added_lines: list[str] | None = None
) -> None:
    """Require changelog updates for user- or co-developer-relevant changes, unless marked internal.

    A purely internal change (refactor, tooling, tests) passes without a changelog entry when
    the lines it adds to ``docs/DEVELOPMENT_LOG.md`` contain ``CHANGELOG_OPT_OUT_MARKER``
    ("Kein CHANGELOG-Eintrag"); the same rule holds in every program of the family.

    Args:
        staged: Staged file paths to inspect.
        errors: Error list to append to.
        dev_log_added_lines: Lines the staged change adds to the development log.
    """
    normalized = {path.replace("\\", "/") for path in staged}
    if not normalized or "CHANGELOG.md" in normalized:
        return

    requires_changelog = any(
        path.startswith(prefix) for path in normalized for prefix in CHANGELOG_RELEVANT_PREFIXES
    ) or any(path in CHANGELOG_CODEV_RELEVANT_PATHS for path in normalized)
    if not requires_changelog:
        return
    if any(CHANGELOG_OPT_OUT_MARKER in line for line in dev_log_added_lines or ()):
        return
    errors.append(
        "CHANGELOG.md missing update: user- or co-developer-relevant changes require a changelog entry "
        f"(purely internal changes: add '{CHANGELOG_OPT_OUT_MARKER}' to the staged DEVELOPMENT_LOG entry)"
    )


def _is_ci_environment() -> bool:
    """Return whether the check runs in a CI environment."""
    return bool(os.environ.get("CI") or os.environ.get("GITHUB_ACTIONS"))


def _collect_process_guidance_warnings() -> list[str]:
    warnings: list[str] = []
    sources = {
        "AGENTS.md": _read("AGENTS.md"),
        ".github/copilot-instructions.md": _read(".github/copilot-instructions.md"),
        ".github/pull_request_template.md": _read(".github/pull_request_template.md"),
    }

    for label, needle in PROCESS_GUIDANCE_RULES.items():
        if not any(needle in text for text in sources.values()):
            warnings.append(
                f"process-guidance ({label}) not found in governance docs/templates"
            )
    return warnings


def _has_any_marker(rel_paths: tuple[str, ...], markers: tuple[str, ...]) -> bool:
    """Return whether any marker appears in at least one existing source file."""

    for rel_path in rel_paths:
        path = ROOT / rel_path
        if not path.exists():
            continue
        text = _read(rel_path)
        if any(marker in text for marker in markers):
            return True
    return False


def _collect_shortcut_coverage_warnings() -> list[str]:
    """Collect non-blocking warnings when key intents miss keyboard shortcut markers."""

    warnings: list[str] = []
    for check in SHORTCUT_COVERAGE_SOFT_CHECKS:
        intent_paths = tuple(check["intent_paths"])
        intent_markers = tuple(check["intent_markers"])
        shortcut_paths = tuple(check["shortcut_paths"])
        shortcut_markers = tuple(check["shortcut_markers"])
        if not _has_any_marker(intent_paths, intent_markers):
            continue
        if _has_any_marker(shortcut_paths, shortcut_markers):
            continue
        warnings.append(
            f"shortcut-coverage ({check['label']}): intent marker found without configured keyboard binding marker"
        )
    return warnings


def _check_runtime_shortcut_integration(errors: list[str]) -> None:
    """Require runtime shortcut and popup policy integration in the GUI."""

    ui_module = _read("app/ui/ui.py")
    _require_substring(
        ui_module,
        "self._shortcuts = WindowShortcutBinder(",
        "app/ui/ui.py",
        errors,
    )
    _require_substring(
        ui_module,
        "dialog_open=blocking(self.root, include_menus=True),",
        "app/ui/ui.py",
        errors,
    )
    _require_substring(
        ui_module,
        "self._shortcuts.registry.evaluate_runtime(",
        "app/ui/ui.py",
        errors,
    )
    _require_substring(
        ui_module,
        "def _open_shortcut_runtime_debug_dialog(self):",
        "app/ui/ui.py",
        errors,
    )


def _check_shared_ui_contracts(errors: list[str]) -> None:
    """Require shared menu/dialog/tooltip contracts in the main UI module."""

    ui_module = _read("app/ui/ui.py")

    required_snippets = (
        "from bw_gui.dialogs import SettingsDialogOrchestrator as SharedSettingsDialogOrchestrator",
        # The menu bar comes from the BwBaseWindow shell, fed by build_menu() (since 2026-07-26).
        "class QuizApp(BwBaseWindow):",
        "from bw_gui.menu import section_spec",
        "def build_menu(self) -> list:",
        "from bw_gui.shortcuts import compose_hover_text as compose_shared_hover_text",
        "from bw_gui.widgets import HoverTooltip as SharedHoverTooltip",
        "self._settings_dialog_orchestrator = SharedSettingsDialogOrchestrator(",
        "tooltip = SharedHoverTooltip(widget, text, theme_key=self.theme_key, text_provider=provider)",
        "self._settings_dialog_orchestrator.open(self.root)",
    )
    forbidden_snippets = (
        "except ModuleNotFoundError",
        "if SharedCustomMenuBar is None",
        "if SharedHoverTooltip is None",
        "if compose_shared_hover_text is None",
        "def _build_native_menu(",
    )

    for snippet in required_snippets:
        _require_substring(ui_module, snippet, "app/ui/ui.py", errors)
    for snippet in forbidden_snippets:
        _forbid_substring(ui_module, snippet, "app/ui/ui.py", errors)


def _check_future_gui_entry_contracts(errors: list[str]) -> None:
    """Require shared GUI bootstrap contracts for newly added entrypoint files."""

    for rel_path in _iter_future_gui_entry_candidates():
        if rel_path in FUTURE_GUI_ENTRY_BASELINES:
            continue

        text = _read(rel_path)
        for snippet in FUTURE_GUI_REQUIRED_SHARED_SNIPPETS:
            _require_substring(text, snippet, rel_path, errors)

        _forbid_substring(text, "import tkinter", rel_path, errors)
        _forbid_substring(text, "from tkinter import", rel_path, errors)


def _check_repo_wide_gui_contracts(errors: list[str]) -> None:
    """Enforce repo-wide GUI contract: no direct tkinter imports and no new local widget bases."""

    for rel_path in _iter_repo_gui_python_files():
        try:
            source = _read(rel_path).lstrip("\ufeff")
            module = ast.parse(source, filename=rel_path)
        except Exception as exc:
            errors.append(f"{rel_path}: failed to parse Python AST -> {exc}")
            continue

        if _contains_direct_tkinter_import(module):
            errors.append(
                f"{rel_path}: direct tkinter/ttk import is forbidden; use bw_gui.runtime and shared bw_gui modules"
            )

        for node in ast.walk(module):
            if not isinstance(node, ast.ClassDef):
                continue

            if node.name in SHARED_PRIMITIVE_CLASS_NAMES:
                marker = f"{rel_path}:{node.name}"
                if marker not in SHARED_PRIMITIVE_CLASS_ALLOWLIST:
                    errors.append(
                        f"{rel_path}:{node.lineno} class '{node.name}' redefines a reserved shared primitive; "
                        "import it from bw_gui.runtime/dialogs/widgets instead"
                    )

            bases = _local_ui_bases(node)
            if not bases:
                continue
            marker = f"{rel_path}:{node.name}"
            if marker in LEGACY_UI_BASECLASS_ALLOWLIST:
                continue
            errors.append(
                f"{rel_path}:{node.lineno} class '{node.name}' uses local UI base {bases}; "
                "move reusable widget implementation to bw-gui"
            )


def _check_gui_migration_backlog(errors: list[str]) -> None:
    """Require explicit backlog tracking for all active GUI exemption baselines/allowlists."""

    backlog = _read(GUI_MIGRATION_BACKLOG_PATH)
    _require_substring(backlog, "## Active Exemptions", GUI_MIGRATION_BACKLOG_PATH, errors)
    _require_substring(backlog, "remove_by:", GUI_MIGRATION_BACKLOG_PATH, errors)

    for rel_path in sorted(FUTURE_GUI_ENTRY_BASELINES):
        _require_substring(backlog, f"- {rel_path}", GUI_MIGRATION_BACKLOG_PATH, errors)

    for marker in sorted(LEGACY_UI_BASECLASS_ALLOWLIST):
        _require_substring(backlog, f"- {marker}", GUI_MIGRATION_BACKLOG_PATH, errors)


def _check_laufkern_fallback_sunset(errors: list[str]) -> None:
    """Wave-3 sunset gate: no ModuleNotFoundError fallback branches remain."""

    for rel_path in _iter_python_files_under(LAUFKERN_FALLBACK_SCAN_ROOTS):
        if "except ModuleNotFoundError" in _read(rel_path):
            errors.append(
                f"{rel_path}: ModuleNotFoundError fallback is forbidden in Wave-3; require shared imports without local fallback branches"
            )


def _check_ui_contract_bridge_decommission(errors: list[str]) -> None:
    """Phase-I decommission gate: ui_contract bridges stay thin shared re-export shims."""

    required_imports = {
        "bw_libs/ui_contract/keybinding.py": "from bw_gui.contracts.keybinding import",
        "bw_libs/ui_contract/hsm.py": "from bw_gui.contracts.hsm import",
        "bw_libs/ui_contract/laufkern.py": "from bw_gui.laufkern import",
    }
    forbidden_local_markers = {
        "bw_libs/ui_contract/keybinding.py": ("class KeyBindingDefinition", "class KeybindingRegistry"),
        "bw_libs/ui_contract/hsm.py": ("class HsmContract", "def build_ui_hsm_contract"),
        "bw_libs/ui_contract/laufkern.py": ("class LaufKernManifest", "def aggregate_completion("),
    }

    for rel_path, import_marker in required_imports.items():
        source = _read(rel_path).lstrip("\ufeff")
        _require_substring(source, "ensure_bw_gui_on_path", rel_path, errors)
        _require_substring(source, import_marker, rel_path, errors)
        for forbidden in forbidden_local_markers[rel_path]:
            _forbid_substring(source, forbidden, rel_path, errors)


def main() -> int:
    repo_root = _repo_root()
    staged = _staged_files(repo_root)
    if staged and not _has_relevant_staged_changes(staged, repo_root):
        print("AI guardrail check skipped (no guardrail-relevant staged files).")
        return 0

    errors: list[str] = []

    _read("AGENTS.md")
    _read(".github/copilot-instructions.md")
    _read(".github/pull_request_template.md")
    _read(".github/workflows/repo-path-guardrails.yml")
    _read("app/ARCHITEKTUR.md")
    _read("docs/DEVELOPMENT_LOG.md")
    _read("CHANGELOG.md")
    _read("bw_libs/ui_contract/keybinding.py")
    _read("bw_libs/ui_contract/hsm.py")
    _read("bw_libs/ui_contract/laufkern.py")

    architecture = _read("app/ARCHITEKTUR.md")
    _require_substring(architecture, "modulare Aufteilung", "app/ARCHITEKTUR.md", errors)

    dev_log = _read("docs/DEVELOPMENT_LOG.md")
    _require_substring(dev_log, "## [Unreleased]", "docs/DEVELOPMENT_LOG.md", errors)

    changelog = _read("CHANGELOG.md")
    _require_substring(changelog, "## [Unreleased]", "CHANGELOG.md", errors)

    _check_development_log_updated(staged, errors)
    _check_changelog_updated(staged, errors, _staged_added_lines(repo_root, "docs/DEVELOPMENT_LOG.md"))
    _check_runtime_shortcut_integration(errors)
    _check_shared_ui_contracts(errors)
    _check_laufkern_fallback_sunset(errors)
    _check_ui_contract_bridge_decommission(errors)
    _check_future_gui_entry_contracts(errors)
    _check_repo_wide_gui_contracts(errors)
    _check_gui_migration_backlog(errors)
    warnings = _collect_process_guidance_warnings()
    warnings.extend(_collect_shortcut_coverage_warnings())

    if errors:
        print("AI guardrail check failed:")
        for item in errors:
            print(f" - {item}")
        return 2

    if warnings and not _is_ci_environment():
        print("AI guardrail process warnings (non-blocking):")
        for item in warnings:
            print(f" - {item}")

    print("AI guardrail check passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
