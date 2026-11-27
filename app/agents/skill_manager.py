import re
from pathlib import Path, PurePosixPath
from typing import ClassVar

import yaml
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

from app.agents.providers import AnalysisOperation


class SkillManagerError(Exception):
    """Raised when a skill required for an analysis is missing or invalid."""


class SkillMetadata(BaseModel):
    name: str = Field(min_length=1, max_length=64)
    description: str = Field(min_length=1, max_length=1024)
    license: str | None = None
    compatibility: str | None = Field(default=None, min_length=1, max_length=500)
    metadata: dict[str, str] = Field(default_factory=dict)
    allowed_tools: str | None = Field(default=None, alias="allowed-tools")

    model_config = ConfigDict(extra="allow", populate_by_name=True)

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        if (
            not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", value)
            or "--" in value
        ):
            raise ValueError("name must use lowercase letters, digits, and single hyphens")
        return value

    @field_validator("description")
    @classmethod
    def validate_description(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("description must not be blank")
        return value


class SkillEntry(BaseModel):
    metadata: SkillMetadata
    directory: Path
    skill_file: Path


class LoadedSkill(BaseModel):
    metadata: SkillMetadata
    instructions: str
    resources: dict[str, str] = Field(default_factory=dict)


class SkillManager:
    MAX_FRONTMATTER_BYTES: ClassVar[int] = 64 * 1024
    MAX_SKILL_BYTES: ClassVar[int] = 512 * 1024
    MAX_RESOURCE_BYTES: ClassVar[int] = 256 * 1024
    OPERATION_SKILLS: ClassVar[dict[AnalysisOperation, str]] = {
        AnalysisOperation.QUALITY: "code-quality-reviewer",
        AnalysisOperation.SECURITY: "secure-code-reviewer",
        AnalysisOperation.REFACTOR: "code-refactoring",
        AnalysisOperation.DOCUMENTATION: "technical-documentation",
    }

    def __init__(self, skills_root: Path | None = None, enabled: bool = True) -> None:
        project_root = Path(__file__).resolve().parents[2]
        self._skills_root = (skills_root or project_root / ".github" / "skills").resolve()
        self.enabled = enabled
        self._catalog: dict[str, SkillEntry] | None = None

    def discover_skills(self) -> dict[str, SkillEntry]:
        if not self.enabled:
            return {}
        if self._catalog is not None:
            return self._catalog.copy()
        if not self._skills_root.is_dir():
            raise SkillManagerError("The configured skills directory is missing.")

        try:
            skill_directories = sorted(self._skills_root.iterdir())
        except OSError as exc:
            raise SkillManagerError("The configured skills directory cannot be read.") from exc

        entries: dict[str, SkillEntry] = {}
        discovered_names: set[str] = set()
        errors: list[str] = []
        for directory in skill_directories:
            if not directory.is_dir():
                continue
            try:
                skill_directory = directory.resolve(strict=True)
                if skill_directory.parent != self._skills_root:
                    raise SkillManagerError("A skill directory resolves outside the skills root.")
                skill_file = skill_directory / "SKILL.md"
                if not skill_file.is_file():
                    raise SkillManagerError("SKILL.md is missing.")
                self._assert_contained(skill_file, skill_directory)
                metadata = self._read_metadata(skill_file)
                if metadata.name in discovered_names:
                    raise SkillManagerError(
                        f"Duplicate skill name '{metadata.name}' was discovered."
                    )
                discovered_names.add(metadata.name)
                if metadata.name != directory.name:
                    raise SkillManagerError("Skill name must match its directory.")
                entries[metadata.name] = SkillEntry(
                    metadata=metadata,
                    directory=skill_directory,
                    skill_file=skill_file,
                )
            except (OSError, UnicodeError, yaml.YAMLError, ValidationError, SkillManagerError) as exc:
                errors.append(f"{directory.name}: {exc}")

        if errors:
            raise SkillManagerError("; ".join(errors))
        self._catalog = entries
        return entries

    def load_for_operation(
        self, operation: AnalysisOperation
    ) -> LoadedSkill | None:
        if not self.enabled:
            return None

        skill_name = self.OPERATION_SKILLS[operation]
        entries = self.discover_skills()
        entry = entries.get(skill_name)
        if entry is None:
            raise SkillManagerError(
                f"The required skill '{skill_name}' is missing or invalid."
            )

        try:
            self._assert_contained(entry.skill_file, entry.directory)
            if entry.skill_file.stat().st_size > self.MAX_SKILL_BYTES:
                raise SkillManagerError("SKILL.md exceeds the allowed size.")
            content = entry.skill_file.read_text(encoding="utf-8")
            current_metadata, instructions = self._parse_skill_document(content)
            if current_metadata != entry.metadata:
                raise SkillManagerError("Skill metadata changed during loading.")
            resources = self._load_linked_resources(instructions, entry.directory)
        except (OSError, UnicodeError, yaml.YAMLError, ValidationError) as exc:
            raise SkillManagerError(
                f"The required skill '{skill_name}' could not be loaded."
            ) from exc
        return LoadedSkill(
            metadata=entry.metadata,
            instructions=instructions,
            resources=resources,
        )

    def _read_metadata(self, skill_file: Path) -> SkillMetadata:
        self._assert_contained(skill_file, skill_file.parent)
        if skill_file.stat().st_size > self.MAX_SKILL_BYTES:
            raise SkillManagerError("SKILL.md exceeds the allowed size.")
        with skill_file.open("r", encoding="utf-8") as file:
            frontmatter_lines: list[str] = []
            total_bytes = 0
            first_line = file.readline()
            if first_line.rstrip("\r\n") != "---":
                raise SkillManagerError("SKILL.md must start with YAML frontmatter.")
            while True:
                line = file.readline()
                if not line:
                    raise SkillManagerError("YAML frontmatter is not closed.")
                total_bytes += len(line.encode("utf-8"))
                if total_bytes > self.MAX_FRONTMATTER_BYTES:
                    raise SkillManagerError("YAML frontmatter exceeds the allowed size.")
                if line.rstrip("\r\n") == "---":
                    break
                frontmatter_lines.append(line)
        raw_metadata = yaml.safe_load("".join(frontmatter_lines))
        if not isinstance(raw_metadata, dict):
            raise SkillManagerError("YAML frontmatter must contain a mapping.")
        return SkillMetadata.model_validate(raw_metadata)

    def _parse_skill_document(self, content: str) -> tuple[SkillMetadata, str]:
        lines = content.splitlines(keepends=True)
        if not lines or lines[0].rstrip("\r\n") != "---":
            raise SkillManagerError("SKILL.md must start with YAML frontmatter.")
        closing_index = next(
            (
                index
                for index, line in enumerate(lines[1:], start=1)
                if line.rstrip("\r\n") == "---"
            ),
            None,
        )
        if closing_index is None:
            raise SkillManagerError("YAML frontmatter is not closed.")
        raw_metadata = yaml.safe_load("".join(lines[1:closing_index]))
        if not isinstance(raw_metadata, dict):
            raise SkillManagerError("YAML frontmatter must contain a mapping.")
        metadata = SkillMetadata.model_validate(raw_metadata)
        instructions = "".join(lines[closing_index + 1 :]).strip()
        if not instructions:
            raise SkillManagerError("Skill instructions are empty.")
        return metadata, instructions

    def _load_linked_resources(
        self, instructions: str, skill_directory: Path
    ) -> dict[str, str]:
        links = re.findall(r"\[[^\]]+\]\(([^)]+)\)", instructions)
        resources: dict[str, str] = {}
        for link in links:
            target = link.split("#", 1)[0].strip()
            if not target or "://" in target or target.startswith(("mailto:", "#")):
                continue
            relative_path = PurePosixPath(target)
            if (
                relative_path.is_absolute()
                or "\\" in target
                or any(part in {"", ".", ".."} for part in relative_path.parts)
                or relative_path.parts[0] not in {"references", "assets"}
            ):
                raise SkillManagerError("A skill resource link is outside the allowed directories.")

            resource_path = skill_directory.joinpath(*relative_path.parts)
            try:
                self._assert_contained(resource_path, skill_directory)
                if not resource_path.is_file():
                    raise SkillManagerError(f"Linked skill resource '{target}' is missing.")
                if resource_path.stat().st_size > self.MAX_RESOURCE_BYTES:
                    raise SkillManagerError(f"Linked skill resource '{target}' exceeds the allowed size.")
                resources[target] = resource_path.read_text(encoding="utf-8")
            except (OSError, UnicodeError) as exc:
                raise SkillManagerError(
                    f"Linked skill resource '{target}' could not be loaded."
                ) from exc
        return resources

    @staticmethod
    def _assert_contained(path: Path, authorized_root: Path) -> None:
        resolved_root = authorized_root.resolve(strict=True)
        resolved_path = path.resolve(strict=True)
        try:
            resolved_path.relative_to(resolved_root)
        except ValueError as exc:
            raise SkillManagerError("A skill file resolves outside its authorized directory.") from exc
