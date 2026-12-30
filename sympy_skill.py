"""Package the installed SymPy skill for the API's hosted shell."""

from base64 import b64encode
from importlib.metadata import distribution
from io import BytesIO
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile


SKILL_DIRECTORY = Path.home() / ".agents" / "skills" / "sympy"


def bundle_python_packages() -> bytes:
    """Bundle the libraries for offline use, leaving out their test suites."""
    buffer = BytesIO()
    with ZipFile(buffer, "w", ZIP_DEFLATED) as archive:
        for name in ("sympy", "mpmath"):
            package = distribution(name)
            for file in package.files or ():
                if file.parts[0] != name and not file.parts[0].endswith(".dist-info"):
                    continue
                if "__pycache__" in file.parts or file.suffix in {".pyc", ".pyo"}:
                    continue
                if "tests" in file.parts or "benchmarks" in file.parts:
                    continue
                archive.write(package.locate_file(file), file)
    return buffer.getvalue()


def read_skill_metadata(manifest: str) -> dict[str, str]:
    """Read the installed skill's one-line name and description."""
    opening, _, rest = manifest.partition("\n")
    header, closing, _ = rest.partition("\n---\n")
    if opening != "---" or not closing:
        raise SystemExit("SKILL.md is missing its metadata header.")

    metadata = {}
    for line in header.splitlines():
        key, _, value = line.partition(":")
        if key in {"name", "description"} and value.strip():
            metadata[key] = value.strip()
    if "name" not in metadata or "description" not in metadata:
        raise SystemExit("SKILL.md must have a name and description.")
    return metadata


def bundle_skill(manifest: str) -> str:
    buffer = BytesIO()
    with ZipFile(buffer, "w", ZIP_DEFLATED) as archive:
        archive.writestr("sympy/SKILL.md", manifest)
        for reference in sorted((SKILL_DIRECTORY / "references").rglob("*.md")):
            archive.write(reference, Path("sympy") / reference.relative_to(SKILL_DIRECTORY))
        archive.writestr(
            "sympy/python_packages.zip", bundle_python_packages(), compress_type=ZIP_STORED
        )
    return b64encode(buffer.getvalue()).decode("ascii")


def sympy_shell_tool() -> dict:
    manifest_path = SKILL_DIRECTORY / "SKILL.md"
    if not manifest_path.is_file():
        raise SystemExit(f"The SymPy skill was not found in {SKILL_DIRECTORY}.")

    manifest = manifest_path.read_text(encoding="utf-8")
    metadata = read_skill_metadata(manifest)
    return {
        "type": "shell",
        "environment": {
            "type": "container_auto",
            "skills": [
                {
                    "type": "inline",
                    "name": metadata["name"],
                    "description": metadata["description"],
                    "source": {
                        "type": "base64",
                        "media_type": "application/zip",
                        "data": bundle_skill(manifest),
                    },
                }
            ],
        },
    }
