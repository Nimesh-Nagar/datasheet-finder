"""Document type and PDF detection, using real URLs DigiKey returned."""

from app.models import DocType
from app.ranking.doctype import classify_document, is_pdf


def test_real_datasheets_stay_datasheets():
    assert classify_document("https://www.silabs.com/documents/public/data-sheets/cp2102n-datasheet.pdf") == DocType.DATASHEET
    assert classify_document("https://datasheets.raspberrypi.com/rp2040/rp2040-datasheet.pdf") == DocType.DATASHEET
    assert classify_document("https://www.nxp.com/docs/en/nxp/data-sheets/IMXRT1060CEC.pdf") == DocType.DATASHEET


def test_guides_are_recognised():
    assert classify_document("https://www.silabs.com/documents/public/quick-start-guides/QSG123-CP2102N-EK-QuickStartGuide.pdf") == DocType.USER_GUIDE
    assert classify_document("https://www.silabs.com/documents/public/user-guides/ug254-cp2102n-miniek.pdf") == DocType.USER_GUIDE
    assert classify_document("https://www.embeddedartists.com/wp-content/uploads/2018/11/iMX_RT1062_Developers_Kit_Users_Guide.pdf") == DocType.USER_GUIDE


def test_errata_and_reference_manuals():
    assert classify_document("https://www.st.com/resource/en/errata_sheet/es0182.pdf") == DocType.ERRATA
    assert classify_document("https://www.st.com/resource/en/reference_manual/rm0090.pdf") == DocType.REFERENCE_MANUAL


def test_brochures_and_handling_notes_are_other():
    assert classify_document("https://download.mikroe.com/documents/brochure/clicks-catalog-web.pdf") == DocType.OTHER
    assert classify_document("https://mm.digikey.com/Volume0/opasdata/d220001/medias/docus/506/Wafer_Chip_Handling.pdf") == DocType.OTHER
    assert classify_document("https://datasheets.raspberrypi.com/debug/raspberry-pi-debug-probe-product-brief.pdf") == DocType.OTHER


def test_pdf_detection():
    assert is_pdf("https://www.st.com/content/ccc/.../DM00037051.pdf/files/DM00037051.pdf/jcr:content/translations/en.DM00037051.pdf")
    assert is_pdf("https://cdn.sparkfun.com/assets/d/a/f/c/9/IMXRT1060CEC.pdf?_gl=1*a8vxh0")   # query string ignored
    assert not is_pdf("https://docs.google.com/document/d/1DJASwxg/edit")
    assert not is_pdf("https://cdn-shop.adafruit.com/product-files/4323/4323_teensy4.0.png")


def test_links_that_are_clearly_not_documents():
    from app.ranking.doctype import is_not_a_document
    assert is_not_a_document("https://cdn-shop.adafruit.com/product-files/4323/4323_teensy4.0.png")
    assert is_not_a_document("https://docs.google.com/document/d/1DJASwxg/edit")
    assert is_not_a_document("https://shop.pimoroni.com/products/inky-frame-5-7?variant=4004839")
    assert not is_not_a_document("https://www.ti.com/lit/gpn/msp430g2553")   # redirects to a PDF
    assert not is_not_a_document("https://www.st.com/resource/en/datasheet/stm32f407vg.pdf")


def test_filename_subject():
    from app.ranking.doctype import filename_subject
    assert filename_subject("https://documentation.espressif.com/esp32_datasheet_en.pdf") == "ESP32"
    assert filename_subject("https://www.espressif.com/files/documentation/esp32-c3_datasheet_en.pdf") == "ESP32C3"
    assert filename_subject("https://datasheets.raspberrypi.com/rp2040/rp2040-datasheet.pdf") == "RP2040"
    assert filename_subject("https://www.ti.com/lit/ds/symlink/lm358.pdf") == "LM358"
