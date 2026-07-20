from base64 import b64decode, b64encode
from datetime import datetime
from io import BytesIO
import json
import os
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from openpyxl import load_workbook
from openpyxl.drawing.image import Image as ExcelImage
from openpyxl.styles import Font

from .models import Regielijst


TEMPLATE_PATH = Path(__file__).resolve().parent.parent / "data" / "regielijst_template.xlsx"

MATERIALEN = [
    {"rij": 11, "naam": "Spons"},
    {"rij": 12, "naam": "Reinigingsmiddel 1L"},
    {"rij": 13, "naam": "Schuurpad"},
    {"rij": 14, "naam": "Schuurpapier per meter"},
    {"rij": 15, "naam": "Schuurspons"},
    {"rij": 16, "naam": "Afplakband"},
    {"rij": 17, "naam": "Afdekmateriaal per meter"},
    {"rij": 18, "naam": "Folie afdek per stuk"},
    {"rij": 19, "naam": "Maskeerpapier per rol"},
    {"rij": 20, "naam": "Emmer klein"},
    {"rij": 21, "naam": "Emmer groot"},
    {"rij": 22, "naam": "Inzetbak groot"},
    {"rij": 23, "naam": "Inzetbak klein"},
    {"rij": 24, "naam": "Rooster"},
    {"rij": 25, "naam": "Patentkwast"},
    {"rij": 26, "naam": "Penseelkwast"},
    {"rij": 27, "naam": "Lakroller"},
    {"rij": 28, "naam": "Muisje"},
    {"rij": 29, "naam": "Roller latex"},
    {"rij": 30, "naam": "Fixeer per liter"},
    {"rij": 31, "naam": "Grondverf blik 1 liter"},
    {"rij": 32, "naam": "Lak blik 1 liter"},
    {"rij": 33, "naam": "Muurverf per liter"},
    {"rij": 34, "naam": "Hybriseal kit"},
    {"rij": 35, "naam": "Crackfree kit"},
    {"rij": 36, "naam": "Epoxy snel"},
    {"rij": 37, "naam": "Epoxy langzaam"},
    {"rij": 38, "naam": "Sonox 1 kg"},
]


def regiecode() -> str:
    return datetime.now().strftime("REG-%Y%m%d-%H%M%S-%f")[:-3]


def build_excel(regielijst: Regielijst) -> bytes:
    if not TEMPLATE_PATH.exists():
        raise FileNotFoundError(f"Excel-template niet gevonden: {TEMPLATE_PATH}")

    workbook = load_workbook(TEMPLATE_PATH)
    sheet = workbook[workbook.sheetnames[0]]

    # Werkadres komt naast het label in A1.
    sheet["B1"] = regielijst.werkadres

    # Arbeid: medewerkers vullen naam en uren in; kantoor vult tarief C4:C7 in.
    for row in range(4, 8):
        sheet[f"A{row}"] = None
        sheet[f"B{row}"] = None
        sheet[f"C{row}"] = None
        sheet[f"D{row}"] = f"=B{row}*C{row}"

    for index, medewerker in enumerate(sorted(regielijst.medewerkers, key=lambda x: x.volgnummer)):
        row = 4 + index
        sheet[f"A{row}"] = medewerker.naam
        sheet[f"B{row}"] = medewerker.uren

    sheet["D8"] = "=SUM(D4:D7)"

    # Materiaalaantallen invullen. Prijzen uit de template blijven intact.
    for row in range(11, 39):
        sheet[f"B{row}"] = None
        sheet[f"D{row}"] = f"=B{row}*C{row}"

    for materiaal in regielijst.materialen:
        if 11 <= materiaal.excel_rij <= 38:
            sheet[f"B{materiaal.excel_rij}"] = materiaal.aantal

    # Klein materiaal is een rechtstreeks bedrag.
    sheet["D41"] = regielijst.klein_materiaal or 0
    sheet["D42"] = "=SUM(D11:D41)"
    sheet["D45"] = "=D8+D42"
    sheet["D46"] = "=D45*C46"
    sheet["D48"] = "=D45+D46"

    # Handtekening klant onderaan de regielijst plaatsen.
    handtekening_data = getattr(regielijst, "handtekening_data", "")
    if handtekening_data:
        try:
            encoded = handtekening_data.split(",", 1)[1]
            image_stream = BytesIO(b64decode(encoded, validate=True))
            signature = ExcelImage(image_stream)
            signature.width = 300
            signature.height = 95

            sheet["A50"] = "Handtekening klant"
            sheet["A50"].font = Font(bold=True)
            sheet.row_dimensions[51].height = 72
            sheet.add_image(signature, "A51")
            sheet.print_area = "A1:D56"
        except (ValueError, IndexError) as exc:
            raise ValueError("De handtekening kon niet in Excel worden geplaatst.") from exc

    output = BytesIO()
    workbook.save(output)
    return output.getvalue()


def send_excel(to_email: str, regielijst: Regielijst, content: bytes) -> bool:
    api_key = os.getenv("BREVO_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("BREVO_API_KEY ontbreekt in Render.")

    ontvanger = (to_email or os.getenv("DEFAULT_EXPORT_EMAIL", "info@janbosschilderwerken.nl")).strip()
    if not ontvanger:
        raise RuntimeError("Het e-mailadres van kantoor ontbreekt.")

    afzender_email = os.getenv("BREVO_FROM_EMAIL", "schilderformulier@gmail.com").strip()
    afzender_naam = os.getenv("BREVO_FROM_NAME", "Jan Bos Regielijst").strip()
    if not afzender_email:
        raise RuntimeError("BREVO_FROM_EMAIL ontbreekt in Render.")

    bestandsnaam = f"{regielijst.regiecode}.xlsx"
    payload = {
        "sender": {"name": afzender_naam, "email": afzender_email},
        "to": [{"email": ontvanger}],
        "subject": f"Regielijst {regielijst.regiecode}",
        "textContent": (
            "Beste,\n\nIn de bijlage staat de ingevulde regielijst.\n\n"
            f"Werkadres: {regielijst.werkadres}\n"
            f"Regiecode: {regielijst.regiecode}\n\n"
            "Op kantoor hoeven alleen de uurtarieven te worden ingevuld.\n\n"
            "Met vriendelijke groet,\nJan Bos Glas en Schilderwerken"
        ),
        "attachment": [{"name": bestandsnaam, "content": b64encode(content).decode("ascii")}],
    }

    request = Request(
        "https://api.brevo.com/v3/smtp/email",
        data=json.dumps(payload).encode("utf-8"),
        headers={"accept": "application/json", "api-key": api_key, "content-type": "application/json"},
        method="POST",
    )

    try:
        with urlopen(request, timeout=30) as response:
            status = response.status
            antwoord = response.read().decode("utf-8", errors="replace")
    except HTTPError as exc:
        fouttekst = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Brevo heeft de e-mail geweigerd: HTTP {exc.code} - {fouttekst}") from exc
    except URLError as exc:
        raise RuntimeError(f"Geen verbinding met de Brevo API: {exc.reason}") from exc
    except TimeoutError as exc:
        raise RuntimeError("De verbinding met de Brevo API duurde te lang.") from exc

    if status not in (200, 201, 202):
        raise RuntimeError(f"Brevo gaf een onverwacht antwoord: HTTP {status} - {antwoord}")
    return True
