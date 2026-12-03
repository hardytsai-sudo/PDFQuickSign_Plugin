#!/usr/bin/env python3
"""Fix runtime.sha256 files to only include runtime directories."""

import hashlib
from pathlib import Path

def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(1024*1024), b''):
            digest.update(block)
    return digest.hexdigest()

def fix_plugin_integrity(plugin_dir):
    plugin_dir = Path(plugin_dir)
    runtime_file = plugin_dir / 'runtime.sha256'
    if not runtime_file.exists():
        runtime_file = plugin_dir / 'runtime-integrity.sha256'
    
    if not runtime_file.exists():
        print(f"No integrity file in {plugin_dir.name}")
        return
    
    # Find runtime directories
    runtime_dirs = []
    import json
    manifest = json.loads((plugin_dir / 'plugin.json').read_text(encoding='utf-8-sig'))
    runtime = manifest.get('runtime', {'mode': 'host'})
    mode = runtime.get('mode', 'host')
    
    if mode == 'host':
        print(f"{plugin_dir.name}: host mode, no integrity needed")
        return
    
    if mode == 'bundled':
        for p in runtime.get('python_paths', []):
            path = plugin_dir / p
            if path.is_dir():
                runtime_dirs.append(path)
        for p in runtime.get('dll_paths', []):
            path = plugin_dir / p
            if path.is_dir():
                runtime_dirs.append(path)
    elif mode == 'worker':
        worker_path = runtime.get('worker', '')
        if worker_path:
            worker_dir = plugin_dir / worker_path
            if worker_dir.is_file():
                runtime_dirs.append(worker_dir.parent)
    
    # Generate new integrity file
    entries = []
    for runtime_dir in runtime_dirs:
        for item in runtime_dir.rglob('*'):
            if item.is_file():
                rel_path = item.relative_to(plugin_dir).as_posix()
                entries.append((sha256_file(item), rel_path))
    
    # Sort by path for consistency
    entries.sort(key=lambda x: x[1])
    
    # Write new integrity file
    lines = [f"{hash}  {path}" for hash, path in entries]
    content = '\n'.join(lines) + '\n' if lines else ''
    runtime_file.write_text(content, encoding='utf-8-sig')
    
    print(f"{plugin_dir.name}: generated {len(entries)} entries to {runtime_file.name}")

if __name__ == '__main__':
    plugin_root = Path(r'D:\ViberCoding\PDFQuickSign_Plugin')
    for plugin_dir in sorted(plugin_dir for plugin_dir in plugin_root.iterdir() if plugin_dir.is_dir()):
        fix_plugin_integrity(plugin_dir)
