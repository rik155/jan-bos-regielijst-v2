from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from .config import settings
from .database import Base, engine, ensure_signature_column, get_db
from .models import Materiaalregel, Medewerkerregel, Regielijst
from .schemas import RegielijstInput
from .services import MATERIALEN, build_excel, regiecode, send_excel

Base.metadata.create_all(bind=engine)
ensure_signature_column()
app = FastAPI(title=settings.app_name)
app.mount("/static", StaticFiles(directory="app/static"), name="static")
templates = Jinja2Templates(directory="app/templates")


@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    return templates.TemplateResponse(
        "index.html",
        {"request": request, "default_email": settings.default_export_email, "materialen": MATERIALEN},
    )


@app.get("/regielijsten", response_class=HTMLResponse)
def regielijsten(request: Request, db: Session = Depends(get_db)):
    items = db.scalars(select(Regielijst).order_by(desc(Regielijst.aangemaakt_op)).limit(100)).all()
    return templates.TemplateResponse("regielijsten.html", {"request": request, "items": items})


@app.post("/api/regielijsten")
def maak_regielijst(payload: RegielijstInput, db: Session = Depends(get_db)):
    # De ontvanger staat bewust server-side vast. Een gebruiker kan dit adres
    # dus niet via de browser of een aangepast API-verzoek wijzigen.
    kantoor_email = settings.default_export_email

    item = Regielijst(
        regiecode=regiecode(),
        werkadres=payload.werkadres.strip(),
        klein_materiaal=payload.klein_materiaal,
        export_email=kantoor_email,
        status="Nieuw",
        handtekening_data=payload.handtekening_data,
    )
    for nr, medewerker in enumerate(payload.medewerkers, 1):
        item.medewerkers.append(Medewerkerregel(volgnummer=nr, naam=medewerker.naam.strip(), uren=medewerker.uren))
    for materiaal in payload.materialen:
        item.materialen.append(
            Materiaalregel(excel_rij=materiaal.excel_rij, naam=materiaal.naam.strip(), aantal=materiaal.aantal)
        )

    db.add(item)
    db.commit()
    db.refresh(item)

    excel = build_excel(item)
    emailed = False
    email_fout = ""
    try:
        emailed = send_excel(kantoor_email, item, excel)
    except Exception as exc:
        email_fout = str(exc)

    return {
        "id": item.id,
        "regiecode": item.regiecode,
        "email_verzonden": emailed,
        "email_fout": email_fout,
    }


@app.get("/api/regielijsten/{regielijst_id}/excel")
def download_excel(regielijst_id: int, db: Session = Depends(get_db)):
    item = db.scalar(select(Regielijst).where(Regielijst.id == regielijst_id))
    if not item:
        raise HTTPException(404, "Regielijst niet gevonden")
    content = build_excel(item)
    return Response(
        content,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{item.regiecode}.xlsx"'},
    )


@app.get("/health")
def health():
    return {"status": "ok"}
