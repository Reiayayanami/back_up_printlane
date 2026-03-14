# Backend/usb_manager.py

import os

ALLOWED_EXTENSIONS = [
    ".pdf", ".docx", ".doc",
    ".png", ".jpg", ".jpeg"
]


def list_printable_files():
    base_path = "/media/pi"
    found_files = []

    if not os.path.exists(base_path):
        return []

    for root, dirs, files in os.walk(base_path):
        for file in files:
            if any(file.lower().endswith(ext) for ext in ALLOWED_EXTENSIONS):
                found_files.append(os.path.join(root, file))

    return found_files
def detect_usb_mounts():
    """
    Temporary placeholder for USB detection.
    Returns empty list for now.
    """
    return []