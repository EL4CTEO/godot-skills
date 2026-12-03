import importlib.util
import pathlib
import tempfile
from unittest.mock import patch

VALIDATOR = pathlib.Path(__file__).resolve().parents[1] / "tools" / "validate_skills.py"
SPEC = importlib.util.spec_from_file_location("validate_skills", VALIDATOR)
validate_skills = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(validate_skills)


def skill_errors(fields):
    with tempfile.TemporaryDirectory() as tmp:
        root = pathlib.Path(tmp)
        skill = root / "fixture"
        skill.mkdir()
        (skill / "SKILL.md").write_text(
            f"---\nname: fixture\n{fields}---\n\n# Fixture\n\nlicense: Example: body text\n",
            encoding="utf-8",
        )
        errors, warnings = [], []
        with patch.object(validate_skills, "ROOT", root):
            validate_skills.check_skill(skill, errors, warnings)
        return errors


def test_rejects_unsafe_plain_scalars():
    for field, value in (
        ("compatibility", "Godot 4.7+ (Web: GDScript only)"),
        ("compatibility", "#1 engine"),
        ("description", "Platform: web"),
        ("description", "First line\n  Web: GDScript only"),
        ("description", "First: line\n  Second line # extra terms\n  Web:"),
        ("license", "License # extra terms"),
        ("example2", "Web:"),
        ("example2", "Web:\tGDScript"),
        ('"example2"', "Web: GDScript"),
    ):
        fields = f"{field}: {value}\n"
        if field != "description":
            fields = "description: A fixture skill.\n" + fields
        errors = skill_errors(fields)
        key = field.strip('"')
        assert len(errors) == 1 and f"{key} has an unsafe YAML plain scalar" in errors[0], errors


def test_rejects_comment_only_description():
    errors = skill_errors("description: # Placeholder\n")
    assert len(errors) == 2, errors
    assert any("description has an unsafe YAML plain scalar" in error for error in errors), errors
    assert "fixture: description length 0 (1-1024)" in errors, errors


def test_accepts_quoted_block_and_nested_values():
    assert not skill_errors(
        "description: 'It''s Web: GDScript #1'\n"
        'compatibility: "Web: \\"GDScript\\" #1" # comment\n'
        "license: https://example.com/terms#license\n"
        "metadata:\n"
        "  author: example # nested comment\n"
        "folded: >- # block header comment\n"
        "  Web: GDScript #1\n"
        "literal: |\n"
        "  Web: GDScript #1\n"
        "collection: {platform: web, language: GDScript}\n"
    )


def test_accepts_multiline_values_and_header_comments():
    fields = (
        "description: A fixture skill.\n"
        "  # A comment: ignored\n"
        'compatibility: "Web: GDScript\n'
        '  only"\n'
        'example: "Double-quoted\n'
        '  Escaped \\"quotes\\"\n'
        '  # Included: text" # trailing comment\n'
        "example2:\n"
        "  'Single-quoted\n"
        "  It''s a quote\n"
        "  # Included: text' # trailing comment\n"
        "metadata: # mapping header comment\n"
        "  author: example # nested comment\n"
        "collection: [web,\n"
        "  {platform: web, language: GDScript}]\n"
    )
    assert not skill_errors(fields)
    fm, _ = validate_skills.frontmatter(f"---\n{fields}---\n")
    assert fm["description"] == "A fixture skill."
    assert fm["compatibility"] == "Web: GDScript only"
    assert fm["example"].endswith(" # Included: text")
    assert fm["example2"].endswith(" # Included: text")
    assert fm["metadata"] == ""


if __name__ == "__main__":
    test_rejects_unsafe_plain_scalars()
    test_rejects_comment_only_description()
    test_accepts_quoted_block_and_nested_values()
    test_accepts_multiline_values_and_header_comments()
    print("4 tests passed")
