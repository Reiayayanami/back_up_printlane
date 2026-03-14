import sys
import select
import re
import time

def scan_qr_id(timeout=1.0):
    """
    Capture fast multi-line QR scanner input,
    extract only 10-digit student ID,
    ignore remaining lines.
    """

    print("Scan Student QR...")

    buffer = ""
    start_time = time.time()

    # Keep collecting input for short time window
    while True:
        if sys.stdin in select.select([sys.stdin], [], [], 0)[0]:
            line = sys.stdin.readline()
            if not line:
                break
            buffer += line.strip() + " "

            # If 10-digit found, break early
            match = re.search(r'\b\d{10}\b', buffer)
            if match:
                break

        # Stop after timeout
        if time.time() - start_time > timeout:
            break

    match = re.search(r'\b\d{10}\b', buffer)

    if not match:
        return None

    return match.group(0)