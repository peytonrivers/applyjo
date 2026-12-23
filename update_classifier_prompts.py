"""Preview or install shared prompt wrappers in six existing workers."""
import argparse
import ast
import shutil
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
NAMES = ("greenhouse", "lever", "ashby", "smartrecruiters", "gem", "workable")


def patch(source):
    tree = ast.parse(source)
    nodes = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "build_prompt"]
    if len(nodes) != 1 or "TAXONOMY" not in source or "industries_niches.json" not in source:
        raise ValueError("Unexpected worker structure; no changes applied")
    node = nodes[0]
    replacement = "def build_prompt(jobs):\n    from classification_prompt import build_prompt as shared_build_prompt\n    return shared_build_prompt(jobs, TAXONOMY)\n"
    lines = source.splitlines(keepends=True)
    updated = "".join(lines[:node.lineno-1]) + replacement + "".join(lines[node.end_lineno:])
    # Remove unused duplicated taxonomy rendering, only if nothing else refers to it.
    parsed = ast.parse(updated)
    if not any(isinstance(n, ast.Name) and n.id == "TAXONOMY_TEXT" and isinstance(n.ctx, ast.Load) for n in ast.walk(parsed)):
        assignments = [n for n in parsed.body if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name) and n.targets[0].id == "TAXONOMY_TEXT"]
        for assignment in reversed(assignments):
            lines = updated.splitlines(keepends=True)
            updated = "".join(lines[:assignment.lineno-1] + lines[assignment.end_lineno:])
    compile(updated, "worker", "exec")
    return updated


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    changes = []
    compile((ROOT / "classification_prompt.py").read_text(encoding="utf-8"), "classification_prompt.py", "exec")
    for name in NAMES:
        path = ROOT / "jobs" / (name + "_ingest.py")
        source = path.read_text(encoding="utf-8")
        updated = patch(source)
        if updated != source:
            changes.append((path, updated))
        print("READY:" if updated != source else "ALREADY UPDATED:", path.name)
    if not args.apply:
        print("Preview only. Run with --apply to install.")
        return
    if not changes:
        return
    backup = ROOT / "backups" / ("prompt-update-" + datetime.now().strftime("%Y%m%d-%H%M%S-%f"))
    backup.mkdir(parents=True)
    for path, _ in changes:
        shutil.copy2(path, backup / path.name)
    for path, updated in changes:
        temporary = path.with_suffix(".py.tmp")
        temporary.write_text(updated, encoding="utf-8")
        temporary.replace(path)
        print("UPDATED:", path.name)
    print("Original workers backed up to:", backup)


if __name__ == "__main__":
    main()
