from services.export_utils import safe_filename


def test_safe_filename_is_short_and_clean():

    name = safe_filename(
        "PERARASU M", "Cover_Letter",
        "Infosys Limited, No. 44, Hosur Road, Electronics City, Bengaluru, Karnataka, 560100, India",
        extension="pdf", max_length=50,
    )

    assert name.endswith(".pdf")
    assert len(name) <= 54
    assert " " not in name and "," not in name


def test_safe_filename_never_empty():
    assert safe_filename("", "  ", extension="md") == "ResumeAI.md"
