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



# ---- Part (product) information --------------------------------------------------
# A DocumentHit is a file. A PartInfo is the orderable product: photo, price, stock, specs.
# Boards often have no datasheet, but they still have a PartInfo.

COMPONENT = "component"   # a chip or other part you solder onto a board
BOARD = "board"           # a development board, evaluation kit or programmer


@dataclass(frozen=True)
class PriceBreak:
    """Unit price when buying at least `quantity` pieces."""

    quantity: int
    unit_price: float


@dataclass(frozen=True)
class Parameter:
    """One line of the spec table, e.g. Core Processor = ARM Cortex-M33."""

    name: str
    value: str


@dataclass(frozen=True)
class PartInfo:
    """Everything a source knows about one orderable part number."""

    part_number: str
    manufacturer: str
    source: str                                   # adapter name, e.g. "digikey"
    kind: str = COMPONENT                         # COMPONENT or BOARD
    description: str = ""                         # short: "IC MCU 32BIT 1MB FLASH 184VFBGA"
    detailed_description: str = ""                # long: "ARM Cortex-M33 MCX N Microcontroller IC ..."
    category_path: tuple[str, ...] = ()           # ("Integrated Circuits (ICs)", "Embedded", "Microcontrollers")
    series: str = ""                              # "MCX N"
    base_product: str = ""                        # family name: "MCXN236"
    utilized_ic: str = ""                         # boards: the chip on the board, "MCXN236"
    photo_url: str = ""
    product_url: str = ""                         # the source's product page (where to buy)
    video_url: str = ""
    datasheet_url: str = ""                       # "" for many boards
    currency: str = ""                            # "INR", "USD", ...
    unit_price: float | None = None               # price for 1 piece
    price_breaks: tuple[PriceBreak, ...] = ()
    stock: int | None = None                      # None = unknown
    min_order: int | None = None
    lead_weeks: int | None = None
    status: str = ""                              # "Active", "Obsolete", "Not For New Designs", ...
    discontinued: bool = False
    end_of_life: bool = False
    rohs: str = ""                                # "ROHS3 Compliant"
    reach: str = ""                               # "REACH Unaffected"
    msl: str = ""                                 # moisture sensitivity level, "3 (168 Hours)"
    eccn: str = ""                                # export control class number
    hts: str = ""                                 # customs tariff code
    parameters: tuple[Parameter, ...] = ()
