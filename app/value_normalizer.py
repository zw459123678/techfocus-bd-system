def normalize_scalar(value):
    if isinstance(value, dict):
        return str(value)
    return value
