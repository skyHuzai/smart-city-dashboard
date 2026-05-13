import streamlit as st
import pandas as pd
import requests
import plotly.express as px
import plotly.graph_objects as go

st.set_page_config(page_title="Smart City Dashboard", page_icon="🏙️", layout="wide")

# ─── Configuration API ─────────────────────────────────────────────────────
import os
API_URL = os.getenv("API_URL", "http://backend:8000")

@st.cache_data(ttl=300)
def api_get(endpoint: str, params: dict = None):
    """Appel générique à l'API FastAPI."""
    try:
        resp = requests.get(f"{API_URL}{endpoint}", params=params, timeout=10)
        resp.raise_for_status()
        return resp.json()
    except Exception as e:
        st.error(f"Erreur API ({endpoint}): {e}")
        return None

# ─── Sidebar ───────────────────────────────────────────────────────────────
st.sidebar.title("🏙️ Smart City Dashboard")
st.sidebar.markdown("*Interface analytique interne*")
st.sidebar.markdown("---")

# Charger la liste des villes
villes_data = api_get("/villes")
villes_noms = [v["nom"] for v in villes_data] if villes_data else ["Paris", "Lyon", "Marseille", "Bordeaux"]

st.sidebar.markdown("### Filtres")
ville_selectionnee = st.sidebar.selectbox("Ville", villes_noms, index=0)

st.sidebar.markdown("---")
st.sidebar.markdown("### Sources de données")
st.sidebar.markdown("""
- 🚄 **SNCF Open Data** — Régularité TGV
- 🌡️ **Open-Meteo** — Météo historique
- 🌫️ **Open-Meteo Air** — Qualité de l'air
""")

# ─── Page Principale : Vue d'ensemble ──────────────────────────────────────
st.title("📊 Tableau de Bord National")
st.markdown("Analyse croisée des données de transport, météo et qualité de l'air.")

# KPIs en haut
scores = api_get("/indicateurs/score-qualite-vie")
if scores:
    cols = st.columns(4)
    
    # Trouver la ville sélectionnée
    ville_score = next((s for s in scores if s["ville"] == ville_selectionnee), None)
    
    if ville_score:
        cols[0].metric("🏆 Score QVT", f"{ville_score['score_total']:.1f}/100", 
                        help="Score Qualité de Vie Territoriale (Transport 40% + Air 30% + Météo 30%)")
        cols[1].metric("🚄 Taux de Retard", f"{ville_score['avg_taux_retard']:.1f}%",
                        help="Taux de retard moyen des TGV")
        cols[2].metric("🌫️ NO2 moyen", f"{ville_score['avg_no2']:.1f} µg/m³",
                        help="Concentration moyenne de dioxyde d'azote")
        cols[3].metric("🌡️ Température", f"{ville_score['avg_temperature']:.1f}°C",
                        help="Température moyenne")

st.markdown("---")

# ─── Indicateur 1 : Corrélation Pluie / Retards ───────────────────────────
st.subheader("1. 🌧️ Corrélation Précipitations ↔ Retards SNCF")

corr_data = api_get("/indicateurs/correlation-pluie-retards", {"ville": ville_selectionnee})
if corr_data and corr_data.get("data"):
    col1, col2 = st.columns([3, 1])
    
    df_corr = pd.DataFrame(corr_data["data"])
    fig_corr = px.scatter(
        df_corr, x="precipitations", y="taux_retard",
        color="ville" if len(df_corr["ville"].unique()) > 1 else None,
        trendline="ols",
        labels={"precipitations": "Précipitations (mm)", "taux_retard": "Taux de Retard (%)"},
        title=f"Impact de la pluie sur les retards — {ville_selectionnee}"
    )
    col1.plotly_chart(fig_corr, use_container_width=True)
    
    with col2:
        pearson = corr_data.get("pearson_r")
        if pearson is not None:
            st.metric("Coefficient de Pearson", f"{pearson:.4f}")
            st.info(corr_data.get("pearson_p_interpretation", ""))
        else:
            st.warning("Pas assez de données pour calculer la corrélation.")
else:
    st.info("Données de corrélation insuffisantes (les données météo et SNCF doivent couvrir les mêmes mois).")

st.markdown("---")

# ─── Indicateur 2 : Saisonnalité Pollution ─────────────────────────────────
st.subheader("2. 🌫️ Saisonnalité de la Pollution (NO2 & PM10)")

saison_data = api_get("/indicateurs/saisonnalite-pollution")
if saison_data:
    df_saison = pd.DataFrame(saison_data)
    
    tab1, tab2 = st.tabs(["NO2", "PM10"])
    
    with tab1:
        fig_no2 = px.line(
            df_saison, x="mois", y="avg_no2", color="ville",
            title="Concentration moyenne de NO2 par mois et par ville",
            labels={"mois": "Mois", "avg_no2": "NO2 (µg/m³)"},
            markers=True
        )
        fig_no2.update_xaxes(dtick=1)
        st.plotly_chart(fig_no2, use_container_width=True)
    
    with tab2:
        fig_pm10 = px.line(
            df_saison, x="mois", y="avg_pm10", color="ville",
            title="Concentration moyenne de PM10 par mois et par ville",
            labels={"mois": "Mois", "avg_pm10": "PM10 (µg/m³)"},
            markers=True
        )
        fig_pm10.update_xaxes(dtick=1)
        st.plotly_chart(fig_pm10, use_container_width=True)
else:
    st.warning("Aucune donnée de pollution disponible.")

st.markdown("---")

# ─── Indicateur 3 : Villes Résilientes ─────────────────────────────────────
st.subheader("3. 🏋️ Classement des Villes Résilientes")
st.markdown("*Score de résilience = capacité à maintenir le service ferroviaire malgré les intempéries*")

resil_data = api_get("/indicateurs/resilience")
if resil_data:
    df_resil = pd.DataFrame(resil_data)
    
    fig_resil = px.bar(
        df_resil, x="ville", y="score_resilience",
        color="score_resilience", color_continuous_scale="RdYlGn",
        title="Score de Résilience (100 = parfait, 0 = service très perturbé)",
        labels={"score_resilience": "Score", "ville": "Ville"},
        text="score_resilience"
    )
    fig_resil.update_traces(texttemplate='%{text:.1f}', textposition='outside')
    st.plotly_chart(fig_resil, use_container_width=True)
    
    # Détails dans un expander
    with st.expander("📋 Détails du classement"):
        st.dataframe(df_resil, use_container_width=True)
else:
    st.warning("Données de résilience insuffisantes (nécessite des mois pluvieux avec données SNCF).")

st.markdown("---")

# ─── Indicateur 4 : Heatmap Retards ────────────────────────────────────────
st.subheader("4. 🗓️ Heatmap des Retards (Mois × Jour de la semaine)")

heatmap_data = api_get("/indicateurs/heatmap-retards", {"ville": ville_selectionnee})
if heatmap_data:
    df_heat = pd.DataFrame(heatmap_data)
    
    # Pivoter pour créer la matrice heatmap
    pivot = df_heat.pivot_table(index='jour_nom', columns='mois', values='avg_taux_retard', aggfunc='mean')
    
    # Réordonner les jours
    jours_order = ['Lun', 'Mar', 'Mer', 'Jeu', 'Ven', 'Sam', 'Dim']
    pivot = pivot.reindex([j for j in jours_order if j in pivot.index])
    
    mois_noms = ['Jan', 'Fév', 'Mar', 'Avr', 'Mai', 'Jun', 'Jul', 'Aoû', 'Sep', 'Oct', 'Nov', 'Déc']
    pivot.columns = [mois_noms[c-1] if c <= 12 else str(c) for c in pivot.columns]
    
    fig_heat = px.imshow(
        pivot,
        labels=dict(x="Mois", y="Jour de la semaine", color="Taux de retard (%)"),
        color_continuous_scale="YlOrRd",
        aspect="auto",
        title=f"Taux de retard moyen — {ville_selectionnee}"
    )
    st.plotly_chart(fig_heat, use_container_width=True)
else:
    st.warning("Pas de données de heatmap disponibles.")

st.markdown("---")

# ─── Indicateur 5 : Score QVT + Carte ──────────────────────────────────────
st.subheader("5. 🗺️ Score Qualité de Vie Territoriale par Ville")

if scores:
    df_scores = pd.DataFrame(scores)
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        # Radar chart pour la ville sélectionnée
        if ville_score:
            categories = ['Transport', 'Air', 'Météo']
            values = [ville_score['score_transport'], ville_score['score_air'], ville_score['score_meteo']]
            
            fig_radar = go.Figure()
            fig_radar.add_trace(go.Scatterpolar(
                r=values + [values[0]],
                theta=categories + [categories[0]],
                fill='toself',
                name=ville_selectionnee
            ))
            fig_radar.update_layout(
                polar=dict(radialaxis=dict(visible=True, range=[0, 100])),
                showlegend=True,
                title=f"Profil QVT — {ville_selectionnee}"
            )
            st.plotly_chart(fig_radar, use_container_width=True)
    
    with col2:
        # Classement général
        st.markdown("**🏆 Classement QVT**")
        for i, s in enumerate(scores):
            medal = "🥇" if i == 0 else "🥈" if i == 1 else "🥉" if i == 2 else f"{i+1}."
            st.markdown(f"{medal} **{s['ville']}** — {s['score_total']:.1f}/100")

st.markdown("---")

# ─── Bonus : Prédiction ML ─────────────────────────────────────────────────
st.subheader("🤖 Prédictions ML (XGBoost)")

tab_retards, tab_pollution = st.tabs(["🚄 Retards SNCF", "🌫️ Pollution NO2"])

with tab_retards:
    predictions = api_get("/predict/retards")
    if predictions and predictions.get("predictions"):
        df_pred = pd.DataFrame(predictions["predictions"])
        
        fig_pred = px.bar(
            df_pred, x="ville", y="taux_retard_predit",
            color="taux_retard_predit", color_continuous_scale="RdYlGn_r",
            title="Taux de retard estimé pour le mois prochain",
            labels={"taux_retard_predit": "Taux prédit (%)", "ville": "Ville"},
            text="taux_retard_predit"
        )
        fig_pred.update_traces(texttemplate='%{text:.1f}%', textposition='outside')
        st.plotly_chart(fig_pred, use_container_width=True)
        
        # Info modèle
        model_info = predictions.get("model_info", {})
        st.caption(f"Modèle : {model_info.get('type', 'N/A')} | Chargé : {'✅' if model_info.get('loaded') else '❌ (fallback statistique)'}")

with tab_pollution:
    predictions_poll = api_get("/predict/pollution")
    if predictions_poll and predictions_poll.get("predictions"):
        df_poll = pd.DataFrame(predictions_poll["predictions"])
        
        fig_poll = px.bar(
            df_poll, x="ville", y="no2_predit",
            color="no2_predit", color_continuous_scale="YlOrRd",
            title="Concentration NO2 prédite pour demain (µg/m³)",
            labels={"no2_predit": "NO2 prédit (µg/m³)", "ville": "Ville"},
            text="no2_predit"
        )
        fig_poll.update_traces(texttemplate='%{text:.1f}', textposition='outside')
        st.plotly_chart(fig_poll, use_container_width=True)
        
        model_info_poll = predictions_poll.get("model_info", {})
        st.caption(f"Modèle : {model_info_poll.get('type', 'N/A')} | Target : {model_info_poll.get('target', 'N/A')}")

st.markdown("---")

# ─── Clustering K-Means ───────────────────────────────────────────────────
st.subheader("🗺️ Clustering K-Means — Profils de Villes")

clustering_data = api_get("/clustering/")
if clustering_data and clustering_data.get("villes"):
    df_cluster = pd.DataFrame(clustering_data["villes"])
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        # Carte des clusters
        if "lat" in df_cluster.columns and "lon" in df_cluster.columns:
            fig_map = px.scatter_mapbox(
                df_cluster, lat="lat", lon="lon",
                color="cluster_name",
                hover_name="ville_nom",
                hover_data={"region": True, "cluster_name": True},
                size_max=15,
                zoom=5,
                center={"lat": 46.5, "lon": 2.5},
                mapbox_style="carto-positron",
                title="Segmentation géographique des villes",
                height=500
            )
            fig_map.update_traces(marker=dict(size=14))
            st.plotly_chart(fig_map, use_container_width=True)
    
    with col2:
        st.markdown(f"**📊 {clustering_data['n_clusters']} clusters identifiés**")
        st.markdown(f"Silhouette Score : **{clustering_data.get('silhouette_score', 0):.4f}**")
        st.markdown("---")
        
        profiles = clustering_data.get("cluster_profiles", {})
        for cid, profile in profiles.items():
            emoji_map = {
                "Éco-Performante": "🌿",
                "Urbaine Dense": "🏙️",
                "Transport Fragile": "⚠️",
                "Équilibrée": "⚖️",
                "Modérée": "📊",
                "Zone Critique": "🚨",
            }
            name = profile.get("name", f"Cluster {cid}")
            emoji = next((e for k, e in emoji_map.items() if k in name), "📌")
            st.markdown(f"{emoji} **{name}** ({profile.get('n_villes', 0)} villes)")
            st.markdown(f"  {', '.join(profile.get('villes', []))}")
    
    # Radar comparatif des clusters
    with st.expander("📊 Profils détaillés des clusters"):
        fig_radar = go.Figure()
        
        feature_labels = {
            'avg_taux_retard': 'Retards',
            'avg_trains_annules': 'Annulations',
            'avg_no2': 'NO2',
            'avg_pm10': 'PM10',
            'avg_temperature': 'Température',
            'avg_precipitations': 'Précipitations',
        }
        
        for cid, profile in profiles.items():
            avg_vals = profile.get("avg_values", {})
            cats = []
            vals = []
            for feat, label in feature_labels.items():
                if feat in avg_vals:
                    cats.append(label)
                    vals.append(avg_vals[feat])
            
            if cats:
                fig_radar.add_trace(go.Scatterpolar(
                    r=vals + [vals[0]],
                    theta=cats + [cats[0]],
                    fill='toself',
                    name=profile.get("name", f"Cluster {cid}")
                ))
        
        fig_radar.update_layout(
            polar=dict(radialaxis=dict(visible=True)),
            showlegend=True,
            title="Comparaison des profils de clusters",
            height=500
        )
        st.plotly_chart(fig_radar, use_container_width=True)

st.markdown("---")

# ─── Métriques ML ─────────────────────────────────────────────────────────
with st.expander("📈 Métriques des Modèles ML"):
    metrics = api_get("/predict/metrics")
    if metrics:
        col_m1, col_m2 = st.columns(2)
        
        with col_m1:
            st.markdown("**🚄 Modèle Retards SNCF**")
            if metrics.get("retards"):
                m = metrics["retards"]
                st.metric("RMSE", f"{m.get('rmse', 'N/A')}")
                st.metric("MAE", f"{m.get('mae', 'N/A')}")
                st.metric("R²", f"{m.get('r2', 'N/A')}")
                
                fi = m.get("feature_importance", {})
                if fi:
                    df_fi = pd.DataFrame([
                        {"Feature": k, "Importance": v}
                        for k, v in fi.items()
                    ])
                    fig_fi = px.bar(df_fi, x="Importance", y="Feature", orientation='h',
                                   title="Feature Importance — Retards",
                                   color="Importance", color_continuous_scale="Viridis")
                    st.plotly_chart(fig_fi, use_container_width=True)
        
        with col_m2:
            st.markdown("**🌫️ Modèle Pollution NO2**")
            if metrics.get("pollution"):
                m = metrics["pollution"]
                st.metric("RMSE", f"{m.get('rmse', 'N/A')}")
                st.metric("MAE", f"{m.get('mae', 'N/A')}")
                st.metric("R²", f"{m.get('r2', 'N/A')}")
                
                fi = m.get("feature_importance", {})
                if fi:
                    df_fi = pd.DataFrame([
                        {"Feature": k, "Importance": v}
                        for k, v in fi.items()
                    ])
                    fig_fi = px.bar(df_fi, x="Importance", y="Feature", orientation='h',
                                   title="Feature Importance — Pollution",
                                   color="Importance", color_continuous_scale="Viridis")
                    st.plotly_chart(fig_fi, use_container_width=True)

st.markdown("---")
st.caption("Smart City Dashboard v2.0 — Données provenant de SNCF Open Data, Open-Meteo et Open-Meteo Air Quality")

