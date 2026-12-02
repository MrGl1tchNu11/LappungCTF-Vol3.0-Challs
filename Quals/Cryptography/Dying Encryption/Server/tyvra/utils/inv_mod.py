def inv_mod(k, p):
    if k == 0:
        raise ZeroDivisionError("TYVRA: Division by zero")
    return pow(k, -1, p)