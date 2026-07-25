"""Interface décisionnelle Streamlit — lecture seule sur gold.*.

Lancer : streamlit run src/interface/app.py
"""

import os
import sys

import pandas as pd
import streamlit as st

sys.path.append(os.path.join(os.path.dirname(__file__), "..", "etl"))
from db import get_engine  # noqa: E402

st.set_page_config(page_title="Élites Voyages — Tableau de bord", layout="wide")
st.title("Élites Voyages — Tableau de bord décisionnel")

engine = get_engine()


def load(query: str) -> pd.DataFrame:
    try:
        return pd.read_sql(query, engine)
    except Exception as exc:  # table pas encore créée / gold pas encore alimenté
        st.warning(f"Donnée indisponible pour le moment : {exc}")
        return pd.DataFrame()


ventes = load("SELECT * FROM gold.fact_vente")
caisse = load("SELECT * FROM gold.fact_caisse")
prospection = load("SELECT * FROM gold.fact_prospection")

if ventes.empty and caisse.empty and prospection.empty:
    st.info(
        "Aucune donnée dans gold pour le moment. Exécute d'abord "
        "`python src/etl/run_pipeline.py` une fois les fichiers sources déposés "
        "et les étapes 6/9/10 complétées."
    )
    st.stop()

col1, col2, col3 = st.columns(3)
col1.metric(
    "CA total (ventes)",
    f"{ventes['ca'].sum():,.0f}" if "ca" in ventes.columns and not ventes.empty else "—",
)
col2.metric("Nb billets vendus", len(ventes))
if not caisse.empty and "montant" in caisse.columns:
    encaisse = caisse.loc[caisse["type_mouvement"] == "encaissement", "montant"].sum()
    decaisse = caisse.loc[caisse["type_mouvement"] == "decaissement", "montant"].sum()
    col3.metric("Solde caisse (période)", f"{encaisse - decaisse:,.0f}")
else:
    col3.metric("Solde caisse (période)", "—")

st.subheader("Top destinations")
if not ventes.empty and "destination_id" in ventes.columns:
    st.bar_chart(ventes["destination_id"].value_counts().head(10))
else:
    st.write("Pas encore de données de destination.")

st.subheader("Top compagnies")
if not ventes.empty and "compagnie_id" in ventes.columns:
    st.bar_chart(ventes["compagnie_id"].value_counts().head(10))
else:
    st.write("Pas encore de données de compagnie.")

st.subheader("Performance par agent")
if not ventes.empty and "agent_id" in ventes.columns and "ca" in ventes.columns:
    st.dataframe(ventes.groupby("agent_id")["ca"].sum().sort_values(ascending=False))
else:
    st.write("Pas encore de données par agent.")

st.subheader("Entonnoir de prospection")
if not prospection.empty and "statut_prospect" in prospection.columns:
    st.bar_chart(prospection["statut_prospect"].value_counts())
else:
    st.write("Pas encore de données de prospection.")
