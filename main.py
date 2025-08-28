
import streamlit as st
import pandas as pd
import numpy as np

st.set_page_config(page_title="Caries & Rinitis Alergica - Analisis y Prevencion", layout="wide")

# ========= Helpers =========
@st.cache_data
def get_article_tables():
    ar_table = pd.DataFrame({
        "Periodo": ["Total (1-9 a)", "Primarios (1-5 a)", "Transicion (6-9 a)"],
        "Caries_AR": [1.03, 0.60, 1.58],
        "Caries_No_AR": [0.89, 0.48, 1.40],
        "Rest_AR": [1.09, 0.63, 1.66],
        "Rest_No_AR": [0.99, 0.58, 1.55],
        "Ratio_Caries": [1.16, 1.25, 1.13],
        "P_adj_Caries": ["<.001", "<.001", "<.001"]
    })
    as_table = pd.DataFrame({
        "Periodo": ["Total (1-9 a)", "Primarios (1-5 a)", "Transicion (6-9 a)"],
        "Caries_AS": [0.97, 0.54, 1.51],
        "Caries_No_AS": [0.92, 0.51, 1.44],
        "Rest_AS": [1.04, 0.58, 1.63],
        "Rest_No_AS": [1.01, 0.56, 1.58],
        "Ratio_Caries": [1.05, 1.07, 1.05],
        "P_adj_Caries": [".873", ".441", ".742"]
    })
    return ar_table, as_table

@st.cache_data
def get_article_metrics():
    return {
        "ar_increase_range": (0.13, 0.25),
        "asthma_effect": 0.00,
        "med_effects": {
            "ah_first_gen": 0.10,
            "ah_second_gen": 0.05,
            "topical_nasal": 0.05,
            "beta2_agonist": 0.05,
        }
    }

def risk_multiplier_from_row(row, metrics):
    base = 1.0
    if bool(row.get("has_ar", False)):
        inc_low, inc_high = metrics["ar_increase_range"]
        base *= (1.0 + (inc_low + inc_high)/2.0)  # ~19%
    meds = metrics["med_effects"]
    if bool(row.get("meds_first_gen_ah", False)):
        base *= (1.0 + meds["ah_first_gen"])
    if bool(row.get("meds_second_gen_ah", False)):
        base *= (1.0 + meds["ah_second_gen"])
    if bool(row.get("meds_topical_nasal", False)):
        base *= (1.0 + meds["topical_nasal"])
    if bool(row.get("meds_beta2", False)):
        base *= (1.0 + meds["beta2_agonist"])
    urb = row.get("urbanization_level", np.nan)
    if pd.notna(urb):
        try:
            urb = float(urb)
            if urb <= 2: base *= 1.05
            elif urb >= 6: base *= 0.98
        except Exception:
            pass
    visits = row.get("dental_visits_per_year", np.nan)
    if pd.notna(visits):
        try:
            visits = float(visits)
            base *= max(0.8, 1.0 - 0.05*(visits-1))
        except Exception:
            pass
    return base

def classify_risk(mult):
    if mult < 0.95: return "Bajo"
    if mult < 1.15: return "Moderado"
    if mult < 1.35: return "Alto"
    return "Muy alto"

def prevention_tips(row):
    tips = []
    if bool(row.get("has_ar", False)):
        tips.append("Control clinico de la rinitis alergica y educacion en respiracion nasal (evitar boca abierta).")
        tips.append("Refuerzo de higiene oral: cepillado 2-3x/dia + pasta fluorada acorde a la edad.")
        tips.append("Controles odontologicos cada 6 meses (fluorizacion si procede).")
    if any([bool(row.get("meds_first_gen_ah", False)),
            bool(row.get("meds_second_gen_ah", False)),
            bool(row.get("meds_topical_nasal", False)),
            bool(row.get("meds_beta2", False))]):
        tips.append("Hidratacion y enjuagues con agua tras medicacion para reducir boca seca.")
    if tips == []:
        tips.append("Mantener higiene oral y visitas odontologicas periodicas.")
    seen = set()
    tips = [t for t in tips if not (t in seen or seen.add(t))]
    return " • " + "\n • ".join(tips)

# ========= Sidebar =========
st.sidebar.title("Navegacion")
section = st.sidebar.radio(
    "Ir a:",
    ["1) Analisis basado en el articulo", "2) Cargar/Agregar pacientes y evaluar riesgo", "3) Conclusion: relacion AR/AS - caries"]
)

st.sidebar.markdown("---")
st.sidebar.subheader("Sobre el modelo")
st.sidebar.write(
    "Este demo usa multiplicadores heuristicos basados en relaciones direccionales del articulo. "
    "No es un modelo clinico validado; usese como apoyo exploratorio."
)

# ========= 1) Insights del articulo =========
if section.startswith("1"):
    st.title("Rinitis alergica y caries infantil: analisis del articulo")
    st.caption("Fuente: Chuang CY, Sun HL, Ku MS. Clinical Otolaryngology (2018).")

    metrics = get_article_metrics()
    ar_low, ar_high = metrics["ar_increase_range"]

    kpi1, kpi2, kpi3, kpi4 = st.columns(4)
    kpi1.metric("Aumento relativo por AR", f"{int((ar_low+ar_high)/2*100)}%",
                f"{int(ar_low*100)}-{int(ar_high*100)}%")
    kpi2.metric("AS -> caries (ajustada por AR)", "No significativa")
    kpi3.metric("Medicacion asociada", "AH 1a/2a, topicos nasales, beta2")
    kpi4.metric("Diseno del estudio", "Cohorte retrospectiva 9 anios")

    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "Cuantitativo",
        "Efecto por edad y sexo",
        "Medicacion y mecanismos",
        "Simulador de carga y costos",
        "Limitaciones y notas"
    ])

    with tab1:
        st.subheader("Resumen cuantitativo (valores del articulo)")
        ar_table, as_table = get_article_tables()
        c1, c2 = st.columns(2)
        with c1:
            st.markdown("**AR vs No-AR** (frecuencia anual de visitas por caries/restauracion)")
            st.dataframe(ar_table)
        with c2:
            st.markdown("**AS vs No-AS** (frecuencia anual; diferencias no significativas tras ajuste)")
            st.dataframe(as_table)
        st.markdown("**Diferencias relativas en caries por AR**")
        st.bar_chart(ar_table.set_index("Periodo")[["Caries_AR","Caries_No_AR"]])
        st.info("AR se asocia con mayor frecuencia de caries en todos los periodos: +25% (1–5 a) y +13% (6–9 a).")

    with tab2:
        st.subheader("Efecto por edad y sexo (del articulo)")
        c3, c4 = st.columns(2)
        with c3:
            st.metric("Primarios (1-5 a): AR vs No-AR", "0.60 vs 0.48", "+25%")
            st.metric("Transicion (6-9 a): AR vs No-AR", "1.58 vs 1.40", "+13%")
        with c4:
            st.write("El aumento por AR se mantiene tras ajustar por confusores y en ambos sexos (tasas de AR mayores en varones).")
        st.markdown("---")
        st.markdown("**Panel de evidencia**")
        st.write("- AR correlaciona con frecuencia de caries; asma no muestra asociacion independiente; restauraciones no directamente.")

    with tab3:
        st.subheader("Medicacion y posibles mecanismos")
        meds = metrics["med_effects"]
        st.markdown("**Hallazgos del articulo**")
        st.write(
            "- AH 1a generacion: asociacion positiva con caries.\n"
            "- AH 2a generacion: asociacion positiva (menor que 1a gen).\n"
            "- Topicos nasales (corticoides): asociacion positiva.\n"
            "- Beta2-agonistas: correlacion positiva en el analisis global."
        )
        st.markdown("**What-if de medicamentos (simulado)**")
        col_m1, col_m2, col_m3, col_m4 = st.columns(4)
        use_1g = col_m1.checkbox("AH 1a gen", value=True)
        use_2g = col_m2.checkbox("AH 2a gen", value=False)
        use_top = col_m3.checkbox("Topico nasal", value=True)
        use_b2 = col_m4.checkbox("Beta2-agonista", value=False)

        base_mult = 1.0 + (ar_low+ar_high)/2.0
        if use_1g: base_mult *= (1 + meds["ah_first_gen"])
        if use_2g: base_mult *= (1 + meds["ah_second_gen"])
        if use_top: base_mult *= (1 + meds["topical_nasal"])
        if use_b2: base_mult *= (1 + meds["beta2_agonist"])
        st.metric("Multiplicador simulado AR + medicacion", f"x{base_mult:.2f}")
        st.caption("Simulacion pedagogica; no validada clinicamente.")

    with tab4:
        st.subheader("Simulador de carga y costos")
        col4a, col4b, col4c, col4d = st.columns(4)
        n_children = col4a.number_input("Ninos evaluados", min_value=100, value=1000, step=100)
        ar_prev = col4b.slider("Prevalencia de AR (%)", 0, 100, 30)
        base_visits = col4c.number_input("Visitas por caries/año (sin AR)", min_value=0.0, value=0.90, step=0.05)
        cost_per_visit = col4d.number_input("Costo por visita", min_value=0.0, value=80000.0, step=1000.0)
        inc = (ar_low+ar_high)/2.0
        n_ar = int(n_children * ar_prev/100.0)
        extra_visits = n_ar * base_visits * inc
        extra_cost = extra_visits * cost_per_visit
        c5, c6 = st.columns(2)
        c5.metric("Consultas adicionales/año", f"{extra_visits:,.1f}")
        c6.metric("Costo adicional estimado", f"{extra_cost:,.0f}")

    with tab5:
        st.subheader("Limitaciones y recomendaciones")
        st.write(
            "- Sin datos de consumo de azucares o flujo salival.\n"
            "- Codigos administrativos; falta de microbiologia oral.\n"
            "- Uso de fluor no detallado.\n"
            "- Asociaciones poblacionales; usar criterio clinico individual."
        )
        st.write(
            "- Controles semestrales, manejo de boca seca si hay medicacion, respiracion nasal, y seguimiento coordinado."
        )

# ========= 2) Cargar/Agregar pacientes y evaluacion =========
if section.startswith("2"):
    st.title("Cargar, agregar pacientes y evaluar riesgo")
    st.write("Puedes **subir un CSV**, **agregar pacientes manualmente** y obtener analisis y graficas automaticas.")

    metrics = get_article_metrics()

    # --- Estado inicial
    if "patients" not in st.session_state:
        st.session_state["patients"] = pd.DataFrame(columns=[
            "patient_id","age","sex","has_ar","has_asthma",
            "meds_first_gen_ah","meds_second_gen_ah","meds_topical_nasal","meds_beta2",
            "urbanization_level","dental_visits_per_year"
        ])

    with st.expander("Subir CSV o combinar con datos existentes"):
        mode = st.radio("Modo de carga", ["Reemplazar con CSV", "Agregar (append) al existente"], horizontal=True)
        file = st.file_uploader("Sube tu CSV", type=["csv"])
        if file is not None:
            df_up = pd.read_csv(file)
            # Normalizacion booleana
            for c in ["has_ar","has_asthma","meds_first_gen_ah","meds_second_gen_ah","meds_topical_nasal","meds_beta2"]:
                if c in df_up.columns:
                    df_up[c] = df_up[c].apply(lambda x: 1 if str(x).strip().lower() in {"1","true","t","yes","y","si","si"} else 0)
                else:
                    df_up[c] = 0
            # Completar columnas faltantes
            if "urbanization_level" not in df_up.columns: df_up["urbanization_level"] = np.nan
            if "dental_visits_per_year" not in df_up.columns: df_up["dental_visits_per_year"] = np.nan

            if mode.startswith("Reemplazar"):
                st.session_state["patients"] = df_up.copy()
            else:
                st.session_state["patients"] = pd.concat([st.session_state["patients"], df_up], ignore_index=True)

            st.success(f"Datos {'reemplazados' if mode.startswith('Reemplazar') else 'agregados'}: {len(df_up)} filas.")

    with st.expander("Agregar paciente manualmente"):
        with st.form("add_patient"):
            c1, c2, c3, c4 = st.columns(4)
            patient_id = c1.text_input("patient_id", value=f"P{len(st.session_state['patients'])+1:03d}")
            age = c2.number_input("age (anios)", min_value=0, max_value=18, value=7, step=1)
            sex = c3.selectbox("sex", ["M","F"])
            urban = c4.number_input("urbanization_level (1-7)", min_value=1, max_value=7, value=3, step=1)

            c5, c6, c7 = st.columns(3)
            has_ar = c5.checkbox("has_ar", value=True)
            has_asthma = c6.checkbox("has_asthma", value=False)
            dental_visits = c7.number_input("dental_visits_per_year", min_value=0.0, max_value=6.0, value=1.0, step=0.5)

            c8, c9, c10, c11 = st.columns(4)
            m1 = c8.checkbox("meds_first_gen_ah", value=False)
            m2 = c9.checkbox("meds_second_gen_ah", value=True)
            m3 = c10.checkbox("meds_topical_nasal", value=True)
            m4 = c11.checkbox("meds_beta2", value=False)

            submitted = st.form_submit_button("Agregar paciente")
            if submitted:
                new_row = {
                    "patient_id": patient_id, "age": age, "sex": sex,
                    "has_ar": int(has_ar), "has_asthma": int(has_asthma),
                    "meds_first_gen_ah": int(m1), "meds_second_gen_ah": int(m2),
                    "meds_topical_nasal": int(m3), "meds_beta2": int(m4),
                    "urbanization_level": urban, "dental_visits_per_year": dental_visits
                }
                st.session_state["patients"] = pd.concat([st.session_state["patients"], pd.DataFrame([new_row])], ignore_index=True)
                st.success("Paciente agregado.")

    # Editor (permite editar celdas)
    st.markdown("### Editor de datos")
    edited_df = st.data_editor(st.session_state["patients"], num_rows="dynamic", use_container_width=True)
    st.session_state["patients"] = edited_df

    # Calcular riesgo y recomendaciones
    df = st.session_state["patients"].copy()
    if not df.empty:
        multipliers = []
        for _, row in df.iterrows():
            multipliers.append(risk_multiplier_from_row(row, metrics))
        df["risk_multiplier"] = multipliers
        df["risk_category"] = df["risk_multiplier"].apply(classify_risk)

        def _tips_apply(r):
            try:
                return prevention_tips(r)
            except Exception:
                return ""
        df["prevention"] = df.apply(_tips_apply, axis=1)

        st.markdown("### Resultados")
        st.dataframe(df, use_container_width=True)

        # Descarga
        st.download_button(
            "Descargar resultados (CSV)",
            data=df.to_csv(index=False).encode("utf-8"),
            file_name="pacientes_riesgo_caries_resultados.csv",
            mime="text/csv"
        )

        # --- Graficas automaticas
        st.markdown("## Graficas")
        # 1) Riesgo medio por AR vs No-AR
        df_g = df.copy()
        df_g["AR"] = df_g["has_ar"].map({1:"Con AR", 0:"Sin AR"})
        mean_by_ar = df_g.groupby("AR")["risk_multiplier"].mean().reset_index()
        st.markdown("**Riesgo medio (multiplicador) segun AR**")
        st.bar_chart(mean_by_ar.set_index("AR"))

        # 2) Distribucion por categoria de riesgo
        st.markdown("**Distribucion de pacientes por categoria de riesgo**")
        counts = df["risk_category"].value_counts().reindex(["Bajo","Moderado","Alto","Muy alto"]).fillna(0)
        st.bar_chart(counts)

        # 3) Scatter edad vs multiplicador (si hay edades)
        if "age" in df.columns:
            st.markdown("**Edad vs. multiplicador de riesgo**")
            st.scatter_chart(df[["age","risk_multiplier"]].rename(columns={"age":"x","risk_multiplier":"y"}))

        # 4) Proporcion de medicacion
        st.markdown("**Uso de medicacion (proporcion)**")
        meds_cols = ["meds_first_gen_ah","meds_second_gen_ah","meds_topical_nasal","meds_beta2"]
        meds_prop = {c:int(df[c].sum()) for c in meds_cols if c in df.columns}
        if meds_prop:
            meds_df = pd.DataFrame({"medicamento": list(meds_prop.keys()), "n_pacientes": list(meds_prop.values())})
            st.bar_chart(meds_df.set_index("medicamento"))

        # 5) Tabla resumen por sexo/AR
        st.markdown("**Resumen por sexo y AR**")
        summary = df.groupby(["sex","has_ar"]).agg(
            n=("patient_id","count"),
            risk_mean=("risk_multiplier","mean")
        ).reset_index()
        summary["has_ar"] = summary["has_ar"].map({1:"Con AR",0:"Sin AR"})
        st.dataframe(summary)

    else:
        st.info("Aun no hay pacientes cargados. Sube un CSV o agrega pacientes manualmente.")

st.markdown("---")
st.caption("Demo educativo; no sustituye juicio clinico. Parametros de riesgo son heuristicos basados en el articulo.")


# ========= 3) Conclusion: Relacion AR/AS con caries =========
if section.startswith("3"):
    st.title("Conclusion: ¿Hay relacion entre rinitis alergica / asma y caries?")
    st.caption("Basado en la evidencia del articulo y, si cargas datos con 'caries_visits', tambien en tus datos.")

    # Evidencia del articulo (resumen concluyente)
    st.subheader("Evidencia del articulo (alta confianza)")
    with st.container():
        c1, c2 = st.columns(2)
        c1.success("La rinitis alergica se asocia con mayor frecuencia de caries en **todas** las edades evaluadas.")
        c2.info("El asma **no** muestra una asociacion independiente con caries al ajustar por rinitis alergica.")
    st.markdown("- Incremento relativo por AR (visitas por caries/año): **~13–25%** segun periodo dentario.")
    st.markdown("- Medicacion (antihistaminicos 1a/2a, topicos nasales) se asocia adicionalmente a mayor frecuencia.")

    st.markdown("---")

    # Verificacion con datos del usuario (si existen y traen 'caries_visits' o 'caries_visits_y')
    st.subheader("Verificacion con tus datos (si incluyes columna 'caries_visits' o 'caries_visits_y')")
    df_all = st.session_state.get("patients", pd.DataFrame()).copy()
    colname = None
    for candidate in ["caries_visits", "caries_visits_y"]:
        if candidate in df_all.columns:
            colname = candidate
            break

    if df_all.empty:
        st.warning("Aun no hay pacientes cargados. Ve a la seccion 2 para subir o agregar pacientes.")
    else:
        if colname is None:
            st.info("Tus datos no incluyen la columna de resultado 'caries_visits' (o 'caries_visits_y'). "
                    "Si la agregas, se calcularan comparaciones y un modelo de regresion sencillo.")
        else:
            st.write(f"Usando columna de resultado: **{colname}**")

            # Limpieza basica
            dfm = df_all.dropna(subset=[colname]).copy()
            if dfm.empty:
                st.warning("No hay valores no nulos en la columna de caries seleccionada.")
            else:
                # Comparacion de medias: AR vs sin AR
                dfm["AR"] = dfm["has_ar"].map({1:"Con AR",0:"Sin AR"})
                mean_by_ar = dfm.groupby("AR")[colname].mean().reset_index()
                st.markdown("**Media de visitas por caries/año segun AR**")
                st.dataframe(mean_by_ar)
                st.bar_chart(mean_by_ar.set_index("AR"))

                # Comparacion de medias: AS vs sin AS
                dfm["AS"] = dfm["has_asthma"].map({1:"Con AS",0:"Sin AS"})
                mean_by_as = dfm.groupby("AS")[colname].mean().reset_index()
                st.markdown("**Media de visitas por caries/año segun AS**")
                st.dataframe(mean_by_as)
                st.bar_chart(mean_by_as.set_index("AS"))

                # Modelo lineal OLS simple: caries ~ has_ar + has_asthma + age + sex(F=1) + visitas odontologicas
                try:
                    X_cols = []
                    X = []
                    y = dfm[colname].astype(float).values
                    # Intercepto
                    X_cols.append("intercept")
                    X.append(np.ones(len(dfm)))
                    # Predictores
                    for name, series in [
                        ("has_ar", dfm["has_ar"].astype(float)),
                        ("has_asthma", dfm["has_asthma"].astype(float)),
                        ("age", dfm.get("age", pd.Series(np.zeros(len(dfm))))),
                        ("sex_F", (dfm.get("sex", pd.Series(["M"]*len(dfm)))=="F").astype(float)),
                        ("dental_visits_per_year", dfm.get("dental_visits_per_year", pd.Series(np.zeros(len(dfm)))))
                    ]:
                        X_cols.append(name)
                        X.append(series.fillna(0).astype(float).values)
                    X = np.vstack(X).T  # n x p

                    # Estimacion OLS
                    XtX = X.T @ X
                    Xty = X.T @ y
                    beta = np.linalg.lstsq(XtX, Xty, rcond=None)[0] if X.shape[1]==X.shape[0]==0 else np.linalg.solve(XtX, Xty)

                    # Errores estandar (asumiendo homocedasticidad)
                    yhat = X @ beta
                    resid = y - yhat
                    n, p = X.shape
                    sigma2 = (resid @ resid) / max(1, (n - p))
                    cov = sigma2 * np.linalg.inv(XtX)
                    se = np.sqrt(np.diag(cov))
                    tvals = beta / np.where(se==0, np.nan, se)

                    # p-val aprox normal (dos colas)
                    import math
                    def p_from_t(t):
                        # Aproximacion normal
                        z = abs(t)
                        return 2.0 * (1.0 - 0.5*(1 + math.erf(z/np.sqrt(2))))

                    pvals = [p_from_t(t) if not np.isnan(t) else np.nan for t in tvals]

                    res_df = pd.DataFrame({
                        "coef": beta,
                        "se": se,
                        "t": tvals,
                        "p_approx": pvals
                    }, index=X_cols)

                    st.markdown("### Regresion lineal: caries_visits ~ AR + AS + edad + sexo(F) + visitas dentales")
                    st.dataframe(res_df.round(4))

                    # Conclusiones simples basadas en los coeficientes
                    msg = []
                    if not np.isnan(res_df.loc["has_ar","p_approx"]) and res_df.loc["has_ar","p_approx"] < 0.05 and res_df.loc["has_ar","coef"] > 0:
                        msg.append("En **tus datos**, la rinitis alergica se asocia positivamente con mayor frecuencia de caries (p<0.05).")
                    elif not np.isnan(res_df.loc["has_ar","p_approx"]) and res_df.loc["has_ar","coef"] > 0:
                        msg.append("En **tus datos**, hay tendencia positiva de AR con caries (p>=0.05).")
                    else:
                        msg.append("En **tus datos**, no se observa aumento asociado a AR (o no es concluyente).")

                    if not np.isnan(res_df.loc["has_asthma","p_approx"]) and res_df.loc["has_asthma","p_approx"] < 0.05:
                        if res_df.loc["has_asthma","coef"] > 0:
                            msg.append("El asma muestra asociacion positiva con caries en tus datos (p<0.05), lo cual **difiere** del articulo.")
                        else:
                            msg.append("El asma muestra asociacion negativa con caries en tus datos (p<0.05), resultado no alineado con el articulo.")
                    else:
                        msg.append("En **tus datos**, el asma no presenta asociacion independiente significativa (p>=0.05), consistente con el articulo.")

                    st.markdown("### Interpretacion automatica")
                    st.write("• " + "\n• ".join(msg))

                except Exception as e:
                    st.error(f"No fue posible ajustar el modelo: {e}")
