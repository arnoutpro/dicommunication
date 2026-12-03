"""The Vue PACS (ELSCINT1) private study keys that can be asked for."""

from app.tools.find_keys import KEYS


def test_the_tamar_report_and_assignment_tags_are_study_keys_with_the_vue_creator() -> None:
    by_tag = {k.tag: k for k in KEYS}
    for tag, vr in (("(07a5,1040)", "LO"), ("(07a3,10fb)", "DT"), ("(07a1,1085)", "UL"), ("(07a3,108d)", "IS"), ("(07a1,106a)", "UI")):
        key = by_tag[tag]
        assert key.vr == vr and key.group == "vue-study" and key.private_creator == "ELSCINT1" and not key.default_return


def test_a_dicom_date_time_is_shown_as_a_date_excel_can_read() -> None:
    from pydicom.dataset import Dataset

    from app.tools.find_keys import format_dt, record_from_dataset

    assert format_dt("20260617150738.000000") == "2026-06-17 15:07:38"
    assert format_dt("20260617150738") == "2026-06-17 15:07:38"
    assert format_dt("20260617150738.250000") == "2026-06-17 15:07:38.25"
    assert format_dt("20260617150738+0200") == "2026-06-17 15:07:38 +02:00"
    assert format_dt("20260617") == "2026-06-17" and format_dt("2026061715") == "2026-06-17 15" and format_dt("202606") == "2026-06"
    assert format_dt("") == "" and format_dt("not a date") == "not a date"
    ds = Dataset()
    ds.private_block(0x07A3, "ELSCINT1", create=True).add_new(0xFB, "DT", "20260617150738.000000")
    assert record_from_dataset(ds, ["TamarReportFinalSignTimestamp"]) == {"TamarReportFinalSignTimestamp": "2026-06-17 15:07:38"}
