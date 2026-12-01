def valid_name(value: str) -> bool:
    return 1 <= len(value.strip()) <= 60
