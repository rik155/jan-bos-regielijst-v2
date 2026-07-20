from pydantic import BaseModel, EmailStr, Field, field_validator


class MedewerkerInput(BaseModel):
    naam: str = Field(min_length=1, max_length=120)
    uren: float = Field(gt=0, le=24)


class MateriaalInput(BaseModel):
    excel_rij: int = Field(ge=11, le=38)
    naam: str = Field(min_length=1, max_length=160)
    aantal: float = Field(gt=0)


class RegielijstInput(BaseModel):
    werkadres: str = Field(min_length=3, max_length=255)
    medewerkers: list[MedewerkerInput] = Field(min_length=1, max_length=4)
    materialen: list[MateriaalInput] = Field(default_factory=list)
    klein_materiaal: float = Field(default=0, ge=0)
    export_email: EmailStr
    handtekening_data: str = Field(min_length=100, max_length=2_000_000)

    @field_validator("medewerkers")
    @classmethod
    def unieke_medewerkers(cls, value: list[MedewerkerInput]) -> list[MedewerkerInput]:
        namen = [item.naam.strip().casefold() for item in value]
        if len(namen) != len(set(namen)):
            raise ValueError("Een medewerker mag maar één keer worden toegevoegd")
        return value


    @field_validator("handtekening_data")
    @classmethod
    def geldige_handtekening(cls, value: str) -> str:
        if not value.startswith("data:image/png;base64,"):
            raise ValueError("De handtekening heeft geen geldig PNG-formaat")
        return value
