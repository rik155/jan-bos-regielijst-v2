from types import SimpleNamespace
from openpyxl import load_workbook
from io import BytesIO
from app.services import build_excel


def test_excel_invulling():
    regielijst = SimpleNamespace(
        werkadres="Teststraat 1",
        klein_materiaal=12.50,
        medewerkers=[SimpleNamespace(volgnummer=1, naam="Jan", uren=7.5)],
        materialen=[SimpleNamespace(excel_rij=11, naam="Spons", aantal=2)],
    )
    content = build_excel(regielijst)
    wb = load_workbook(BytesIO(content), data_only=False)
    ws = wb[wb.sheetnames[0]]
    assert ws["B1"].value == "Teststraat 1"
    assert ws["A4"].value == "Jan"
    assert ws["B4"].value == 7.5
    assert ws["C4"].value is None
    assert ws["B11"].value == 2
    assert ws["D41"].value == 12.5
