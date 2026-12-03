"""cx_Freeze build for the optional Outlook integration plugin worker."""
import os
import sys
from pathlib import Path

from cx_Freeze import Executable, setup


ROOT = Path(__file__).resolve().parent
MAIN = Path(os.environ.get("PDFQS_MAIN_ROOT", r"D:\ViberCoding\PDFQuickSign")).resolve()
PLUGIN = ROOT / "OutlookIntegration"
OUTPUT = PLUGIN / "worker"
if not (MAIN / "outlook_integration.py").is_file():
    raise RuntimeError("PDFQuickSign 主專案路徑無效：" + str(MAIN))
sys.path.insert(0, str(MAIN))

setup(
    name="PDFQuickSign-Outlook-Plugin",
    version="0.2.2",
    options={"build_exe": {
        "build_exe": str(OUTPUT),
        "include_files": [(str(Path(os.environ.get("PDFQS_OUTLOOK_ADDIN_ROOT",
                                      MAIN / "outlook_addin"))), "outlook_addin")],
        "packages": [],
        "includes": ["outlook_integration", "outlook_bridge", "outlook_import",
                     "win32com.client", "win32com.client.dynamic",
                     "pythoncom", "pywintypes", "win32api", "win32con"],
        "excludes": ["pytest", "unittest", "tkinter", "PIL", "pymupdf", "pypdf",
                     "pyhanko", "cryptography", "lxml"],
        "include_msvcr": True,
        "optimize": 1,
    }},
    executables=[Executable(
        str(PLUGIN / "worker_source.py"),
        base=None,
        target_name="PDFQuickSign.OutlookPlugin.exe",
        icon=str(MAIN / "PDFQuickSign.ico"),
    )],
)
