#!/usr/bin/env python3
"""Generate runtime.sha256 for bundled runtime (only Python files)."""

import hashlib
from pathlib import Path


def sha256_file(path: Path) -> str:
    """Calculate SHA-256 hash of a file."""
    h = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def generate_runtime_hash(plugin_dir: Path):
    """Generate runtime.sha256 for bundled runtime."""
    runtime_dir = plugin_dir / 'runtime' / 'python'
    output_file = plugin_dir / 'runtime.sha256'

    entries = []

    for item in runtime_dir.rglob('*'):
        if item.is_file():
            rel_path = item.relative_to(plugin_dir).as_posix()
            hash_value = sha256_file(item)
            entries.append(f'{hash_value}  {rel_path}')

    entries.sort(key=lambda x: x.split('  ')[1])

    output_file.write_text('\n'.join(entries) + '\n', encoding='utf-8')
    print(f'Generated {len(entries)} entries to {output_file}')


if __name__ == '__main__':
    import sys
    plugin_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else Path('.').resolve()
    generate_runtime_hash(plugin_dir)
