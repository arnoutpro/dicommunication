"""The Gleamer AI result tags that can be asked for in Dicomtag Analytics."""

from pydicom.dataset import Dataset

from app.tools.find_keys import KEYS, build_identifier, record_from_dataset


def test_the_gleamer_tags_are_image_keys() -> None:
    by_tag = {k.tag: k for k in KEYS if k.group == "gleamer"}
    assert set(by_tag) == {
        "(1337,1001)", "(1337,1002)", "(3679,0020)", "(3679,2011)", "(3679,2020)", "(3679,2021)", "(3679,2030)", "(3679,2031)",
    }
    assert all(k.levels == ("IMAGE",) and not k.default_return for k in by_tag.values())
    assert by_tag["(1337,1001)"].private_creator == "AI_RESULTS_02"


def test_a_query_carries_the_results_creator_and_the_full_3679_tags() -> None:
    ident = build_identifier(
        "IMAGE",
        {"StudyInstanceUID": "1.2.3", "SeriesInstanceUID": "1.2.4", "GleamerGlobalResultCode": "FINDINGS", "GleamerStudyResultCode": "POSITIVE"},
        ["GleamerObservations"],
    )
    assert ident[0x13370010].value == "AI_RESULTS_02"
    assert ident[0x13371001].value == "FINDINGS"
    assert 0x13371002 in ident
    assert ident[0x36792020].value == "POSITIVE"
    assert 0x36790010 not in ident  # the 3679 block has no fixed creator, so none is invented


def test_a_result_is_read_back_from_a_response() -> None:
    ds = Dataset()
    ds.private_block(0x1337, "AI_RESULTS_02", create=True).add_new(0x01, "LO", "FINDINGS")
    ds.add_new(0x36790020, "LO", "BoneView")
    ds.add_new(0x36792020, "LO", "DOUBT")
    row = record_from_dataset(ds, ["GleamerGlobalResultCode", "GleamerProductsDescription", "GleamerStudyResultCode"])
    assert row == {"GleamerGlobalResultCode": "FINDINGS", "GleamerProductsDescription": "BoneView", "GleamerStudyResultCode": "DOUBT"}
