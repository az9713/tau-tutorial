#!/usr/bin/env python3
"""Generate the Tau docs -> code map, one block per docs *section*.

Granularity is the H2/H3 headings inside each docs page (e.g. "Listing
sessions", "Resuming", "Branching from history (/tree)"), not the page as a
whole. Each section links to its anchor on the live site and lists the code
that implements it.

Page order and prev/next mirror `website/data/sidebar.yaml`, so walking "Next"
here walks the same chain as https://twotimespi.dev/quickstart/.

Run:  python tau-code-map/_generate.py
Out:  tau-code-map/*.html + tau-code-map/assets/map.css

Convention: a location carries a :line only where that line was verified
against source. Where it was not, the file or directory is cited alone.
"""

from __future__ import annotations

import re
from pathlib import Path

OUT = Path(__file__).resolve().parent
SITE = "https://twotimespi.dev"
COMMIT = "d9d5a02"

# Code links pin to the public release commit rather than `main`, so a later
# push cannot silently invalidate the line numbers. 720a730 is Tau 0.3.5 and is
# present on origin; the local d9d5a02 changed markdown only (0 .py files), so
# every line cited here is identical in both.
REPO = "https://github.com/huggingface/tau"
REF = "720a73004a399e81bfb9951a84f757200238b9c4"
REF_SHORT = "720a730"

_PATH_RE = re.compile(
    r"^((?:tau_coding|tau_agent|tau_ai)/[\w/.\-]+|"
    r"dev-notes/[\w/.\-]+|website/[\w/.\-]+|pyproject\.toml)"
)


def code_link(loc: str) -> str:
    """Turn a location string into GitHub links.

    Handles `pkg/file.py:123`, ranges `:1766-1771`, extra refs `, :873` and
    `_handler:394`, and directories (trailing slash -> tree URL). Prose
    locations such as "15 files, 1,752 ln" are returned unlinked.
    """
    m = _PATH_RE.match(loc)
    if not m:
        return loc
    path = m.group(1)
    in_src = path.startswith(("tau_coding/", "tau_agent/", "tau_ai/"))
    full = f"src/{path}" if in_src else path
    is_dir = path.endswith("/")
    base = f"{REPO}/{'tree' if is_dir else 'blob'}/{REF}/{full}"

    head = f'<a class="src" href="{base}">{path}</a>'
    rest = loc[len(path):]

    def repl(mm: re.Match[str]) -> str:
        start, end = mm.group(1), mm.group(2)
        frag = f"#L{start}" + (f"-L{end}" if end else "")
        shown = start + (f"-{end}" if end else "")
        return f':<a class="src" href="{base}{frag}">{shown}</a>'

    return head + re.sub(r":(\d+)(?:-(\d+))?", repl, rest)

# S = section: (heading, [(symbol, location, note), ...])  -- rows may be []
# A section with rows == [] renders as "no direct implementation" + reason in note.


Row = tuple[str, str, str]
Section = dict[str, object]


def S(heading: str, rows: list[Row], note: str = "") -> Section:
    return {"h": heading, "rows": rows, "note": note}


def _rows(s: Section) -> list[Row]:
    value = s["rows"]
    assert isinstance(value, list)
    return value


PAGES: list[dict] = [
    dict(
        slug="quickstart", label="Quickstart", section="Use Tau", doc="/quickstart/",
        lede="Install, authenticate, run. Every step here is CLI entry point plus credential storage.",
        sections=[
            S("1. Install Tau", [
                ("pyproject.toml", "pyproject.toml", "Declares the <code>tau</code> console script and the <code>tau-ai</code> distribution name."),
                ("version.py", "tau_coding/version.py", "The version string reported by <code>--version</code>."),
            ]),
            S("Upgrade Tau", [
                ("updater.py", "tau_coding/updater.py", "Performs the in-place upgrade."),
                ("update_check.py", "tau_coding/update_check.py", "Checks whether a newer release exists."),
                ("_startup_update_notice()", "tau_coding/cli.py:458", "Prints the 'update available' line at launch."),
            ]),
            S("2. Connect a model", [
                ("setup_command()", "tau_coding/cli.py:103", "Backs <code>tau setup</code>."),
                ("oauth_registry.py", "tau_coding/oauth_registry.py", "Maps a provider to its login flow."),
                ("oauth_device.py", "tau_coding/oauth_device.py", "Device-code flow."),
                ("oauth_anthropic.py", "tau_coding/oauth_anthropic.py", "Anthropic subscription login."),
                ("credentials.py", "tau_coding/credentials.py", "Stores the resulting token."),
            ]),
            S("3. Start a session", [
                ("main()", "tau_coding/cli.py:136", "Entry point; resolves provider and mode from flags."),
                ("run_openai_tui()", "tau_coding/cli.py:426", "Builds the session and launches Textual."),
                ("CodingSession", "tau_coding/session.py:241", "The session object everything hangs off."),
            ]),
            S("4. Come back later", [
                ("SessionManager", "tau_coding/session_manager.py:98", "Finds and loads prior sessions."),
                ("validate_session_id()", "tau_coding/session_manager.py:26", "Guards the id before path use."),
            ]),
            S("One-shot mode", [
                ("main()", "tau_coding/cli.py:136", "The <code>--print</code> branch. Same loop, different consumer."),
                ("rendering/", "tau_coding/rendering/", "Non-TUI output rendering."),
            ]),
            S("Where to go next", [], "Navigation only — links to other docs pages. No implementation."),
        ],
    ),
    dict(
        slug="concepts", label="Core concepts", section="Use Tau", doc="/concepts/",
        lede="The nouns of the system. Almost all are defined once in <code>tau_agent</code> and reused everywhere.",
        sections=[
            S("The agent loop", [
                ("run_agent_loop()", "tau_agent/loop.py:44", "The loop, 318 lines, one async generator."),
                ("has_more_tools", "tau_agent/loop.py:141", "The continue-or-stop decision in one boolean."),
                ("AgentHarness", "tau_agent/harness.py:61", "Holds state and drives the loop."),
            ]),
            S("Providers and models", [
                ("ModelProvider", "tau_agent/provider.py:20", "The Protocol every adapter satisfies."),
                ("create_model_provider()", "tau_coding/provider_runtime.py:56", "Builds the live provider from config."),
                ("data/catalog.toml", "tau_coding/data/catalog.toml", "28 providers with their metadata."),
            ]),
            S("Tools", [
                ("AgentTool", "tau_agent/tools.py", "Frozen dataclass: name, description, schema, execute_fn."),
                ("create_coding_tools()", "tau_coding/tools.py:164", "Builds read, write, edit, bash in that order."),
            ]),
            S("Sessions", [
                ("CodingSessionRecord", "tau_coding/session_manager.py:58", "One session's metadata."),
                ("tau_agent/session/jsonl.py", "tau_agent/session/jsonl.py:19", "<code>entry_to_json_line()</code> — the on-disk format."),
            ]),
            S("Project instructions (AGENTS.md)", [
                ("discover_project_context()", "tau_coding/context.py:13", "Finds instruction files for the cwd."),
                ("format_project_context()", "tau_coding/system_prompt.py:152", "Renders them into the prompt."),
            ]),
            S("Skills and prompt templates", [
                ("load_skills()", "tau_coding/skills.py:39", "Discovers skills."),
                ("PromptTemplate", "tau_coding/prompt_templates.py:24", "A saved, parameterizable prompt."),
            ]),
            S("Context and compaction", [
                ("estimate_context_usage()", "tau_coding/context_window.py:173", "Usage against the window."),
                ("CodingSession.compact()", "tau_coding/session.py:1431", "Summarizes and swaps history."),
            ]),
            S("Thinking modes", [
                ("THINKING_LEVELS", "tau_coding/thinking.py:12", "off, minimal, low, medium, high, xhigh."),
                ("DEFAULT_THINKING_LEVEL", "tau_coding/thinking.py:20", "medium."),
                ("reasoning_effort_for_level()", "tau_coding/thinking.py:55", "Maps a level to the OpenAI wire value."),
                ("anthropic_thinking_budget_for_level()", "tau_coding/thinking.py:63", "Maps a level to an Anthropic token budget."),
            ]),
            S("Two interfaces", [
                ("TuiEventAdapter", "tau_coding/tui/adapter.py:19", "The TUI consumer — 99 lines."),
                ("main()", "tau_coding/cli.py:136", "The print-mode consumer."),
            ], "Both consume the same <code>AgentEvent</code> stream. Neither is privileged."),
        ],
    ),
    dict(
        slug="tui", label="The interactive session", section="Guides", doc="/guides/tui/",
        lede="The Textual interface. It only ever <em>consumes</em> events — it never reaches into the loop.",
        sections=[
            S("Sending a prompt", [
                ("PromptInput", "tau_coding/tui/app.py:476", "The input widget, incl. multiline and submit."),
                ("harness.prompt()", "tau_agent/harness.py:152", "Turns the text into a run."),
            ]),
            S("Cancelling and steering a run", [
                ("harness.steer()", "tau_agent/harness.py:120", "Injects a message between turns, mid-run."),
                ("harness.follow_up()", "tau_agent/harness.py:127", "Queues for after the run settles."),
                ("_drain_steering_messages()", "tau_agent/harness.py:204", "What the loop calls each turn."),
                ("append_interrupted_tool_results()", "tau_agent/harness.py:219", "Closes dangling tool calls after an abort."),
            ]),
            S("The command palette and slash commands", [
                ("CommandRegistry", "tau_coding/commands.py:152", "Resolves a typed line to a command."),
                ("tui/autocomplete.py", "tau_coding/tui/autocomplete.py", "Completion UI."),
            ]),
            S("Running shell commands directly", [
                ("TerminalCommandRequest", "tau_coding/session.py:172", "A <code>!</code> shell request."),
                ("TerminalCommandResult", "tau_coding/session.py:143", "Its result."),
                ("ShellSettings", "tau_coding/shell_config.py:18", "Aliases and the command prefix."),
                ("load_shell_settings()", "tau_coding/shell_config.py:35", "Reads them from disk."),
            ]),
            S("Referencing files with @", [
                ("tui/autocomplete.py", "tau_coding/tui/autocomplete.py", "Path completion behind <code>@</code>."),
            ]),
            S("Dropping files into the prompt", [
                ("tui/file_drop.py", "tau_coding/tui/file_drop.py", "Terminal drag-and-drop parsing."),
                ("ProcessedImage", "tau_coding/image_processing.py:22", "A dropped image prepared for the model."),
                ("unsupported_image_reason()", "tau_coding/image_processing.py:56", "Why an image was rejected."),
            ]),
            S("Tool output", [
                ("ToolExecutionStartEvent", "tau_agent/events.py:52", "Fires before the tool runs, so a spinner can show."),
                ("ToolExecutionEndEvent", "tau_agent/events.py:67", "Result plus <code>is_error</code>."),
                ("render_result", "tau_agent/tools.py", "Optional per-tool result renderer."),
            ]),
            S("Long sessions", [
                ("estimate_context_usage()", "tau_coding/context_window.py:173", "Drives the usage indicator."),
                ("auto_compaction_threshold_for_context_window()", "tau_coding/context_window.py:166", "When compaction kicks in."),
            ]),
            S("Picking models and themes", [
                ("ModelChoice", "tau_coding/session.py:135", "A selected provider/model pair."),
                ("_model_command()", "tau_coding/commands.py:615", "Backs <code>/model</code>."),
                ("_theme_command()", "tau_coding/commands.py:698", "Backs <code>/theme</code>."),
            ]),
            S("The sidebar", [
                ("tui/state.py", "tau_coding/tui/state.py", "View state, kept separate from session state."),
                ("SessionStats", "tau_coding/session_stats.py:17", "The numbers shown."),
                ("calculate_session_stats()", "tau_coding/session_stats.py:42", "Computes them."),
            ]),
            S("Next", [], "Navigation only."),
        ],
    ),
    dict(
        slug="sessions", label="Sessions", section="Guides", doc="/guides/sessions/",
        lede="Conversations persisted as JSONL — resumable, branchable, exportable. Storage primitives "
             "live in <code>tau_agent</code>; management lives in <code>tau_coding</code>.",
        sections=[
            S("Listing sessions", [
                ("SessionManager", "tau_coding/session_manager.py:98", "Enumerates saved sessions."),
                ("CodingSessionRecord", "tau_coding/session_manager.py:58", "One row of that listing."),
                ("_deduplicate_records()", "tau_coding/session_manager.py:327", "Collapses duplicates before display."),
                ("_status_command()", "tau_coding/commands.py:422", "Backs <code>/session</code>."),
            ]),
            S("Resuming", [
                ("_resume_command()", "tau_coding/commands.py:540", "Backs <code>/resume</code>."),
                ("validate_session_id()", "tau_coding/session_manager.py:26", "Rejects ids unsafe as path components."),
                ("entries_from_json_lines()", "tau_agent/session/jsonl.py:35", "Rebuilds history from the file."),
                ("_migrate_session_entry()", "tau_agent/session/jsonl.py:45", "Upgrades entries written by older versions."),
            ]),
            S("Branching from history (/tree)", [
                ("_tree_command()", "tau_coding/commands.py:555", "Backs <code>/tree</code>."),
                ("SessionTreeChoice", "tau_coding/session.py:154", "A chosen branch point."),
                ("SessionTreeBranchResult", "tau_coding/session.py:164", "The resulting new branch."),
                ("entries_by_id()", "tau_agent/session/tree.py:12", "Indexes entries so a parent can be found."),
                ("branch_summary.py", "tau_coding/branch_summary.py", "Summarizes the branch you forked from."),
            ]),
            S("Renaming", [
                ("_name_command()", "tau_coding/commands.py:561", "Backs <code>/name</code>."),
                ("CodingSessionRecord", "tau_coding/session_manager.py:58", "Holds the stored title."),
            ]),
            S("Exporting", [
                ("_export_command()", "tau_coding/commands.py:409", "Backs <code>/export</code>."),
                ("export_session_html()", "tau_coding/session_export.py:78", "Renders a readable HTML transcript."),
                ("export_session_jsonl()", "tau_coding/session_export.py:65", "Raw export."),
                ("export_session_artifact()", "tau_coding/session_export.py:94", "Picks format from the path suffix."),
                ("normalize_export_format()", "tau_coding/session_export.py:109", "html vs jsonl resolution."),
            ]),
            S("Where sessions live", [
                ("TauPaths", "tau_coding/paths.py:12", "The single authority for every Tau path."),
                ("_slugify_path()", "tau_coding/paths.py:104", "Turns a project path into a directory name."),
            ]),
        ],
    ),
    dict(
        slug="providers-and-models", label="Providers &amp; models", section="Guides",
        doc="/guides/providers-and-models/",
        lede="Which model, over which transport, with which credentials. The widest topic in the docs.",
        sections=[
            S("The fastest setup: /login", [
                ("_login_command()", "tau_coding/commands.py:717", "Backs <code>/login</code>."),
                ("oauth_registry.py", "tau_coding/oauth_registry.py", "Chooses the flow for a provider."),
                ("oauth.py", "tau_coding/oauth.py", "Shared OAuth machinery."),
            ]),
            S("OAuth subscriptions", [
                ("oauth_anthropic.py", "tau_coding/oauth_anthropic.py", "Claude subscription login."),
                ("oauth_github_copilot.py", "tau_coding/oauth_github_copilot.py", "Copilot login."),
                ("oauth_device.py", "tau_coding/oauth_device.py", "Device-code flow."),
                ("OAuthRuntimeCredentialResolver", "tau_coding/provider_runtime.py:287", "Refreshes the token at request time."),
                ("_refresh_lock()", "tau_coding/provider_runtime.py:253", "Serializes concurrent refreshes."),
            ]),
            S("OpenCode Go and Zen", [
                ("data/catalog.toml", "tau_coding/data/catalog.toml", "These are catalog entries, not special-cased code."),
            ]),
            S("Hugging Face Inference Providers", [
                ("data/catalog.toml", "tau_coding/data/catalog.toml", "Catalog entry using the openai-compatible kind."),
                ("tau_ai/openai_compatible.py", "tau_ai/openai_compatible.py", "The transport it rides on."),
            ]),
            S("Moonshot AI API vs. Kimi Code", [
                ("data/catalog.toml", "tau_coding/data/catalog.toml", "Two catalog entries differing in base_url and auth."),
            ]),
            S("Managing saved credentials", [
                ("credentials.py", "tau_coding/credentials.py", "Read/write of stored keys."),
                ("CredentialReader", "tau_coding/provider_config.py:59", "The interface config code depends on."),
                ("_logout_command()", "tau_coding/commands.py:750", "Backs <code>/logout</code>."),
            ]),
            S("Choosing and switching models", [
                ("_model_command()", "tau_coding/commands.py:615", "Backs <code>/model</code>."),
                ("_scoped_models_command()", "tau_coding/commands.py:636", "Backs <code>/scoped-models</code>."),
                ("ScopedModelConfig", "tau_coding/provider_config.py:331", "Different models for different jobs."),
                ("ProviderSelection", "tau_coding/provider_config.py:372", "The resolved choice."),
            ]),
            S("Claude Opus 5", [
                ("data/catalog.toml", "tau_coding/data/catalog.toml", "Model metadata: context window, pricing, thinking levels."),
                ("ModelCatalogMetadata", "tau_coding/provider_catalog.py:40", "The parsed form."),
            ]),
            S("Adding a custom / local provider", [
                ("user_catalog_path()", "tau_coding/catalog_loader.py:128", "<code>~/.tau/catalog.toml</code> — user level only, by design."),
                ("effective_catalog()", "tau_coding/catalog_loader.py:133", "Overlays user entries onto built-ins."),
                ("_parse_catalog_text()", "tau_coding/catalog_loader.py:190", "Rejects unknown keys; invalid catalogs fail loudly."),
                ("OpenAICompatibleProviderConfig", "tau_coding/provider_config.py:111", "The kind to start with for custom services."),
            ]),
            S("llama.cpp quickstart", [
                ("OpenAICompatibleProviderConfig", "tau_coding/provider_config.py:111", "A local server is just another openai-compatible base_url."),
            ]),
            S("How credentials are resolved", [
                ("create_model_provider()", "tau_coding/provider_runtime.py:56", "Assembles config plus credentials into a live provider."),
                ("OpenAICodexCredentialResolver", "tau_coding/provider_runtime.py:195", "Codex-specific resolution."),
                ("_oauth_credential()", "tau_coding/provider_runtime.py:278", "Prefers a stored OAuth token when present."),
                ("_required_oauth_provider()", "tau_coding/provider_runtime.py:324", "Errors when a provider demands OAuth."),
            ]),
        ],
    ),
    dict(
        slug="skills-and-prompts", label="Skills &amp; prompt templates", section="Guides",
        doc="/guides/skills-and-prompts/",
        lede="Skills are reference knowledge read on demand. Prompt templates are saved prompts you "
             "invoke by name. Adjacent code, different mechanisms.",
        sections=[
            S("Where the files go", [
                ("TauResourcePaths", "tau_coding/resources.py:38", "Roots for user and project resources."),
                ("resource_paths_with_cwd()", "tau_coding/resources.py:128", "Adds project-local dirs for a cwd."),
                ("_dedupe_paths()", "tau_coding/resources.py:116", "Same dir reached two ways is loaded once."),
                ("user_agents_skills_dir()", "tau_coding/paths.py:53", "The <code>~/.agents</code> interop directory."),
            ]),
            S("Skills", [
                ("Skill", "tau_coding/skills.py:20", "Name, description, path — only these reach the prompt."),
                ("load_skills()", "tau_coding/skills.py:39", "Discovery across all roots, in precedence order."),
                ("load_skills_with_diagnostics()", "tau_coding/skills.py:56", "Reports why a skill was skipped."),
                ("build_skill_index()", "tau_coding/skills.py:143", "The index the model sees."),
                ("expand_skill_command()", "tau_coding/skills.py:88", "<code>/skill:name</code> to a real prompt."),
                ("parse_skill_invocation()", "tau_coding/skills.py:126", "Parses the invocation form."),
            ]),
            S("Prompt templates", [
                ("PromptTemplate", "tau_coding/prompt_templates.py:24", "A saved prompt."),
                ("load_prompt_templates()", "tau_coding/prompt_templates.py:33", "Discovery."),
                ("render_prompt_template()", "tau_coding/prompt_templates.py:70", "Substitutes <code>{{ variable }}</code>."),
                ("_template_references_arguments()", "tau_coding/prompt_templates.py:127", "Detects whether args are expected."),
            ]),
            S("Skill vs. prompt template — which?", [
                ("format_skills_for_prompt()", "tau_coding/system_prompt.py:172", "Skills go into the system prompt as an index."),
                ("expand_prompt_template_command()", "tau_coding/prompt_templates.py:95", "Templates expand at invocation instead."),
            ], "The distinction is mechanical: a skill is background knowledge indexed up front; a template is text expanded on demand."),
        ],
    ),
    dict(
        slug="project-instructions", label="Project instructions", section="Guides",
        doc="/guides/project-instructions/",
        lede="AGENTS.md and friends — per-repository standing instructions, found by walking upward.",
        sections=[
            S("What to put in it", [
                ("ProjectContextFile", "tau_coding/system_prompt.py:17", "One discovered instruction file."),
                ("format_project_context()", "tau_coding/system_prompt.py:152", "How its contents reach the prompt."),
            ]),
            S("Where Tau looks", [
                ("discover_project_context()", "tau_coding/context.py:13", "The entry point."),
                ("_context_file_candidates()", "tau_coding/context.py:44", "Which filenames count."),
                ("_find_project_root()", "tau_coding/context.py:65", "Walks upward to the repo root."),
                ("_ancestor_agents_files()", "tau_coding/context.py:72", "Collects from every ancestor, not just the root."),
                ("_dedupe_resolved_paths()", "tau_coding/context.py:86", "One file, one inclusion."),
            ]),
            S("Reloading after edits", [
                ("_reload_command()", "tau_coding/commands.py:504", "Backs <code>/reload</code>."),
                ("CodingReloadSummary", "tau_coding/reload.py:23", "What changed on reload."),
                ("ReloadCategorySummary", "tau_coding/reload.py:9", "Per-category counts."),
            ]),
        ],
    ),
    dict(
        slug="context", label="Managing context", section="Guides", doc="/guides/context/",
        lede="Token accounting and compaction as a conversation approaches the model's window.",
        sections=[
            S("Seeing context usage", [
                ("ContextUsageEstimate", "tau_coding/context_window.py:110", "The reported figure."),
                ("estimate_context_usage()", "tau_coding/context_window.py:173", "Computes it."),
                ("estimate_message_tokens()", "tau_coding/context_window.py:128", "Per message."),
                ("estimate_tool_tokens()", "tau_coding/context_window.py:146", "Tool schemas count too."),
                ("_context_command()", "tau_coding/commands.py:510", "Backs the context readout."),
            ]),
            S("Automatic compaction", [
                ("auto_compaction_threshold_for_context_window()", "tau_coding/context_window.py:166", "The trigger point."),
                ("CompactionPlan", "tau_coding/session.py:190", "What gets summarized vs kept."),
                ("summarize_messages_for_compaction()", "tau_coding/context_window.py:193", "Selects what to fold."),
            ]),
            S("Manual compaction", [
                ("_compact_command()", "tau_coding/commands.py:402", "Backs <code>/compact</code>."),
                ("CodingSession.compact()", "tau_coding/session.py:1431", "Runs it; accepts optional instructions."),
                ("build_compaction_summary_prompt()", "tau_coding/context_window.py:204", "The summarization prompt."),
            ]),
            S("Thinking modes", [
                ("THINKING_LEVELS", "tau_coding/thinking.py:12", "The six levels."),
                ("next_thinking_level()", "tau_coding/thinking.py:77", "Cycling with the hotkey."),
                ("_thinking_command()", "tau_coding/commands.py:646", "The slash-command path."),
                ("normalize_thinking_level()", "tau_coding/thinking.py:32", "Parses user input to a level."),
            ]),
        ],
    ),
    dict(
        slug="print-mode", label="Print mode &amp; scripting", section="Guides", doc="/guides/print-mode/",
        lede="Non-interactive Tau — one prompt in, text out. Same loop, different listener.",
        sections=[
            S("Basic use", [
                ("main()", "tau_coding/cli.py:136", "The <code>--print</code> branch."),
                ("run_agent_loop()", "tau_agent/loop.py:44", "Unchanged — this is the point."),
            ]),
            S("Output formats", [
                ("rendering/", "tau_coding/rendering/", "Plain-text and Rich renderers."),
                ("_force_utf8_streams()", "tau_coding/cli.py:74", "Windows stdout fix; without it non-ASCII mangles."),
                ("_is_utf8_encoding()", "tau_coding/cli.py:67", "The check behind it."),
            ]),
            S("Choosing provider, model, and directory", [
                ("main()", "tau_coding/cli.py:136", "Flags are parameters on this one function."),
                ("ProviderSelection", "tau_coding/provider_config.py:372", "The resolved provider/model."),
            ]),
            S("Recording the session id", [
                ("SessionManager", "tau_coding/session_manager.py:98", "Creates and names the session."),
                ("validate_session_id()", "tau_coding/session_manager.py:26", "Ids you pass back in are validated."),
            ]),
            S("Exit status", [
                ("main()", "tau_coding/cli.py:136", "Typer exit codes are raised here."),
            ]),
        ],
    ),
    dict(
        slug="extensions", label="Extensions", section="Guides", doc="/guides/extensions/",
        lede="Python modules that register tools and commands, observe events, intercept tool calls, "
             "and customize rendering. The largest guide in the docs.",
        sections=[
            S("Quick start", [
                ("setup(tau)", "tau_coding/extensions/api.py", "The one function every extension defines."),
                ("data/examples/extensions/", "tau_coding/data/examples/extensions/", "Installed worked examples."),
            ]),
            S("Where extensions live", [
                ("extension_dirs()", "tau_coding/extensions/loader.py:47", "The search path."),
                ("discover_extensions()", "tau_coding/extensions/loader.py:66", "Finds candidates without importing."),
                ("DiscoveredExtension", "tau_coding/extensions/loader.py:22", "A candidate."),
                ("_manifest_entries()", "tau_coding/extensions/loader.py:193", "Directory extensions with a manifest."),
            ], "Project extensions run arbitrary Python and stay disabled unless you pass "
               "<code>--project-extensions</code>. That gate is deliberate."),
            S("The extension API", [
                ("extensions/api.py", "tau_coding/extensions/api.py", "The whole public surface, 989 lines."),
                ("load_extensions()", "tau_coding/extensions/loader.py:146", "Imports and calls setup()."),
                ("ExtensionLoadResult", "tau_coding/extensions/loader.py:40", "Successes and failures together — loading never hard-fails."),
                ("ExtensionError", "tau_coding/extensions/api.py:271", "Raised for misuse of the API."),
            ]),
            S("Tools", [
                ("AgentTool", "tau_agent/tools.py", "Extension tools are ordinary AgentTools."),
                ("ToolDefinition", "tau_coding/tools.py:96", "App-level form; <code>.to_agent_tool()</code> at :114 converts."),
            ]),
            S("Commands", [
                ("SlashCommand", "tau_coding/commands.py:141", "Same type the built-ins use."),
                ("CommandRegistry", "tau_coding/commands.py:152", "Extensions register into this."),
            ]),
            S("UI dialogs", [
                ("MainViewHandle", "tau_coding/extensions/api.py:156", "Controlled UI access — extensions never touch Textual directly."),
                ("_DeadMainViewHandle", "tau_coding/extensions/api.py:417", "What you hold after the view is gone; calls no-op instead of crashing."),
            ]),
            S("Component widgets", [
                ("ComponentBridge", "tau_coding/extensions/api.py:192", "Widget embedding across the adapter boundary."),
            ]),
            S("Events", [
                ("TurnStartEvent", "tau_coding/extensions/api.py:316", "Extension-facing turn start."),
                ("TurnEndEvent", "tau_coding/extensions/api.py:330", "Extension-facing turn end."),
                ("extensions/runtime.py", "tau_coding/extensions/runtime.py", "Dispatches lifecycle events and tool hooks."),
                ("before_tool_call / after_tool_call", "tau_agent/loop.py:240, :264", "Where the interception actually happens in the loop."),
            ]),
            S("Messages and persistence", [
                ("CustomMessage", "tau_agent/messages.py:208", "Extension-authored messages persist like any other."),
                ("ExtensionGeneration", "tau_coding/extensions/api.py:282", "Tracks reload generations."),
            ]),
            S("Custom message rendering", [
                ("CustomMessageView", "tau_coding/extensions/api.py:63", "How an extension renders its own message type."),
                ("MessageRenderOptions", "tau_coding/extensions/api.py:77", "Render context, incl. expanded state."),
                ("_default_theme()", "tau_coding/extensions/api.py:141", "Fallback when none is supplied."),
            ]),
            S("Growing and maintaining an extension", [
                ("_reload_command()", "tau_coding/commands.py:504", "<code>/reload</code> re-imports extensions."),
                ("CodingReloadSummary", "tau_coding/reload.py:23", "What changed."),
            ]),
            S("Example extensions", [
                ("data/examples/extensions/", "tau_coding/data/examples/extensions/", "Shipped with the package."),
            ]),
            S("Not yet supported", [], "Describes deliberate gaps in the API. No implementation by definition."),
        ],
    ),
    dict(
        slug="themes", label="Themes", section="Guides", doc="/guides/themes/",
        lede="TUI colour schemes, shipped as JSON and overridable per user.",
        sections=[
            S("Adding a custom theme", [
                ("TuiSettings", "tau_coding/tui/config.py:87", "Holds the selected theme."),
                ("load_tui_settings()", "tau_coding/tui/config.py:120", "Reads user settings."),
                ("save_tui_settings()", "tau_coding/tui/config.py:131", "Persists a change."),
                ("_theme_command()", "tau_coding/commands.py:698", "Backs <code>/theme</code>."),
            ]),
            S("Theme format", [
                ("tui/themes/tau-light.json", "tau_coding/tui/themes/tau-light.json", "The canonical example to copy."),
                ("tui/themes/tau-dark.json", "tau_coding/tui/themes/tau-dark.json", "Dark variant."),
                ("tui/themes/high-contrast.json", "tau_coding/tui/themes/high-contrast.json", "Accessibility theme."),
                ("tui_settings_from_json()", "tau_coding/tui/config.py:139", "Parsing and validation."),
                ("TuiConfigError", "tau_coding/tui/config.py:45", "Raised on a malformed theme."),
            ]),
        ],
    ),
    dict(
        slug="cli", label="CLI", section="Reference", doc="/reference/cli/",
        lede="Every flag and subcommand. One module.",
        sections=[
            S("Commands", [
                ("main()", "tau_coding/cli.py:136", "The default command."),
                ("setup_command()", "tau_coding/cli.py:103", "<code>tau setup</code>"),
                ("providers_command()", "tau_coding/cli.py:98", "<code>tau providers</code>"),
                ("diagnostics.py", "tau_coding/diagnostics.py", "Environment reporting."),
                ("updater.py", "tau_coding/updater.py", "<code>tau update</code>"),
            ]),
            S("Options", [
                ("main()", "tau_coding/cli.py:136", "Every flag is a parameter here — the single source of truth."),
                ("run_openai_tui()", "tau_coding/cli.py:426", "Where the parsed options are applied."),
            ]),
            S("Provider setup options", [
                ("ProviderSelection", "tau_coding/provider_config.py:372", "Resolved provider and model."),
                ("create_model_provider()", "tau_coding/provider_runtime.py:56", "Builds the runtime provider."),
                ("effective_catalog()", "tau_coding/catalog_loader.py:133", "The catalog those names resolve against."),
            ]),
        ],
    ),
    dict(
        slug="slash-commands", label="Slash commands", section="Reference", doc="/reference/slash-commands/",
        lede="This page is a table, not a set of headings — so each command maps to its handler. "
             "All of them are registered in one place.",
        sections=[
            S("The registry", [
                ("create_default_command_registry()", "tau_coding/commands.py:207", "Registers every built-in. Read this to enumerate them."),
                ("CommandRegistry", "tau_coding/commands.py:152", "Resolution and dispatch."),
                ("SlashCommand", "tau_coding/commands.py:141", "Name, description, handler."),
                ("_parse_command()", "tau_coding/commands.py:826", "Splits a typed line into name and arguments."),
            ]),
            S("Session commands", [
                ("/quit", "tau_coding/commands.py:212 &rarr; _exit_command:394", "Exit."),
                ("/new", "tau_coding/commands.py:221 &rarr; _new_command:398", "Fresh session."),
                ("/session", "tau_coding/commands.py:246 &rarr; _status_command:422", "Current session status."),
                ("/resume", "tau_coding/commands.py:308 &rarr; _resume_command:540", "Reopen a prior session."),
                ("/tree", "tau_coding/commands.py:317 &rarr; _tree_command:555", "Branch from history."),
                ("/name", "tau_coding/commands.py:326 &rarr; _name_command:561", "Rename."),
                ("/export", "tau_coding/commands.py:238 &rarr; _export_command:409", "Write a transcript."),
            ]),
            S("Context commands", [
                ("/compact", "tau_coding/commands.py:230 &rarr; _compact_command:402", "Summarize history."),
                ("/system", "tau_coding/commands.py:255 &rarr; _system_command:459", "Show the system prompt."),
            ]),
            S("Model commands", [
                ("/model", "tau_coding/commands.py:335 &rarr; _model_command:615", "Switch model."),
                ("/scoped-models", "tau_coding/commands.py:352 &rarr; _scoped_models_command:636", "Per-job models."),
                ("/tools", "tau_coding/commands.py:343 &rarr; _tools_command:611", "List active tools."),
                ("/login", "tau_coding/commands.py:370 &rarr; _login_command:717", "Authenticate."),
                ("/logout", "tau_coding/commands.py:378 &rarr; _logout_command:750", "Clear credentials."),
            ]),
            S("Resource commands", [
                ("/skills", "tau_coding/commands.py:273 &rarr; _skills_command:483", "List skills."),
                ("/skill", "tau_coding/commands.py:264 &rarr; _skill_command:527", "Invoke one explicitly."),
                ("/prompts", "tau_coding/commands.py:291 &rarr; _prompts_command:534", "List prompt templates."),
                ("/reload", "tau_coding/commands.py:300 &rarr; _reload_command:504", "Re-read resources from disk."),
                ("/theme", "tau_coding/commands.py:361 &rarr; _theme_command:698", "Switch theme."),
                ("/hotkeys", "tau_coding/commands.py:282 &rarr; _hotkeys_command:465", "Show key bindings."),
            ]),
        ],
    ),
    dict(
        slug="keybindings", label="Keyboard shortcuts", section="Reference", doc="/reference/keybindings/",
        lede="Bindings are configuration, not hardcoded constants — which is why they are overridable.",
        sections=[
            S("Prompting", [
                ("TuiKeybindings", "tau_coding/tui/config.py:50", "The real binding set. Start here, not app.py."),
                ("PromptInput", "tau_coding/tui/app.py:476", "Where prompt keys are handled."),
            ]),
            S("Navigation &amp; pickers", [
                ("BINDINGS", "tau_coding/tui/app.py:798, :873", "Textual's per-widget binding blocks."),
                ("CompletionActionTarget", "tau_coding/tui/app.py:433", "Picker navigation targets."),
            ]),
            S("Models &amp; thinking", [
                ("next_thinking_level()", "tau_coding/thinking.py:77", "The cycle behind the thinking hotkey."),
                ("ModelChoice", "tau_coding/session.py:135", "What the model picker selects."),
            ]),
            S("Output &amp; session", [
                ("_hotkeys_command()", "tau_coding/commands.py:465", "Renders the shortcut list shown by <code>/hotkeys</code>."),
                ("TuiSettings", "tau_coding/tui/config.py:87", "Where overrides are stored."),
            ]),
        ],
        note="Two layers: Textual's <code>BINDINGS</code> class variables, and Tau's "
             "<code>TuiKeybindings</code> config that populates them. The docs describe the second.",
    ),
    dict(
        slug="configuration", label="Configuration &amp; files", section="Reference",
        doc="/reference/configuration/",
        lede="Every file Tau reads or writes, and the precedence between them. The longest reference "
             "page and the one most exposed to drift.",
        sections=[
            S("Tau home", [
                ("TauPaths", "tau_coding/paths.py:12", "The single authority for every path."),
                ("_slugify_path()", "tau_coding/paths.py:104", "Project path to directory name."),
            ]),
            S("Network proxies", [
                ("normalize_proxy_url()", "tau_ai/http.py", "Rewrites generic <code>socks://</code> to <code>socks5://</code>, which httpx rejects otherwise."),
                ("normalized_proxy_environment()", "tau_ai/http.py", "Applies that fix around client construction."),
                ("create_async_client()", "tau_ai/http.py", "The wrapped httpx client."),
            ]),
            S("Providers", [
                ("ProviderSettings", "tau_coding/provider_config.py:343", "<code>~/.tau/providers.json</code>."),
                ("effective_catalog()", "tau_coding/catalog_loader.py:133", "Built-in plus user overlay."),
            ]),
            S("Provider catalog overlays", [
                ("user_catalog_path()", "tau_coding/catalog_loader.py:128", "User level only — no project-level catalog, so a clone cannot redirect a base_url."),
                ("_parse_catalog_text()", "tau_coding/catalog_loader.py:190", "Unknown keys rejected."),
                ("_CatalogProvider", "tau_coding/catalog_loader.py:86", "The overlay schema."),
                ("_CatalogModelMetadata", "tau_coding/catalog_loader.py:68", "Per-model overlay fields."),
            ]),
            S("Anthropic prompt-cache compat keys", [
                ("supportsCacheControl", "tau_coding/provider_config.py:1433", "Detected false for any non-api.anthropic.com base URL."),
                ("supportsLongCacheRetention", "tau_coding/provider_config.py:1428", "Clamps the 1-hour TTL to 5 minutes."),
                ("supportsCacheControlOnTools", "tau_coding/provider_config.py:1434", "Drops only the tool-schema breakpoint."),
                ("resolution", "tau_coding/provider_config.py:1766-1771", "Where the three are read and applied."),
                ("cache_control_on_tools", "tau_ai/anthropic.py:385", "The wire-side consumer."),
            ]),
            S("Provider preferences", [
                ("ProviderSettings", "tau_coding/provider_config.py:343", "Headers, timeouts, retries."),
                ("ScopedModelConfig", "tau_coding/provider_config.py:331", "Per-scope model overrides."),
                ("ProviderModelMetadata", "tau_coding/provider_config.py:66", "Merged model metadata."),
            ]),
            S("Shell settings", [
                ("ShellSettings", "tau_coding/shell_config.py:18", "Aliases and command prefix."),
                ("shell_settings_path()", "tau_coding/shell_config.py:30", "Where they live."),
                ("load_shell_settings()", "tau_coding/shell_config.py:35", "Reading."),
                ("ShellConfigError", "tau_coding/shell_config.py:13", "Malformed config."),
            ]),
            S("TUI settings", [
                ("TuiSettings", "tau_coding/tui/config.py:87", "The settings object."),
                ("tui_settings_path()", "tau_coding/tui/config.py:115", "Location."),
                ("TuiKeybindings", "tau_coding/tui/config.py:50", "Binding overrides."),
            ]),
            S("Sessions", [
                ("TauPaths", "tau_coding/paths.py:12", "Session directory resolution."),
                ("SessionManager", "tau_coding/session_manager.py:98", "What reads and writes there."),
            ]),
            S("Skills, prompts &amp; project context", [
                ("user_skills_dir()", "tau_coding/paths.py:38", "<code>~/.tau/skills</code>"),
                ("user_agents_skills_dir()", "tau_coding/paths.py:53", "<code>~/.agents/skills</code>"),
                ("project_skills_dir()", "tau_coding/paths.py:70", "<code>&lt;cwd&gt;/.tau/skills</code>"),
                ("project_agents_skills_dir()", "tau_coding/paths.py:82", "<code>&lt;cwd&gt;/.agents/skills</code>"),
            ], "Precedence runs low to high in that order; a later skill of the same name wins."),
            S("Context", [
                ("estimate_context_usage()", "tau_coding/context_window.py:173", "The usage figure."),
                ("auto_compaction_threshold_for_context_window()", "tau_coding/context_window.py:166", "The automatic trigger."),
            ]),
        ],
    ),
    dict(
        slug="tools", label="Built-in tools", section="Reference", doc="/reference/tools/",
        lede="Four tools. This page is hand-maintained on purpose — see ADR 0002.",
        sections=[
            S("read", [
                ("create_read_tool_definition()", "tau_coding/tools.py:188", "Schema and behaviour."),
                ("create_read_tool()", "tau_coding/tools.py:407", "The AgentTool."),
                ("ReadOperations", "tau_coding/tools.py:59", "Injectable filesystem ops, so tests need no disk."),
                ("TruncationResult", "tau_coding/tools.py:69", "Output limits and continuation hints."),
                ("ImageSupportState", "tau_coding/tools.py:52", "Whether the active model accepts images."),
                ("_validate_local_read_path()", "tau_coding/tools.py:140", "Path guard."),
            ]),
            S("write", [
                ("create_write_tool_definition()", "tau_coding/tools.py:421", "Schema."),
                ("create_write_tool()", "tau_coding/tools.py:473", "The AgentTool."),
            ]),
            S("edit", [
                ("create_edit_tool_definition()", "tau_coding/tools.py:478", "Schema, including match rules."),
                ("create_edit_tool()", "tau_coding/tools.py:583", "The AgentTool."),
            ], "write and edit share per-path locks, so two concurrent edits to one file cannot interleave."),
            S("bash", [
                ("create_bash_tool_definition()", "tau_coding/tools.py:588", "Schema."),
                ("create_bash_tool()", "tau_coding/tools.py:724", "The AgentTool; applies the configured prefix."),
                ("ShellSettings", "tau_coding/shell_config.py:18", "Where that prefix comes from."),
            ]),
            S("Choosing the right tool", [
                ("create_coding_tools()", "tau_coding/tools.py:164", "Order is read, write, edit, bash — and order is part of the prompt."),
                ("ToolDefinition", "tau_coding/tools.py:96", "Descriptions the model reads when choosing."),
            ], "ADR 0002 (<code>dev-notes/adr/0002-keep-tool-docs-hand-written.md</code>) records why this page is hand-written rather than generated from docstrings."),
        ],
    ),
    dict(
        slug="architecture", label="Architecture overview", section="How Tau works",
        doc="/internals/architecture/",
        lede="Three packages and the boundary between them. This page maps to package structure "
             "more than to individual modules.",
        sections=[
            S("Three packages", [
                ("tau_agent/", "15 files, 1,752 ln", "The portable brain."),
                ("tau_ai/", "17 files, 4,891 ln", "Provider adapters."),
                ("tau_coding/", "58 files, 29,771 ln", "The application — 82% of the codebase."),
            ]),
            S("tau_ai — talking to models", [
                ("tau_ai/anthropic.py", "tau_ai/anthropic.py", "Anthropic Messages transport."),
                ("tau_ai/openai_compatible.py", "tau_ai/openai_compatible.py", "Chat-completions and responses APIs."),
                ("canonicalize_provider_stream()", "tau_ai/stream.py:88", "Vendor stream to canonical events."),
                ("tau_ai/fake.py", "tau_ai/fake.py", "Scripted provider so tests never hit a network."),
            ]),
            S("tau_agent — the portable brain", [
                ("run_agent_loop()", "tau_agent/loop.py:44", "The loop."),
                ("AgentHarness", "tau_agent/harness.py:61", "State and queues."),
                ("ModelProvider", "tau_agent/provider.py:20", "The contract tau_ai implements."),
            ]),
            S("tau_coding — the coding application", [
                ("CodingSession", "tau_coding/session.py:241", "Assembles provider, tools, prompt."),
                ("main()", "tau_coding/cli.py:136", "Entry point."),
                ("tui/", "tau_coding/tui/", "One frontend."),
            ]),
            S("Dependency direction", [
                ("tau_ai/provider.py", "tau_ai/provider.py", "A 5-line re-export of tau_agent's contract."),
                ("tau_ai/events.py", "tau_ai/events.py", "Re-exports the 12 assistant stream events."),
            ], "Real direction is <code>tau_coding &rarr; tau_ai &rarr; tau_agent</code>: tau_agent imports "
               "tau_ai zero times, while tau_ai imports tau_agent in 13 of 17 files. The docs drew this "
               "backwards until commit <code>d9d5a02</code>."),
            S("Why the boundary matters", [
                ("TuiEventAdapter", "tau_coding/tui/adapter.py:19", "The TUI consumer, 99 lines."),
                ("main()", "tau_coding/cli.py:136", "The print-mode consumer."),
            ], "Two frontends, zero loop changes. That is the claim, and this is the evidence."),
        ],
    ),
    dict(
        slug="agent-loop", label="The agent loop &amp; events", section="How Tau works",
        doc="/internals/agent-loop/",
        lede="The centre of the project, and the tightest doc-to-code correspondence in this chain.",
        sections=[
            S("What the loop does", [
                ("run_agent_loop()", "tau_agent/loop.py:44", "The whole loop."),
                ("outer / inner while", "tau_agent/loop.py:85, :87", "Outer handles follow-ups; inner runs turns."),
                ("has_more_tools", "tau_agent/loop.py:141", "The continue-or-stop decision."),
                ("_assistant_events()", "tau_agent/loop.py:189", "12 provider events collapse to 3 agent events."),
                ("_execute_tool_call()", "tau_agent/loop.py:225", "Hooks, cancellation, lookup, execute, result."),
                ("_run_tool()", "tau_agent/loop.py:285", "Catches Exception on purpose."),
                ("_provider_context()", "tau_agent/loop.py:171", "Hides empty failed turns from the model."),
            ]),
            S("What the loop does not do", [
                ("no rendering", "tau_agent/loop.py", "The loop yields events; it never formats output."),
                ("no persistence", "tau_agent/harness.py:192", "<code>_notify()</code> broadcasts to listeners; saving is one of them."),
                ("no permissions", "tau_agent/loop.py:240", "<code>before_tool_call</code> is a hook the app supplies."),
            ]),
            S("Event-first design", [
                ("AgentEvent", "tau_agent/events.py:75", "The 10 events a frontend consumes."),
                ("AssistantMessageEvent", "tau_agent/provider_events.py", "The 12 a provider emits."),
                ("canonicalize_provider_stream()", "tau_ai/stream.py:88", "Where the 12 are produced."),
                ("_snapshot()", "tau_ai/stream.py:40", "Deep copy per event, so any single event can drive a redraw."),
                ("AgentHarness._run()", "tau_agent/harness.py:169", "Calls the loop, notifies listeners, re-yields."),
            ]),
        ],
    ),
    dict(
        slug="design-principles", label="Design principles", section="How Tau works",
        doc="/internals/design-principles/",
        lede="The one page in this chain that is rationale rather than feature. Each section maps to "
             "places you can watch the principle being obeyed — not to a module that implements it.",
        sections=[
            S("Small layers beat magic", [
                ("tau_agent/provider.py", "tau_agent/provider.py", "32 lines, two Protocols — the whole provider contract."),
                ("tau_coding/tui/adapter.py", "tau_coding/tui/adapter.py:19", "99 lines for an entire frontend boundary."),
            ]),
            S("Events are the contract", [
                ("AgentEvent", "tau_agent/events.py:75", "Discriminated union — exhaustively matchable."),
                ("_notify()", "tau_agent/harness.py:192", "Listeners are unprivileged; the TUI is just one."),
            ]),
            S("The core stays portable", [
                ("tau_agent/", "tau_agent/", "Zero imports of tau_ai or tau_coding."),
                ("ModelProvider", "tau_agent/provider.py:20", "A Protocol, so no provider code is depended on."),
            ]),
            S("Tools are ordinary typed functions", [
                ("AgentTool", "tau_agent/tools.py", "A frozen dataclass, not a class hierarchy."),
                ("_run_tool()", "tau_agent/loop.py:302", "<em>&ldquo;tools are an isolation boundary&rdquo;</em> — the bare except is justified in-source."),
                ("ReadOperations", "tau_coding/tools.py:59", "Injected ops, so tests need no filesystem."),
            ]),
            S("Sessions are durable and inspectable", [
                ("entry_to_json_line()", "tau_agent/session/jsonl.py:19", "Plain JSONL you can read with any tool."),
                ("_migrate_session_entry()", "tau_agent/session/jsonl.py:45", "Old sessions keep opening."),
                ("export_session_html()", "tau_coding/session_export.py:78", "Inspectable by a human, too."),
            ]),
            S("Small product divergences are explicit", [
                ("_provider_context()", "tau_agent/loop.py:171", "Durable history and model context are deliberately different."),
                ("_finish_reason()", "tau_ai/stream.py:80", "Vendor stop reasons normalized to three."),
                ("dev-notes/adr/", "dev-notes/adr/", "Divergences that needed a decision are recorded as ADRs."),
            ]),
            S("Documentation follows implementation", [
                ("ADR 0002", "dev-notes/adr/0002-keep-tool-docs-hand-written.md", "Records why tool docs stay hand-written."),
                ("self_docs.py", "tau_coding/self_docs.py", "Docs bundled into the package point back at website/content/."),
            ], "This principle is also the one most easily broken — three drift findings were fixed in "
               "commit <code>d9d5a02</code>, including a dependency arrow drawn backwards."),
        ],
    ),
    dict(
        slug="custom-frontend", label="Build your own frontend", section="How Tau works",
        doc="/internals/custom-frontend/",
        lede="Consume the event stream, render it however you like. The public surface is small "
             "enough to list in full.",
        sections=[
            S("Minimal event loop", [
                ("AgentHarness", "tau_agent/harness.py:61", "Construct one."),
                ("harness.prompt()", "tau_agent/harness.py:152", "Returns AsyncIterator[AgentEvent]."),
                ("harness.continue_()", "tau_agent/harness.py:155", "Resume without a new prompt."),
                ("AgentEvent", "tau_agent/events.py:75", "The 10 events to switch on."),
                ("TuiEventAdapter", "tau_coding/tui/adapter.py:19", "The worked example — read this one."),
            ]),
            S("Steering and follow-ups", [
                ("harness.steer()", "tau_agent/harness.py:120", "Mid-run injection, applied between turns."),
                ("harness.follow_up()", "tau_agent/harness.py:127", "Applied after the run settles."),
                ("clear_queues()", "tau_agent/harness.py:134", "Drop anything queued."),
                ("queue_mode", "tau_agent/harness.py:213", "All-at-once vs one-at-a-time draining."),
            ]),
            S("Slash commands", [
                ("CommandRegistry", "tau_coding/commands.py:152", "Reusable, but lives in tau_coding — not part of the portable core."),
                ("CommandResult", "tau_coding/commands.py:94", "What a handler returns."),
            ], "A custom frontend may implement its own command layer; nothing in tau_agent requires this one."),
            S("Restoring and switching sessions", [
                ("entries_from_json_lines()", "tau_agent/session/jsonl.py:35", "Rebuild history from disk."),
                ("entries_by_id()", "tau_agent/session/tree.py:12", "Index for branch navigation."),
                ("SessionManager", "tau_coding/session_manager.py:98", "The app-level convenience wrapper."),
            ]),
            S("Cancellation, pickers, keybindings", [
                ("CancellationToken", "tau_agent/provider.py:14", "The Protocol the loop checks."),
                ("SimpleCancellationToken", "tau_agent/harness.py:166", "The harness's implementation."),
                ("append_interrupted_tool_results()", "tau_agent/harness.py:219", "Call after an abort or the next request has dangling tool calls."),
            ]),
            S("What not to depend on", [
                ("tau_coding/tui/", "tau_coding/tui/", "Textual internals are not a public API."),
                ("MainViewHandle", "tau_coding/extensions/api.py:156", "Even extensions get a mediated handle, never the widget tree."),
            ], "<code>adapter.py</code> being 99 lines is the argument for this whole design."),
        ],
    ),
]

# ---------------------------------------------------------------------------


def anchor(heading: str) -> str:
    """Approximate Hugo's anchorize: lowercase, drop non-alnum, spaces to hyphens."""
    text = re.sub(r"<[^>]+>", "", heading)
    text = text.replace("&amp;", "&").replace("&rarr;", "").replace("&mdash;", "")
    text = text.lower()
    text = re.sub(r"[^a-z0-9 \-]", "", text)
    return text.strip().replace(" ", "-")


CSS = """
@import url("https://fonts.googleapis.com/css2?family=Spectral:ital,wght@0,300;0,400;0,500;0,600;0,800;1,400&family=Space+Grotesk:wght@400;500;600&family=JetBrains+Mono:wght@400;500&family=Caveat:wght@500;600&display=swap");

:root{
  --ground:#FFFFFF; --grid:#DCE4F2; --grid-strong:#C9D6EE;
  --ink:#13213C; --ink-soft:#54607A; --accent:#1B3FA0;
  --red:#D6435B; --green:#1F8A5F; --paper-edge:#EEF2FA; --paper:#FFFFFF;
  --shadow:rgba(19,33,60,.28);
  --serif:"Spectral", Georgia, "Times New Roman", serif;
  --grotesk:"Space Grotesk", ui-sans-serif, system-ui, -apple-system, sans-serif;
  --mono:"JetBrains Mono", ui-monospace, "Cascadia Mono", Consolas, monospace;
  --math:"STIX Two Text","Cambria Math","Times New Roman",serif;
  --cell:28px; --maxw:1080px;
}
@media (prefers-color-scheme: dark){
  :root{
    --ground:#0B1424; --grid:#18294A; --grid-strong:#25396180;
    --ink:#DFE7F7; --ink-soft:#93A2C2; --accent:#88A8F5;
    --red:#F0748A; --green:#4FC48D; --paper-edge:#16233D; --paper:#101C31;
    --shadow:rgba(0,0,0,.55);
  }
}
*,*::before,*::after{box-sizing:border-box;}
html,body{margin:0;padding:0;}
body{
  background:var(--ground); color:var(--ink);
  font-family:var(--serif); font-size:17px; line-height:1.7;
  -webkit-font-smoothing:antialiased; min-height:100vh;
  padding-bottom:70px; position:relative;
  background-image:
    linear-gradient(var(--grid) 1px, transparent 1px),
    linear-gradient(90deg, var(--grid) 1px, transparent 1px);
  background-size:var(--cell) var(--cell), var(--cell) var(--cell);
}
body::after{
  content:""; position:fixed; top:0; bottom:0;
  left:calc(var(--cell)*3 + 1px); width:1.5px;
  background:var(--red); opacity:.45; pointer-events:none; z-index:1;
}
@media (max-width:720px){ body::after{ left:calc(var(--cell)*1.5); } }

.wrap{ position:relative; z-index:2; max-width:var(--maxw); margin:0 auto; padding:0 32px; }
@media (max-width:720px){ .wrap{ padding:0 22px; } }

a{ color:var(--accent); text-decoration:none; border-bottom:1px solid var(--grid-strong); }
a:hover{ border-color:var(--accent); }
a:focus-visible{ outline:2px solid var(--accent); outline-offset:3px; border-radius:2px; }

.eyebrow{
  font-family:var(--grotesk); font-weight:500; font-size:12.5px;
  letter-spacing:.22em; text-transform:uppercase; color:var(--ink-soft); margin:0 0 12px;
}
.eyebrow a{ border:none; color:inherit; }
.eyebrow a:hover{ color:var(--accent); }
.glyph-tau{ font-family:var(--math); font-style:italic; color:var(--accent); }

.masthead{ padding:52px 0 20px; }
.masthead h1{
  font-family:var(--serif); font-weight:400; font-size:clamp(30px,5vw,42px);
  line-height:1.14; letter-spacing:-0.015em; margin:0 0 12px; text-wrap:balance;
}
.masthead .standfirst{ color:var(--ink-soft); font-size:18.5px; max-width:64ch; margin:0 0 18px; }
.pagelink{
  display:inline-flex; align-items:center; gap:8px;
  font-family:var(--grotesk); font-size:13px; color:var(--ink-soft);
  border:1px solid var(--grid-strong); border-radius:20px; padding:5px 14px;
}
.pagelink:hover{ border-color:var(--accent); color:var(--accent); }

/* one card per docs section */
.sec{
  background:var(--paper); border:1px solid var(--grid-strong); border-radius:6px;
  padding:26px 30px 24px; box-shadow:0 24px 48px -32px var(--shadow); margin-bottom:18px;
}
@media (max-width:860px){ .sec{ padding:20px 18px; } }
.sec-head{ display:flex; align-items:baseline; justify-content:space-between; gap:16px; flex-wrap:wrap; margin:0 0 14px; }
.sec h2{
  font-family:var(--serif); font-weight:400; font-style:italic; font-size:24px;
  letter-spacing:-0.01em; margin:0;
}
.sec h2 .hash{ font-family:var(--mono); font-style:normal; font-size:14px; color:var(--grid-strong); margin-right:8px; }
.anchorlink{
  font-family:var(--grotesk); font-size:11.5px; letter-spacing:.06em; text-transform:uppercase;
  color:var(--ink-soft); border:none; white-space:nowrap;
}
.anchorlink:hover{ color:var(--accent); }

.table-scroll{ overflow-x:auto; }
table{ width:100%; border-collapse:collapse; font-size:14.5px; min-width:540px; }
th,td{ text-align:left; padding:8px 12px; border-bottom:1px solid var(--grid-strong); vertical-align:top; }
tr:last-child td{ border-bottom:none; }
th{
  font-family:var(--grotesk); font-size:11px; letter-spacing:.08em;
  text-transform:uppercase; color:var(--ink-soft); font-weight:600; white-space:nowrap;
}
td.sym code{ white-space:nowrap; color:var(--accent); }
td.loc{ font-family:var(--mono); font-size:11.5px; color:var(--ink-soft); white-space:nowrap; }
a.src{
  color:var(--ink-soft); border-bottom:1px dotted var(--grid-strong);
  transition:color .15s ease, border-color .15s ease;
}
a.src:hover{ color:var(--accent); border-bottom:1px solid var(--accent); }
a.src:focus-visible{ outline:2px solid var(--accent); outline-offset:2px; }
code{
  font-family:var(--mono); font-size:.85em; background:var(--paper-edge);
  border:1px solid var(--grid-strong); border-radius:3px; padding:1px 5px;
  overflow-wrap:break-word;
}
td.sym code{ background:none; border:none; padding:0; }

.nomap{
  font-family:var(--grotesk); font-size:14px; color:var(--ink-soft);
  border-left:3px solid var(--grid-strong); padding:8px 16px; margin:0;
}
.secnote{
  border-left:3px solid var(--accent);
  background:color-mix(in srgb, var(--accent) 6%, transparent);
  border-radius:0 5px 5px 0; padding:11px 16px; margin:14px 0 0;
  font-size:14.5px;
}
.secnote b{
  display:block; font-family:var(--grotesk); font-weight:600; font-size:11.5px;
  letter-spacing:.07em; text-transform:uppercase; color:var(--accent); margin-bottom:4px;
}
.pagenote{ margin-bottom:18px; }

.prevnext{ display:flex; justify-content:space-between; gap:16px; margin-top:22px; }
.prevnext a{
  display:block; max-width:48%; border:1px solid var(--grid-strong); border-radius:6px;
  padding:12px 16px; font-family:var(--grotesk); font-size:14px; color:var(--ink); background:var(--paper);
}
.prevnext a:hover{ border-color:var(--accent); }
.prevnext .dir{
  display:block; font-size:11px; letter-spacing:.1em; text-transform:uppercase;
  color:var(--ink-soft); margin-bottom:3px;
}
.prevnext .next{ margin-left:auto; text-align:right; }

.chain{ margin:0; padding:0; list-style:none; }
.chain li{
  display:grid; grid-template-columns:26px minmax(0,1fr) auto auto; gap:14px;
  align-items:baseline; padding:8px 0; border-bottom:1px solid var(--grid-strong);
}
.chain li:last-child{ border-bottom:none; }
.chain .n{ font-family:var(--mono); font-size:12px; color:var(--ink-soft); font-variant-numeric:tabular-nums; }
.chain .grp{ font-family:var(--grotesk); font-size:11px; letter-spacing:.06em; text-transform:uppercase; color:var(--ink-soft); }
.chain .cnt{ font-family:var(--mono); font-size:11.5px; color:var(--ink-soft); font-variant-numeric:tabular-nums; }
.chain a{ font-size:16.5px; border-bottom:none; }
.chain a:hover{ border-bottom:1px solid var(--accent); }

.foot{
  margin-top:22px; padding-top:18px; border-top:1px solid var(--grid-strong);
  font-family:var(--grotesk); font-size:12.5px; color:var(--ink-soft);
}
"""

SHELL = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<link rel="stylesheet" href="assets/map.css">
</head>
<body>
<div class="wrap">
{body}
</div>
</body>
</html>
"""


def render_section(p: dict, s: Section, n: int) -> str:
    heading = str(s["h"])
    note_text = str(s["note"])
    rows_list = _rows(s)
    a = anchor(heading)
    if rows_list:
        rows = "\n".join(
            f'        <tr><td class="sym"><code>{sym}</code></td>'
            f'<td class="loc">{code_link(loc)}</td><td>{what}</td></tr>'
            for sym, loc, what in rows_list
        )
        inner = (
            '      <div class="table-scroll">\n      <table>\n'
            "        <thead><tr><th>Symbol</th><th>Location</th><th>What it does</th></tr></thead>\n"
            f"        <tbody>\n{rows}\n        </tbody>\n"
            "      </table>\n      </div>"
        )
    else:
        inner = f'      <p class="nomap">No direct implementation. {note_text}</p>'

    note = ""
    if note_text and rows_list:
        note = f'\n      <div class="secnote"><b>Worth knowing</b>{note_text}</div>'

    return f"""    <section class="sec">
      <div class="sec-head">
        <h2><span class="hash">{n:02d}</span>{heading}</h2>
        <a class="anchorlink" href="{SITE}{p["doc"]}#{a}">docs &#8599;</a>
      </div>
{inner}{note}
    </section>"""


def build_page(i: int, p: dict) -> str:
    prev_p = PAGES[i - 1] if i > 0 else None
    next_p = PAGES[i + 1] if i < len(PAGES) - 1 else None
    secs = "\n".join(render_section(p, s, n + 1) for n, s in enumerate(p["sections"]))

    prev_html = (
        f'    <a class="prev" href="{prev_p["slug"]}.html"><span class="dir">&larr; Previous</span>{prev_p["label"]}</a>'
        if prev_p else
        '    <a class="prev" href="index.html"><span class="dir">&larr; Previous</span>All topics</a>'
    )
    next_html = (
        f'    <a class="next" href="{next_p["slug"]}.html"><span class="dir">Next &rarr;</span>{next_p["label"]}</a>'
        if next_p else
        '    <a class="next" href="index.html"><span class="dir">Next &rarr;</span>Back to all topics</a>'
    )

    pagenote = ""
    if p.get("note"):
        pagenote = f'  <div class="secnote pagenote"><b>Worth knowing</b>{p["note"]}</div>\n'

    n_sec = len(p["sections"])
    n_sym = sum(len(_rows(s)) for s in p["sections"])
    body = f"""  <header class="masthead">
    <p class="eyebrow"><a href="index.html">&#8942; docs &rarr; code</a> &nbsp;/&nbsp; {p["section"]} &nbsp;/&nbsp; page {i + 1} of {len(PAGES)}</p>
    <h1>{p["label"]}</h1>
    <p class="standfirst">{p["lede"]}</p>
    <a class="pagelink" href="{SITE}{p["doc"]}">{SITE}{p["doc"]} &#8599;</a>
  </header>

{pagenote}{secs}

  <nav class="prevnext">
{prev_html}
{next_html}
  </nav>

  <p class="foot">{n_sec} sections &middot; {n_sym} symbols &middot; every path and line links to
  <a href="{REPO}/tree/{REF}">huggingface/tau @ {REF_SHORT}</a> (Tau 0.3.5)</p>
"""
    return SHELL.format(title=f'{p["label"]} — Tau docs to code', body=body)


def build_index() -> str:
    items = []
    for i, p in enumerate(PAGES):
        ns, nsym = len(p["sections"]), sum(len(_rows(s)) for s in p["sections"])
        items.append(
            f'      <li><span class="n">{i + 1:02d}</span>'
            f'<a href="{p["slug"]}.html">{p["label"]}</a>'
            f'<span class="grp">{p["section"]}</span>'
            f'<span class="cnt">{ns} sec / {nsym} sym</span></li>'
        )
    tot_sec = sum(len(p["sections"]) for p in PAGES)
    tot_sym = sum(len(_rows(s)) for p in PAGES for s in p["sections"])
    body = f"""  <header class="masthead">
    <p class="eyebrow"><span class="glyph-tau">&tau;</span> &nbsp; docs &rarr; code</p>
    <h1>Every section of the Tau docs, mapped to the code that implements it</h1>
    <p class="standfirst">
      {len(PAGES)} pages, {tot_sec} sections, {tot_sym} symbols. The unit is the <em>section</em> &mdash;
      &ldquo;Listing sessions&rdquo;, &ldquo;Resuming&rdquo;, &ldquo;Branching from history&rdquo; each get their own
      block. Walking &ldquo;Next&rdquo; here walks the same chain as
      <a href="{SITE}/quickstart/">{SITE}/quickstart/</a>.
    </p>
  </header>

  <section class="sec">
    <div class="sec-head"><h2>The chain</h2></div>
    <ul class="chain">
{chr(10).join(items)}
    </ul>
  </section>

  <section class="sec">
    <div class="sec-head"><h2>How to read this</h2></div>
    <p style="margin:0 0 14px">
      Every section heading links out to its anchor on the live docs site, so you can read the prose
      and the code side by side. Section order and page order both come from the site itself
      (<code>website/data/sidebar.yaml</code> and the headings in each source file), not from a guess.
    </p>
    <div class="secnote"><b>Every location is a link</b>
      Click a filename to open it on GitHub, or a line number to jump straight to that line.
      Links pin to <a href="{REPO}/tree/{REF}">{REF_SHORT}</a> (Tau 0.3.5) rather than
      <code>main</code>, so a later commit cannot silently shift the lines out from under them.
    </div>
    <div class="secnote"><b>On line numbers</b>
      Symbols are the anchor; line numbers are a convenience, correct at <code>{REF_SHORT}</code>.
      A symbol survives a refactor that moves every line in the file &mdash; if a line looks wrong,
      grep the symbol. Locations carry a <code>:line</code> only where that line was checked against
      source; otherwise the file or directory is cited alone.
    </div>
    <div class="secnote"><b>Sections with no code</b>
      A few sections are navigation or describe deliberate gaps &mdash; &ldquo;Where to go next&rdquo;,
      &ldquo;Not yet supported&rdquo;. Those say so rather than inventing a mapping.
    </div>
  </section>

  <p class="foot">
    Generated by <code>tau-code-map/_generate.py</code>. Styling reuses Tau's own tokens from
    <code>website/assets/css/main.css</code>.
  </p>
"""
    return SHELL.format(title="Tau docs to code — all sections", body=body)


def main() -> None:
    (OUT / "assets").mkdir(parents=True, exist_ok=True)
    (OUT / "assets" / "map.css").write_text(CSS, encoding="utf-8")
    for i, p in enumerate(PAGES):
        (OUT / f"{p['slug']}.html").write_text(build_page(i, p), encoding="utf-8")
    (OUT / "index.html").write_text(build_index(), encoding="utf-8")
    tot_sec = sum(len(p["sections"]) for p in PAGES)
    tot_sym = sum(len(_rows(s)) for p in PAGES for s in p["sections"])
    empty = [(p["slug"], s["h"]) for p in PAGES for s in p["sections"] if not _rows(s)]
    print(f"{len(PAGES)} pages, {tot_sec} sections, {tot_sym} symbols -> {OUT}")
    print(f"sections with no mapping ({len(empty)}): " + ", ".join(f"{a}/{b}" for a, b in empty))


if __name__ == "__main__":
    main()
