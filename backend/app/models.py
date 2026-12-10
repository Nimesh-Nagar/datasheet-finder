'''
Stores information about a document.
'''

from dataclasses import dataclass 
from enum import Enum 

# Different types of electronic component documents.

class DocType(str, Enum):
    ''' 
    Document types that can be found in the DigiKey and Mouser APIs.

    '''

    DATASHEET = "datasheet"
    REFERENCE_MANUAL = "reference_manual"
    ERRATA = "errata" # Errata are corrections to previously published documents, such as datasheets or reference manuals.
    USER_GUIDE = "user_guide"
    APP_NOTE = "app_note" # Application notes are documents that provide guidance on how to use a particular product or technology.
    OTHER = "other" # Other document types that don't fit into the above categories.



# Stores information about a document.
@dataclass(frozen=True)
class DocumentHit: 
    ''' 
    A DocumentHit is a document that was found in the DigiKey or Mouser APIs. 
    It contains the following information 
    '''

    title:str
    document_type: DocType
    url : str
    manufacturer: str
    part_number: str
    source: str # Adapter name, e.g. "digikey" or "mouser"

