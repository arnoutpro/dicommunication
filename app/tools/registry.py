"""Auto-discovery registry: any module in app/tools/ that calls register() appears in the UI."""

from __future__ import annotations

import pkgutil
from importlib import import_module
from pathlib import Path

from app.tools.base import BaseTool

# Fallback when pkgutil cannot see frozen modules. Keep in sync with app/tools/*.py.
BUILTIN_TOOL_MODULES = (
    "anon_engine",
    "anon_verify",
    "anon_tags",
    "anonymize",
    "pixel_redact",
    "image_edit",
    "image_edit_engine",
    "image_edit_record",
    "dicom_compare",
    "dicom_import",
    "dicom_send",
    "dicomweb",
    "dicom_preview",
    "echo",
    "find",
    "find_advanced",
    "find_keys",
    "fhir_analyzer",
    "hl7",
    "hl7_analyzer",
    "label_text",
    "mwl",
    "pdf_store",
    "ping",
    "redact_engine",
    "send_image",
    "store",
    "stroke_font",
    "tag_editor",
)

_REGISTRY: dict[str, BaseTool] = {}
_DISCOVERED = False


def register(tool: BaseTool) -> BaseTool:
    existing = _REGISTRY.get(tool.id)
    if existing is not None and type(existing) is not type(tool):
        raise ValueError(f"Duplicate tool id: {tool.id}")
    _REGISTRY[tool.id] = tool
    return tool


def get_tool(tool_id: str) -> BaseTool:
    try:
        return _REGISTRY[tool_id]
    except KeyError as exc:
        raise KeyError(f"Unknown tool: {tool_id}") from exc


def list_tools(*, exclude: frozenset[str] | set[str] | None = None) -> list[BaseTool]:
    tools = list(_REGISTRY.values())
    if exclude:
        return [tool for tool in tools if tool.id not in exclude]
    return tools


CATEGORY_LABELS = {
    "connectivity": "Connectivity",
    "dimse": "DIMSE",
    "dicomweb": "DICOMweb",
    "hl7": "HL7",
    "fhir": "FHIR",
    "general": "General",
}
CATEGORY_ORDER = ("connectivity", "dimse", "dicomweb", "hl7", "fhir", "general")
TOOL_ORDER = (
    "ping",
    "c-echo",
    "c-store",
    "pdf-store",
    "c-find",
    "c-find-advanced",
    "mwl-find",
    "send-image",
    "dicom-import",
    "dicom-send",
    "dicomweb",
    "hl7-send",
    "hl7-analyzer",
    "fhir-analyzer",
    "tag-editor",
    "dicom-compare",
    "anonymize",
    "dicom-pixel-redact",
    "dicom-image-edit",
)


def category_label(category: str) -> str:
    """Display label for a tool category id ("dimse" -> "DIMSE")."""
    return CATEGORY_LABELS.get(category, category.replace("_", " ").title())


def list_tools_by_category(
    *, exclude: frozenset[str] | set[str] | None = None
) -> list[tuple[str, list[BaseTool]]]:
    buckets: dict[str, list[BaseTool]] = {}
    for tool in list_tools(exclude=exclude):
        buckets.setdefault(tool.category, []).append(tool)

    def _tool_sort(tool: BaseTool) -> tuple[int, str]:
        try:
            return TOOL_ORDER.index(tool.id), tool.name
        except ValueError:
            return len(TOOL_ORDER), tool.name

    groups: list[tuple[str, list[BaseTool]]] = []
    seen: set[str] = set()
    for category in CATEGORY_ORDER:
        if category in buckets:
            groups.append((category_label(category), sorted(buckets[category], key=_tool_sort)))
            seen.add(category)
    for category in sorted(buckets):
        if category in seen:
            continue
        groups.append((category_label(category), sorted(buckets[category], key=_tool_sort)))
    return groups


def discover() -> None:
    global _DISCOVERED
    if _DISCOVERED:
        return
    names = set(BUILTIN_TOOL_MODULES)
    package_dir = Path(__file__).parent
    try:
        for path in sorted(package_dir.glob("*.py")):
            if path.name in {"__init__.py", "base.py", "registry.py"}:
                continue
            names.add(path.stem)
    except OSError:
        pass
    try:
        import app.tools as tools_pkg

        for module_info in pkgutil.iter_modules(tools_pkg.__path__):
            if module_info.name in {"base", "registry"}:
                continue
            names.add(module_info.name)
    except (ImportError, AttributeError, OSError):
        pass
    for name in sorted(names):
        import_module(f"app.tools.{name}")
    _DISCOVERED = True
