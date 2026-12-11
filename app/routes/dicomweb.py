"""DICOMweb checks: ``/tools/dicomweb`` (the page is the generic tool page) and its run route.

Registered before the generic ``/tools/{tool_id}/run`` so the form's own fields reach the tool.
"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import HTMLResponse

from app.models import ToolResult
from app.routes._shared import _hx, display_tool_name, execute_tool, page, templates
from app.tools import get_tool

router = APIRouter()


@router.post("/tools/dicomweb/run")
async def dicomweb_run(request: Request) -> HTMLResponse:
    form = await request.form()
    base_url = str(form.get("base_url") or "").strip()
    store_test = bool(form.get("store_test"))
    options = {
        "base_url": base_url,
        "authorization": str(form.get("authorization") or ""),
        "verify_tls": bool(form.get("verify_tls")),
        "store_test": store_test,
        "action": "store" if store_test else "check",  # what the audit entry keys on: only STOW-RS writes
    }
    status_code = 200
    try:
        result = execute_tool(request, "dicomweb", None, options)
    except HTTPException as exc:
        result = ToolResult(tool_id="dicomweb", tool_name=get_tool("dicomweb").name, ok=False, summary=str(exc.detail))
        status_code = exc.status_code
    if _hx(request):
        return templates.TemplateResponse(
            request, "partials/result.html",
            {"request": request, "result": result, "display_tool_name": display_tool_name}, status_code=status_code,
        )
    return templates.TemplateResponse(
        request, get_tool("dicomweb").template,
        page(request, nav="tools", tool=get_tool("dicomweb"), tool_id="dicomweb", result=result, base_url=base_url),
        status_code=status_code,
    )
