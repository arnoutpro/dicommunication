"""The Dicommunication menu: sections by task, every tool reachable once, and the filter box."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import create_app
from app.shell import PROMOTED_TAB_TOOL_IDS, TAB_DIMSE, TAB_FHIR, TAB_HL7, TAB_HOME, TAB_SECTIONS, sidebar_sections
from app.store import ConfigStore
from app.tools import list_tools


ALL_TABS = (TAB_HOME, TAB_DIMSE, TAB_HL7, TAB_FHIR)


def test_every_registered_tool_is_in_exactly_one_tab_menu_once() -> None:
    tools = list_tools(exclude=PROMOTED_TAB_TOOL_IDS)
    listed = [link["tool_id"] for tab in ALL_TABS for section in sidebar_sections(tools, tab) for link in section["links"] if link["tool_id"]]
    assert sorted(listed) == sorted(tool.id for tool in tools)
    assert len(listed) == len(set(listed))


def test_a_tool_the_sections_do_not_name_still_shows_up_under_more_in_dimse() -> None:
    class Fake:
        id, name = "brand-new", "Brand new tool"

    sections = sidebar_sections([*list_tools(exclude=PROMOTED_TAB_TOOL_IDS), Fake()], TAB_DIMSE)
    assert sections[-1]["id"] == "more" and sections[-1]["links"][0]["href"] == "/tools/brand-new"
    assert all(section["id"] != "more" for section in sidebar_sections(list_tools(exclude=PROMOTED_TAB_TOOL_IDS), TAB_DIMSE))


def test_the_protocols_have_their_own_tabs() -> None:
    tools = list_tools(exclude=PROMOTED_TAB_TOOL_IDS)
    names = {tab: [link["tool_id"] for s in sidebar_sections(tools, tab) for link in s["links"]] for tab in (TAB_HL7, TAB_FHIR)}
    assert names[TAB_HL7] == ["hl7-send", "hl7-analyzer"] and names[TAB_FHIR] == ["fhir-analyzer"]
    assert set(TAB_SECTIONS) == set(ALL_TABS)


def test_the_menus_render_per_tab_and_mark_the_current_page(tmp_path) -> None:
    with TestClient(create_app(ConfigStore(tmp_path / "config"))) as client:
        home = client.get("/").text
        assert "Overview" in home and 'class="active">Dashboard<' in home
        assert 'class="tab-item active"' not in home  # the dashboard is behind the logo, no tab is selected
        for label in ("DIMSE", "HL7", "FHIR"):
            assert f"</svg>{label}</a>" in home
        assert "</svg>Dicommunication</a>" not in home

        tool = client.get("/tools/c-find").text
        assert 'class="active">C-FIND<' in tool and 'id="nav-filter"' in tool
        assert '<a href="/testbench" class="tab-item active">' in tool
        assert "Test a node" in tool and "Query, store and edit" in tool
        assert '<span class="crumb-trail">Query, store and edit</span>' in tool

        hl7 = client.get("/tools/hl7-analyzer").text
        assert '<a href="/tools/hl7-send" class="tab-item active">' in hl7 and 'class="active">HL7 Analyzer<' in hl7
        assert "C-FIND" not in hl7.split('<nav>')[1].split('</nav>')[0] and "nav-filter" not in hl7
        fhir = client.get("/tools/fhir-analyzer").text
        assert '<a href="/tools/fhir-analyzer" class="tab-item active">' in fhir
        assert "nav-filter" not in client.get("/router").text
