# Jan Bos Regielijst

Losse FastAPI-app voor het invullen en versturen van regielijsten.

## Wat de schilder invult
- Werkadres
- Maximaal 4 medewerkers met uren
- Gebruikte materiaalaantallen
- Bedrag klein materiaal

De uurtarieven blijven leeg in Excel en worden op kantoor ingevuld.

## Render variabelen
- `BREVO_API_KEY`
- `DEFAULT_EXPORT_EMAIL` (standaard `info@janbosschilderwerken.nl`)
- `BREVO_FROM_EMAIL`
- `BREVO_FROM_NAME` (optioneel)

## Lokaal starten
```bash
python -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```


## Handtekening
De klant tekent onderaan het formulier. De handtekening wordt opgeslagen en als afbeelding onderaan de Excel-regielijst geplaatst.
