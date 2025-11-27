class QWEConverterError(Exception):
    """Custom exception for QWE conversion errors."""

    pass


def to_none(value: str):
    none_values = {"none", "null", "_"}
    if value.strip().lower() in none_values:
        return None
    raise QWEConverterError(f"Cannot convert '{value}' to None.")


def to_boolean(value: str) -> bool:
    true_values = {"true"}
    false_values = {"false"}
    value_lower = value.strip().lower()
    if value_lower in true_values:
        return True
    elif value_lower in false_values:
        return False
    else:
        raise QWEConverterError(f"Cannot convert '{value}' to boolean.")


def to_integer(value: str) -> int:
    try:
        return int(value)
    except ValueError:
        raise QWEConverterError(f"Cannot convert '{value}' to integer.")


def to_float(value: str) -> float:
    try:
        return float(value)
    except ValueError:
        raise QWEConverterError(f"Cannot convert '{value}' to float.")


def convert(value: str) -> object:
    conversion_order = [
        to_boolean,
        to_integer,
        to_float,
    ]
    for converter in conversion_order:
        try:
            return converter(value)
        except QWEConverterError:
            continue
    return value  # Fallback to string if no conversion succeeded
