def compute_price(pages, color_percent):
    if color_percent == 0:
        return pages * 2
    elif color_percent <= 25:
        return pages * 3
    else:
        return pages * 4