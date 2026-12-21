"""Phase 2 of the app overhaul: a top tab row (one tab per product; the
shared Configuration opens from a top-bar button) replaces the old always-everything sidebar from
Phase 1. Each tab's content area still has its own left sidebar with
sub-menus; Configuration is no longer nested under every product's own page.
"""

from __future__ import annotations

from app.shell import (
    TAB_ANALYTICS,
    TAB_ANONYMIZER,
    TAB_PIXEL_REDACT,
    TAB_CONFIG,
    TAB_DIMSE,
    TAB_FHIR,
    TAB_HL7,
    TAB_HOME,
    TAB_IMPORT,
    TAB_IMAGE_EDIT,
    TAB_ORDER,
    TAB_ROUTER,
    active_tab,
)


def test_active_tab_maps_nav_and_tool_id() -> None:
    assert active_tab("home") == TAB_HOME
    assert active_tab("echo-board") == TAB_HOME
    assert active_tab("health") == TAB_HOME
    assert active_tab("testbench") == TAB_DIMSE
    assert active_tab("worklist") == TAB_DIMSE
    assert active_tab("tools") == TAB_DIMSE
    assert active_tab("tools", "c-echo") == TAB_DIMSE
    assert active_tab("tools", "hl7-send") == TAB_HL7
    assert active_tab("tools", "hl7-analyzer") == TAB_HL7
    assert active_tab("tools", "fhir-analyzer") == TAB_FHIR
    assert active_tab("tools", "c-find-advanced") == TAB_ANALYTICS
    assert active_tab("tools", "anonymize") == TAB_ANONYMIZER
    assert active_tab("tools", "dicom-pixel-redact") == TAB_PIXEL_REDACT
    assert active_tab("tools", "dicom-import") == TAB_IMPORT
    assert active_tab("router") == TAB_ROUTER
    assert active_tab("config") == TAB_CONFIG
    assert active_tab("config-local") == TAB_CONFIG
    assert active_tab("config-identities") == TAB_CONFIG
    assert active_tab("config-remotes") == TAB_CONFIG
    assert active_tab("logs") == TAB_CONFIG
    # Pages that aren't part of one protocol (the dashboard, About, Help) sit behind the logo and select no tab.
    assert active_tab("about") == TAB_HOME
    assert active_tab("help") == TAB_HOME


def test_every_page_shows_the_tab_row_with_one_active_tab(client) -> None:
    for path in ("/testbench", "/tools/hl7-send", "/tools/fhir-analyzer", "/tools/c-find-advanced", "/tools/anonymize", "/tools/dicom-import", "/router"):
        response = client.get(path)
        assert response.status_code == 200, path
        body = response.text
        assert 'class="tab-row"' in body, path
        assert body.count('class="tab-item active"') == 1, path


def test_configuration_is_a_sidebar_item_not_a_product_tab(client) -> None:
    for path in ("/", "/router", "/about"):
        body = client.get(path).text
        assert '<a href="/config" class="sidebar-config-link"' in body, path
        assert 'topbar-config' not in body, path
        assert 'href="/config"' not in body.split("topbar-actions")[1].split("</header>")[0], path
        assert '<nav class="tab-row"' in body and 'href="/config"' not in body.split('<nav class="tab-row"')[1].split("</nav>")[0], path


def test_the_dashboard_selects_no_tab_and_the_protocol_tabs_lead_the_row(client) -> None:
    body = client.get("/").text
    assert 'class="tab-item active"' not in body
    assert TAB_ORDER[:3] == (TAB_DIMSE, TAB_HL7, TAB_FHIR)
    assert body.index("</svg>DIMSE</a>") < body.index("</svg>HL7</a>") < body.index("</svg>FHIR</a>") < body.index("</svg>Dicomtag Analytics</a>")


def test_analytics_tab_active_and_isolated(client) -> None:
    body = client.get("/tools/c-find-advanced").text
    assert '<a href="/tools/c-find-advanced" class="tab-item active">' in body
    assert "</svg>Dicomtag Analytics</a>" in body
    assert "Configured nodes" not in body
    assert 'href="/logs"' not in body
    assert "Test a node" not in body


def test_anonymizer_tab_active_and_isolated(client) -> None:
    body = client.get("/tools/anonymize").text
    assert '<a href="/tools/anonymize" class="tab-item active">' in body
    assert "</svg>Dicom Anonymizer</a>" in body
    assert "Configured nodes" not in body
    assert "Test a node" not in body


def test_pixel_redact_tab_active_and_isolated(client) -> None:
    body = client.get("/tools/dicom-pixel-redact").text
    assert '<a href="/tools/dicom-pixel-redact" class="tab-item active">' in body
    assert "</svg>Dicom Pixel Redact</a>" in body
    assert "Configured nodes" not in body
    assert "Test a node" not in body


def test_image_edit_tab_active_and_isolated(client) -> None:
    assert active_tab("tools", "dicom-image-edit") == TAB_IMAGE_EDIT
    body = client.get("/tools/dicom-image-edit").text
    assert '<a href="/tools/dicom-image-edit" class="tab-item active">' in body
    assert "</svg>Dicom Image Edit</a>" in body
    assert "Configured nodes" not in body
    assert "Test a node" not in body


def test_import_tab_is_last_below_the_pixel_redact_and_isolated(client) -> None:
    assert TAB_ORDER[-3:] == (TAB_PIXEL_REDACT, TAB_IMAGE_EDIT, TAB_IMPORT)
    body = client.get("/tools/dicom-import").text
    assert '<a href="/tools/dicom-import" class="tab-item active">' in body
    assert "</svg>Dicom Import</a>" in body
    assert body.index("</svg>Dicom Pixel Redact</a>") < body.index("</svg>Dicom Image Edit</a>") < body.index("</svg>Dicom Import</a>")
    assert "Configured nodes" not in body
    assert "Test a node" not in body


def test_router_tab_active_and_isolated(client) -> None:
    body = client.get("/router").text
    assert '<a href="/router" class="tab-item active">' in body
    assert "</svg>Dicom Router</a>" in body
    assert "Configured nodes" not in body
    assert "Test a node" not in body


def test_config_tab_active_and_holds_logs(client) -> None:
    for path in ("/config", "/config/local", "/config/identities", "/config/remotes", "/config/transfer", "/logs"):
        body = client.get(path).text
        # The sidebar item is the selected state; no product tab is.
        assert '<a href="/config" class="sidebar-config-link active" aria-current="page"' in body, path
        assert 'class="tab-item active"' not in body, path
        assert '<span class="crumb-trail">Configuration</span>' in body, path
        assert 'href="/logs"' in body, path
        assert 'href="/config/remotes"' in body, path


def test_configuration_not_duplicated_on_every_product_tab(client) -> None:
    # Phase 1 showed "Configured nodes" and Logs on every single page.
    # Phase 2 moves them to the Configuration tab only.
    for path in ("/tools/c-find-advanced", "/tools/anonymize", "/tools/dicom-pixel-redact", "/router"):
        body = client.get(path).text
        assert "Configured nodes" not in body, path


def test_dimse_tab_sidebar_has_test_tools_but_not_promoted_products(client) -> None:
    body = client.get("/testbench").text
    assert "Testbench" in body and "Worklist" in body
    assert "C-ECHO board" in client.get("/").text  # the overview pages sit behind the logo
    # Dicomtag Analytics/Anonymizer/Pixel Redact are promoted to their own tabs —
    # each href appears exactly once, as that tab's own link in the tab
    # row, not a second time in the Dicommunication tab's tool list.
    assert body.count('href="/tools/c-find-advanced"') == 1
    assert body.count('href="/tools/anonymize"') == 1
    assert body.count('href="/tools/dicom-pixel-redact"') == 1
    assert body.count('href="/tools/dicom-import"') == 1  # its own tab, not also in the DIMSE list
