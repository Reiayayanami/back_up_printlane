import sys
from PyQt6.QtWidgets import QApplication
from GUI.main_window import PrintlaneKiosk
from Backend.database import initialize_database, initialize_admin_table

def main():

    initialize_database()
    initialize_admin_table()
    
    app = QApplication(sys.argv)

    window = PrintlaneKiosk()
    window.show()

    sys.exit(app.exec())

if __name__ == "__main__":
    main()