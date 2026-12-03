"""Isolated worker for Classic Outlook registration and repair."""
from __future__ import annotations

import json
import sys


def execute(data):
    if not isinstance(data, dict):
        raise ValueError("Outlook 操作格式錯誤")
    operation = data.get("operation")
    if operation == "job":
        from pathlib import Path
        from outlook_bridge import get_mail, read_outlook_job, save_mail_documents
        job_file = str(data.get("job_file") or "")
        folder = Path(str(data.get("folder") or "")).resolve()
        if not folder.is_dir():
            raise ValueError("Outlook 外掛暫存資料夾無效")
        entry_id, store_id = read_outlook_job(job_file)
        paths = save_mail_documents(get_mail(entry_id, store_id), str(folder))
        return {"paths": paths, "entry_id": entry_id, "store_id": store_id}
    if operation not in {"status", "diagnostic", "enable", "disable", "available"}:
        raise ValueError("不支援的 Outlook 操作")
    import outlook_integration as integration
    if operation == "status":
        return {"message": integration.status()}
    if operation == "diagnostic":
        return {"message": integration.read_diagnostic(5000)}
    if operation == "available":
        return {"available": integration.outlook_available()}
    if operation == "enable":
        return {"message": integration.enable()}
    return {"message": integration.disable()}


def main():
    try:
        if "--self-test" in sys.argv:
            import win32com.client
            import outlook_integration as integration
            for path in (integration.source_path(), integration.probe_source_path(), integration.strong_name_key_path()):
                if not path.is_file():
                    raise FileNotFoundError("Outlook 增益集資源不完整：" + str(path))
            result = {"ready": True}
        elif "--request" in sys.argv:
            raw = sys.stdin.buffer.read(1024 * 1024 + 1)
            if len(raw) > 1024 * 1024:
                raise ValueError("Outlook 要求資料過大")
            result = execute(json.loads(raw.decode("utf-8")))
        else:
            raise ValueError("請由 Outlook 外掛呼叫 Worker")
        reply = {"ok": True, "result": result}
        code = 0
    except Exception as exc:
        reply = {"ok": False, "error": str(exc)}
        code = 2
    sys.stdout.buffer.write((json.dumps(reply, ensure_ascii=True) + "\n").encode("ascii"))
    sys.stdout.buffer.flush()
    return code


if __name__ == "__main__":
    raise SystemExit(main())
