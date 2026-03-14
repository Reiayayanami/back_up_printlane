# Switch pricing mode here
from Backend.pricing_single import compute_price
# from Backend.pricing_multi import compute_price


def compute_total_price(pages, color_percent):
    """
    Wrapper that calls compute_price.
    Keeps compatibility with the rest of the system.
    """
    return compute_price(pages, color_percent)