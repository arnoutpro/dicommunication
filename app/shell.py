"""One application: Dicommunication.

Everything that used to be five separate windows sharing one process —
Dicommunication itself, Dicomtag Analytics, Dicom Anonymizer, Dicom Router,
and Dicom Pixel Redact (and now Dicom Import) — is now reachable from the single main window's own
navigation. There's exactly one Start-menu shortcut / .app bundle / uvicorn
process; every tool page lives at its plain path (``/tools/<id>``, or
``/router`` for Dicom Router, which isn't a `BaseTool`).

Phase 2 groups that navigation into a top tab row, one tab per product plus
a shared Configuration tab — see TAB_* below. `active_tab()` maps a page's
existing `nav` (and, for generic tool pages, `tool_id`) to the tab it
belongs under, so call sites that already pass `nav`/`tool_id` to `page()`
don't need to change.
"""

from __future__ import annotations

PRODUCT_DICOMM = "Dicommunication"
PRODUCT_ANALYTICS = "Dicomtag Analytics"

# Accepted, but ignored, by `--profile` for backward compatibility with
# shortcuts/scripts from before the five products merged into one window.
PROFILE_DICOMM = "dicommunication"
PROFILES = (
    PROFILE_DICOMM,
    "dicomtag-analytics",
    "vue-analytics",
    "dicom-anonymizer",
    "dicom-router",
    "dicom-pixel-redact",
)

LEGACY_ANALYTICS_NAMES = frozenset(
    {
        "Vue PACS Database Analytics",
        "C-FIND Advanced",
    }
)


def display_tool_name(name: str) -> str:
    """Show the current product name for stored results from earlier titles."""
    if name in LEGACY_ANALYTICS_NAMES:
        return PRODUCT_ANALYTICS
    return name


def profile_start_path(profile: str) -> str:  # noqa: ARG001 — kept for launcher.py's call site
    return "/"


def profile_window_title(profile: str) -> str:  # noqa: ARG001 — kept for launcher.py's call site
    return PRODUCT_DICOMM


# ---------------------------------------------------------------------------
# Tabs (Phase 2)
# ---------------------------------------------------------------------------

TAB_DIMSE = "dimse"
TAB_HL7 = "hl7"
TAB_FHIR = "fhir"
TAB_HOME = "home"  # the dashboard and its overview pages: behind the logo, not a tab in the row
TAB_ANALYTICS = "analytics"
TAB_ANONYMIZER = "anonymizer"
TAB_ROUTER = "router"
TAB_SEND = "send"
TAB_PIXEL_REDACT = "pixel-redact"
TAB_IMAGE_EDIT = "image-edit"
TAB_IMPORT = "import"
TAB_CONFIG = "config"

# The tab row lists the products. Configuration is shared by all of them, so
# it isn't a tab: it opens from a button in the top bar (DESIGN.md: Help and
# Config on the right), and its pages still get TAB_CONFIG for their sidebar.
TAB_ORDER = (TAB_DIMSE, TAB_HL7, TAB_FHIR, TAB_ANALYTICS, TAB_ANONYMIZER, TAB_ROUTER, TAB_SEND, TAB_PIXEL_REDACT, TAB_IMAGE_EDIT, TAB_IMPORT)

TAB_LABELS = {
    TAB_DIMSE: "DIMSE",
    TAB_HL7: "HL7",
    TAB_FHIR: "FHIR",
    TAB_HOME: PRODUCT_DICOMM,
    TAB_ANALYTICS: PRODUCT_ANALYTICS,
    TAB_ANONYMIZER: "Dicom Anonymizer",
    TAB_ROUTER: "Dicom Router",
    TAB_SEND: "Dicom Send",
    TAB_PIXEL_REDACT: "Dicom Pixel Redact",
    TAB_IMAGE_EDIT: "Dicom Image Edit",
    TAB_IMPORT: "Dicom Import",
    TAB_CONFIG: "Configuration",
}

# Where each tab's own link in the tab row goes.
TAB_HREFS = {
    TAB_DIMSE: "/testbench",
    TAB_HL7: "/tools/hl7-send",
    TAB_FHIR: "/tools/fhir-analyzer",
    TAB_HOME: "/",
    TAB_ANALYTICS: "/tools/c-find-advanced",
    TAB_ANONYMIZER: "/tools/anonymize",
    TAB_ROUTER: "/router",
    TAB_SEND: "/tools/dicom-send",
    TAB_PIXEL_REDACT: "/tools/dicom-pixel-redact",
    TAB_IMAGE_EDIT: "/tools/dicom-image-edit",
    TAB_IMPORT: "/tools/dicom-import",
    TAB_CONFIG: "/config",
}

# The first three used to be the "single-tool shell" products; they're full tabs
# now, so the Dicommunication tab's own Test tools list (and its "registered
# tools" summary on the dashboard) no longer lists them — each has its own
# tab-level home instead. Dicom Import has its own tab as well.
PROMOTED_TAB_TOOL_IDS = frozenset({"c-find-advanced", "anonymize", "dicom-pixel-redact", "dicom-image-edit", "dicom-import", "dicom-send"})

_CONFIG_NAV_VALUES = frozenset(
    {
        "config",
        "config-local",
        "config-identities",
        "config-remotes",
        "config-transfer",
        "config-users",
        "config-security",
        "config-health", "config-modality-history", "config-updates",
        "config-audit",
        "logs",
    }
)

_DIMSE_NAV_VALUES = frozenset({"testbench", "worklist"})

_TOOL_ID_TABS = {
    "hl7-send": TAB_HL7,
    "hl7-analyzer": TAB_HL7,
    "fhir-analyzer": TAB_FHIR,
    "c-find-advanced": TAB_ANALYTICS,
    "anonymize": TAB_ANONYMIZER,
    "dicom-pixel-redact": TAB_PIXEL_REDACT,
    "dicom-image-edit": TAB_IMAGE_EDIT,
    "dicom-import": TAB_IMPORT,
    "dicom-send": TAB_SEND,
}


def active_tab(nav: str, tool_id: str | None = None) -> str:
    """Which tab a page belongs under, from the `nav`/`tool_id` it already
    passes to `page()`. Pages that aren't part of one protocol in particular (the
    dashboard, About, Help) sit behind the logo and select no tab, like
    Configuration.
    """
    if nav in _CONFIG_NAV_VALUES:
        return TAB_CONFIG
    if nav == "router":
        return TAB_ROUTER
    if nav == "tools" and tool_id in _TOOL_ID_TABS:
        return _TOOL_ID_TABS[tool_id]
    if nav == "tools" or nav in _DIMSE_NAV_VALUES:
        return TAB_DIMSE
    return TAB_HOME


# ---------------------------------------------------------------------------
# Each tab's sidebar, grouped by what the person is doing
# ---------------------------------------------------------------------------

# (id, label, open by default, entries). An entry is ("page", label, href, nav) for a page of its own, or
# ("tool", tool_id) for a registered tool, which brings its own name. A tool that is not listed anywhere still appears,
# under "More" in the DIMSE tab, so a new tool never disappears from the menu.
TAB_SECTIONS = {
    TAB_HOME: (
        ("overview", "Overview", True, (
            ("page", "Dashboard", "/", "home"),
            ("page", "C-ECHO board", "/echo-board", "echo-board"),
            ("page", "Node health", "/node-health", "health"),
        )),
    ),
    TAB_DIMSE: (
        ("test", "Test a node", True, (
            ("page", "Testbench", "/testbench", "testbench"),
            ("tool", "ping"),
            ("tool", "c-echo"),
            ("tool", "dicomweb"),
        )),
        ("dicom", "Query, store and edit", True, (
            ("tool", "c-find"),
            ("tool", "mwl-find"),
            ("page", "Worklist", "/worklist", "worklist"),
            ("tool", "c-store"),
            ("tool", "send-image"),
            ("tool", "pdf-store"),
            ("tool", "tag-editor"),
            ("tool", "dicom-compare"),
        )),
    ),
    TAB_HL7: (("hl7", "HL7", True, (("tool", "hl7-send"), ("tool", "hl7-analyzer"))),),
    TAB_FHIR: (("fhir", "FHIR", True, (("tool", "fhir-analyzer"),)),),
}


def sidebar_sections(tools, tab: str = TAB_DIMSE) -> list[dict]:
    """The sections of ``tab``'s menu with their entries resolved to labels and links. ``tools`` are the registered tools."""
    by_id = {tool.id: tool for tool in tools}
    sections: list[dict] = []
    for section_id, label, is_open, entries in TAB_SECTIONS.get(tab, ()):
        items = []
        for entry in entries:
            if entry[0] == "page":
                _kind, name, href, nav = entry
                items.append({"label": name, "href": href, "nav": nav, "tool_id": ""})
            elif entry[1] in by_id:
                items.append({"label": by_id[entry[1]].name, "href": f"/tools/{entry[1]}", "nav": "", "tool_id": entry[1]})
        if items:
            sections.append({"id": section_id, "label": label, "open": is_open, "links": items})
    if tab == TAB_DIMSE:
        placed = {entry[1] for sections_ in TAB_SECTIONS.values() for _i, _l, _o, entries in sections_ for entry in entries if entry[0] == "tool"}
        leftovers = [tool for tool in tools if tool.id not in placed]
        if leftovers:
            sections.append({
                "id": "more", "label": "More", "open": True,
                "links": [{"label": tool.name, "href": f"/tools/{tool.id}", "nav": "", "tool_id": tool.id} for tool in leftovers],
            })
    return sections
