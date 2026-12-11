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
    authorization = str(form.get("authorization") or "")
    verify_tls = bool(form.get("verify_tls"))
    node_id = str(form.get("node_id") or "")
    if node_id:
        # A saved node brings its own URL, Authorization and certificate setting; the page never has them.
        node = request.app.state.store.load().get_remote(node_id)
        if node is None or not node.dicomweb_url:
            base_url, authorization = "", ""
        else:
            base_url, authorization, verify_tls = node.dicomweb_url, node.dicomweb_authorization, node.dicomweb_verify_tls
    store_test = bool(form.get("store_test"))
    options = {
        "base_url": base_url,
        "authorization": authorization,
        "verify_tls": verify_tls,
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
        page(request, nav="tools", tool=get_tool("dicomweb"), tool_id="dicomweb", result=result, base_url=base_url if not node_id else "", node_id=node_id),
        status_code=status_code,
    )
