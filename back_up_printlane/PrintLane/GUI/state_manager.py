class StateManager:
    """
    Lightweight kiosk state container.
    Holds current transaction data.
    No business logic here.
    """

    def __init__(self):
        self.reset()

    def reset(self):
        self.service = None
        self.pages = 1
        self.paper_size = None
        self.file_path = None
        self.payment_method = None
        self.wallet_id = None
        self.inserted_denominations = []