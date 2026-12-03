#!/usr/bin/env python3
"""OutlookIntegration worker integrity and clean install verification."""
from pathlib import Path
import hashlib
import json
import shutil
import tempfile

def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(1024*1024), b''):
            digest.update(block)
    return digest.hexdigest()

def verify_worker_integrity(plugin_dir):
    plugin_dir = Path(plugin_dir)
    integrity_file = plugin_dir / 'runtime-integrity.sha256'
    worker_dir = plugin_dir / 'worker'
    
    if not integrity_file.exists():
        raise FileNotFoundError(f"Integrity file not found: {integrity_file}")
    if not worker_dir.is_dir():
        raise FileNotFoundError(f"Worker directory not found: {worker_dir}")
    
    # Read expected hashes
    expected = {}
    for line in integrity_file.read_text(encoding='utf-8-sig').strip().splitlines():
        parts = line.split('  ', 1)
        if len(parts) == 2:
            hash_val, rel_path = parts
            expected[rel_path] = hash_val
    
    # Verify all worker files
    errors = []
    for item in worker_dir.rglob('*'):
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
    worker_dir = plugin_dir / 'worker'
    
    temp_dir = Path(tempfile.mkdtemp(prefix="pdfqs_outlook_test_"))
    try:
        dest_worker = temp_dir / 'worker'
        shutil.copytree(worker_dir, dest_worker)
        
        # Count files
        count = sum(1 for _ in dest_worker.rglob('*') if _.is_file())
        return True, count, str(temp_dir)
    except Exception as e:
        return False, 0, str(temp_dir)
    finally:
        # Cleanup
        try:
            shutil.rmtree(temp_dir)
        except:
            pass

if __name__ == '__main__':
    plugin_root = Path(r'D:\ViberCoding\PDFQuickSign_Plugin')
    outlook_dir = plugin_root / 'OutlookIntegration'
    
    print("=" * 60)
    print("OutlookIntegration Worker Integrity Check")
    print("=" * 60)
    
    # Step 1: Verify integrity
    print("\nStep 1: Verifying worker integrity...")
    errors, total_files = verify_worker_integrity(outlook_dir)
    if errors:
        print("FAILED: Integrity verification failed")
        for e in errors[:5]:
            print(f"  - {e}")
    else:
        print(f"PASSED: {total_files} files checked")
    
    # Step 2: Test clean install
    print("\nStep 2: Testing clean install...")
    ok, count, temp_path = test_clean_install(outlook_dir)
    if ok:
        print(f"PASSED: Installed {count} files to temp directory")
        print(f"  Temp path: {temp_path}")
    else:
        print(f"FAILED: Clean install failed")
    
    # Summary
    print("\n" + "=" * 60)
    if not errors and ok:
        print("All tests PASSED")
    else:
        print("Some tests FAILED")
    print("=" * 60)
