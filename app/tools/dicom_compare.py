"""DICOM Tag Compare: compare pasted DICOM tag dumps side by side, in the browser.

Nothing runs on the server: the page loads ``app/static/js/tagcompare/dicom-compare.js`` (built in the
``dicomtagcompare`` repository, see ``tagcompare/README.md``) and what is pasted never leaves the browser. This module
only puts the page in the tool list and the sidebar.
"""

from __future__ import annotations

from typing import Any

from app.models import LocalAE, RemoteNode, ToolResult
from app.tools.base import BaseTool
from app.tools.registry import register


class DicomCompareTool(BaseTool):
    id = "dicom-compare"
    name = "DICOM Tag Compare"
    description = (
        "Paste the tags of one, two or three DICOM objects (pydicom, dcmdump, dcm4che, DICOM JSON or CSV) to see "
        "which tags match, differ or exist in only one of them. It runs in your browser: nothing is uploaded or stored."
    )
    category = "general"
    requires_remote = False
    template = "dicom_compare.html"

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
            summary="DICOM Tag Compare runs in the browser; there is nothing to run on the server.",
        )


register(DicomCompareTool())
