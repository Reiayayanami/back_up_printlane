import os
from PyQt6 import uic
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtWidgets import (
    QMainWindow,
    QStackedWidget,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QLabel,
    QMessageBox,
    QInputDialog,
    QLineEdit,
    QHeaderView,
    QRadioButton,
    QDialog,
    QGridLayout,
)

from Backend.database import (
    verify_admin_pin,
    update_admin_pin,
    get_all_wallets,
    get_wallet_by_id,
    get_wallet_by_student_id,
    verify_wallet_pin,
    set_wallet_pin,
    create_wallet,
    update_wallet_info,
    add_balance,
    deduct_balance,
    reset_wallet_pin,
    delete_wallet,
    update_wallet_balance,
    add_log,
    get_recent_logs,
)
from GUI.threads import USBScanThread, IntakeThread, SerialManager


class PrintlaneKiosk(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setFixedSize(800, 480)

        self.home_ui = uic.loadUi("GUI/ui/home.ui")
        self.service_ui = uic.loadUi("GUI/ui/service.ui")
        self.print_ui = uic.loadUi("GUI/ui/print_options.ui")
        self.photocopy_ui = uic.loadUi("GUI/ui/photocopy_options.ui")
        self.legal_ui = uic.loadUi("GUI/ui/legal_notice.ui")
        self.copy_notice_ui = uic.loadUi("GUI/ui/copy_notice.ui")
        self.file_source_ui = uic.loadUi("GUI/ui/file_source.ui")
        self.file_list_ui = uic.loadUi("GUI/ui/file_list.ui")
        self.job_summary_ui = uic.loadUi("GUI/ui/summary.ui")
        self.payment_ui = uic.loadUi("GUI/ui/payment.ui")
        self.processing_ui = uic.loadUi("GUI/ui/processing.ui")
        self.success_ui = uic.loadUi("GUI/ui/success.ui")
        self.wallet_menu_ui = uic.loadUi("GUI/ui/wallet_menu.ui")
        self.wallet_scan_ui = uic.loadUi("GUI/ui/wallet_scan.ui")
        self.privacy_ui = uic.loadUi("GUI/ui/privacy_notice.ui")
        self.register_ui = uic.loadUi("GUI/ui/register_wallet.ui")

        self.stack = QStackedWidget()
        self.create_admin_pages()
        self.create_student_dashboard_page()
        self.create_topup_page()
        self.create_page_selection_page()

        self.stack.addWidget(self.home_ui)
        self.stack.addWidget(self.service_ui)
        self.stack.addWidget(self.wallet_menu_ui)
        self.stack.addWidget(self.wallet_scan_ui)
        self.stack.addWidget(self.register_ui)
        self.stack.addWidget(self.print_ui)
        self.stack.addWidget(self.photocopy_ui)
        self.stack.addWidget(self.legal_ui)
        self.stack.addWidget(self.copy_notice_ui)
        self.stack.addWidget(self.file_source_ui)
        self.stack.addWidget(self.file_list_ui)
        self.stack.addWidget(self.job_summary_ui)
        self.stack.addWidget(self.payment_ui)
        self.stack.addWidget(self.processing_ui)
        self.stack.addWidget(self.success_ui)
        self.stack.addWidget(self.privacy_ui)
        self.stack.addWidget(self.admin_home_ui)
        self.stack.addWidget(self.wallet_manager_ui)
        self.stack.addWidget(self.admin_settings_ui)
        self.stack.addWidget(self.admin_logs_ui)
        self.stack.addWidget(self.student_dashboard_ui)
        self.stack.addWidget(self.topup_ui)
        self.stack.addWidget(self.page_selection_ui)

        self.setCentralWidget(self.stack)
        self.stack.setCurrentWidget(self.home_ui)

        self.admin_clicks = 0
        self.home_ui.versionLabel.mousePressEvent = self.v1_clicked

        self.print_color = False
        self.copy_color = False
        self.copy_count = 1
        self.usb_files = []
        self.file_source_origin = ""

        self.dev_dummy_files_enabled = True
        self.selected_file_path = ""
        self.selected_file_name = ""
        self.selected_total_pages = 0
        self.current_selected_print_pages = 0
        self.current_print_total_cost = 0.0
        self.current_print_type_label = ""
        self.current_print_payment_method = ""
        self.current_print_change = 0.0
        self.current_service_type = ""
        self.current_job_label = ""

        self.inserted_cash_amount = 0.0
        self.serial_manager = None

        self.pending_wallet_deduction = 0.0
        self.pending_wallet_id = None
        self.pending_wallet_is_logged_in_user = False

        self.logged_in_wallet_id = None
        self.logged_in_name = ""
        self.logged_in_student_id = ""
        self.logged_in_course = ""
        self.logged_in_balance = 0.0
        self.student_session_active = False

        self.topup_target_amount = 0.0
        self.topup_inserted_amount = 0.0
        self.topup_accepted_amount = 0.0
        self.topup_change_due = 0.0
        self.topup_is_closing = False
        self.topup_is_finalized = False

        self.setup_navigation()
        self.apply_kiosk_styles()
        self.update_print_cost()
        self.update_copy_cost()
        self.start_mega_serial()
        self.log_event("APP_START", "PrintLane kiosk started", "Main window initialized")

    def setup_navigation(self):
        self.home_ui.btn_print.clicked.connect(
            lambda: self.stack.setCurrentWidget(self.service_ui)
        )
        self.home_ui.btn_wallet.clicked.connect(
            lambda: self.stack.setCurrentWidget(self.wallet_menu_ui)
        )

        self.service_ui.btn_back.clicked.connect(
            lambda: self.stack.setCurrentWidget(self.home_ui)
        )
        self.service_ui.btn_print_service.clicked.connect(
            lambda: self.stack.setCurrentWidget(self.print_ui)
        )
        self.service_ui.btn_photocopy_service.clicked.connect(
            lambda: self.stack.setCurrentWidget(self.photocopy_ui)
        )

        self.print_ui.btn_back.clicked.connect(self.handle_print_back)
        self.print_ui.btn_color.clicked.connect(self.print_color_mode)
        self.print_ui.btn_bw.clicked.connect(self.print_bw_mode)
        self.print_ui.btn_continue.clicked.connect(
            lambda: self.stack.setCurrentWidget(self.legal_ui)
        )

        self.photocopy_ui.btn_back.clicked.connect(self.handle_photocopy_back)
        self.photocopy_ui.btn_plus.clicked.connect(self.copy_plus)
        self.photocopy_ui.btn_minus.clicked.connect(self.copy_minus)
        self.photocopy_ui.btn_bw_copy.clicked.connect(self.copy_bw_mode)
        self.photocopy_ui.btn_continue.clicked.connect(
            lambda: self.stack.setCurrentWidget(self.copy_notice_ui)
        )

        self.legal_ui.btn_no.clicked.connect(self.handle_legal_no)
        self.legal_ui.btn_yes.clicked.connect(self.open_file_source_from_print)

        self.copy_notice_ui.btn_no.clicked.connect(self.handle_copy_notice_no)
        self.copy_notice_ui.btn_yes.clicked.connect(self.start_photocopy)

        self.file_source_ui.btn_usb.clicked.connect(self.scan_usb_files)
        self.file_source_ui.btn_back.clicked.connect(self.handle_file_source_back)

        self.file_list_ui.btn_back.clicked.connect(
            lambda: self.stack.setCurrentWidget(self.file_source_ui)
        )
        self.file_list_ui.file_list.itemClicked.connect(self.file_selected)

        self.btn_page_selection_back.clicked.connect(self.handle_page_selection_back)
        self.btn_page_selection_continue.clicked.connect(self.continue_from_page_selection)
        self.radio_all_pages.toggled.connect(self.update_page_selection_cost)
        self.radio_custom_pages_select.toggled.connect(self.update_page_selection_cost)
        self.input_custom_pages_select.textChanged.connect(self.handle_custom_pages_text_changed)

        self.job_summary_ui.btn_cancel.clicked.connect(self.handle_job_summary_cancel)
        self.job_summary_ui.btn_proceed.clicked.connect(self.open_payment_page)

        self.payment_ui.btn_back.clicked.connect(self.handle_payment_back)
        self.payment_ui.btn_confirm.clicked.connect(self.handle_print_payment)
        self.payment_ui.radio_wallet.toggled.connect(self.update_payment_mode_ui)
        self.payment_ui.radio_cash.toggled.connect(self.update_payment_mode_ui)

        self.success_ui.btn_home.clicked.connect(self.finish_print_job)

        self.wallet_menu_ui.btn_login.clicked.connect(
            self.show_wallet_login_options
        )
        self.wallet_menu_ui.btn_register.clicked.connect(
            lambda: self.stack.setCurrentWidget(self.privacy_ui)
        )
        self.wallet_menu_ui.btn_back.clicked.connect(
            lambda: self.stack.setCurrentWidget(self.home_ui)
        )

        self.wallet_scan_ui.btn_back.clicked.connect(
            lambda: self.stack.setCurrentWidget(self.wallet_menu_ui)
        )

        self.privacy_ui.btn_no.clicked.connect(
            lambda: self.stack.setCurrentWidget(self.home_ui)
        )
        self.privacy_ui.btn_yes.clicked.connect(
            lambda: self.stack.setCurrentWidget(self.register_ui)
        )

        self.register_ui.btn_cancel.clicked.connect(
            lambda: self.stack.setCurrentWidget(self.wallet_menu_ui)
        )
        self.register_ui.btn_scan.clicked.connect(self.simulate_qr_scan)
        self.register_ui.btn_register.clicked.connect(self.handle_student_registration)

    def create_page_selection_page(self):
        self.page_selection_ui = QWidget()
        layout = QVBoxLayout()
        layout.setContentsMargins(25, 20, 25, 20)
        layout.setSpacing(14)

        title = QLabel("SELECT PAGES")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("font-size: 26px; font-weight: bold;")
        layout.addWidget(title)

        self.lbl_selected_filename = QLabel("File: -")
        self.lbl_selected_filename.setStyleSheet("font-size: 18px; font-weight: bold;")
        layout.addWidget(self.lbl_selected_filename)

        self.lbl_selected_total_pages = QLabel("Total Pages Available: 0")
        self.lbl_selected_total_pages.setStyleSheet("font-size: 18px;")
        layout.addWidget(self.lbl_selected_total_pages)

        self.radio_all_pages = QRadioButton("All Pages")
        self.radio_custom_pages_select = QRadioButton("Custom Pages")
        self.radio_all_pages.setChecked(True)
        self.radio_all_pages.setStyleSheet("font-size: 18px;")
        self.radio_custom_pages_select.setStyleSheet("font-size: 18px;")
        layout.addWidget(self.radio_all_pages)
        layout.addWidget(self.radio_custom_pages_select)

        self.input_custom_pages_select = QLineEdit()
        self.input_custom_pages_select.setPlaceholderText("Enter pages like: 1-3 or 2,4,6")
        self.input_custom_pages_select.setReadOnly(True)
        self.input_custom_pages_select.setStyleSheet("font-size: 18px; padding: 8px;")
        self.input_custom_pages_select.mousePressEvent = self.open_custom_pages_keypad
        layout.addWidget(self.input_custom_pages_select)

        self.lbl_page_selection_cost = QLabel("Estimated Cost: ₱0.00")
        self.lbl_page_selection_cost.setStyleSheet("font-size: 20px; font-weight: bold;")
        layout.addWidget(self.lbl_page_selection_cost)

        bottom_row = QHBoxLayout()
        self.btn_page_selection_back = QPushButton("Back")
        self.btn_page_selection_continue = QPushButton("Continue")
        self.btn_page_selection_back.setMinimumHeight(60)
        self.btn_page_selection_continue.setMinimumHeight(60)
        self.btn_page_selection_back.setStyleSheet("font-size: 20px; font-weight: bold;")
        self.btn_page_selection_continue.setStyleSheet("font-size: 20px; font-weight: bold; background-color: #2e7d32; color: white;")
        bottom_row.addWidget(self.btn_page_selection_back)
        bottom_row.addWidget(self.btn_page_selection_continue)
        layout.addLayout(bottom_row)

        self.page_selection_ui.setLayout(layout)

    def update_print_mode_styles(self):
        if self.print_color:
            self.print_ui.btn_color.setStyleSheet(
                "font-size: 20px; font-weight: bold; "
                "background-color: #ff7043; color: white; "
                "border: 3px solid #ffcc80;"
            )
            self.print_ui.btn_bw.setStyleSheet(
                "font-size: 20px; font-weight: bold; "
                "background-color: #757575; color: white; "
                "border: 1px solid #bdbdbd;"
            )
        else:
            self.print_ui.btn_bw.setStyleSheet(
                "font-size: 20px; font-weight: bold; "
                "background-color: #616161; color: white; "
                "border: 3px solid #eeeeee;"
            )
            self.print_ui.btn_color.setStyleSheet(
                "font-size: 20px; font-weight: bold; "
                "background-color: #ff7043; color: white; "
                "border: 1px solid #ffab91;"
            )

    def apply_kiosk_styles(self):
        self.service_ui.btn_print_service.setMinimumHeight(100)
        self.service_ui.btn_print_service.setStyleSheet(
            "font-size: 24px; font-weight: bold; background-color: #1976d2; color: white;"
        )
        self.service_ui.btn_photocopy_service.setMinimumHeight(100)
        self.service_ui.btn_photocopy_service.setStyleSheet(
            "font-size: 24px; font-weight: bold; background-color: #6a1b9a; color: white;"
        )
        self.service_ui.btn_back.setMinimumHeight(55)
        self.service_ui.btn_back.setStyleSheet(
            "font-size: 18px; font-weight: bold; background-color: #616161; color: white;"
        )

        self.print_ui.btn_continue.setStyleSheet(
            "font-size: 20px; font-weight: bold; background-color: #2e7d32; color: white;"
        )
        self.print_ui.btn_back.setStyleSheet(
            "font-size: 18px; font-weight: bold; background-color: #616161; color: white;"
        )
        self.update_print_mode_styles()

        self.photocopy_ui.btn_continue.setStyleSheet(
            "font-size: 20px; font-weight: bold; background-color: #2e7d32; color: white;"
        )
        self.photocopy_ui.btn_back.setStyleSheet(
            "font-size: 18px; font-weight: bold; background-color: #616161; color: white;"
        )
        self.photocopy_ui.btn_bw_copy.setStyleSheet(
            "font-size: 20px; font-weight: bold; "
            "background-color: #616161; color: white; "
            "border: 3px solid #eeeeee;"
        )

        self.legal_ui.btn_yes.setStyleSheet(
            "font-size: 20px; font-weight: bold; background-color: #2e7d32; color: white;"
        )
        self.legal_ui.btn_no.setStyleSheet(
            "font-size: 20px; font-weight: bold; background-color: #c62828; color: white;"
        )

        self.copy_notice_ui.btn_yes.setStyleSheet(
            "font-size: 20px; font-weight: bold; background-color: #2e7d32; color: white;"
        )
        self.copy_notice_ui.btn_no.setStyleSheet(
            "font-size: 20px; font-weight: bold; background-color: #c62828; color: white;"
        )

        self.file_source_ui.btn_usb.setStyleSheet(
            "font-size: 22px; font-weight: bold; background-color: #1976d2; color: white;"
        )
        self.file_source_ui.btn_back.setStyleSheet(
            "font-size: 18px; font-weight: bold; background-color: #616161; color: white;"
        )

        self.payment_ui.btn_back.setStyleSheet(
            "font-size: 20px; font-weight: bold; background-color: #616161; color: white;"
        )
        self.payment_ui.btn_confirm.setStyleSheet(
            "font-size: 20px; font-weight: bold; background-color: #2e7d32; color: white;"
        )

        self.success_ui.btn_home.setStyleSheet(
            "font-size: 20px; font-weight: bold; background-color: #1976d2; color: white;"
        )

    def create_topup_page(self):
        self.topup_ui = QWidget()
        layout = QVBoxLayout()
        layout.setContentsMargins(25, 20, 25, 20)
        layout.setSpacing(14)

        title = QLabel("TOP UP WALLET")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("font-size: 26px; font-weight: bold;")
        layout.addWidget(title)

        self.lbl_topup_current_balance = QLabel("Current Balance: ₱0.00")
        self.lbl_topup_current_balance.setStyleSheet("font-size: 18px; font-weight: bold;")
        layout.addWidget(self.lbl_topup_current_balance)

        self.lbl_topup_target = QLabel("Target Amount: ₱0.00")
        self.lbl_topup_target.setStyleSheet("font-size: 18px;")
        layout.addWidget(self.lbl_topup_target)

        self.lbl_topup_inserted = QLabel("Inserted Amount: ₱0.00")
        self.lbl_topup_inserted.setStyleSheet("font-size: 18px;")
        layout.addWidget(self.lbl_topup_inserted)

        self.lbl_topup_accepted = QLabel("Accepted Amount: ₱0.00")
        self.lbl_topup_accepted.setStyleSheet("font-size: 18px;")
        layout.addWidget(self.lbl_topup_accepted)

        self.lbl_topup_change_due = QLabel("Change Due: ₱0.00")
        self.lbl_topup_change_due.setStyleSheet("font-size: 18px;")
        layout.addWidget(self.lbl_topup_change_due)

        self.lbl_topup_remaining = QLabel("Remaining: ₱0.00")
        self.lbl_topup_remaining.setStyleSheet("font-size: 18px; color: red;")
        layout.addWidget(self.lbl_topup_remaining)

        self.lbl_topup_status = QLabel("Status: Waiting")
        self.lbl_topup_status.setStyleSheet("font-size: 18px; font-weight: bold;")
        layout.addWidget(self.lbl_topup_status)

        self.btn_set_target = QPushButton("Set Target Amount")
        self.btn_set_target.setMinimumHeight(60)
        self.btn_set_target.setStyleSheet("font-size: 20px; font-weight: bold;")
        layout.addWidget(self.btn_set_target)

        money_row_1 = QHBoxLayout()
        self.btn_insert_1 = QPushButton("₱1")
        self.btn_insert_5 = QPushButton("₱5")
        self.btn_insert_10 = QPushButton("₱10")
        for btn in [self.btn_insert_1, self.btn_insert_5, self.btn_insert_10]:
            btn.setMinimumHeight(65)
            btn.setStyleSheet("font-size: 20px; font-weight: bold;")
            money_row_1.addWidget(btn)
        layout.addLayout(money_row_1)

        money_row_2 = QHBoxLayout()
        self.btn_insert_20 = QPushButton("₱20")
        self.btn_insert_50 = QPushButton("₱50")
        self.btn_insert_100 = QPushButton("₱100")
        for btn in [self.btn_insert_20, self.btn_insert_50, self.btn_insert_100]:
            btn.setMinimumHeight(65)
            btn.setStyleSheet("font-size: 20px; font-weight: bold;")
            money_row_2.addWidget(btn)
        layout.addLayout(money_row_2)

        bottom_row = QHBoxLayout()
        self.btn_topup_confirm = QPushButton("Confirm Top Up")
        self.btn_topup_cancel = QPushButton("Cancel")
        self.btn_topup_confirm.setMinimumHeight(60)
        self.btn_topup_cancel.setMinimumHeight(60)
        self.btn_topup_confirm.setStyleSheet("font-size: 20px; font-weight: bold;")
        self.btn_topup_cancel.setStyleSheet("font-size: 20px; font-weight: bold;")
        bottom_row.addWidget(self.btn_topup_confirm)
        bottom_row.addWidget(self.btn_topup_cancel)
        layout.addLayout(bottom_row)

        self.topup_ui.setLayout(layout)

        self.btn_set_target.clicked.connect(self.set_topup_target_amount)
        self.btn_insert_1.clicked.connect(lambda: self.simulate_money_insert(1))
        self.btn_insert_5.clicked.connect(lambda: self.simulate_money_insert(5))
        self.btn_insert_10.clicked.connect(lambda: self.simulate_money_insert(10))
        self.btn_insert_20.clicked.connect(lambda: self.simulate_money_insert(20))
        self.btn_insert_50.clicked.connect(lambda: self.simulate_money_insert(50))
        self.btn_insert_100.clicked.connect(lambda: self.simulate_money_insert(100))
        self.btn_topup_confirm.clicked.connect(self.confirm_topup)
        self.btn_topup_cancel.clicked.connect(self.cancel_topup)

    def create_student_dashboard_page(self):
        self.student_dashboard_ui = QWidget()
        self.student_dashboard_ui.setStyleSheet("""
            QWidget {
                background-color: #111111;
                color: white;
                font-family: "Times New Roman";
            }
            QLabel {
                color: white;
                font-family: "Times New Roman";
            }
            QPushButton {
                background-color: #2b2b2b;
                color: white;
                font-family: "Times New Roman";
                font-size: 22px;
                font-weight: bold;
                border: 1px solid #3a3a3a;
                border-radius: 8px;
                padding: 10px;
            }
        """)

        layout = QVBoxLayout()
        layout.setContentsMargins(20, 18, 20, 16)
        layout.setSpacing(14)

        top_row = QHBoxLayout()
        top_row.setSpacing(10)

        self.lbl_student_greeting = QLabel("Hello, Student")
        self.lbl_student_greeting.setStyleSheet(
            'font-family: "Times New Roman"; font-size: 24px; font-weight: bold;'
        )
        top_row.addWidget(self.lbl_student_greeting)

        top_row.addStretch()

        self.lbl_student_balance = QLabel("Credits: ₱0.00")
        self.lbl_student_balance.setStyleSheet(
            'font-family: "Times New Roman"; font-size: 20px; font-weight: bold;'
        )
        top_row.addWidget(self.lbl_student_balance)

        layout.addLayout(top_row)

        self.lbl_student_info = QLabel("Student ID: - | Course: -")
        self.lbl_student_info.setStyleSheet(
            'font-family: "Times New Roman"; font-size: 16px;'
        )
        layout.addWidget(self.lbl_student_info)

        self.btn_student_topup = QPushButton("Top Up")
        self.btn_student_topup.setMinimumHeight(78)
        self.btn_student_topup.setStyleSheet("""
            background-color: #2b2b2b;
            color: white;
            font-family: "Times New Roman";
            font-size: 22px;
            font-weight: bold;
            border: 1px solid #3a3a3a;
            border-radius: 6px;
            padding: 10px;
        """)
        layout.addWidget(self.btn_student_topup)

        self.btn_student_print = QPushButton("Print")
        self.btn_student_print.setMinimumHeight(78)
        self.btn_student_print.setStyleSheet("""
            background-color: #2b2b2b;
            color: white;
            font-family: "Times New Roman";
            font-size: 22px;
            font-weight: bold;
            border: 1px solid #3a3a3a;
            border-radius: 6px;
            padding: 10px;
        """)
        layout.addWidget(self.btn_student_print)

        self.btn_student_photocopy = QPushButton("Photocopy")
        self.btn_student_photocopy.setMinimumHeight(78)
        self.btn_student_photocopy.setStyleSheet("""
            background-color: #2b2b2b;
            color: white;
            font-family: "Times New Roman";
            font-size: 22px;
            font-weight: bold;
            border: 1px solid #3a3a3a;
            border-radius: 6px;
            padding: 10px;
        """)
        layout.addWidget(self.btn_student_photocopy)

        self.btn_student_logout = QPushButton("Logout")
        self.btn_student_logout.setMinimumHeight(52)
        self.btn_student_logout.setStyleSheet("""
            background-color: #2b2b2b;
            color: white;
            font-family: "Times New Roman";
            font-size: 18px;
            font-weight: bold;
            border: 1px solid #3a3a3a;
            border-radius: 6px;
            padding: 8px;
        """)
        layout.addWidget(self.btn_student_logout)

        self.student_dashboard_ui.setLayout(layout)

        self.btn_student_topup.clicked.connect(self.open_topup_page)
        self.btn_student_print.clicked.connect(self.open_student_print_flow)
        self.btn_student_photocopy.clicked.connect(self.open_student_photocopy_flow)
        self.btn_student_logout.clicked.connect(self.logout_student)

    def create_admin_pages(self):
        self.admin_home_ui = QWidget()
        self.admin_home_ui.setStyleSheet("""
            QWidget {
                background-color: #111111;
                color: white;
                font-family: "Times New Roman";
            }
            QLabel {
                color: white;
                font-family: "Times New Roman";
            }
            QPushButton {
                background-color: #2b2b2b;
                color: white;
                font-family: "Times New Roman";
                font-weight: bold;
                border: 1px solid #3a3a3a;
                border-radius: 6px;
                padding: 10px;
            }
        """)

        home_layout = QVBoxLayout()
        home_layout.setContentsMargins(24, 18, 24, 16)
        home_layout.setSpacing(16)

        admin_title = QLabel("ADMIN DASHBOARD")
        admin_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        admin_title.setStyleSheet(
            'font-family: "Times New Roman"; font-size: 28px; font-weight: bold;'
        )
        home_layout.addWidget(admin_title)

        self.btn_wallet_manager = QPushButton("Wallet Manager")
        self.btn_wallet_manager.setMinimumHeight(92)
        self.btn_wallet_manager.setStyleSheet("""
            background-color: #2b2b2b;
            color: white;
            font-family: "Times New Roman";
            font-size: 22px;
            font-weight: bold;
            border: 1px solid #3a3a3a;
            border-radius: 6px;
            padding: 10px;
        """)
        home_layout.addWidget(self.btn_wallet_manager)

        self.btn_admin_settings = QPushButton("Admin Settings")
        self.btn_admin_settings.setMinimumHeight(92)
        self.btn_admin_settings.setStyleSheet("""
            background-color: #2b2b2b;
            color: white;
            font-family: "Times New Roman";
            font-size: 22px;
            font-weight: bold;
            border: 1px solid #3a3a3a;
            border-radius: 6px;
            padding: 10px;
        """)
        home_layout.addWidget(self.btn_admin_settings)

        self.btn_admin_home_back = QPushButton("Back to Home")
        self.btn_admin_home_back.setMinimumHeight(52)
        self.btn_admin_home_back.setStyleSheet("""
            background-color: #2b2b2b;
            color: white;
            font-family: "Times New Roman";
            font-size: 18px;
            font-weight: bold;
            border: 1px solid #3a3a3a;
            border-radius: 6px;
            padding: 8px;
        """)
        home_layout.addWidget(self.btn_admin_home_back)

        self.admin_home_ui.setLayout(home_layout)

        self.wallet_manager_ui = QWidget()
        wallet_layout = QVBoxLayout()
        wallet_layout.setContentsMargins(20, 15, 20, 15)
        wallet_layout.setSpacing(12)

        wallet_title = QLabel("WALLET MANAGER")
        wallet_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        wallet_title.setStyleSheet("font-size: 24px; font-weight: bold;")
        wallet_layout.addWidget(wallet_title)

        self.tbl_wallets = QTableWidget()
        self.tbl_wallets.setColumnCount(5)
        self.tbl_wallets.setHorizontalHeaderLabels(
            ["Wallet ID", "Name", "Student ID", "Course", "Balance"]
        )
        self.tbl_wallets.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.tbl_wallets.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.tbl_wallets.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.tbl_wallets.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )
        wallet_layout.addWidget(self.tbl_wallets)

        actions_row_1 = QHBoxLayout()
        self.btn_wallet_refresh = QPushButton("Refresh")
        self.btn_wallet_create = QPushButton("Create Wallet")
        self.btn_wallet_edit = QPushButton("Edit Wallet")
        self.btn_wallet_add_balance = QPushButton("Add Balance")
        actions_row_1.addWidget(self.btn_wallet_refresh)
        actions_row_1.addWidget(self.btn_wallet_create)
        actions_row_1.addWidget(self.btn_wallet_edit)
        actions_row_1.addWidget(self.btn_wallet_add_balance)
        wallet_layout.addLayout(actions_row_1)

        actions_row_2 = QHBoxLayout()
        self.btn_wallet_deduct_balance = QPushButton("Deduct Balance")
        self.btn_wallet_reset_pin = QPushButton("Reset Wallet PIN")
        self.btn_wallet_delete = QPushButton("Delete Wallet")
        self.btn_wallet_back = QPushButton("Back")
        actions_row_2.addWidget(self.btn_wallet_deduct_balance)
        actions_row_2.addWidget(self.btn_wallet_reset_pin)
        actions_row_2.addWidget(self.btn_wallet_delete)
        actions_row_2.addWidget(self.btn_wallet_back)
        wallet_layout.addLayout(actions_row_2)

        self.wallet_manager_ui.setLayout(wallet_layout)

        self.admin_settings_ui = QWidget()
        settings_layout = QVBoxLayout()
        settings_layout.setContentsMargins(30, 20, 30, 20)
        settings_layout.setSpacing(18)

        settings_title = QLabel("ADMIN SETTINGS")
        settings_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        settings_title.setStyleSheet("font-size: 24px; font-weight: bold;")
        settings_layout.addWidget(settings_title)

        self.btn_change_admin_pin = QPushButton("Change Admin PIN")
        self.btn_change_admin_pin.setMinimumHeight(80)
        self.btn_change_admin_pin.setStyleSheet("font-size: 20px; font-weight: bold;")
        settings_layout.addWidget(self.btn_change_admin_pin)

        self.btn_admin_logs = QPushButton("View System Logs")
        self.btn_admin_logs.setMinimumHeight(80)
        self.btn_admin_logs.setStyleSheet("font-size: 20px; font-weight: bold;")
        settings_layout.addWidget(self.btn_admin_logs)

        self.btn_shutdown_system = QPushButton("Shut Down System")
        self.btn_shutdown_system.setMinimumHeight(80)
        self.btn_shutdown_system.setStyleSheet(
            "font-size: 20px; font-weight: bold; background-color: #aa2222; color: white;"
        )
        settings_layout.addWidget(self.btn_shutdown_system)

        self.btn_admin_settings_back = QPushButton("Back")
        self.btn_admin_settings_back.setMinimumHeight(55)
        self.btn_admin_settings_back.setStyleSheet(
            "font-size: 18px; font-weight: bold;"
        )
        settings_layout.addWidget(self.btn_admin_settings_back)

        self.admin_settings_ui.setLayout(settings_layout)

        self.admin_logs_ui = QWidget()
        logs_layout = QVBoxLayout()
        logs_layout.setContentsMargins(20, 15, 20, 15)
        logs_layout.setSpacing(12)

        logs_title = QLabel("SYSTEM LOGS")
        logs_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        logs_title.setStyleSheet("font-size: 24px; font-weight: bold;")
        logs_layout.addWidget(logs_title)

        self.tbl_logs = QTableWidget()
        self.tbl_logs.setColumnCount(4)
        self.tbl_logs.setHorizontalHeaderLabels(
            ["Timestamp", "Event", "Description", "Details"]
        )
        self.tbl_logs.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.tbl_logs.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.tbl_logs.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.tbl_logs.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )
        logs_layout.addWidget(self.tbl_logs)

        logs_button_row = QHBoxLayout()
        self.btn_logs_refresh = QPushButton("Refresh Logs")
        self.btn_logs_back = QPushButton("Back")
        logs_button_row.addWidget(self.btn_logs_refresh)
        logs_button_row.addWidget(self.btn_logs_back)
        logs_layout.addLayout(logs_button_row)

        self.admin_logs_ui.setLayout(logs_layout)

        self.btn_wallet_manager.clicked.connect(self.open_wallet_manager)
        self.btn_admin_settings.clicked.connect(
            lambda: self.stack.setCurrentWidget(self.admin_settings_ui)
        )
        self.btn_admin_home_back.clicked.connect(
            lambda: self.stack.setCurrentWidget(self.home_ui)
        )

        self.btn_wallet_refresh.clicked.connect(self.load_wallets)
        self.btn_wallet_create.clicked.connect(self.handle_create_wallet)
        self.btn_wallet_edit.clicked.connect(self.handle_edit_wallet)
        self.btn_wallet_add_balance.clicked.connect(self.handle_add_balance)
        self.btn_wallet_deduct_balance.clicked.connect(self.handle_deduct_balance)
        self.btn_wallet_reset_pin.clicked.connect(self.handle_reset_wallet_pin)
        self.btn_wallet_delete.clicked.connect(self.handle_delete_wallet)
        self.btn_wallet_back.clicked.connect(
            lambda: self.stack.setCurrentWidget(self.admin_home_ui)
        )

        self.btn_change_admin_pin.clicked.connect(self.handle_change_admin_pin)
        self.btn_admin_logs.clicked.connect(self.open_admin_logs)
        self.btn_shutdown_system.clicked.connect(self.handle_system_shutdown)
        self.btn_admin_settings_back.clicked.connect(
            lambda: self.stack.setCurrentWidget(self.admin_home_ui)
        )
        self.btn_logs_refresh.clicked.connect(self.load_logs)
        self.btn_logs_back.clicked.connect(
            lambda: self.stack.setCurrentWidget(self.admin_settings_ui)
        )

    def log_event(self, event_type, description, details=""):
        try:
            add_log(event_type, description, details)
        except Exception as e:
            print(f"Log write failed: {e}")

    def load_logs(self):
        logs = get_recent_logs()
        self.tbl_logs.setRowCount(len(logs))

        for row_index, log_row in enumerate(logs):
            for col_index, value in enumerate(log_row):
                text_value = "" if value is None else str(value)
                self.tbl_logs.setItem(
                    row_index, col_index, QTableWidgetItem(text_value)
                )

    def open_admin_logs(self):
        self.load_logs()
        self.stack.setCurrentWidget(self.admin_logs_ui)

    def handle_system_shutdown(self):
        reply = QMessageBox.question(
            self,
            "Confirm Shutdown",
            "Shut down the system now?\n\nUse this before turning AVR power off.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )

        if reply != QMessageBox.StandardButton.Yes:
            return

        self.log_event(
            "SYSTEM_SHUTDOWN_REQUEST",
            "Shutdown requested from admin settings",
            "User confirmed shutdown dialog",
        )

        if os.name == "nt":
            QMessageBox.information(
                self,
                "Windows Dev Mode",
                "Shutdown command is skipped on Windows development mode.\nUse this button on the Raspberry Pi kiosk.",
            )
            return

        QMessageBox.information(
            self,
            "Shutting Down",
            "The system will now shut down safely.",
        )
        os.system("sudo shutdown -h now")

    def open_file_source_from_print(self):
        self.file_source_origin = "print"
        self.stack.setCurrentWidget(self.file_source_ui)

    def handle_legal_no(self):
        if self.student_session_active:
            self.stack.setCurrentWidget(self.student_dashboard_ui)
        else:
            self.stack.setCurrentWidget(self.home_ui)

    def handle_copy_notice_no(self):
        if self.student_session_active:
            self.stack.setCurrentWidget(self.student_dashboard_ui)
        else:
            self.stack.setCurrentWidget(self.home_ui)

    def handle_file_source_back(self):
        if self.file_source_origin == "print":
            self.stack.setCurrentWidget(self.legal_ui)
            return

        if self.student_session_active:
            self.stack.setCurrentWidget(self.student_dashboard_ui)
        else:
            self.stack.setCurrentWidget(self.home_ui)

    def handle_print_back(self):
        if self.student_session_active:
            self.stack.setCurrentWidget(self.student_dashboard_ui)
        else:
            self.stack.setCurrentWidget(self.service_ui)

    def handle_photocopy_back(self):
        if self.student_session_active:
            self.stack.setCurrentWidget(self.student_dashboard_ui)
        else:
            self.stack.setCurrentWidget(self.service_ui)

    def print_color_mode(self):
        self.print_color = True
        self.update_print_mode_styles()
        self.update_page_selection_cost()

    def print_bw_mode(self):
        self.print_color = False
        self.update_print_mode_styles()
        self.update_page_selection_cost()

    def update_print_cost(self):
        pass

    def copy_plus(self):
        self.copy_count += 1
        self.photocopy_ui.label_count.setText(str(self.copy_count))
        self.update_copy_cost()

    def copy_minus(self):
        if self.copy_count > 1:
            self.copy_count -= 1
        self.photocopy_ui.label_count.setText(str(self.copy_count))
        self.update_copy_cost()

    def copy_bw_mode(self):
        self.copy_color = False
        self.update_copy_mode_styles()
        self.update_copy_cost()

    def update_copy_mode_styles(self):
        self.photocopy_ui.btn_bw_copy.setStyleSheet(
            "font-size: 20px; font-weight: bold; "
            "background-color: #616161; color: white; "
            "border: 3px solid #eeeeee;"
        )

    def update_copy_cost(self):
        price = 2
        total = price * self.copy_count
        self.photocopy_ui.label_cost.setText(f"Total Cost: ₱{total:.2f}")

    def start_photocopy(self):
        price_per_page = 2
        total_cost = self.copy_count * price_per_page
        copy_type = "Black & White"

        self.current_selected_print_pages = self.copy_count
        self.current_print_total_cost = float(total_cost)
        self.current_print_type_label = copy_type
        self.current_service_type = "photocopy"
        self.current_job_label = f"{self.copy_count} page(s) photocopy"

        self.job_summary_ui.label_bw.setText("Job: Photocopy")
        self.job_summary_ui.label_color.setText("Copy Type: Black & White")
        self.job_summary_ui.label_paper.setText(f"Copies: {self.copy_count}")
        self.job_summary_ui.label_total.setText(f"Total Cost: ₱{total_cost:.2f}")

        self.stack.setCurrentWidget(self.job_summary_ui)

    def scan_usb_files(self):
        self.usb_thread = USBScanThread()
        self.usb_thread.scan_complete.connect(self.populate_file_list)
        self.usb_thread.start()

    def populate_file_list(self, files):
        self.file_list_ui.file_list.clear()

        if not files and self.dev_dummy_files_enabled:
            files = [
                "__DUMMY__/sample_thesis.pdf",
                "__DUMMY__/report_final.docx",
                "__DUMMY__/reviewer_notes.pdf",
            ]

        for file_path in files:
            self.file_list_ui.file_list.addItem(os.path.basename(file_path))

        self.usb_files = files
        self.stack.setCurrentWidget(self.file_list_ui)

    def file_selected(self, item):
        index = self.file_list_ui.file_list.row(item)
        file_path = self.usb_files[index]

        self.file_source_origin = ""
        self.selected_file_path = file_path
        self.selected_file_name = os.path.basename(file_path)

        if file_path.startswith("__DUMMY__/"):
            if file_path.endswith("sample_thesis.pdf"):
                self.selected_total_pages = 12
            elif file_path.endswith("report_final.docx"):
                self.selected_total_pages = 8
            else:
                self.selected_total_pages = 5

            self.open_page_selection()
            return

        self.intake_thread = IntakeThread(file_path, "Legal")
        self.intake_thread.finished.connect(self.prepare_page_selection_from_intake)
        self.intake_thread.start()

    def prepare_page_selection_from_intake(self, data):
        self.selected_file_path = data["file_path"]
        self.selected_file_name = os.path.basename(data["file_path"])
        self.selected_total_pages = data["bw_pages"] + data["color_pages"]
        self.open_page_selection()

    def open_keypad_dialog(
        self,
        title,
        initial_text="",
        password_mode=False,
        allowed_keys=None,
        max_length=None,
    ):
        if allowed_keys is None:
            allowed_keys = ["1", "2", "3", "4", "5", "6", "7", "8", "9", "0"]

        dialog = QDialog(self)
        dialog.setWindowTitle(title)
        dialog.setModal(True)
        dialog.setFixedSize(420, 360)

        layout = QVBoxLayout()
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        label = QLabel(title)
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        label.setStyleSheet("font-size: 22px; font-weight: bold;")
        layout.addWidget(label)

        display = QLineEdit()
        display.setReadOnly(True)
        display.setAlignment(Qt.AlignmentFlag.AlignCenter)
        display.setText(initial_text)
        display.setStyleSheet("font-size: 24px; padding: 10px;")
        if password_mode:
            display.setEchoMode(QLineEdit.EchoMode.Password)
        layout.addWidget(display)

        grid = QGridLayout()
        grid.setSpacing(8)

        keypad_order = [
            "1", "2", "3",
            "4", "5", "6",
            "7", "8", "9",
        ]

        for index, key in enumerate(keypad_order):
            button = QPushButton(key)
            button.setMinimumHeight(55)
            button.setStyleSheet("font-size: 22px; font-weight: bold;")
            row = index // 3
            col = index % 3
            grid.addWidget(button, row, col)

            def make_append_handler(value):
                return lambda: append_key(value)

            button.clicked.connect(make_append_handler(key))

        bottom_keys = []
        if "," in allowed_keys:
            bottom_keys.append(",")
        else:
            bottom_keys.append("Clear")

        bottom_keys.append("0")

        if "-" in allowed_keys:
            bottom_keys.append("-")
        else:
            bottom_keys.append("Back")

        for col, key in enumerate(bottom_keys):
            button = QPushButton(key)
            button.setMinimumHeight(55)
            button.setStyleSheet("font-size: 22px; font-weight: bold;")
            grid.addWidget(button, 3, col)

            if key == "Clear":
                button.clicked.connect(lambda: display.clear())
            elif key == "Back":
                button.clicked.connect(lambda: display.setText(display.text()[:-1]))
            else:
                def make_append_handler(value):
                    return lambda: append_key(value)

                button.clicked.connect(make_append_handler(key))

        layout.addLayout(grid)

        action_row = QHBoxLayout()

        btn_cancel = QPushButton("Cancel")
        btn_cancel.setMinimumHeight(50)
        btn_cancel.setStyleSheet("font-size: 20px; font-weight: bold; background-color: #c62828; color: white;")

        btn_clear = QPushButton("Clear")
        btn_clear.setMinimumHeight(50)
        btn_clear.setStyleSheet("font-size: 20px; font-weight: bold;")

        btn_ok = QPushButton("OK")
        btn_ok.setMinimumHeight(50)
        btn_ok.setStyleSheet("font-size: 20px; font-weight: bold; background-color: #2e7d32; color: white;")

        action_row.addWidget(btn_cancel)
        action_row.addWidget(btn_clear)
        action_row.addWidget(btn_ok)
        layout.addLayout(action_row)

        dialog.setLayout(layout)

        def append_key(value):
            if value not in allowed_keys:
                return

            if max_length is not None and len(display.text()) >= max_length:
                return

            display.setText(display.text() + value)

        btn_cancel.clicked.connect(dialog.reject)
        btn_clear.clicked.connect(lambda: display.clear())
        btn_ok.clicked.connect(dialog.accept)

        if dialog.exec() == QDialog.DialogCode.Accepted:
            return display.text(), True

        return initial_text, False

    def open_custom_pages_keypad(self, event):
        text, ok = self.open_keypad_dialog(
            "Enter Custom Pages",
            initial_text=self.input_custom_pages_select.text(),
            password_mode=False,
            allowed_keys=["1", "2", "3", "4", "5", "6", "7", "8", "9", "0", ",", "-"],
            max_length=30,
        )

        if ok:
            self.input_custom_pages_select.setText(text)

    def open_keyboard_dialog(
        self,
        title,
        initial_text="",
        max_length=None,
    ):
        dialog = QDialog(self)
        dialog.setWindowTitle(title)
        dialog.setModal(True)
        dialog.setFixedSize(760, 420)

        layout = QVBoxLayout()
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(10)

        label = QLabel(title)
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        label.setStyleSheet("font-size: 20px; font-weight: bold;")
        layout.addWidget(label)

        display = QLineEdit()
        display.setReadOnly(True)
        display.setText(initial_text)
        display.setStyleSheet("font-size: 22px; padding: 10px;")
        layout.addWidget(display)

        keyboard_rows = [
            ["1", "2", "3", "4", "5", "6", "7", "8", "9", "0"],
            ["Q", "W", "E", "R", "T", "Y", "U", "I", "O", "P"],
            ["A", "S", "D", "F", "G", "H", "J", "K", "L"],
            ["Z", "X", "C", "V", "B", "N", "M"],
        ]

        def append_text(value):
            if max_length is not None and len(display.text()) >= max_length:
                return
            display.setText(display.text() + value)

        for row_keys in keyboard_rows:
            row_layout = QHBoxLayout()
            row_layout.setSpacing(6)

            for key in row_keys:
                button = QPushButton(key)
                button.setMinimumHeight(44)
                button.setStyleSheet("font-size: 18px; font-weight: bold;")
                button.clicked.connect(lambda checked=False, value=key: append_text(value))
                row_layout.addWidget(button)

            layout.addLayout(row_layout)

        control_row = QHBoxLayout()
        control_row.setSpacing(6)

        btn_space = QPushButton("Space")
        btn_space.setMinimumHeight(48)
        btn_space.setStyleSheet("font-size: 18px; font-weight: bold;")
        btn_space.clicked.connect(lambda: append_text(" "))

        btn_back = QPushButton("Backspace")
        btn_back.setMinimumHeight(48)
        btn_back.setStyleSheet("font-size: 18px; font-weight: bold;")
        btn_back.clicked.connect(lambda: display.setText(display.text()[:-1]))

        btn_clear = QPushButton("Clear")
        btn_clear.setMinimumHeight(48)
        btn_clear.setStyleSheet("font-size: 18px; font-weight: bold;")
        btn_clear.clicked.connect(lambda: display.clear())

        control_row.addWidget(btn_space, 2)
        control_row.addWidget(btn_back, 1)
        control_row.addWidget(btn_clear, 1)
        layout.addLayout(control_row)

        action_row = QHBoxLayout()

        btn_cancel = QPushButton("Cancel")
        btn_cancel.setMinimumHeight(50)
        btn_cancel.setStyleSheet("font-size: 18px; font-weight: bold; background-color: #c62828; color: white;")

        btn_ok = QPushButton("OK")
        btn_ok.setMinimumHeight(50)
        btn_ok.setStyleSheet("font-size: 18px; font-weight: bold; background-color: #2e7d32; color: white;")

        action_row.addWidget(btn_cancel)
        action_row.addWidget(btn_ok)
        layout.addLayout(action_row)

        dialog.setLayout(layout)

        btn_cancel.clicked.connect(dialog.reject)
        btn_ok.clicked.connect(dialog.accept)

        if dialog.exec() == QDialog.DialogCode.Accepted:
            return display.text(), True

        return initial_text, False

    def handle_custom_pages_text_changed(self):
        text = self.input_custom_pages_select.text().strip()

        if text:
            self.radio_custom_pages_select.setChecked(True)

        self.update_page_selection_cost()

    def open_page_selection(self):
        self.radio_all_pages.setChecked(True)
        self.input_custom_pages_select.clear()
        self.lbl_selected_filename.setText(f"File: {self.selected_file_name}")
        self.lbl_selected_total_pages.setText(
            f"Total Pages Available: {self.selected_total_pages}"
        )
        self.update_page_selection_cost()
        self.stack.setCurrentWidget(self.page_selection_ui)

    def get_selected_page_count(self):
        if self.selected_total_pages <= 0:
            return 0

        if self.radio_all_pages.isChecked():
            return self.selected_total_pages

        text = self.input_custom_pages_select.text().strip()
        if not text:
            return 0

        selected_pages = set()
        parts = [part.strip() for part in text.split(",") if part.strip()]

        for part in parts:
            if "-" in part:
                try:
                    start, end = part.split("-")
                    start = int(start.strip())
                    end = int(end.strip())

                    if start <= 0 or end <= 0:
                        return 0

                    if end < start:
                        return 0

                    if end > self.selected_total_pages:
                        return 0

                    for page in range(start, end + 1):
                        selected_pages.add(page)
                except Exception:
                    return 0
            else:
                try:
                    page = int(part)

                    if page <= 0 or page > self.selected_total_pages:
                        return 0

                    selected_pages.add(page)
                except Exception:
                    return 0

        return len(selected_pages)

    def update_page_selection_cost(self):
        selected_pages = self.get_selected_page_count()
        price_per_page = 4 if self.print_color else 2
        total_cost = selected_pages * price_per_page
        self.lbl_page_selection_cost.setText(f"Estimated Cost: ₱{total_cost:.2f}")

    def handle_page_selection_back(self):
        self.stack.setCurrentWidget(self.file_list_ui)

    def handle_job_summary_cancel(self):
        self.stack.setCurrentWidget(self.page_selection_ui)

    def continue_from_page_selection(self):
        selected_pages = self.get_selected_page_count()

        if selected_pages <= 0:
            QMessageBox.warning(
                self,
                "Invalid Page Selection",
                "Please choose All Pages or enter a valid custom page range.",
            )
            return

        self.current_selected_print_pages = selected_pages

        price_per_page = 4 if self.print_color else 2
        total_cost = selected_pages * price_per_page
        print_type = "Colored" if self.print_color else "Black & White"

        self.current_print_total_cost = float(total_cost)
        self.current_print_type_label = print_type
        self.current_service_type = "print"
        self.current_job_label = self.selected_file_name

        self.job_summary_ui.label_bw.setText(f"File: {self.selected_file_name}")
        self.job_summary_ui.label_color.setText(f"Print Type: {print_type}")
        self.job_summary_ui.label_paper.setText(f"Pages to Print: {selected_pages}")
        self.job_summary_ui.label_total.setText(f"Total Cost: ₱{total_cost:.2f}")
        self.stack.setCurrentWidget(self.job_summary_ui)

    def open_payment_page(self):
        self.payment_ui.input_wallet.clear()
        self.payment_ui.input_cash.clear()
        self.inserted_cash_amount = 0.0

        if self.student_session_active:
            self.payment_ui.radio_wallet.setChecked(True)
            self.payment_ui.label_wallet.setText(
                f"Logged-in Wallet ID: {self.logged_in_wallet_id}"
            )
            self.success_ui.btn_home.setText("Back to Dashboard")
        else:
            self.payment_ui.radio_cash.setChecked(True)
            self.payment_ui.label_wallet.setText("Enter Student ID")
            self.success_ui.btn_home.setText("Back to Home")

        self.update_payment_mode_ui()
        self.stack.setCurrentWidget(self.payment_ui)

    def update_payment_mode_ui(self):
        use_wallet = self.payment_ui.radio_wallet.isChecked()

        self.payment_ui.label_wallet.setVisible(use_wallet)
        self.payment_ui.input_wallet.setVisible(use_wallet)

        self.payment_ui.label_cash.setVisible(not use_wallet)
        self.payment_ui.input_cash.setVisible(not use_wallet)

    def handle_payment_back(self):
        self.stack.setCurrentWidget(self.job_summary_ui)

    def handle_print_payment(self):
        if self.current_print_total_cost <= 0:
            QMessageBox.warning(
                self,
                "No Print Cost",
                "Print total is not ready yet.",
            )
            return

        if self.payment_ui.radio_wallet.isChecked():
            self.process_wallet_payment()
        elif self.payment_ui.radio_cash.isChecked():
            self.process_cash_payment()
        else:
            QMessageBox.warning(
                self,
                "Select Payment Method",
                "Please choose Wallet or Cash.",
            )

    def process_wallet_payment(self):
        total_cost = self.current_print_total_cost

        if self.student_session_active:
            if self.logged_in_balance < total_cost:
                QMessageBox.warning(
                    self,
                    "Insufficient Balance",
                    f"Your wallet balance is only ₱{self.logged_in_balance:.2f}.",
                )
                return

            self.pending_wallet_deduction = float(total_cost)
            self.pending_wallet_id = self.logged_in_wallet_id
            self.pending_wallet_is_logged_in_user = True

            self.current_print_payment_method = "Wallet"
            self.current_print_change = 0.0
            self.start_processing_screen()
            return
        student_id_text = self.payment_ui.input_wallet.text().strip()

        if not student_id_text:
            QMessageBox.warning(
                self,
                "Missing Student ID",
                "Please enter a valid Student ID.",
            )
            return

        wallet = get_wallet_by_student_id(student_id_text)

        if not wallet:
            QMessageBox.warning(
                self,
                "Wallet Not Found",
                "No wallet matches that Student ID.",
            )
            return

        wallet_id, name, student_id, course, balance, pin = wallet
        wallet_balance = float(balance)

        if wallet_balance < total_cost:
            QMessageBox.warning(
                self,
                "Insufficient Balance",
                f"Wallet balance is only ₱{wallet_balance:.2f}.",
            )
            return

        self.pending_wallet_deduction = float(total_cost)
        self.pending_wallet_id = wallet_id
        self.pending_wallet_is_logged_in_user = False

        self.current_print_payment_method = "Wallet"
        self.current_print_change = 0.0
        self.start_processing_screen()

    def process_cash_payment(self):
        total_cost = self.current_print_total_cost

        if self.inserted_cash_amount > 0:
            inserted_amount = float(self.inserted_cash_amount)
        else:
            cash_text = self.payment_ui.input_cash.text().strip()

            if not cash_text:
                QMessageBox.warning(
                    self,
                    "No Cash Entered",
                    "Please insert money through the acceptor or enter a test amount.",
                )
                return

            try:
                inserted_amount = float(cash_text)
            except ValueError:
                QMessageBox.warning(
                    self,
                    "Invalid Amount",
                    "Cash amount must be a valid number.",
                )
                return

        if inserted_amount < total_cost:
            QMessageBox.warning(
                self,
                "Insufficient Cash",
                f"Inserted cash must be at least ₱{total_cost:.2f}.",
            )
            return

        self.current_print_payment_method = "Cash"
        self.current_print_change = inserted_amount - total_cost
        self.start_processing_screen()

    def start_processing_screen(self):
        if self.current_service_type == "photocopy":
            self.processing_ui.label_status.setText(
                "Payment accepted.\nPreparing your photocopy job..."
            )
        else:
            self.processing_ui.label_status.setText(
                "Payment accepted.\nPreparing your print job..."
            )

        self.stack.setCurrentWidget(self.processing_ui)
        QTimer.singleShot(1500, self.complete_print_job)

    def complete_print_job(self):
        if self.current_print_payment_method == "Wallet":
            if self.pending_wallet_id is not None and self.pending_wallet_deduction > 0:
                wallet = get_wallet_by_id(self.pending_wallet_id)

                if wallet:
                    wallet_balance = float(wallet[4])
                    new_balance = wallet_balance - self.pending_wallet_deduction
                    update_wallet_balance(self.pending_wallet_id, new_balance)

                    if self.pending_wallet_is_logged_in_user:
                        self.logged_in_balance = new_balance
                        self.update_student_dashboard()
        if self.current_service_type == "photocopy":
            summary_text = (
                f"Job: Photocopy\n"
                f"Copy Type: {self.current_print_type_label}\n"
                f"Copies: {self.current_selected_print_pages}\n"
                f"Amount Paid: ₱{self.current_print_total_cost:.2f}\n"
                f"Payment Method: {self.current_print_payment_method}"
            )
        else:
            summary_text = (
                f"File: {self.current_job_label}\n"
                f"Print Type: {self.current_print_type_label}\n"
                f"Pages Printed: {self.current_selected_print_pages}\n"
                f"Amount Paid: ₱{self.current_print_total_cost:.2f}\n"
                f"Payment Method: {self.current_print_payment_method}"
            )

        if self.current_print_payment_method == "Cash":
            summary_text += f"\nChange: ₱{self.current_print_change:.2f}"

        self.success_ui.label_summary.setText(summary_text)
        self.stack.setCurrentWidget(self.success_ui)

    def finish_print_job(self):
        self.selected_file_path = ""
        self.selected_file_name = ""
        self.selected_total_pages = 0
        self.current_selected_print_pages = 0
        self.current_print_total_cost = 0.0
        self.current_print_type_label = ""
        self.current_print_payment_method = ""
        self.current_print_change = 0.0
        self.current_service_type = ""
        self.current_job_label = ""
        self.pending_wallet_deduction = 0.0
        self.pending_wallet_id = None
        self.pending_wallet_is_logged_in_user = False

        self.payment_ui.input_wallet.clear()
        self.payment_ui.input_cash.clear()
        self.processing_ui.label_status.setText("Please wait...")
        self.success_ui.label_summary.setText("Summary")

        if self.student_session_active:
            self.stack.setCurrentWidget(self.student_dashboard_ui)
        else:
            self.stack.setCurrentWidget(self.home_ui)

    def v1_clicked(self, event):
        self.admin_clicks += 1

        if self.admin_clicks < 5:
            return

        self.admin_clicks = 0

        admin_pin, ok = self.open_keypad_dialog(
            "Enter 6-digit Admin PIN",
            initial_text="",
            password_mode=True,
            allowed_keys=["1", "2", "3", "4", "5", "6", "7", "8", "9", "0"],
            max_length=6,
        )

        if not ok:
            return

        if verify_admin_pin(admin_pin.strip()):
            self.stack.setCurrentWidget(self.admin_home_ui)
        else:
            QMessageBox.warning(self, "Access Denied", "Incorrect admin PIN.")

    def open_wallet_manager(self):
        self.load_wallets()
        self.stack.setCurrentWidget(self.wallet_manager_ui)

    def load_wallets(self):
        wallets = get_all_wallets()
        self.tbl_wallets.setRowCount(len(wallets))

        for row_index, wallet in enumerate(wallets):
            for col_index, value in enumerate(wallet):
                if col_index == 4:
                    display_value = f"₱{float(value):.2f}"
                else:
                    display_value = str(value)

                self.tbl_wallets.setItem(
                    row_index, col_index, QTableWidgetItem(display_value)
                )

    def get_selected_wallet_id(self):
        current_row = self.tbl_wallets.currentRow()

        if current_row < 0:
            QMessageBox.warning(
                self, "No Wallet Selected", "Please select a wallet first."
            )
            return None

        item = self.tbl_wallets.item(current_row, 0)

        if item is None:
            QMessageBox.warning(
                self, "Selection Error", "Selected wallet could not be read."
            )
            return None

        return int(item.text())

    def handle_create_wallet(self):
        name, ok = self.open_keyboard_dialog(
            "Enter student name",
            initial_text="",
            max_length=50,
        )
        if not ok or not name.strip():
            return

        student_id, ok = self.open_keyboard_dialog(
            "Enter student ID",
            initial_text="",
            max_length=20,
        )
        if not ok or not student_id.strip():
            return

        course, ok = self.open_keyboard_dialog(
            "Enter course",
            initial_text="",
            max_length=30,
        )
        if not ok or not course.strip():
            return

        balance_text, ok = self.open_keypad_dialog(
            "Enter starting balance",
            initial_text="0",
            password_mode=False,
            allowed_keys=["1", "2", "3", "4", "5", "6", "7", "8", "9", "0"],
            max_length=6,
        )
        if not ok:
            return

        balance_text = balance_text.strip()
        if not balance_text:
            return

        balance = float(balance_text)

        result = create_wallet(
            name.strip(),
            student_id.strip(),
            course.strip(),
            balance,
        )

        if result == "success":
            self.load_wallets()
            QMessageBox.information(self, "Success", "Wallet created successfully.")
        else:
            QMessageBox.warning(
                self, "Duplicate Student ID", "That student ID already exists."
            )

    def handle_edit_wallet(self):
        wallet_id = self.get_selected_wallet_id()
        if wallet_id is None:
            return

        wallet = get_wallet_by_id(wallet_id)
        if not wallet:
            QMessageBox.warning(self, "Error", "Wallet not found.")
            return

        _, current_name, current_student_id, current_course, _, _ = wallet

        name, ok = self.open_keyboard_dialog(
            "Edit student name",
            initial_text=current_name,
            max_length=50,
        )
        if not ok or not name.strip():
            return

        student_id, ok = self.open_keyboard_dialog(
            "Edit student ID",
            initial_text=current_student_id,
            max_length=20,
        )
        if not ok or not student_id.strip():
            return

        course, ok = self.open_keyboard_dialog(
            "Edit course",
            initial_text=current_course,
            max_length=30,
        )
        if not ok or not course.strip():
            return

        result = update_wallet_info(
            wallet_id,
            name.strip(),
            student_id.strip(),
            course.strip(),
        )

        if result == "success":
            self.load_wallets()
            QMessageBox.information(self, "Success", "Wallet updated successfully.")
        else:
            QMessageBox.warning(
                self, "Duplicate Student ID", "That student ID already exists."
            )

    def handle_add_balance(self):
        wallet_id = self.get_selected_wallet_id()
        if wallet_id is None:
            return

        text, ok = self.open_keypad_dialog(
            "Enter amount to add",
            initial_text="",
            password_mode=False,
            allowed_keys=["1", "2", "3", "4", "5", "6", "7", "8", "9", "0"],
            max_length=6,
        )

        if not ok:
            return

        text = text.strip()

        if not text:
            return

        amount = float(text)

        if amount <= 0:
            return

        add_balance(wallet_id, amount)
        self.load_wallets()
        QMessageBox.information(self, "Success", "Balance added successfully.")

    def handle_deduct_balance(self):
        wallet_id = self.get_selected_wallet_id()
        if wallet_id is None:
            return

        text, ok = self.open_keypad_dialog(
            "Enter amount to deduct",
            initial_text="",
            password_mode=False,
            allowed_keys=["1", "2", "3", "4", "5", "6", "7", "8", "9", "0"],
            max_length=6,
        )

        if not ok:
            return

        text = text.strip()

        if not text:
            return

        amount = float(text)

        if amount <= 0:
            return

        result = deduct_balance(wallet_id, amount)

        if result == "success":
            self.load_wallets()
            QMessageBox.information(self, "Success", "Balance deducted successfully.")
        elif result == "insufficient":
            QMessageBox.warning(
                self, "Insufficient Balance", "Wallet balance is not enough."
            )
        else:
            QMessageBox.warning(self, "Error", "Wallet not found.")

    def handle_reset_wallet_pin(self):
        wallet_id = self.get_selected_wallet_id()
        if wallet_id is None:
            return

        confirm = QMessageBox.question(
            self,
            "Reset Wallet PIN",
            "Reset this wallet PIN? The student will create a new PIN on next login.",
        )

        if confirm != QMessageBox.StandardButton.Yes:
            return

        reset_wallet_pin(wallet_id)
        QMessageBox.information(self, "Success", "Wallet PIN reset successfully.")

    def handle_delete_wallet(self):
        wallet_id = self.get_selected_wallet_id()
        if wallet_id is None:
            return

        confirm = QMessageBox.question(
            self,
            "Delete Wallet",
            "Delete this wallet permanently?",
        )

        if confirm != QMessageBox.StandardButton.Yes:
            return

        delete_wallet(wallet_id)
        self.load_wallets()
        QMessageBox.information(self, "Success", "Wallet deleted successfully.")

    def show_wallet_login_options(self):
        choice, ok = QInputDialog.getItem(
            self,
            "Wallet Login",
            "Choose login method:",
            ["Scan QR", "Manual Login"],
            0,
            False,
        )

        if not ok:
            return

        if choice == "Scan QR":
            self.stack.setCurrentWidget(self.wallet_scan_ui)
        else:
            self.handle_manual_login()

    def handle_student_registration(self):
        name = self.register_ui.input_name.text().strip()
        course = self.register_ui.input_course.text().strip()
        student_id = self.register_ui.input_student.text().strip()

        if not name or not course or not student_id:
            QMessageBox.warning(self, "Incomplete Input", "Please complete all fields.")
            return

        pin, ok = self.open_keypad_dialog(
     "Create 4-digit Wallet PIN",
        initial_text="",
        password_mode=True,
        allowed_keys=["1","2","3","4","5","6","7","8","9","0"],
        max_length=4,
            )

        if not ok:
            return

        pin = pin.strip()

        if not pin.isdigit() or len(pin) != 4:
            QMessageBox.warning(self, "Invalid PIN", "PIN must be exactly 4 digits.")
            return

        confirm_pin, ok = self.open_keypad_dialog(
            "Confirm 4-digit Wallet PIN",
            initial_text="",
            password_mode=True,
            allowed_keys=["1", "2", "3", "4", "5", "6", "7", "8", "9", "0"],
            max_length=4,
        )
        if not ok:
            return

        confirm_pin = confirm_pin.strip()

        if pin != confirm_pin:
            QMessageBox.warning(self, "PIN Mismatch", "PINs do not match.")
            return

        result = create_wallet(
            name=name,
            student_id=student_id,
            course=course,
            balance=0,
            pin=pin,
        )

        if result == "exists":
            QMessageBox.warning(
                self,
                "Duplicate Student ID",
                "A wallet with that Student ID already exists.",
            )
            return

        QMessageBox.information(
            self,
            "Registration Successful",
            "Wallet created successfully. You can now log in.",
        )

        self.register_ui.input_name.clear()
        self.register_ui.input_course.clear()
        self.register_ui.input_student.clear()

        self.stack.setCurrentWidget(self.wallet_menu_ui)

    def handle_manual_login(self):
        student_id, ok = self.open_keypad_dialog(
            "Enter Student ID",
            initial_text="",
            password_mode=False,
            allowed_keys=["1", "2", "3", "4", "5", "6", "7", "8", "9", "0"],
            max_length=20,
        )
        if not ok:
            return

        student_id = student_id.strip()

        if not student_id:
            QMessageBox.warning(self, "Missing Student ID", "Please enter Student ID.")
            return

        wallet = get_wallet_by_student_id(student_id)

        if not wallet:
            QMessageBox.warning(self, "Wallet Not Found", "No wallet matches that Student ID.")
            return

        wallet_id, name, student_id, course, balance, pin = wallet

        if pin is None or str(pin).strip() == "":
            self.handle_first_time_pin_setup(student_id, name)
            return

        entered_pin, ok = self.open_keypad_dialog(
            "Enter 4-digit Wallet PIN",
            initial_text="",
            password_mode=True,
            allowed_keys=["1", "2", "3", "4", "5", "6", "7", "8", "9", "0"],
            max_length=4,
        )
        if not ok:
            return

        entered_pin = entered_pin.strip()

        if not entered_pin:
            QMessageBox.warning(self, "Missing PIN", "Please enter your PIN.")
            return

        result = verify_wallet_pin(student_id, entered_pin)

        if result == "success":
            self.logged_in_wallet_id = wallet_id
            self.logged_in_name = name
            self.logged_in_student_id = student_id
            self.logged_in_course = course
            self.logged_in_balance = float(balance)
            self.student_session_active = True

            self.update_student_dashboard()

            QMessageBox.information(
                self,
                "Login Successful",
                f"Welcome, {name}.",
            )
            self.stack.setCurrentWidget(self.student_dashboard_ui)
        elif result == "no_pin":
            self.handle_first_time_pin_setup(student_id, name)
        elif result == "invalid":
            QMessageBox.warning(self, "Invalid PIN", "Incorrect wallet PIN.")
        else:
            QMessageBox.warning(self, "Wallet Not Found", "No wallet matches that Student ID.")

    def handle_first_time_pin_setup(self, student_id, name):
        pin, ok = self.open_keypad_dialog(
            f"{name}, create your 4-digit PIN:",
            initial_text="",
            password_mode=True,
            allowed_keys=["1", "2", "3", "4", "5", "6", "7", "8", "9", "0"],
            max_length=4,
        )
        if not ok:
            return

        pin = pin.strip()

        if not pin.isdigit() or len(pin) != 4:
            QMessageBox.warning(self, "Invalid PIN", "PIN must be exactly 4 digits.")
            return

        confirm_pin, ok = self.open_keypad_dialog(
            "Confirm your 4-digit PIN:",
            initial_text="",
            password_mode=True,
            allowed_keys=["1", "2", "3", "4", "5", "6", "7", "8", "9", "0"],
            max_length=4,
        )
        if not ok:
            return

        confirm_pin = confirm_pin.strip()

        if pin != confirm_pin:
            QMessageBox.warning(self, "PIN Mismatch", "PINs do not match.")
            return

        set_wallet_pin(student_id, pin)

        QMessageBox.information(
            self,
            "PIN Created",
            "Your wallet PIN has been created. You can now log in.",
        )

    def open_topup_page(self):
        self.topup_target_amount = 0.0
        self.topup_inserted_amount = 0.0
        self.topup_accepted_amount = 0.0
        self.topup_change_due = 0.0
        self.topup_is_closing = False
        self.topup_is_finalized = False
        self.update_topup_labels()
        self.stack.setCurrentWidget(self.topup_ui)

    def update_topup_labels(self):
        self.lbl_topup_current_balance.setText(
            f"Current Balance: ₱{self.logged_in_balance:.2f}"
        )
        self.lbl_topup_target.setText(
            f"Target Amount: ₱{self.topup_target_amount:.2f}"
        )
        self.lbl_topup_inserted.setText(
            f"Inserted Amount: ₱{self.topup_inserted_amount:.2f}"
        )
        self.lbl_topup_accepted.setText(
            f"Accepted Amount: ₱{self.topup_accepted_amount:.2f}"
        )
        self.lbl_topup_change_due.setText(
            f"Change Due: ₱{self.topup_change_due:.2f}"
        )

        remaining = self.topup_target_amount - self.topup_inserted_amount
        if remaining < 0:
            remaining = 0.0

        self.lbl_topup_remaining.setText(f"Remaining: ₱{remaining:.2f}")

        if self.topup_is_finalized:
            self.lbl_topup_status.setText("Status: Finalized")
        elif self.topup_is_closing:
            self.lbl_topup_status.setText("Status: Closing...")
        else:
            self.lbl_topup_status.setText("Status: Accepting")

    def set_topup_target_amount(self):
        text, ok = self.open_keypad_dialog(
            "Enter Target Amount",
            initial_text="",
            password_mode=False,
            allowed_keys=["1", "2", "3", "4", "5", "6", "7", "8", "9", "0"],
            max_length=6,
        )

        if not ok:
            return

        text = text.strip()

        if not text:
            return

        amount = float(text)

        if amount <= 0:
            QMessageBox.warning(self, "Invalid Amount", "Please enter a valid target amount.")
            return

        self.topup_target_amount = amount
        self.topup_inserted_amount = 0.0
        self.topup_accepted_amount = 0.0
        self.topup_change_due = 0.0
        self.topup_is_closing = False
        self.topup_is_finalized = False
        self.update_topup_labels()

    def simulate_money_insert(self, amount):
        if self.topup_target_amount <= 0:
            QMessageBox.warning(
                self,
                "No Target Amount",
                "Please set a target amount first.",
            )
            return

        if self.topup_is_closing or self.topup_is_finalized:
            QMessageBox.information(
                self,
                "Top Up Closing",
                "The acceptors are already closing or finalized.",
            )
            return

        self.topup_inserted_amount += float(amount)
        self.update_topup_labels()

        if self.topup_inserted_amount >= self.topup_target_amount:
            self.topup_is_closing = True
            self.update_topup_labels()
            QTimer.singleShot(100, self.finalize_topup_session)

    def finalize_topup_session(self):
        if self.topup_is_finalized:
            return

        self.topup_is_closing = False
        self.topup_is_finalized = True

        if self.topup_inserted_amount >= self.topup_target_amount:
            self.topup_accepted_amount = float(self.topup_target_amount)
            self.topup_change_due = float(self.topup_inserted_amount - self.topup_target_amount)
        else:
            self.topup_accepted_amount = float(self.topup_inserted_amount)
            self.topup_change_due = 0.0

        self.update_topup_labels()

    def confirm_topup(self):
        if self.topup_target_amount <= 0:
            QMessageBox.warning(
                self,
                "No Target Amount",
                "Please set a target amount first.",
            )
            return

        if self.topup_inserted_amount <= 0:
            QMessageBox.warning(
                self,
                "No Money Inserted",
                "No amount has been inserted yet.",
            )
            return

        if not self.topup_is_finalized:
            QMessageBox.warning(
                self,
                "Not Finalized",
                "Please wait for the top-up session to finalize.",
            )
            return

        if self.topup_accepted_amount <= 0:
            QMessageBox.warning(
                self,
                "Nothing to Credit",
                "No accepted amount is available to credit.",
            )
            return

        self.logged_in_balance += self.topup_accepted_amount
        update_wallet_balance(self.logged_in_wallet_id, self.logged_in_balance)

        self.update_student_dashboard()

        if self.topup_change_due > 0:
            QMessageBox.information(
                self,
                "Top Up Successful",
                f"₱{self.topup_accepted_amount:.2f} has been added to your wallet.\n"
                f"Change to dispense: ₱{self.topup_change_due:.2f}",
            )
        else:
            QMessageBox.information(
                self,
                "Top Up Successful",
                f"₱{self.topup_accepted_amount:.2f} has been added to your wallet.",
            )

        self.topup_target_amount = 0.0
        self.topup_inserted_amount = 0.0
        self.topup_accepted_amount = 0.0
        self.topup_change_due = 0.0
        self.topup_is_closing = False
        self.topup_is_finalized = False
        self.update_topup_labels()
        self.stack.setCurrentWidget(self.student_dashboard_ui)

    def cancel_topup(self):
        self.topup_target_amount = 0.0
        self.topup_inserted_amount = 0.0
        self.topup_accepted_amount = 0.0
        self.topup_change_due = 0.0
        self.topup_is_closing = False
        self.topup_is_finalized = False
        self.update_topup_labels()
        self.stack.setCurrentWidget(self.student_dashboard_ui)

    def update_student_dashboard(self):
        self.lbl_student_greeting.setText(f"Hello, {self.logged_in_name}")
        self.lbl_student_balance.setText(f"Credits: ₱{self.logged_in_balance:.2f}")
        self.lbl_student_info.setText(
            f"Student ID: {self.logged_in_student_id} | Course: {self.logged_in_course}"
        )

    def logout_student(self):
        self.logged_in_wallet_id = None
        self.logged_in_name = ""
        self.logged_in_student_id = ""
        self.logged_in_course = ""
        self.logged_in_balance = 0.0
        self.student_session_active = False

        QMessageBox.information(self, "Logged Out", "You have been logged out.")
        self.stack.setCurrentWidget(self.home_ui)

    def open_student_print_flow(self):
        self.stack.setCurrentWidget(self.print_ui)

    def open_student_photocopy_flow(self):
        self.copy_count = 1
        self.copy_color = False
        self.photocopy_ui.label_count.setText(str(self.copy_count))
        self.update_copy_mode_styles()
        self.update_copy_cost()
        self.stack.setCurrentWidget(self.photocopy_ui)

    def handle_change_admin_pin(self):
        current_pin, ok = self.open_keypad_dialog(
            "Enter Current 6-digit Admin PIN",
            initial_text="",
            password_mode=True,
            allowed_keys=["1", "2", "3", "4", "5", "6", "7", "8", "9", "0"],
            max_length=6,
        )
        if not ok:
            return

        current_pin = current_pin.strip()

        if not current_pin:
            return

        if not verify_admin_pin(current_pin):
            QMessageBox.warning(self, "Incorrect PIN", "Current admin PIN is incorrect.")
            return

        new_pin, ok = self.open_keypad_dialog(
            "Enter New 6-digit Admin PIN",
            initial_text="",
            password_mode=True,
            allowed_keys=["1", "2", "3", "4", "5", "6", "7", "8", "9", "0"],
            max_length=6,
        )
        if not ok:
            return

        new_pin = new_pin.strip()

        if not new_pin.isdigit() or len(new_pin) != 6:
            QMessageBox.warning(self, "Invalid PIN", "Admin PIN must be exactly 6 digits.")
            return

        confirm_pin, ok = self.open_keypad_dialog(
            "Confirm New 6-digit Admin PIN",
            initial_text="",
            password_mode=True,
            allowed_keys=["1", "2", "3", "4", "5", "6", "7", "8", "9", "0"],
            max_length=6,
        )
        if not ok:
            return

        confirm_pin = confirm_pin.strip()

        if confirm_pin != new_pin:
            QMessageBox.warning(self, "PIN Mismatch", "New admin PINs do not match.")
            return

        update_admin_pin(new_pin)
        self.log_event("ADMIN_PIN_CHANGED", "Admin PIN changed successfully", "")
        QMessageBox.information(self, "Success", "Admin PIN updated successfully.")

    def start_mega_serial(self):
        try:
            self.serial_manager = SerialManager(port="COM5", baudrate=9600)
            self.serial_manager.cash_received.connect(self.handle_cash_inserted)
            self.serial_manager.hardware_error.connect(self.handle_serial_error)
            self.serial_manager.start()
            self.log_event("SERIAL_CONNECTED", "Mega serial started", "Port=COM5 Baud=9600")
            print("Mega serial started")
        except Exception as e:
            self.log_event("SERIAL_CONNECT_FAILED", "Mega serial connection failed", str(e))
            print(f"Mega not connected: {e}")

    def handle_serial_error(self, message):
        self.log_event("SERIAL_ERROR", "Serial manager reported an error", str(message))
        print(f"Serial error: {message}")

    def handle_cash_inserted(self, value):
        value = float(value)

        if self.stack.currentWidget() == self.payment_ui and self.payment_ui.radio_cash.isChecked():
            self.inserted_cash_amount += value
            self.payment_ui.input_cash.setText(f"{self.inserted_cash_amount:.2f}")
            self.log_event(
                "CASH_INSERTED_PAYMENT",
                "Cash received during payment",
                f"value={value:.2f}, total_inserted={self.inserted_cash_amount:.2f}",
            )
            print(f"Payment inserted money: {self.inserted_cash_amount:.2f}")
            return

        if self.stack.currentWidget() == self.topup_ui:
            if self.topup_target_amount <= 0:
                self.log_event("TOPUP_CASH_IGNORED", "Top-up cash ignored", f"value={value:.2f}, reason=no_target")
                print(f"Top-up ignored, no target set: {value:.2f}")
                return

            if self.topup_is_closing or self.topup_is_finalized:
                self.log_event("TOPUP_CASH_IGNORED", "Top-up cash ignored", f"value={value:.2f}, reason=closing_or_finalized")
                print(f"Top-up ignored, already closing/finalized: {value:.2f}")
                return

            self.topup_inserted_amount += value
            self.update_topup_labels()
            self.log_event(
                "CASH_INSERTED_TOPUP",
                "Cash received during top-up",
                f"value={value:.2f}, total_inserted={self.topup_inserted_amount:.2f}, target={self.topup_target_amount:.2f}",
            )
            print(f"Top-up inserted money: {self.topup_inserted_amount:.2f}")

            if self.topup_inserted_amount >= self.topup_target_amount:
                self.topup_is_closing = True
                self.update_topup_labels()
                QTimer.singleShot(100, self.finalize_topup_session)
            return

        self.log_event("CASH_EVENT_IGNORED", "Cash event received outside active screen", f"value={value:.2f}")
        print(f"Cash event received outside active payment/top-up screen: {value:.2f}")

    def simulate_qr_scan(self):
        self.register_ui.input_name.setText("Juan Dela Cruz")
        self.register_ui.input_course.setText("BSIT")
        self.register_ui.input_student.setText("202312345")