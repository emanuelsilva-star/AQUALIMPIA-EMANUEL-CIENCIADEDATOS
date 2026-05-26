"""
analisis_aqualimpia.py
----------------------
Script principal de analisis exploratorio para AquaLimpia S.A.
Proyecto: Semana 8 - Ciencia de Datos IACC
Autor: [Nombre Estudiante]
Fecha: Mayo 2026

Dependencias: pandas, numpy, scipy, matplotlib, seaborn, openpyxl, joblib
"""

import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
import seaborn as sns
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from utils_aqualimpia import (
    calcular_completitud,
    detectar_outliers_iqr,
    estadisticas_descriptivas,
    test_normalidad_shapiro,
    correlacion_spearman,
    analizar_plantas_paralelo,
    agregar_indicadores
)

# ================================================================
# CONFIGURACION GENERAL
# ================================================================
sns.set_theme(style="whitegrid", palette="muted")
plt.rcParams["font.family"] = "DejaVu Sans"
plt.rcParams["figure.dpi"] = 120

RUTA_DATOS = os.path.join(os.path.dirname(__file__), "dataset_set_A_aguas_residuales.xlsx")
RUTA_SALIDA = os.path.dirname(__file__)
UMBRAL_DBO = 30.0   # mg/L limite normativo referencial


# ================================================================
# 1. CARGA Y PREPARACION DE DATOS
# ================================================================

def cargar_datos(ruta):
    df = pd.read_excel(ruta)
    df["fecha_registro"] = pd.to_datetime(df["fecha_registro"])
    df = df.sort_values("fecha_registro").reset_index(drop=True)
    df = agregar_indicadores(df)
    return df


# ================================================================
# 2. CALIDAD DE DATOS
# ================================================================

def evaluar_calidad(df):
    print("\n" + "="*60)
    print("  EVALUACION DE CALIDAD DE DATOS")
    print("="*60)

    resumen_calidad, duplicados = calcular_completitud(df)
    print(f"\nRegistros totales      : {len(df)}")
    print(f"Variables              : {len(df.columns)}")
    print(f"Registros duplicados   : {duplicados}")
    print(f"\n--- Completitud por columna ---")
    print(resumen_calidad.to_string(index=False))

    vars_numericas = ["caudal_entrada_m3_d", "DBO_entrada_mg_L",
                      "DBO_salida_mg_L", "energia_aeracion_kWh",
                      "lodos_generados_kg_d", "pH_entrada"]
    print(f"\n--- Deteccion de outliers (metodo IQR) ---")
    for var in vars_numericas:
        resultado = detectar_outliers_iqr(df[var], nombre=var)
        print(f"  {var}: {resultado['n_outliers']} outliers detectados "
              f"[rango esperado: {resultado['limite_inferior']} - {resultado['limite_superior']}]")

    print(f"\n--- Test de normalidad Shapiro-Wilk ---")
    for var in ["DBO_entrada_mg_L", "DBO_salida_mg_L", "eficiencia_dbo_pct"]:
        test = test_normalidad_shapiro(df[var], nombre=var)
        print(f"  {var}: W={test['estadistico_W']}, p={test['p_valor']} -> {test['interpretacion']}")

    return resumen_calidad


# ================================================================
# 3. ESTADISTICAS DESCRIPTIVAS
# ================================================================

def estadisticas_generales(df):
    print("\n" + "="*60)
    print("  ESTADISTICAS DESCRIPTIVAS")
    print("="*60)
    vars_clave = {
        "caudal_entrada_m3_d": "Caudal entrada (m3/d)",
        "DBO_entrada_mg_L": "DBO entrada (mg/L)",
        "DBO_salida_mg_L": "DBO salida (mg/L)",
        "eficiencia_dbo_pct": "Eficiencia DBO (%)",
        "energia_aeracion_kWh": "Energia aireacion (kWh)",
        "lodos_generados_kg_d": "Lodos generados (kg/d)"
    }
    filas = []
    for col, etiqueta in vars_clave.items():
        est = estadisticas_descriptivas(df[col], nombre=etiqueta)
        filas.append(est)
    df_est = pd.DataFrame(filas)
    print(df_est.to_string(index=False))

    print(f"\n--- Analisis por planta (Joblib paralelo) ---")
    resultados_planta = analizar_plantas_paralelo(df)
    df_plantas = pd.DataFrame(resultados_planta)
    print(df_plantas.to_string(index=False))

    print(f"\n--- Correlaciones Spearman ---")
    pares = [
        ("caudal_entrada_m3_d", "DBO_entrada_mg_L", "Caudal", "DBO entrada"),
        ("DBO_entrada_mg_L", "DBO_salida_mg_L", "DBO entrada", "DBO salida"),
        ("caudal_entrada_m3_d", "energia_aeracion_kWh", "Caudal", "Energia"),
    ]
    for x, y, nx, ny in pares:
        corr = correlacion_spearman(df[x], df[y], nx, ny)
        print(f"  {nx} vs {ny}: rho={corr['rho']}, p={corr['p_valor']}, "
              f"{'significativa' if corr['significativa'] else 'no significativa'} ({corr['fuerza']})")

    return df_plantas


# ================================================================
# 4. DASHBOARD EXPLORATORIO
# ================================================================

def construir_dashboard(df, df_plantas):
    fig = plt.figure(figsize=(18, 14))
    fig.suptitle("Dashboard Exploratorio - AquaLimpia S.A.\nDesempeno de Plantas de Tratamiento de Aguas Residuales",
                 fontsize=15, fontweight="bold", y=0.98)
    gs = gridspec.GridSpec(3, 3, figure=fig, hspace=0.45, wspace=0.38)

    colores_plantas = {
        "Planta Norte": "#2c7bb6",
        "Planta Centro": "#1a9641",
        "Planta Sur": "#d7191c"
    }

    # --- Grafico 1: DBO salida por planta (boxplot) ---
    ax1 = fig.add_subplot(gs[0, 0])
    datos_box = [df[df["planta"] == p]["DBO_salida_mg_L"].dropna()
                 for p in colores_plantas.keys()]
    bp = ax1.boxplot(datos_box, patch_artist=True, notch=False,
                     medianprops=dict(color="black", linewidth=2))
    for patch, color in zip(bp["boxes"], colores_plantas.values()):
        patch.set_facecolor(color)
        patch.set_alpha(0.7)
    ax1.axhline(UMBRAL_DBO, color="red", linestyle="--", linewidth=1.5, label=f"Limite normativo ({UMBRAL_DBO})")
    ax1.set_xticks([1, 2, 3])
    ax1.set_xticklabels(["Norte", "Centro", "Sur"], fontsize=9)
    ax1.set_title("DBO salida por planta", fontsize=11, fontweight="bold")
    ax1.set_ylabel("DBO salida (mg/L)", fontsize=9)
    ax1.legend(fontsize=8)

    # --- Grafico 2: Eficiencia DBO media por planta (barras) ---
    ax2 = fig.add_subplot(gs[0, 1])
    nombres = df_plantas["planta"].str.replace("Planta ", "")
    eficiencias = df_plantas["eficiencia_dbo_media"]
    colores_bar = [colores_plantas.get(p, "#888") for p in df_plantas["planta"]]
    bars = ax2.bar(nombres, eficiencias, color=colores_bar, alpha=0.8, edgecolor="white")
    for bar, val in zip(bars, eficiencias):
        ax2.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.3,
                 f"{val:.1f}%", ha="center", va="bottom", fontsize=9, fontweight="bold")
    ax2.set_ylim(0, 100)
    ax2.set_title("Eficiencia remocion DBO (%)", fontsize=11, fontweight="bold")
    ax2.set_ylabel("Eficiencia media (%)", fontsize=9)

    # --- Grafico 3: Cumplimiento normativo (pie) ---
    ax3 = fig.add_subplot(gs[0, 2])
    n_cumple = df["cumplimiento_norma"].sum()
    n_no_cumple = len(df) - n_cumple
    wedges, texts, autotexts = ax3.pie(
        [n_cumple, n_no_cumple],
        labels=["Cumple", "No cumple"],
        colors=["#1a9641", "#d7191c"],
        autopct="%1.1f%%", startangle=90,
        textprops={"fontsize": 9}
    )
    ax3.set_title("Cumplimiento normativo\n(total registros)", fontsize=11, fontweight="bold")

    # --- Grafico 4: Serie temporal DBO salida ---
    ax4 = fig.add_subplot(gs[1, :2])
    for planta, color in colores_plantas.items():
        sub = df[df["planta"] == planta].sort_values("fecha_registro")
        ax4.plot(sub["fecha_registro"], sub["DBO_salida_mg_L"],
                 label=planta, color=color, alpha=0.7, linewidth=1.2, marker="o", markersize=2)
    ax4.axhline(UMBRAL_DBO, color="red", linestyle="--", linewidth=1.5, label=f"Limite ({UMBRAL_DBO} mg/L)")
    ax4.set_title("Evolucion temporal de DBO salida por planta", fontsize=11, fontweight="bold")
    ax4.set_xlabel("Fecha", fontsize=9)
    ax4.set_ylabel("DBO salida (mg/L)", fontsize=9)
    ax4.legend(fontsize=8)
    ax4.tick_params(axis="x", rotation=30)

    # --- Grafico 5: Caudal vs Energia (scatter) ---
    ax5 = fig.add_subplot(gs[1, 2])
    for planta, color in colores_plantas.items():
        sub = df[df["planta"] == planta]
        ax5.scatter(sub["caudal_entrada_m3_d"], sub["energia_aeracion_kWh"],
                    color=color, alpha=0.5, s=25, label=planta.replace("Planta ", ""))
    ax5.set_title("Caudal vs Energia de aireacion", fontsize=11, fontweight="bold")
    ax5.set_xlabel("Caudal entrada (m3/d)", fontsize=9)
    ax5.set_ylabel("Energia aireacion (kWh)", fontsize=9)
    ax5.legend(fontsize=8)

    # --- Grafico 6: Distribucion eficiencia DBO (histograma) ---
    ax6 = fig.add_subplot(gs[2, 0])
    ax6.hist(df["eficiencia_dbo_pct"].dropna(), bins=20,
             color="#2c7bb6", alpha=0.75, edgecolor="white")
    ax6.axvline(df["eficiencia_dbo_pct"].mean(), color="red",
                linestyle="--", linewidth=1.5, label=f"Media: {df['eficiencia_dbo_pct'].mean():.1f}%")
    ax6.set_title("Distribucion eficiencia DBO", fontsize=11, fontweight="bold")
    ax6.set_xlabel("Eficiencia (%)", fontsize=9)
    ax6.set_ylabel("Frecuencia", fontsize=9)
    ax6.legend(fontsize=8)

    # --- Grafico 7: Alertas operativas por planta (barras apiladas) ---
    ax7 = fig.add_subplot(gs[2, 1])
    alertas_cat = df.groupby(["planta", "alerta_operativa"]).size().unstack(fill_value=0)
    alertas_cat.index = alertas_cat.index.str.replace("Planta ", "")
    colores_alerta = {"Normal": "#1a9641", "Alerta leve": "#fdae61", "Alerta critica": "#d7191c"}
    for col in ["Normal", "Alerta leve", "Alerta critica"]:
        if col in alertas_cat.columns:
            ax7.bar(alertas_cat.index, alertas_cat[col],
                    label=col, color=colores_alerta.get(col, "#888"),
                    alpha=0.85,
                    bottom=alertas_cat[[c for c in ["Normal", "Alerta leve", "Alerta critica"]
                                        if c in alertas_cat.columns and c != col and
                                        list(alertas_cat.columns).index(c) <
                                        list(alertas_cat.columns).index(col)]].sum(axis=1)
                    if any(True for c in ["Normal", "Alerta leve", "Alerta critica"]
                           if c in alertas_cat.columns and c != col and
                           list(alertas_cat.columns).index(c) <
                           list(alertas_cat.columns).index(col)) else 0)
    ax7.set_title("Alertas operativas por planta", fontsize=11, fontweight="bold")
    ax7.set_ylabel("Cantidad de registros", fontsize=9)
    ax7.legend(fontsize=8)

    # --- Grafico 8: DBO entrada vs salida (scatter diagonal) ---
    ax8 = fig.add_subplot(gs[2, 2])
    for planta, color in colores_plantas.items():
        sub = df[df["planta"] == planta]
        ax8.scatter(sub["DBO_entrada_mg_L"], sub["DBO_salida_mg_L"],
                    color=color, alpha=0.5, s=25, label=planta.replace("Planta ", ""))
    lim = max(df["DBO_entrada_mg_L"].max(), df["DBO_salida_mg_L"].max()) + 10
    ax8.plot([0, lim], [0, lim], "k--", linewidth=1, alpha=0.3, label="Sin tratamiento")
    ax8.axhline(UMBRAL_DBO, color="red", linestyle="--", linewidth=1, label="Limite normativo")
    ax8.set_title("DBO entrada vs DBO salida", fontsize=11, fontweight="bold")
    ax8.set_xlabel("DBO entrada (mg/L)", fontsize=9)
    ax8.set_ylabel("DBO salida (mg/L)", fontsize=9)
    ax8.legend(fontsize=7)

    ruta_fig = os.path.join(RUTA_SALIDA, "dashboard_aqualimpia.png")
    fig.savefig(ruta_fig, bbox_inches="tight", dpi=130)
    plt.close(fig)
    print(f"\n[OK] Dashboard guardado en: {ruta_fig}")
    return ruta_fig


# ================================================================
# 5. EXPORTACION DE ARCHIVOS POR AREA
# ================================================================

def exportar_operaciones(df):
    columnas = ["fecha_registro", "planta", "caudal_entrada_m3_d",
                "DBO_entrada_mg_L", "DBO_salida_mg_L",
                "energia_aeracion_kWh", "lodos_generados_kg_d",
                "eficiencia_dbo_pct", "alerta_operativa"]
    df_op = df[columnas].copy()
    df_op = df_op.sort_values(["planta", "fecha_registro"])
    ruta = os.path.join(RUTA_SALIDA, "reporte_operaciones.xlsx")
    with pd.ExcelWriter(ruta, engine="openpyxl") as writer:
        df_op.to_excel(writer, sheet_name="Operaciones", index=False)
    print(f"[OK] Reporte Operaciones guardado en: {ruta}")
    return ruta


def exportar_ambiental(df):
    columnas = ["fecha_registro", "planta", "DBO_salida_mg_L", "cumplimiento_norma"]
    df_amb = df[columnas].copy()
    df_amb["cumplimiento_norma"] = df_amb["cumplimiento_norma"].map({1: "Cumple", 0: "No cumple"})
    df_amb = df_amb.sort_values(["planta", "fecha_registro"])
    ruta = os.path.join(RUTA_SALIDA, "reporte_gestion_ambiental.xlsx")
    with pd.ExcelWriter(ruta, engine="openpyxl") as writer:
        df_amb.to_excel(writer, sheet_name="Gestion Ambiental", index=False)
    print(f"[OK] Reporte Gestion Ambiental guardado en: {ruta}")
    return ruta


# ================================================================
# 6. EJECUCION PRINCIPAL
# ================================================================

if __name__ == "__main__":
    print("\n" + "="*60)
    print("  PROYECTO AquaLimpia S.A. - Analisis de Datos")
    print("  Ciencia de Datos - Semana 8 - IACC")
    print("="*60)

    print("\n[1/5] Cargando dataset...")
    df = cargar_datos(RUTA_DATOS)
    print(f"      Datos cargados: {df.shape[0]} registros x {df.shape[1]} columnas")
    print(f"      Plantas: {sorted(df['planta'].unique())}")
    print(f"      Periodo: {df['fecha_registro'].min().date()} a {df['fecha_registro'].max().date()}")

    print("\n[2/5] Evaluando calidad de datos...")
    resumen_calidad = evaluar_calidad(df)

    print("\n[3/5] Calculando estadisticas descriptivas...")
    df_plantas = estadisticas_generales(df)

    print("\n[4/5] Construyendo dashboard exploratorio...")
    ruta_dashboard = construir_dashboard(df, df_plantas)

    print("\n[5/5] Exportando archivos por area...")
    exportar_operaciones(df)
    exportar_ambiental(df)

    print("\n" + "="*60)
    print("  Analisis completado exitosamente.")
    print("  Archivos generados:")
    print("    - dashboard_aqualimpia.png")
    print("    - reporte_operaciones.xlsx")
    print("    - reporte_gestion_ambiental.xlsx")
    print("="*60)
