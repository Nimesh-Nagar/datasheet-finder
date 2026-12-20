"""Text cleaning shared by the normaliser and the relevance filter."""


def normalize(text: str) -> str:
    """Uppercase and keep only letters and digits: 'stm32 f407' -> 'STM32F407'."""
    return "".join(filter(str.isalnum, text.upper()))