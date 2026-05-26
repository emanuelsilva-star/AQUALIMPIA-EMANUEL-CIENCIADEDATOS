"""
utils_aqualimpia.py
-------------------
Modulo de funciones reutilizables para el analisis de aguas residuales.
Proyecto: AquaLimpia S.A. - Semana 8 - Ciencia de Datos IACC
Librerias: NumPy, SciPy, Joblib, Pandas
"""

import numpy as np
from scipy import stats
from joblib import Parallel, delayed
import pandas as pd
import warnings
warnings.filterwarnings("ignore")


# ---------------------------------------------------------------
# 1. FUNCIONES DE CALIDAD DE DATOS
# ---------------------------------------------------------------

def calcular_completitud(df):
    """
    Calcula el porcentaje de completitud por columna.
    Retorna un DataFrame con el resumen de calidad.
    """
    total = len(df)
    nulos = df.isnull().sum()
    completitud = ((total - nulos) / total * 100).round(2)
    duplicados = df.duplicated().sum()
    resumen = pd.DataFrame({
        "columna": df.columns,
        "nulos": nulos.values,
        "completitud_pct": completitud.values
    })
    resumen["estado"] = resumen["completitud_pct"].apply(
        lambda x: "OK" if x == 100 else ("ADVERTENCIA" if x >= 95 else "CRITICO")
    )
    return resumen, duplicados


def detectar_outliers_iqr(serie, nombre="variable"):
    """
    Detecta outliers usando el rango intercuartilico (IQR).
    Retorna un dict con estadisticas y los indices afectados.
    """
    q1 = np.percentile(serie.dropna(), 25)
    q3 = np.percentile(serie.dropna(), 75)
    iqr = q3 - q1
    lim_inf = q1 - 1.5 * iqr
    lim_sup = q3 + 1.5 * iqr
    outliers_idx = serie[(serie < lim_inf) | (serie > lim_sup)].index.tolist()
    return {
        "variable": nombre,
        "Q1": round(q1, 2),
        "Q3": round(q3, 2),
        "IQR": round(iqr, 2),
        "limite_inferior": round(lim_inf, 2),
        "limite_superior": round(lim_sup, 2),
        "n_outliers": len(outliers_idx),
        "indices_outliers": outliers_idx
    }


# ---------------------------------------------------------------
# 2. FUNCIONES ESTADISTICAS (NumPy + SciPy)
# ---------------------------------------------------------------

def estadisticas_descriptivas(serie, nombre="variable"):
    """
    Calcula estadisticas descriptivas completas usando NumPy y SciPy.
    """
    datos = serie.dropna().values
    return {
        "variable": nombre,
        "n": len(datos),
        "media": round(np.mean(datos), 3),
        "mediana": round(np.median(datos), 3),
        "desv_std": round(np.std(datos, ddof=1), 3),
        "cv_pct": round((np.std(datos, ddof=1) / np.mean(datos)) * 100, 2),
        "min": round(np.min(datos), 3),
        "max": round(np.max(datos), 3),
        "asimetria": round(float(stats.skew(datos)), 3),
        "curtosis": round(float(stats.kurtosis(datos)), 3)
    }


def calcular_eficiencia_dbo(dbo_entrada, dbo_salida):
    """
    Calcula la eficiencia de remocion de DBO (%).
    Usa NumPy vectorizado para mayor rendimiento.
    """
    entrada = np.array(dbo_entrada)
    salida = np.array(dbo_salida)
    eficiencia = np.where(entrada > 0, (1 - salida / entrada) * 100, np.nan)
    return np.round(eficiencia, 2)


def test_normalidad_shapiro(serie, nombre="variable", alpha=0.05):
    """
    Aplica el test de Shapiro-Wilk para verificar normalidad.
    Retorna el resultado e interpretacion.
    """
    datos = serie.dropna().values
    if len(datos) > 5000:
        datos = np.random.choice(datos, 5000, replace=False)
    stat, p_valor = stats.shapiro(datos)
    es_normal = p_valor > alpha
    return {
        "variable": nombre,
        "estadistico_W": round(float(stat), 4),
        "p_valor": round(float(p_valor), 4),
        "es_normal": es_normal,
        "interpretacion": "Distribucion normal" if es_normal else "No sigue distribucion normal"
    }


def correlacion_spearman(x, y, nombre_x="X", nombre_y="Y"):
    """
    Calcula correlacion de Spearman entre dos variables.
    Util cuando los datos no son normales.
    """
    datos_x = np.array(x.dropna())
    datos_y = np.array(y.dropna())
    min_len = min(len(datos_x), len(datos_y))
    rho, p_valor = stats.spearmanr(datos_x[:min_len], datos_y[:min_len])
    fuerza = "fuerte" if abs(rho) >= 0.7 else ("moderada" if abs(rho) >= 0.4 else "debil")
    return {
        "variable_x": nombre_x,
        "variable_y": nombre_y,
        "rho": round(float(rho), 4),
        "p_valor": round(float(p_valor), 4),
        "significativa": p_valor < 0.05,
        "fuerza": fuerza
    }


# ---------------------------------------------------------------
# 3. PROCESAMIENTO PARALELO (Joblib)
# ---------------------------------------------------------------

def analizar_planta(nombre_planta, df_planta):
    """
    Funcion auxiliar: analiza estadisticas de una planta individual.
    Se usa dentro del procesamiento paralelo con Joblib.
    """
    eficiencia = calcular_eficiencia_dbo(
        df_planta["DBO_entrada_mg_L"], df_planta["DBO_salida_mg_L"]
    )
    cumplimiento_pct = df_planta["cumplimiento_norma"].mean() * 100
    return {
        "planta": nombre_planta,
        "registros": len(df_planta),
        "caudal_medio": round(df_planta["caudal_entrada_m3_d"].mean(), 1),
        "DBO_entrada_media": round(df_planta["DBO_entrada_mg_L"].mean(), 1),
        "DBO_salida_media": round(df_planta["DBO_salida_mg_L"].mean(), 1),
        "eficiencia_dbo_media": round(float(np.nanmean(eficiencia)), 2),
        "cumplimiento_pct": round(cumplimiento_pct, 1),
        "energia_media_kWh": round(df_planta["energia_aeracion_kWh"].mean(), 1),
        "lodos_medios_kg_d": round(df_planta["lodos_generados_kg_d"].mean(), 1)
    }


def analizar_plantas_paralelo(df):
    """
    Ejecuta el analisis por planta en paralelo usando Joblib.
    Retorna una lista de diccionarios con resultados por planta.
    """
    plantas = df["planta"].unique().tolist()
    resultados = Parallel(n_jobs=-1)(
        delayed(analizar_planta)(p, df[df["planta"] == p].copy())
        for p in plantas
    )
    return resultados


# ---------------------------------------------------------------
# 4. FUNCIONES DE ALERTAS OPERATIVAS
# ---------------------------------------------------------------

def clasificar_alerta_dbo(dbo_salida, umbral_cumplimiento=30.0):
    """
    Clasifica el nivel de alerta segun el DBO de salida.
    Retorna una etiqueta categorica.
    """
    if dbo_salida <= umbral_cumplimiento:
        return "Normal"
    elif dbo_salida <= umbral_cumplimiento * 1.3:
        return "Alerta leve"
    else:
        return "Alerta critica"


def agregar_indicadores(df):
    """
    Agrega columnas calculadas al DataFrame:
    - eficiencia_dbo_pct
    - alerta_operativa
    Retorna el DataFrame enriquecido.
    """
    df = df.copy()
    df["eficiencia_dbo_pct"] = calcular_eficiencia_dbo(
        df["DBO_entrada_mg_L"], df["DBO_salida_mg_L"]
    )
    df["alerta_operativa"] = df["DBO_salida_mg_L"].apply(clasificar_alerta_dbo)
    return df
