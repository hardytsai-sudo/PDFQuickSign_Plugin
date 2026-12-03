#!/usr/bin/env python3
"""Verify bundled plugins integrity and clean install."""

import hashlib
import json
import shutil
import tempfile
from pathlib import Path

def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(1024*1024), b''):
            digest.update(block)
    return digest.hexdigest()

def verify_bundled_plugin(plugin_dir):
    plugin_dir = Path(plugin_dir)
    plugin_json = plugin_dir / 'plugin.json'
    integrity_file = plugin_dir / 'runtime.sha256'
    
    if not plugin_json.exists():
        raise FileNotFoundError(f"plugin.json not found: {plugin_json}")
    if not integrity_file.exists():
        raise FileNotFoundError(f"Integrity file not found: {integrity_file}")
    
    config = json.loads(plugin_json.read_text(encoding='utf-8-sig'))
    runtime = config.get('runtime', {})
    mode = runtime.get('mode')
    
    if mode != 'bundled':
        raise ValueError(f"Not a bundled plugin: {plugin_dir.name}")
    
    python_paths = runtime.get('python_paths', [])
    
    # Read expected hashes
    expected = {}
    for line in integrity_file.read_text(encoding='utf-8-sig').strip().splitlines():
        parts = line.split('  ', 1)
        if len(parts) == 2:
            hash_val, rel_path = parts
            expected[rel_path] = hash_val
    
    # Verify all runtime files
    errors = []
    runtime_dirs = [plugin_dir / p for p in python_paths]
    
    for runtime_dir in runtime_dirs:
        if not runtime_dir.is_dir():
            errors.append(f"Runtime directory not found: {runtime_dir}")
            continue
        for item in runtime_dir.rglob('*'):
            if item.is_file():
                rel_path = item.relative_to(plugin_dir).as_posix()
                if rel_path in expected:
                    actual = sha256_file(item)
                    if actual != expected[rel_path]:
                        errors.append(f"Hash mismatch: {rel_path}")
                else:
                    errors.append(f"Unexpected file: {rel_path}")
    
    # Check for missing files
    for rel_path in expected:
        if not (plugin_dir / rel_path).exists():
            errors.append(f"Missing file: {rel_path}")
    
    return errors, len(expected)

def test_clean_install(plugin_dir):
    plugin_dir = Path(plugin_dir)
    config = json.loads((plugin_dir / 'plugin.json').read_text(encoding='utf-8-sig'))
    runtime = config.get('runtime', {})
    python_paths = runtime.get('python_paths', [])
    
    temp_dir = Path(tempfile.mkdtemp(prefix="pdfqs_bundled_test_"))
    try:
        for p in python_paths:
            src = plugin_dir / p
            if src.is_dir():
                dest = temp_dir / p
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copytree(src, dest)
        
        count = sum(1 for _ in temp_dir.rglob('*') if _.is_file())
        return True, count, str(temp_dir)
    except Exception as e:
        return False, 0, str(temp_dir)
    finally:
        try:
            shutil.rmtree(temp_dir)
        except:
            pass

if __name__ == '__main__':
    plugin_root = Path(r'D:\ViberCoding\PDFQuickSign_Plugin')
    plugins = ['BatchTools', 'DocumentCompare', 'Mermaid']
    
    print("=" * 60)
    print("Bundled Plugins Integrity & Install Verification")
    print("=" * 60)
    
    results = {}
    for name in plugins:
        plugin_dir = plugin_root / name
        if not plugin_dir.is_dir():
            print(f"\n{name}: NOT FOUND")
            results[name] = {'integrity': False, 'install': False}
            continue
        
        print(f"\n{name}:")
        # Integrity check
        try:
            errors, total = verify_bundled_plugin(plugin_dir)
            if errors:
                print(f"  Integrity: FAILED ({len(errors)} errors)")
                for e in errors[:3]:
                    print(f"    - {e}")
                results[name] = {'integrity': False, 'install': False}
            else:
                print(f"  Integrity: PASSED ({total} files)")
                results[name] = {'integrity': True}
        except Exception as e:
            print(f"  Integrity: ERROR - {e}")
            results[name] = {'integrity': False}
        
        # Clean install test
        try:
            ok, count, temp_path = test_clean_install(plugin_dir)
            if ok:
                print(f"  Install: PASSED ({count} files)")
                results[name]['install'] = True
            else:
                print(f"  Install: FAILED")
                results[name]['install'] = False
        except Exception as e:
            print(f"  Install: ERROR - {e}")
            results[name]['install'] = False
    
    print("\n" + "=" * 60)
    print("Summary:")
    for name, res in results.items():
        status = "✅" if res.get('integrity') and res.get('install') else "❌"
        print(f"  {name}: {status}")
    print("=" * 60)
