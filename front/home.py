import pandas as pd
import plotly.express as px
import streamlit as st

from front.api_client import delete, get, post


def _plot_results(rows, prefix):
    frame = pd.DataFrame(rows)
    if frame.empty:
        return
    numeric = list(frame.select_dtypes(include="number").columns)
    dimensions = [c for c in frame.columns if c not in numeric]
    if not dimensions and len(numeric) > 1:
        dimensions = numeric[:-1]
    st.dataframe(frame, use_container_width=True, hide_index=True)
    if not numeric:
        st.caption("Pour tracer un graphique, le résultat doit contenir une colonne de catégorie et une colonne numérique.")
        return
    if len(numeric) == 1 and not dimensions:
        chart = px.histogram(frame, x=numeric[0], title=f"Distribution de {numeric[0]}")
        st.plotly_chart(chart, use_container_width=True)
        return
    x = st.selectbox("Catégorie (axe X)", dimensions, key=f"{prefix}_x")
    measures = [column for column in numeric if column != x]
    if not measures:
        measures = numeric
    y = st.selectbox("Mesure (axe Y)", measures, key=f"{prefix}_y")
    chart_type = st.selectbox("Type de graphique", ["Barres", "Ligne", "Nuage de points"], key=f"{prefix}_type")
    if chart_type == "Ligne":
        chart = px.line(frame, x=x, y=y, markers=True, title=f"{y} par {x}")
    elif chart_type == "Nuage de points":
        chart = px.scatter(frame, x=x, y=y, title=f"{y} par {x}")
    else:
        chart = px.bar(frame, x=x, y=y, title=f"{y} par {x}")
    chart.update_layout(xaxis_title=x, yaxis_title=y, margin=dict(l=20, r=20, t=55, b=20))
    st.plotly_chart(chart, use_container_width=True)


def render_home():
    st.title("🎓 EduData Intelligence")
    st.caption("Interrogez les sources en langage naturel, contrôlez le plan, puis visualisez les résultats réellement calculés.")
    tabs = st.tabs(["Assistant", "Sources", "Fichiers", "État du système"])

    with tabs[0]:
        st.subheader("Questionner une ou plusieurs sources")
        st.info("Le modèle propose un plan structuré. Le backend vérifie le schéma, exécute les lectures autorisées et renvoie les lignes utilisées pour le graphique.")
        try:
            sources = get("/api/sources")
            files = get("/api/files")
        except Exception as exc:
            st.error(f"API indisponible : {exc}")
            sources, files = [], []
        with st.form("query_form"):
            question = st.text_area("Question en français", placeholder="Ex. : Compare la moyenne des notes et le taux de présence par département.")
            selected_sources = st.multiselect("Bases de données", sources,
                                              format_func=lambda s: f'{s["name"]} ({s["kind"]})')
            tabular_files = [f for f in files if not f["filename"].lower().endswith(".pdf")]
            selected_files = st.multiselect("Fichiers tabulaires importés", tabular_files,
                                            format_func=lambda f: f'{f["filename"]} · {f["id"][:8]}')
            submitted = st.form_submit_button("Exécuter l’analyse", type="primary")
        if submitted:
            st.session_state.pop("last_query_result", None)
            if not question.strip():
                st.warning("Écris une question avant de lancer l'analyse.")
            elif not selected_sources and not selected_files:
                st.warning("Sélectionne au moins une base ou un fichier.")
            else:
                with st.spinner("Découverte des schémas, validation du plan et lecture des données…"):
                    try:
                        result = post("/api/query", json={
                            "question": question,
                            "source_ids": [s["id"] for s in selected_sources],
                            "file_ids": [f["id"] for f in selected_files],
                        })
                        st.session_state["last_query_result"] = result
                    except Exception as exc:
                        st.error(f"L'analyse a échoué : {exc}")
        result = st.session_state.get("last_query_result")
        if result:
            st.subheader("Résultat de la dernière analyse")
            if result.get("data_executed"):
                st.success(result.get("answer", "Données calculées."))
                if result.get("plan_explanation"):
                    st.caption(result["plan_explanation"])
                _plot_results(result.get("rows", []), "query_result")
                with st.expander("Plan d'exécution validé"):
                    st.json(result.get("plan", {}))
                with st.expander("Provenance et jointures"):
                    st.json(result.get("provenance", []))
                for warning in result.get("warnings", []):
                    st.warning(warning)
            else:
                st.warning(result.get("notice") or result.get("answer", "Aucun résultat exécutable."))
                if result.get("plan"):
                    with st.expander("Plan proposé"):
                        st.json(result["plan"])

    with tabs[1]:
        st.subheader("Enregistrer et vérifier les bases")
        with st.form("source_form"):
            name = st.text_input("Nom de la source", placeholder="SQLite démonstration")
            kind = st.selectbox("Type", ["sqlite", "mongodb", "neo4j"])
            sqlite_file = None
            if kind == "sqlite":
                sqlite_file = st.file_uploader(
                    "Choisir une base SQLite depuis votre ordinateur",
                    type=["sqlite", "sqlite3", "db"],
                    help="Sélectionnez un fichier .sqlite, .sqlite3 ou .db. Il sera copié dans le projet et interrogé en lecture seule.",
                )
                connection = None
            else:
                placeholder = {
                    "mongodb": "mongodb://127.0.0.1:27017/edudata_demo",
                    "neo4j": "bolt://utilisateur:mot_de_passe@127.0.0.1:7687",
                }[kind]
                connection = st.text_input("URI de connexion", placeholder=placeholder, type="password")
            submitted = st.form_submit_button("Ajouter la source")
        if submitted:
            try:
                if kind == "sqlite":
                    if sqlite_file is None:
                        st.error("Choisis d'abord un fichier SQLite avec le bouton de parcours.")
                        st.stop()
                    post("/api/sources/sqlite-upload", data={"name": name}, files={
                        "file": (sqlite_file.name, sqlite_file.getvalue(), sqlite_file.type or "application/octet-stream")
                    })
                else:
                    post("/api/sources", json={"name": name, "kind": kind, "connection": connection})
                st.success("Source enregistrée.")
                st.rerun()
            except Exception as exc:
                st.error(f"Impossible d'enregistrer la source : {exc}")
        try:
            for source in get("/api/sources"):
                with st.expander(f'{source["name"]} · {source["kind"]}'):
                    c1, c2, c3 = st.columns(3)
                    if c1.button("Tester la connexion", key=f'test_{source["id"]}'):
                        try:
                            result = post(f'/api/sources/{source["id"]}/test')
                            (st.success if result.get("ok") else st.error)(result.get("message"))
                        except Exception as exc:
                            st.error(f"Test de connexion impossible : {exc}")
                    if c2.button("Découvrir le schéma", key=f'schema_{source["id"]}'):
                        try:
                            st.json(get(f'/api/sources/{source["id"]}/schema'))
                        except Exception as exc:
                            st.error(f"Schéma indisponible : {exc}")
                    if c3.button("Supprimer", key=f'delete_{source["id"]}', type="secondary"):
                        try:
                            delete(f'/api/sources/{source["id"]}')
                            st.session_state["source_deleted_message"] = f'Source « {source["name"]} » supprimée de l’application.'
                            st.rerun()
                        except Exception as exc:
                            st.error(f"Impossible de supprimer la source : {exc}")
            deleted_message = st.session_state.pop("source_deleted_message", None)
            if deleted_message:
                st.success(deleted_message)
        except Exception as exc:
            st.warning(f"Impossible de charger les sources : {exc}")

    with tabs[2]:
        st.subheader("Importer et analyser les fichiers")
        uploaded = st.file_uploader("Choisis un CSV, Excel (.xlsx/.xls), JSON ou PDF", type=["pdf", "csv", "xlsx", "xls", "json"])
        if uploaded and st.button("Importer le fichier"):
            try:
                result = post("/api/files/upload", files={"file": (uploaded.name, uploaded.getvalue(), uploaded.type)})
                st.success(f'Fichier importé : {result["filename"]}')
                st.json(result)
                st.rerun()
            except Exception as exc:
                st.error(f"Échec de l'import : {exc}")
        try:
            files = get("/api/files")
            if files:
                st.dataframe(pd.DataFrame(files), use_container_width=True, hide_index=True)
                tabular_files = [f for f in files if not f["filename"].lower().endswith(".pdf")]
                selection = st.selectbox("Fichier tabulaire à analyser", tabular_files,
                                         format_func=lambda f: f'{f["filename"]} · {f["id"][:8]}', key="analysis_file") if tabular_files else None
                if not tabular_files:
                    st.caption("Il n'y a que des PDF importés. Ils peuvent être interrogés dans l'Assistant, mais pas analysés comme des tableaux.")
                if selection and st.button("Calculer les statistiques"):
                    try:
                        analysis = post(f'/api/files/{selection["id"]}/analyze')
                        st.session_state["last_file_analysis"] = analysis["analysis"]
                    except Exception as exc:
                        st.error(f"Analyse impossible : {exc}")
            else:
                st.caption("Aucun fichier importé pour le moment.")
        except Exception as exc:
            st.warning(f"Impossible de charger les fichiers : {exc}")
        analysis = st.session_state.get("last_file_analysis")
        if analysis:
            st.metric("Lignes", analysis["rows"])
            st.metric("Colonnes", analysis["columns_count"])
            st.json(analysis)

    with tabs[3]:
        st.subheader("État du système")
        try:
            st.json(get("/api/health"))
            st.json(get("/api/models/status"))
        except Exception as exc:
            st.error(f"API indisponible : {exc}")
