"""Ranking, using the real cases from check_popular and try_digi_key."""

from app.models import DocType, DocumentHit
from app.normalize.query import QueryNormalizer
from app.ranking.ranker import CHIP, RELATED, Ranker

NO_ALIASES = QueryNormalizer(aliases={})
REAL = QueryNormalizer()
RANKER = Ranker()


def hit(part, maker, url, doc_type=DocType.DATASHEET):
    return DocumentHit(f"{part} doc", doc_type, url, maker, part, "digikey")


def rank(groups, query):
    """groups: lists of hits that share one URL (like SearchService builds)."""
    return RANKER.rank(groups, query)


def test_exact_family_beats_longer_name():
    # ATmega328P: 328PB is a different chip, it must not come first
    pb = hit("ATMEGA328PB-AU", "Microchip Technology", "https://ww1.microchip.com/ATmega328PB.pdf")
    p = hit("ATMEGA328P-AU", "Microchip Technology", "https://ww1.microchip.com/ATmega328P.pdf")
    result = rank([[pb], [p]], NO_ALIASES.normalize("ATmega328P"))
    assert result[0].hit.part_number == "ATMEGA328P-AU"


def test_manufacturer_site_beats_distributor_copy():
    copy = hit("NRF52840-CKAA-F-R", "Nordic Semiconductor ASA", "https://mm.digikey.com/Volume0/nRF52840_PS.pdf")
    original = hit("NRF52840-QIAA-R", "Nordic Semiconductor ASA", "https://www.nordicsemi.com/nRF52840_PS.pdf")
    result = rank([[copy], [original]], NO_ALIASES.normalize("nRF52840"))
    assert result[0].hit.url.startswith("https://www.nordicsemi.com")
    assert result[0].official and not result[1].official


def test_third_party_probes_are_related_not_chip():
    chip = hit("DS18B20Z+T&R", "Analog Devices Inc./Maxim Integrated", "https://www.analog.com/media/en/ds18b20.pdf")
    probe = hit("DS18B20A05", "Some Probe Maker", "https://mm.digikey.com/Volume0/DS18B20A05.pdf")
    result = rank([[probe], [chip]], NO_ALIASES.normalize("DS18B20"))
    assert [r.group for r in result] == [CHIP, RELATED]
    assert result[0].hit.part_number == "DS18B20Z+T&R"


def test_eval_kit_is_related_and_other_maker_is_related():
    datasheet = hit("CP2102N-A02-GQFN20R", "Silicon Labs", "https://www.silabs.com/cp2102n-datasheet.pdf")
    kit = hit("CP2102N-EK", "Silicon Labs", "https://www.silabs.com/quick-start-guides/QSG123.pdf", DocType.USER_GUIDE)
    wafer = hit("CP210-2N4416-CT20", "Central Semiconductor Corp", "https://mm.digikey.com/Wafer_Chip_Handling.pdf", DocType.OTHER)
    result = rank([[wafer], [kit], [datasheet]], NO_ALIASES.normalize("CP2102N"))
    groups = {r.hit.part_number: r.group for r in result}
    assert groups == {"CP2102N-A02-GQFN20R": CHIP, "CP2102N-EK": RELATED, "CP210-2N4416-CT20": RELATED}
    assert result[0].hit.part_number == "CP2102N-A02-GQFN20R"


def test_searching_for_a_board_keeps_it_as_chip():
    board = hit("NUCLEO-F446RE", "STMicroelectronics", "https://www.st.com/nucleo-f446re.pdf")
    assert rank([[board]], NO_ALIASES.normalize("NUCLEO-F446RE"))[0].group == CHIP


def test_many_makers_all_stay_chip_documents():
    ti = hit("LM358DR", "Texas Instruments", "https://www.ti.com/lit/ds/symlink/lm358.pdf")
    st = hit("LM358DT", "STMicroelectronics", "https://www.st.com/resource/en/datasheet/lm358.pdf")
    onsemi = hit("LM358DR2G", "onsemi", "https://www.onsemi.com/pdf/datasheet/lm358-d.pdf")
    result = rank([[ti], [st], [onsemi]], NO_ALIASES.normalize("LM358"))
    assert all(r.group == CHIP and r.official for r in result)


def test_variants_sharing_one_pdf_become_one_result():
    url = "https://www.st.com/resource/en/datasheet/stm32f407vg.pdf"
    variants = [hit(p, "STMicroelectronics", url) for p in ("STM32F407VET6TR", "STM32F407VGT6", "STM32F407ZGT6")]
    result = rank([variants], NO_ALIASES.normalize("STM32F407"))
    assert len(result) == 1
    assert set(result[0].variants) == {"STM32F407VET6TR", "STM32F407VGT6", "STM32F407ZGT6"}


def test_web_page_ranks_below_pdf():
    page = hit("MAKER-PI-RP2040", "Cytron", "https://docs.google.com/document/d/1DJASwxg/edit")
    pdf = hit("MAKER-NANO-RP2040", "Cytron", "https://mm.digikey.com/MAKER-NANO-RP2040.pdf")
    result = rank([[page], [pdf]], NO_ALIASES.normalize("MAKER"))
    assert result[0].pdf and not result[1].pdf


def test_alias_expected_maker_gets_the_chip_first():
    chip = hit("SC0914(13)", "Raspberry Pi", "https://datasheets.raspberrypi.com/rp2040/rp2040-datasheet.pdf")
    copy = hit("SC0914(7)", "Seeed Technology Co., Ltd", "https://files.seeedstudio.com/rp2040_datasheet.pdf")
    result = rank([[copy], [chip]], REAL.normalize("rp2040"))
    assert result[0].hit.manufacturer == "Raspberry Pi"
    assert result[1].group == RELATED   # not the expected maker


def test_dev_kits_with_glued_kit_words_are_related():
    # ESP32-S3: the DevKitC came first; TPS54331: the EVM came first
    kit = hit("ESP32-S3-DEVKITC-1-N32R16V", "Espressif Systems", "https://docs.espressif.com/esp32-s3-devkitc-1.pdf")
    chip = hit("ESP32-S3FN8", "Espressif Systems", "https://www.espressif.com/esp32-s3_datasheet_en.pdf")
    result = rank([[kit], [chip]], NO_ALIASES.normalize("ESP32-S3"))
    assert result[0].hit.part_number == "ESP32-S3FN8" and result[1].group == RELATED

    evm = hit("TPS54331EVM-232", "Texas Instruments", "https://www.ti.com/lit/ug/sluu337/sluu337.pdf")
    ic = hit("TPS54331DR", "Texas Instruments", "https://www.ti.com/lit/ds/symlink/tps54331.pdf")
    result = rank([[evm], [ic]], NO_ALIASES.normalize("TPS54331"))
    assert result[0].hit.part_number == "TPS54331DR" and result[1].group == RELATED


def test_link_without_pdf_ending_is_not_punished():
    # TI links like ti.com/lit/gpn/... redirect to the PDF
    ti = hit("MSP430G2553IPW28R", "Texas Instruments", "https://www.ti.com/lit/gpn/msp430g2553")
    image = hit("MSP430G2553XX", "Texas Instruments", "https://www.ti.com/images/msp430g2553.png")
    result = rank([[image], [ti]], NO_ALIASES.normalize("MSP430G2553"))
    assert result[0].hit.part_number == "MSP430G2553IPW28R"


def test_plain_family_query_prefers_the_document_named_after_it():
    # "esp32": the original ESP32 datasheet, not the C3/C6/S3 ones
    c3 = hit("ESP32-C3FH4", "Espressif Systems", "https://www.espressif.com/documentation/esp32-c3_datasheet_en.pdf")
    s3 = hit("ESP32-S3FN8", "Espressif Systems", "https://www.espressif.com/documentation/esp32-s3_datasheet_en.pdf")
    original = hit("ESP32-D0WD-V3", "Espressif Systems", "https://documentation.espressif.com/esp32_datasheet_en.pdf")
    result = rank([[c3], [s3], [original]], NO_ALIASES.normalize("esp32"))
    assert result[0].hit.part_number == "ESP32-D0WD-V3"


def test_tie_goes_to_the_document_covering_more_variants():
    small = hit("LM358A-TSR", "3PEAK", "https://static.3peak.com/res/doc/ds/LM358A.pdf")
    url = "https://www.st.com/resource/en/datasheet/lm2904.pdf"
    big = [hit(p, "STMicroelectronics", url) for p in ("LM358DT", "LM358PT", "LM358N")]
    result = rank([[small], big], NO_ALIASES.normalize("LM358"))
    assert result[0].hit.manufacturer == "STMicroelectronics"
