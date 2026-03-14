import os

# =========================================================
# SYSTEM MODE FLAGS
# =========================================================

HARDWARE_MODE = False   # True on Raspberry Pi
KIOSK_MODE = False      # True = no Exit option (real kiosk mode)

# =========================================================
# PRINTING LIMITS
# =========================================================

MAX_PAGES = 50

# =========================================================
# PRICING TABLE (PHP)
# =========================================================

SHORT_BW = 1
A4LONG_BW = 2
SHORT_COLOR = 3
A4LONG_COLOR = 4

# =========================================================
# CASH HANDLING
# =========================================================

COIN_DENOMINATIONS = [20, 10, 5, 1]
VALID_DENOMINATIONS = [1, 5, 10, 20, 50, 100, 200, 500, 1000]

LOW_COIN_THRESHOLD = 5

# =========================================================
# DIRECTORY STRUCTURE
# =========================================================

# Get project root directory safely
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Controlled temp directory for file intake
TEMP_DIR = os.path.join(BASE_DIR, "temp")

# Local backup folder (used in Windows testing)
LOCAL_BACKUP_DIR = os.path.join(BASE_DIR, "backup")

# Raspberry Pi USB mount point
PI_USB_MOUNT = "/media/pi"

# Manual backup USB mount fallback
BACKUP_FOLDER = "/media/usb"

# =========================================================
# FILE INTAKE RULES
# =========================================================

ALLOWED_EXTENSIONS = [
    ".pdf",
    ".doc",
    ".docx",
    ".jpg",
    ".jpeg",
    ".png"
]