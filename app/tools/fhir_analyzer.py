"""FHIR Analyzer: inspect, validate, scrub, compare and answer a pasted FHIR resource or Bundle, in the browser.

Nothing runs on the server: the page loads ``app/static/js/analyzers/fhir-analyzer.js`` (built from
``analyzers/src``) and what is pasted never leaves the browser. This module only puts the page in the
tool list and the sidebar.
"""

from __future__ import annotations

from typing import Any

from app.models import LocalAE, RemoteNode, ToolResult
from app.tools.base import BaseTool
from app.tools.registry import register


class FhirAnalyzerTool(BaseTool):
    id = "fhir-analyzer"
    name = "FHIR Analyzer"
    description = (
        "Paste a FHIR resource or Bundle (JSON or XML) to see its elements and references, check it, scrub the "
        "patient data, compare it with another and build an OperationOutcome. It runs in your browser: nothing is "
        "uploaded or stored."
    )
    category = "fhir"
    requires_remote = False
    template = "fhir_analyzer.html"

    def run(
        self,
        local: LocalAE,
        remote: RemoteNode | None,
        options: dict[str, Any] | None = None,
    ) -> ToolResult:
        return ToolResult(
            tool_id=self.id,
            tool_name=self.name,
            ok=True,
            summary="The FHIR Analyzer runs in the browser; there is nothing to run on the server.",
        )


register(FhirAnalyzerTool())
