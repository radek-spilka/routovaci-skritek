"""Pydantic schémata: tvar a pravidla dat, která do aplikace vstupují a z ní vystupují."""
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

PoeTyp = Literal["zadne", "poe", "poe_plus"]
Razeni = Literal["cena_asc", "cena_desc", "nazev_asc", "nazev_desc"]


class FiltrProduktu(BaseModel):
    kategorie: list[int] = []
    vyrobce: list[int] = []
    protokol: list[int] = []
    cena_od: Optional[int] = Field(None, ge=0)
    cena_do: Optional[int] = Field(None, ge=0)
    porty_min: Optional[int] = Field(None, ge=0, le=1000)
    rychlost_min: Optional[int] = Field(None, ge=0)
    poe: PoeTyp = "zadne"
    poe_budget_min: Optional[int] = Field(None, ge=0)
    sfp_min: Optional[int] = Field(None, ge=0, le=100)
    sfp_plus_min: Optional[int] = Field(None, ge=0, le=100)
    l3: bool = False
    razeni: Razeni = "cena_asc"

    @field_validator("cena_od", "cena_do", "porty_min", "rychlost_min", "poe_budget_min",
                     "sfp_min", "sfp_plus_min", mode="before")
    @classmethod
    def prazdne_je_nic(cls, v):
        # prázdné pole formuláře = bez omezení
        return None if v == "" else v


class ProduktVypis(BaseModel):
    id: int
    sku: str
    nazev: str
    cena: int
    cena_text: str
    kategorie: str
    vyrobce: str
    skladem_ks: int
    dostupnost: str
    parametry: list[str]
    obrazek: str
    url: str


class VysledekFiltru(BaseModel):
    pocet: int
    produkty: list[ProduktVypis]


class PolozkaDoKosiku(BaseModel):
    produkt_id: int
    mnozstvi: int = Field(default=1, ge=1, le=999)


class ZmenaMnozstvi(BaseModel):
    mnozstvi: int = Field(ge=1, le=999)


class PolozkaKosiku(BaseModel):
    produkt_id: int
    nazev: str
    mnozstvi: int
    mezisoucet_text: str


class StavKosiku(BaseModel):
    pocet_kusu: int
    pocet_polozek: int
    celkem_text: str
    polozka: Optional[PolozkaKosiku] = None


class ProduktVstup(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    nazev: str = Field(min_length=2, max_length=150)
    sku: str = Field(min_length=2, max_length=40, pattern=r"^[A-Za-z0-9][A-Za-z0-9-]*$")
    popis: str = Field(default="", max_length=3000)
    cena: int = Field(gt=0, le=10_000_000)
    kategorie_id: int
    vyrobce_id: int
    porty_rj45: int = Field(ge=0, le=1000)
    rychlost_portu: Optional[int] = Field(default=None, gt=0)
    poe_typ: PoeTyp = "zadne"
    poe_budget_w: Optional[int] = Field(default=None, gt=0, le=10_000)
    sfp_sloty: int = Field(ge=0, le=100)
    sfp_plus_sloty: int = Field(ge=0, le=100)
    l3: bool = False
    min_zasoba: int = Field(ge=0, le=100_000)
    aktivni: bool = False
    protokoly: list[int] = []

    @field_validator("rychlost_portu", "poe_budget_w", mode="before")
    @classmethod
    def prazdne_je_nic(cls, v):
        return None if v == "" else v

    @field_validator("sku")
    @classmethod
    def sku_velkymi(cls, v: str) -> str:
        return v.upper()

    @model_validator(mode="after")
    def rozpocet_jen_s_poe(self):
        if self.poe_typ == "zadne":
            self.poe_budget_w = None
        return self
