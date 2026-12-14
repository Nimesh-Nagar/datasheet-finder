from app.models import DocumentHit

def normalize(text: str) -> str:
    """ Uppercase and remove non-alphanumeric characters from the text. 'stm32 f407' -> 'STM32F407' """
    return "".join(filter(str.isalnum, text.upper()))

def is_relevant(hit: DocumentHit, query: str) -> bool:
    """ Returns True if the hit is relevant to the query. A hit is relevant if its part number starts with the normalized query. """

    # return normalize(query) in normalize(hit.part_number) 

    return normalize(hit.part_number).startswith(normalize(query))  
