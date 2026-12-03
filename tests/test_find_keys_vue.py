"""The Vue PACS (ELSCINT1) private study keys that can be asked for."""

from app.tools.find_keys import KEYS


def test_the_tamar_report_and_assignment_tags_are_study_keys_with_the_vue_creator() -> None:
    by_tag = {k.tag: k for k in KEYS}
    for tag, vr in (("(07a5,1040)", "LO"), ("(07a3,10fb)", "DT"), ("(07a1,1085)", "UL"), ("(07a3,108d)", "IS"), ("(07a1,106a)", "UI")):
        key = by_tag[tag]
        assert key.vr == vr and key.group == "vue-study" and key.private_creator == "ELSCINT1" and not key.default_return
