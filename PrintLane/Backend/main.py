from Backend.config import *
from Backend.classification import classify_page
from Backend.pricing_single import compute_price
from Backend.hardware import scan_document, print_file
from Backend.database import (
    get_wallet,
    register_wallet,
    update_balance,
    get_coin_inventory,
    update_coin,
    log_transaction,
    log_event
)

import os
import re


# =========================================================
# STANDARD RESULT FORMAT
# =========================================================
def _result(ok, code, message, phase, data=None):
    return {
        "ok": ok,
        "code": code,
        "message": message,
        "phase": phase,
        "data": data or {}
    }


# =========================================================
# UTILITIES
# =========================================================
def extract_wallet_id(raw_scan):
    if raw_scan is None:
        return None
    match = re.search(r"\b\d{10}\b", str(raw_scan))
    return match.group(0) if match else None


def safe_cleanup(file_path):
    try:
        if file_path and os.path.exists(file_path):
            os.remove(file_path)
    except Exception as exc:
        log_event("CLEANUP_FAILED", str(exc))


def _inserted_coin_counts(inserted_denominations):
    counts = {}
    for value in inserted_denominations:
        if value in COIN_DENOMINATIONS:
            counts[value] = counts.get(value, 0) + 1
    return counts


# =========================================================
# BALANCE CHECK (ADMIN + GUI)
# =========================================================
def handle_balance_check(wallet_scan_raw):

    wallet_id = extract_wallet_id(wallet_scan_raw)

    if not wallet_id:
        return _result(
            False,
            "INVALID_WALLET_QR",
            "Invalid QR code.",
            "validation"
        )

    user = get_wallet(wallet_id)

    if not user:
        return _result(
            False,
            "WALLET_NOT_FOUND",
            "Wallet not registered.",
            "validation"
        )

    return _result(
        True,
        "OK",
        "Balance retrieved.",
        "complete",
        {
            "wallet_id": wallet_id,
            "balance": user[0]
        }
    )


# =========================================================
# VALIDATION
# =========================================================
def validate_pages(pages):
    if not isinstance(pages, int):
        return _result(False, "INVALID_PAGES_TYPE", "Pages must be integer.", "validation")
    if pages < 1 or pages > MAX_PAGES:
        return _result(False, "INVALID_PAGES_RANGE",
                       f"Pages must be 1 to {MAX_PAGES}.", "validation")
    return _result(True, "OK", "Pages valid.", "validation", {"pages": pages})


def validate_paper_size(paper_size):
    if not isinstance(paper_size, str):
        return _result(False, "INVALID_PAPER_TYPE", "Paper size must be string.", "validation")
    normalized = paper_size.title()
    if normalized not in ["Short", "A4", "Long"]:
        return _result(False, "INVALID_PAPER_SIZE",
                       "Paper size must be Short, A4, or Long.", "validation")
    return _result(True, "OK", "Paper valid.", "validation", {"paper_size": normalized})


def validate_inserted_denominations(inserted_denominations):
    if inserted_denominations is None:
        inserted_denominations = []
    if not isinstance(inserted_denominations, list):
        return _result(False, "INVALID_INSERTED_TYPE",
                       "Inserted cash must be a list.", "validation")

    for value in inserted_denominations:
        if not isinstance(value, int) or value not in VALID_DENOMINATIONS:
            return _result(False, "INVALID_DENOMINATION",
                           f"Invalid denomination: {value}", "validation")

    return _result(True, "OK", "Inserted valid.", "validation", {
        "inserted_total": sum(inserted_denominations)
    })


# =========================================================
# CHANGE PLANNING
# =========================================================
def build_change_plan(amount, inventory):
    remaining = int(amount)
    plan = {}
    working = dict(inventory or {})

    for denom in COIN_DENOMINATIONS:
        available = int(working.get(denom, 0))
        while remaining >= denom and available > 0:
            remaining -= denom
            available -= 1
            plan[denom] = plan.get(denom, 0) + 1
        working[denom] = available

    if remaining != 0:
        return None
    return plan


# =========================================================
# HANDLE PRINT OR COPY (SAFE CASH FIXED)
# =========================================================
def handle_print_or_copy(
        service,
        pages,
        paper_size,
        payment_method,
        wallet_scan_raw=None,
        inserted_denominations=None,
        file_path=None,
        auto_register_wallet=True,
        scan_callable=None,
        print_callable=None
):

    if service not in ["1", "2"]:
        return _result(False, "INVALID_SERVICE", "Invalid service.", "validation")

    pages_val = validate_pages(pages)
    if not pages_val["ok"]:
        return pages_val

    paper_val = validate_paper_size(paper_size)
    if not paper_val["ok"]:
        return paper_val
    normalized_paper = paper_val["data"]["paper_size"]

    chosen_scan = scan_callable or scan_document
    chosen_print = print_callable or print_file

    # FILE INTAKE
    if service == "1":
        if not file_path or not os.path.exists(file_path):
            return _result(False, "FILE_NOT_FOUND", "File missing.", "validation")
    else:
        try:
            file_path = chosen_scan()
        except Exception as exc:
            return _result(False, "SCAN_FAILED", str(exc), "hardware")

        if not file_path or not os.path.exists(file_path):
            return _result(False, "SCAN_OUTPUT_MISSING", "Scan failed.", "hardware")

    page_class = classify_page(file_path)
    total_cost = compute_price(page_class, normalized_paper, pages)
    tx_type = "PHOTOCOPY" if service == "2" else "PRINT"

    # ================= WALLET =================
    if payment_method == "1":

        wallet_id = extract_wallet_id(wallet_scan_raw)
        if not wallet_id:
            return _result(False, "INVALID_WALLET_QR", "Invalid QR.", "validation")

        user = get_wallet(wallet_id)

        if not user and auto_register_wallet:
            register_wallet(wallet_id)
            user = get_wallet(wallet_id)

        if not user:
            return _result(False, "WALLET_NOT_FOUND", "Wallet missing.", "validation")

        balance = user[0]
        if balance < total_cost:
            return _result(False, "INSUFFICIENT_BALANCE",
                           "Not enough balance.", "validation")

        try:
            chosen_print(file_path)
        except Exception as exc:
            return _result(False, "PRINT_FAILED", str(exc), "hardware")

        new_balance = balance - total_cost
        update_balance(wallet_id, new_balance)

        log_transaction((
            wallet_id,
            tx_type,
            total_cost,
            total_cost,
            0,
            "WALLET"
        ))

        safe_cleanup(file_path)

        return _result(True, "SUCCESS", "Service complete.", "complete", {
            "payment_method": "WALLET",
            "new_balance": new_balance,
            "total_cost": total_cost
        })

    # ================= CASH (SAFE ORDER) =================
    if payment_method == "2":

        val = validate_inserted_denominations(inserted_denominations)
        if not val["ok"]:
            return val

        inserted_total = val["data"]["inserted_total"]

        if inserted_total < total_cost:
            return _result(False, "INSUFFICIENT_INSERTED",
                           "Not enough cash.", "validation")

        change = inserted_total - total_cost
        inventory = get_coin_inventory()

        coin_insert_counts = _inserted_coin_counts(inserted_denominations)
        simulated_inventory = dict(inventory)

        for denom, qty in coin_insert_counts.items():
            simulated_inventory[denom] = simulated_inventory.get(denom, 0) + qty

        change_plan = {}
        if change > 0:
            planned = build_change_plan(change, simulated_inventory)
            if planned is None:
                return _result(False, "CHANGE_UNAVAILABLE",
                               "Cannot dispense change.", "validation")
            change_plan = planned

        try:
            chosen_print(file_path)
        except Exception as exc:
            return _result(False, "PRINT_FAILED", str(exc), "hardware")

        # Now update inventory AFTER success
        for denom, qty in coin_insert_counts.items():
            update_coin(denom, qty)

        for denom, qty in change_plan.items():
            update_coin(denom, -qty)

        log_transaction((
            None,
            tx_type,
            total_cost,
            inserted_total,
            change,
            "CASH"
        ))

        safe_cleanup(file_path)

        return _result(True, "SUCCESS", "Service complete.", "complete", {
            "payment_method": "CASH",
            "total_cost": total_cost,
            "amount_paid": inserted_total,
            "change_given": change,
            "change_plan": change_plan
        })

    return _result(False, "INVALID_PAYMENT_METHOD",
                   "Invalid payment method.", "validation")


# =========================================================
# STRICT TOP-UP
# =========================================================
def handle_topup(wallet_scan_raw, selected_amount, inserted_denominations):

    wallet_id = extract_wallet_id(wallet_scan_raw)
    if not wallet_id:
        return _result(False, "INVALID_WALLET_QR",
                       "Invalid QR code.", "validation")

    user = get_wallet(wallet_id)

    if not user:
        register_wallet(wallet_id)
        user = get_wallet(wallet_id)

    if not isinstance(selected_amount, int) or selected_amount <= 0:
        return _result(False, "INVALID_TOPUP_AMOUNT",
                       "Invalid top-up amount.", "validation")

    val = validate_inserted_denominations(inserted_denominations)
    if not val["ok"]:
        return val

    inserted_total = val["data"]["inserted_total"]

    if inserted_total < selected_amount:
        return _result(False, "TOPUP_UNDERPAY",
                       "Inserted amount less than selected top-up.",
                       "validation")

    if inserted_total > selected_amount:
        log_event("TOPUP_OVERPAY_REJECTED",
                  f"{wallet_id} inserted {inserted_total} for {selected_amount}")
        return _result(False, "TOPUP_OVERPAY",
                       "Inserted amount exceeds selected top-up.",
                       "validation")

    new_balance = user[0] + selected_amount
    update_balance(wallet_id, new_balance)

    coin_insert_counts = _inserted_coin_counts(inserted_denominations)
    for denom, qty in coin_insert_counts.items():
        update_coin(denom, qty)

    log_transaction((
        wallet_id,
        "TOPUP",
        selected_amount,
        selected_amount,
        0,
        "CASH"
    ))

    return _result(True, "TOPUP_SUCCESS",
                   "Top-up successful.", "complete", {
                       "wallet_id": wallet_id,
                       "new_balance": new_balance,
                       "topup_amount": selected_amount
                   })