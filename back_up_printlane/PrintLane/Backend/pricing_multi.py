# Backend/pricing.py

PRICES = {
    "CLASS_1": {  # Black & White
        "Short": 1,
        "A4": 2,
        "Long": 2
    },
    "CLASS_2": {  # Color
        "Short": 3,
        "A4": 4,
        "Long": 4
    },
    "CLASS_3": {  # Image-heavy (same price tier as color)
        "Short": 3,
        "A4": 4,
        "Long": 4
    }
}


def compute_page_price(page_class: str, paper_size: str) -> int:
    paper_size = paper_size.title()

    if page_class not in PRICES:
        raise ValueError("Invalid page class")

    if paper_size not in PRICES[page_class]:
        raise ValueError("Invalid paper size")

    return PRICES[page_class][paper_size]


def compute_total_price(bw_count: int, color_count: int, paper_size: str) -> int:
    total = 0

    # CLASS_1 = BW
    total += bw_count * compute_page_price("CLASS_1", paper_size)

    # CLASS_2 & CLASS_3 treated as color
    total += color_count * compute_page_price("CLASS_2", paper_size)

    return total