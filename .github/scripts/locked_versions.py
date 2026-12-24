"""Print pinned requirements for the given packages from poetry.lock.

Used by the CI workflow to install the development tools (e.g. pytest,
coverage, pylint) in the versions locked in poetry.lock, so that updates of
the lock file are tested.

Usage: python .github/scripts/locked_versions.py pytest coverage
"""
import sys
import tomllib

with open('poetry.lock', 'rb') as f:
    lock = tomllib.load(f)

versions = {}
for package in lock['package']:
    versions.setdefault(package['name'], set()).add(package['version'])

pins = []
for name in sys.argv[1:]:
    found = versions.get(name)
    if found is None or len(found) != 1:
        sys.exit(f'Expected exactly one locked version of {name}, got {found}')
    pins.append(f'{name}=={found.pop()}')
print(' '.join(pins))
