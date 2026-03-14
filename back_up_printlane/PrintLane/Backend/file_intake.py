import os
import shutil
import uuid
from Backend.config import TEMP_DIR, ALLOWED_EXTENSIONS
from Backend.main import _result


def ensure_temp_directory():
    if not os.path.exists(TEMP_DIR):
        os.makedirs(TEMP_DIR)


def clear_temp_directory():
    if not os.path.exists(TEMP_DIR):
        return

    for file in os.listdir(TEMP_DIR):
        file_path = os.path.join(TEMP_DIR, file)
        try:
            if os.path.isfile(file_path):
                os.remove(file_path)
        except Exception:
            pass


def intake_file(raw_path):
    """
    Production-grade file intake.
    Copies user-selected file into controlled temp directory.
    """

    ensure_temp_directory()

    if not raw_path or not os.path.exists(raw_path):
        return _result(
            False,
            "FILE_NOT_FOUND",
            "Selected file does not exist.",
            "validation"
        )

    _, ext = os.path.splitext(raw_path)
    ext = ext.lower()

    if ext not in ALLOWED_EXTENSIONS:
        return _result(
            False,
            "INVALID_FILE_TYPE",
            "Unsupported file format.",
            "validation"
        )

    try:
        unique_name = f"{uuid.uuid4().hex}{ext}"
        temp_path = os.path.join(TEMP_DIR, unique_name)
        shutil.copy2(raw_path, temp_path)

        return _result(
            True,
            "FILE_READY",
            "File successfully loaded.",
            "complete",
            {"temp_path": temp_path}
        )

    except Exception as exc:
        return _result(
            False,
            "FILE_COPY_FAILED",
            str(exc),
            "system"
        )