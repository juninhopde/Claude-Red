#!/usr/bin/env python3
"""Install the repository's skills into a Codex skills directory."""
import argparse
import filecmp
import os
from pathlib import Path
import re
import shutil
import sys

SOURCE = Path(__file__).resolve().parent / 'Skills'


def same_tree(left: Path, right: Path) -> bool:
    comparison = filecmp.dircmp(left, right)
    return (not (comparison.left_only or comparison.right_only or comparison.funny_files)
            and all(filecmp.cmp(left / name, right / name, shallow=False) for name in comparison.common_files)
            and all(same_tree(left / name, right / name) for name in comparison.common_dirs))


def install(target: Path, category: str | None, dry_run: bool) -> int:
    if category and (not re.fullmatch(r'[a-z0-9-]+', category) or not (SOURCE / category).is_dir()):
        raise ValueError(f'Unknown category: {category}')
    source = SOURCE / category if category else SOURCE
    skills = sorted(source.glob('*/SKILL.md') if category else source.glob('*/*/SKILL.md'))
    if not skills:
        raise ValueError(f'No skills found in {source}')
    names = set()
    for skill in skills:
        name = skill.parent.name
        lines = skill.read_text(encoding='utf-8').splitlines()
        if not re.fullmatch(r'[a-z0-9-]+', name) or len(lines) < 4 or lines[0] != '---' or lines[1] != f'name: {name}' or not any(line.startswith('description:') for line in lines[2:lines.index('---', 1)]):
            raise ValueError(f'Invalid skill metadata: {skill}')
        if name in names:
            raise ValueError(f'Duplicate skill name: {name}')
        names.add(name)
        destination = target / name
        if destination.exists():
            if not destination.is_dir() or not same_tree(skill.parent, destination):
                raise FileExistsError(f'Destination already exists and differs: {destination}')
    for skill in skills:
        destination = target / skill.parent.name
        print(f'{"Would install" if dry_run else "Installing"}: {destination}')
        if not dry_run and not destination.exists():
            target.mkdir(parents=True, exist_ok=True)
            shutil.copytree(skill.parent, destination)
    return len(skills)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--target', type=Path, default=Path(os.environ.get('CODEX_HOME', Path.home() / '.codex')) / 'skills', help='Codex skills directory (default: $CODEX_HOME/skills or ~/.codex/skills)')
    parser.add_argument('--category', help='Install only one category, e.g. web')
    parser.add_argument('--dry-run', action='store_true', help='Validate and print destinations without writing')
    args = parser.parse_args()
    try:
        count = install(args.target.expanduser(), args.category, args.dry_run)
    except (ValueError, OSError) as exc:
        print(f'Error: {exc}', file=sys.stderr)
        return 1
    print(f'{"Validated" if args.dry_run else "Installed or already present"}: {count} skill(s).')
    return 0


if __name__ == '__main__':
    sys.exit(main())
