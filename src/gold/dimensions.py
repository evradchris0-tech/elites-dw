"""M5 — construction des dimensions conformes, avec clés de substitution (surrogate keys).

Chaque dimension a un identifiant technique entier (SERIAL) indépendant de la clé
métier. `build_all_dimensions` peuple toutes les dimensions depuis silver.* et
retourne les tables de correspondance (valeur métier → id) utilisées par les faits.
"""
from __future__ import annotations

import pandas as pd
from loguru import logger

from src.db import get_engine

_MOIS_FR = ["janvier", "février", "mars", "avril", "mai", "juin",
            "juillet", "août", "septembre", "octobre", "novembre", "décembre"]
_JOURS_FR = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]


def _load_silver(engine, source: str) -> pd.DataFrame:
    return pd.read_sql_table(source, engine, schema="silver")


def _is_nan(value) -> bool:
    try:
        return value is None or bool(pd.isna(value))
    except (TypeError, ValueError):
        return value is None


def _clean_values(series) -> list[str]:
    seen = set()
    for value in series:
        if _is_nan(value):
            continue
        text = str(value).strip()
        if text:
            seen.add(text)
    return sorted(seen)


def _dim_map(engine, table: str, value_col: str) -> dict:
    df = pd.read_sql_table(table, engine, schema="gold")
    id_col = next(c for c in df.columns if c.endswith("_id"))
    return dict(zip(df[value_col], df[id_col], strict=True))


def _populate_simple(engine, table: str, value_col: str, values) -> dict:
    existing = set(_dim_map(engine, table, value_col))
    nouveaux = [v for v in _clean_values(values) if v not in existing]
    if nouveaux:
        pd.DataFrame({value_col: nouveaux}).to_sql(
            table, engine, schema="gold", if_exists="append", index=False
        )
        logger.info("gold.{} : +{} valeurs", table, len(nouveaux))
    return _dim_map(engine, table, value_col)


def agent_from_file(source_file) -> str | None:
    """L'agent d'un journal de prospection est encodé dans le nom de fichier."""
    if isinstance(source_file, str):
        if "AGENT-A" in source_file:
            return "Agent A"
        if "AGENT-B" in source_file:
            return "Agent B"
    return None


def build_dim_date(engine, *date_series) -> None:
    """Dimension date **continue** (sans trou) sur toute la période couverte par les faits."""
    valeurs = pd.concat([pd.Series(list(s)) for s in date_series], ignore_index=True)
    valides = pd.to_datetime(valeurs, errors="coerce").dropna()
    if valides.empty:
        return
    plage = pd.date_range(valides.min().normalize(), valides.max().normalize(), freq="D")
    existants = set(pd.read_sql_table("dim_date", engine, schema="gold")["date_id"].tolist())
    rows = []
    for d in plage:
        date_id = int(d.strftime("%Y%m%d"))
        if date_id in existants:
            continue
        rows.append({
            "date_id": date_id,
            "date_complete": d.date(),
            "annee": int(d.year),
            "mois": int(d.month),
            "mois_nom": _MOIS_FR[d.month - 1],
            "trimestre": (d.month - 1) // 3 + 1,
            "jour": int(d.day),
            "jour_semaine": _JOURS_FR[d.weekday()],
        })
    if rows:
        pd.DataFrame(rows).to_sql(
            "dim_date", engine, schema="gold", if_exists="append", index=False
        )
        logger.info("gold.dim_date : +{} jours (continu)", len(rows))


def build_dim_client(engine, *frames) -> dict:
    """dim_client : un pseudonyme par client (+ téléphone pseudonymisé si connu)."""
    tel_par_pseudo: dict[str, str | None] = {}
    for df in frames:
        if "nom_prenom" not in df.columns:
            continue
        tels = df["telephone"] if "telephone" in df.columns else [None] * len(df)
        for pseudo, tel in zip(df["nom_prenom"], tels, strict=True):
            if _is_nan(pseudo) or not str(pseudo).strip():
                continue
            pseudo = str(pseudo).strip()
            tel_ok = None if _is_nan(tel) or not str(tel).strip() else str(tel).strip()
            if pseudo not in tel_par_pseudo or (tel_par_pseudo[pseudo] is None and tel_ok):
                tel_par_pseudo[pseudo] = tel_ok
    existing = set(_dim_map(engine, "dim_client", "pseudonyme"))
    nouveaux = {p: t for p, t in tel_par_pseudo.items() if p not in existing}
    if nouveaux:
        pd.DataFrame(
            {"pseudonyme": list(nouveaux), "telephone": list(nouveaux.values())}
        ).to_sql("dim_client", engine, schema="gold", if_exists="append", index=False)
        logger.info("gold.dim_client : +{} clients", len(nouveaux))
    return _dim_map(engine, "dim_client", "pseudonyme")


def build_dim_agent(engine, noms_agents) -> dict:
    """dim_agent (version courante ; l'historisation SCD2 est gérée par scd2.py)."""
    existing = set(_dim_map(engine, "dim_agent", "nom_agent"))
    nouveaux = [a for a in _clean_values(noms_agents) if a not in existing]
    if nouveaux:
        pd.DataFrame({"nom_agent": nouveaux}).to_sql(
            "dim_agent", engine, schema="gold", if_exists="append", index=False
        )
        logger.info("gold.dim_agent : +{} agents", len(nouveaux))
    return _dim_map(engine, "dim_agent", "nom_agent")


def build_all_dimensions(engine) -> dict:
    prospection = _load_silver(engine, "prospection")
    ventes = _load_silver(engine, "ventes")
    caisse = _load_silver(engine, "caisse")
    vide = pd.Series(dtype="object")

    build_dim_date(engine, prospection.get("date", vide), ventes.get("date", vide),
                   caisse.get("date", vide))

    agents = list(ventes.get("agent", vide))
    agents += [agent_from_file(sf) for sf in prospection.get("source_file", vide)]

    return {
        "client": build_dim_client(engine, prospection, ventes),
        "agent": build_dim_agent(engine, agents),
        "compagnie": _populate_simple(engine, "dim_compagnie", "nom_compagnie",
                                      ventes.get("compagnie", vide)),
        "canal": _populate_simple(engine, "dim_canal", "nom_canal",
                                  prospection.get("lieu_prospection", vide)),
        "type_visa": _populate_simple(engine, "dim_type_visa", "nom_type_visa",
                                      prospection.get("type_visa", vide)),
        "destination": _populate_simple(engine, "dim_destination", "nom_destination",
                                        prospection.get("destination", vide)),
        "demarcheur": _populate_simple(engine, "dim_demarcheur", "nom_demarcheur",
                                       ventes.get("demarcheur", vide)),
        "categorie_sortie": _populate_simple(engine, "dim_categorie_sortie", "nom_categorie",
                                             caisse.get("categorie_sortie", vide)),
    }


def run() -> dict:
    engine = get_engine()
    return {k: len(v) for k, v in build_all_dimensions(engine).items()}


if __name__ == "__main__":
    print(run())
