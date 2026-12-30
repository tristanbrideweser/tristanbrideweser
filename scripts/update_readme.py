from pathlib import Path
import re
import yaml


def load_yaml(path: Path) -> dict:
    if not path.exists():
        raise FileNotFoundError(f"Missing YAML file: {path}")
    return yaml.safe_load(path.read_text(encoding="utf-8")) or {}


def render_course_table(yaml_path: Path) -> str:
    data = load_yaml(yaml_path)
    lines = [f"#### {data['program']}"]
    if subtitle := data.get("subtitle"):
        lines.append(f"*{subtitle}*")
    lines.extend(["", "| Term | Courses |", "| :--- | :--- |"])

    for entry in data.get("terms", []):
        term_label = f"**{entry['term']}**"
        if entry.get("in_progress"):
            term_label += " *(in progress)*"
        courses = "<br>".join(
            f"{c['code']}: {c['title']}" for c in entry.get("courses", [])
        )
        lines.append(f"| {term_label} | {courses} |")

    return "\n".join(lines)


def build_courses_markdown(data_dir: Path, files: list[str]) -> str:
    sections = ["# Courses"]
    for name in files:
        sections.extend(["", render_course_table(data_dir / name)])
    return "\n".join(sections) + "\n"


def build_readme_summary(data_dir: Path, files: list[str]) -> str:
    lines = [
        "|  |  |  |",
        "| :--- | :--- | :--- |",
    ]
    for name in files:
        data = load_yaml(data_dir / name)
        terms = data.get("terms", [])
        span = f"{terms[0]['term']} – {terms[-1]['term']}" if terms else ""
        count = sum(len(t.get("courses", [])) for t in terms)
        program = data["program"]
        lines.append(f"| **{program}** | {span} | {count} courses |")

    lines.extend(["", "→ [View full course breakdown](docs/COURSES.MD)"])
    return "\n".join(lines)


def render_projects_section(yaml_path: Path, include_archived: bool = False) -> str:
    data = load_yaml(yaml_path)
    lines = ["### 🔬 Current Projects", ""]

    for proj in data.get("projects", []):
        status = proj.get("status", "active")
        if status != "active" and not include_archived:
            continue
        lines.append(f"**{proj['name']}**")
        lines.append(f"<br> *{proj['tagline']}*")
        lines.append("")

    return "\n".join(lines).strip()


def inject_section(readme_path: Path, marker: str, content: str) -> None:
    text = readme_path.read_text(encoding="utf-8")
    pattern = rf"(<!-- {marker}:START -->)(.*?)(<!-- {marker}:END -->)"
    replacement = rf"\1\n{content}\n\3"
    updated, count = re.subn(pattern, replacement, text, flags=re.DOTALL)
    if count == 0:
        raise ValueError(f"Markers for {marker} not found in {readme_path}")
    readme_path.write_text(updated, encoding="utf-8")


def main() -> None:
    root = Path(__file__).resolve().parent.parent
    data_dir = root / "data"
    course_files = ["ms_rob.yaml", "mbt.yaml", "bs_ds.yaml"]

    # 1. Generate full course breakdown
    docs_dir = root / "docs"
    docs_dir.mkdir(parents=True, exist_ok=True)
    (docs_dir / "COURSES.MD").write_text(
        build_courses_markdown(data_dir, course_files), encoding="utf-8"
    )

    # 2. Inject summary tables and active projects into README.md
    readme_path = root / "README.md"
    inject_section(readme_path, "COURSES", build_readme_summary(data_dir, course_files))
    inject_section(
        readme_path,
        "PROJECTS",
        render_projects_section(data_dir / "projects.yaml", include_archived=False),
    )


if __name__ == "__main__":
    main()
