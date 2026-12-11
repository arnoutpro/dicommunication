"""HL7 Analyzer: inspect, validate, scrub, compare and answer a pasted HL7 v2 message, in the browser.

Nothing runs on the server: the page loads ``app/static/js/analyzers/hl7-analyzer.js`` (built from
``analyzers/src``) and the message never leaves the browser. This module only puts the page in the
tool list and the sidebar.
"""

from __future__ import annotations

from typing import Any

from app.models import LocalAE, RemoteNode, ToolResult
from app.tools.base import BaseTool
from app.tools.registry import register


class Hl7AnalyzerTool(BaseTool):
    id = "hl7-analyzer"
    name = "HL7 Analyzer"
    description = (
        "Paste an HL7 v2 message to see its segments and fields, check it, scrub the patient data, "
        "compare it with its ACK and build the reply. It runs in your browser: nothing is uploaded or stored."
    )
    category = "hl7"
    requires_remote = False
    template = "hl7_analyzer.html"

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
            summary="The HL7 Analyzer runs in the browser; there is nothing to run on the server.",
        )


register(Hl7AnalyzerTool())
