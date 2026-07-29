"""Schémas de validation déclaratifs (pandera) sur les tables silver.*.

Vérifient à chaque exécution : types, nullabilité, plages admissibles, unicité des
clés métier, valeurs autorisées, et la **cohérence arithmétique** du CA des ventes.
Un jeu conforme passe intégralement ; un jeu corrompu est rejeté par la bonne règle.
"""

from __future__ import annotations

import pandas as pd
import pandera.pandas as pa
from pandera.pandas import Check, Column, DataFrameSchema

_PSEUDO_CLI = r"^CLI_[0-9a-f]{12}$"
_PSEUDO_TEL = r"^TEL_[0-9a-f]{12}$"
_MIN_DATE = pd.Timestamp("2022-01-01")
_MAX_DATE = pd.Timestamp.now().normalize() + pd.Timedelta(days=1)

CATEGORIES_CAISSE = [
    "depenses",
    "versement_bancaire",
    "virement_iata",
    "salaire",
    "sorties_promoteurs",
    "approvisionnement_caisse",
]

# Cohérence : CA = DV + commission + commissions IATA + frais, avec DV = tarif_avec − tarif_sans.
_ca_coherent = Check(
    lambda df: (
        (
            df["ca_de_ventes"]
            - (
                (df["tarif_avec_dv"] - df["tarif_sans_dv"])
                + df["commission"]
                + df["commission_iata"]
                + df["frais_emission"]
            )
        ).abs()
        <= 1.0
    ),
    error="CA incohérent (≠ DV + commission + commissions IATA + frais)",
)


def _amount(nullable: bool = True) -> Column:
    return Column(float, Check.ge(0), nullable=nullable, coerce=True, required=True)


SCHEMAS: dict[str, DataFrameSchema] = {
    "prospection": DataFrameSchema(
        {
            "date": Column("datetime64[ns]", nullable=True, coerce=True),
            "nom_prenom": Column(
                str, Check.str_matches(_PSEUDO_CLI), nullable=True, required=False
            ),
            "telephone": Column(str, Check.str_matches(_PSEUDO_TEL), nullable=True, required=False),
            "dv": _amount(nullable=True),
        },
        strict=False,
        coerce=True,
    ),
    "ventes": DataFrameSchema(
        {
            "date": Column(
                "datetime64[ns]", Check.in_range(_MIN_DATE, _MAX_DATE), nullable=False, coerce=True
            ),
            "numero_billet": Column(str, nullable=False, unique=True),
            "nom_prenom": Column(
                str, Check.str_matches(_PSEUDO_CLI), nullable=True, required=False
            ),
            "tarif_sans_dv": _amount(),
            "tarif_avec_dv": _amount(),
            "commission": _amount(),
            "commission_iata": _amount(),
            "frais_emission": _amount(),
            "ca_de_ventes": _amount(),
        },
        checks=[_ca_coherent],
        strict=False,
        coerce=True,
    ),
    "caisse": DataFrameSchema(
        {
            "date": Column(
                "datetime64[ns]", Check.in_range(_MIN_DATE, _MAX_DATE), nullable=False, coerce=True
            ),
            "categorie_sortie": Column(str, Check.isin(CATEGORIES_CAISSE), nullable=False),
            "montant": Column(float, Check.gt(0), nullable=False, coerce=True),
        },
        strict=False,
        coerce=True,
    ),
}


def validate(source: str, df: pd.DataFrame) -> dict:
    """Valide un DataFrame contre le schéma de sa source. Retourne un compte-rendu."""
    try:
        SCHEMAS[source].validate(df, lazy=True)
        return {"statut": "OK", "violations": 0, "par_regle": {}}
    except pa.errors.SchemaErrors as exc:
        cases = exc.failure_cases
        par_regle = cases.groupby("check").size().to_dict() if "check" in cases.columns else {}
        return {"statut": "ECHEC", "violations": int(len(cases)), "par_regle": par_regle}
