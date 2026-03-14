import os
from Backend.config import *
from Backend.database import get_coin_inventory, update_coin, log_event
import os
from config import TEMP_FOLDER
TEMP_FOLDER = "temp_files"

def scan_document():
    output = f"{TEMP_FOLDER}/scanned.png"

    if HARDWARE_MODE:
        os.system(f"scanimage --format=png --resolution 300 > {output}")
    else:
        print("[SIMULATION] Scanning document...")
        open(output, "a").close()

    return output


def print_file(path):
    if HARDWARE_MODE:
        os.system(f"lp '{path}'")
    else:
        print(f"[SIMULATION] Printing {path}")


def build_change_plan(amount, inventory=None):
    if amount < 0:
        return None
    if amount == 0:
        return {}

    remaining = int(amount)
    working_inventory = dict(inventory or get_coin_inventory())
    plan = {}

    for denom in COIN_DENOMINATIONS:
        available = int(working_inventory.get(denom, 0))
        while remaining >= denom and available > 0:
            remaining -= denom
            available -= 1
            plan[denom] = plan.get(denom, 0) + 1
        working_inventory[denom] = available

    if remaining > 0:
        return None
    return plan


def apply_change_plan(change_plan):
    for denom, qty in (change_plan or {}).items():
        update_coin(denom, -qty)


def make_change(amount):
    plan = build_change_plan(amount)
    if plan is None:
        log_event("LOW_COINS", "Unable to dispense exact change.")
        return None
    apply_change_plan(plan)
    return plan


def low_coin_check():
    inventory = get_coin_inventory()
    warnings = []
    for denom, qty in inventory.items():
        if qty < LOW_COIN_THRESHOLD:
            log_event("LOW_COINS", f"Low on {denom}")
            warnings.append(denom)
    return warnings
