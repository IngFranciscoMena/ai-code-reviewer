from pathlib import Path

import pytest

from app.agents.providers import AnalysisOperation
from app.agents.skill_manager import SkillManager, SkillManagerError

SKILL_NAMES = {
    "code-quality-reviewer",
    "secure-code-reviewer",
    "code-refactoring",
    "technical-documentation",
}


def create_skill_tree(root: Path) -> None:
    for name in SKILL_NAMES:
        checks = {
            "code-quality-reviewer": (
                "syntax,structure,parameters,exceptions,imports,complexity"
            ),
            "secure-code-reviewer": (
                "syntax,structure,parameters,exceptions,imports,suspicious_patterns"
            ),
            "code-refactoring": (
                "syntax,structure,parameters,exceptions,imports,complexity"
            ),
            "technical-documentation": (
                "syntax,structure,parameters,exceptions,imports"
            ),
        }[name]
        skill_directory = root / name
        references = skill_directory / "references"
        references.mkdir(parents=True)
        (references / "criteria.md").write_text(
            f"Criteria for {name}.", encoding="utf-8"
        )
        (skill_directory / "SKILL.md").write_text(
            f"---\nname: {name}\ndescription: Description for {name}.\n"
            f"metadata:\n  ai_code_reviewer_static_checks: \"{checks}\"\n"
            "---\nFollow the instructions for this skill. "
            "[Read criteria](references/criteria.md).\n",
            encoding="utf-8",
        )


def test_discovers_metadata_then_loads_only_requested_skill(tmp_path: Path) -> None:
    create_skill_tree(tmp_path)
    manager = SkillManager(skills_root=tmp_path)

    discovered = manager.discover_skills()
    assert set(discovered) == SKILL_NAMES

    loaded = manager.load_for_operation(AnalysisOperation.SECURITY)

    assert loaded is not None
    assert loaded.metadata.name == "secure-code-reviewer"
    assert "Follow the instructions for this skill." in loaded.instructions
    assert loaded.resources == {
        "references/criteria.md": "Criteria for secure-code-reviewer."
    }


def test_reports_missing_required_skill(tmp_path: Path) -> None:
    create_skill_tree(tmp_path)
    (tmp_path / "secure-code-reviewer" / "SKILL.md").unlink()

    with pytest.raises(SkillManagerError, match="SKILL.md is missing"):
        SkillManager(skills_root=tmp_path).load_for_operation(
            AnalysisOperation.SECURITY
        )


def test_reports_duplicate_skill_names(tmp_path: Path) -> None:
    create_skill_tree(tmp_path)
    refactor_skill = tmp_path / "code-refactoring" / "SKILL.md"
    refactor_skill.write_text(
        "---\nname: code-quality-reviewer\n"
        "description: Duplicate skill.\n---\nInstructions.\n",
        encoding="utf-8",
    )

    with pytest.raises(SkillManagerError, match="Duplicate skill name"):
        SkillManager(skills_root=tmp_path).discover_skills()


def test_reports_invalid_metadata(tmp_path: Path) -> None:
    create_skill_tree(tmp_path)
    invalid_skill = tmp_path / "technical-documentation" / "SKILL.md"
    invalid_skill.write_text(
        "---\nname: Technical-Documentation\ndescription: Invalid name.\n"
        "---\nInstructions.\n",
        encoding="utf-8",
    )

    with pytest.raises(SkillManagerError, match="name must use lowercase"):
        SkillManager(skills_root=tmp_path).discover_skills()


def test_reports_malformed_yaml_frontmatter(tmp_path: Path) -> None:
    create_skill_tree(tmp_path)
    invalid_skill = tmp_path / "secure-code-reviewer" / "SKILL.md"
    invalid_skill.write_text(
        "---\nname: [unterminated\ndescription: Invalid YAML.\n"
        "---\nInstructions.\n",
        encoding="utf-8",
    )

    with pytest.raises(SkillManagerError, match="secure-code-reviewer"):
        SkillManager(skills_root=tmp_path).discover_skills()


def test_rejects_resource_links_outside_skill_resource_directories(
    tmp_path: Path,
) -> None:
    create_skill_tree(tmp_path)
    quality_skill = tmp_path / "code-quality-reviewer" / "SKILL.md"
    quality_skill.write_text(
        "---\nname: code-quality-reviewer\n"
        "description: Quality reviewer.\n---\n"
        "[Escaping resource](references/../../outside.md)\n",
        encoding="utf-8",
    )

    with pytest.raises(SkillManagerError, match="outside the allowed directories"):
        SkillManager(skills_root=tmp_path).load_for_operation(
            AnalysisOperation.QUALITY
        )


def test_disabled_manager_does_not_read_skill_directory(tmp_path: Path) -> None:
    manager = SkillManager(skills_root=tmp_path / "missing", enabled=False)

    assert manager.discover_skills() == {}
    assert manager.load_for_operation(AnalysisOperation.QUALITY) is None


