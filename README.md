# Proyecto de Análisis de Datos - AquaLimpia S.A.
**Ciencia de Datos | Semana 8 | IACC**

---

## Descripción general

Este repositorio contiene el desarrollo completo del proyecto analítico solicitado por la empresa **AquaLimpia S.A.**, cuya actividad principal es el tratamiento de aguas residuales urbanas e industriales. El análisis responde a la necesidad de identificar patrones de incumplimiento normativo en los parámetros de calidad del efluente tratado, especialmente en los niveles de Demanda Biológica de Oxígeno (DBO).

---

## Objetivos del proyecto

1. Caracterizar el desempeño operativo de las tres plantas de tratamiento (Norte, Centro y Sur) durante el período julio–octubre 2025.
2. Identificar variables que expliquen los incumplimientos normativos en DBO de salida.
3. Generar información diferenciada para el Área de Operaciones y el Área de Gestión Ambiental.
4. Proporcionar un flujo de trabajo reproducible, documentado y modular.

---

## Preguntas de investigación

- ¿Cuál de las tres plantas presenta mayor tasa de incumplimiento normativo?
- ¿Existe correlación entre el caudal de entrada y la eficiencia de remoción de DBO?
- ¿Qué variables operativas están más asociadas con episodios de DBO de salida elevada?
- ¿Es posible anticipar alertas operativas a partir de los datos disponibles?

---

## Estructura del repositorio

```
aqualimpia_proyecto/
│
├── analisis_aqualimpia.py          # Script principal de análisis
├── utils_aqualimpia.py             # Módulo externo con funciones reutilizables
├── dataset_set_A_aguas_residuales.xlsx  # Dataset original
│
├── dashboard_aqualimpia.png        # Dashboard exploratorio generado
├── reporte_operaciones.xlsx        # Archivo de salida para Área de Operaciones
├── reporte_gestion_ambiental.xlsx  # Archivo de salida para Gestión Ambiental
│
├── README.md                       # Este archivo
└── requirements.txt                # Dependencias del proyecto
```

---

## Descripción del dataset

| Variable | Descripción | Unidad |
|---|---|---|
| `fecha_registro` | Fecha del registro diario | Fecha |
| `planta` | Planta de tratamiento | Categórica |
| `caudal_entrada_m3_d` | Caudal de aguas residuales de entrada | m³/día |
| `DBO_entrada_mg_L` | Demanda biológica de oxígeno en afluente | mg/L |
| `SST_entrada_mg_L` | Sólidos suspendidos totales en afluente | mg/L |
| `pH_entrada` | pH del afluente | Adimensional |
| `energia_aeracion_kWh` | Energía consumida en aireación | kWh |
| `lodos_generados_kg_d` | Lodos producidos | kg/día |
| `DBO_salida_mg_L` | DBO del efluente tratado | mg/L |
| `cumplimiento_norma` | Estado de cumplimiento normativo | 1=Cumple / 0=No cumple |

- **Registros:** 200
- **Plantas:** Planta Norte, Planta Centro, Planta Sur
- **Período:** Julio a octubre de 2025
- **Valores nulos:** Ninguno
- **Registros duplicados:** Ninguno

---

## Flujo de trabajo reproducible

```
[Dataset] 
    │
    ▼
[Carga y preparación]  →  analisis_aqualimpia.py :: cargar_datos()
    │                      utils_aqualimpia.py :: agregar_indicadores()
    ▼
[Calidad de datos]     →  utils_aqualimpia.py :: calcular_completitud()
    │                      utils_aqualimpia.py :: detectar_outliers_iqr()
    │                      utils_aqualimpia.py :: test_normalidad_shapiro()
    ▼
[Estadísticas]         →  utils_aqualimpia.py :: estadisticas_descriptivas()
    │                      utils_aqualimpia.py :: analizar_plantas_paralelo()   ← Joblib
    │                      utils_aqualimpia.py :: correlacion_spearman()
    ▼
[Dashboard]            →  analisis_aqualimpia.py :: construir_dashboard()
    │                      matplotlib / seaborn
    ▼
[Exportación]          →  analisis_aqualimpia.py :: exportar_operaciones()
                           analisis_aqualimpia.py :: exportar_ambiental()
                           pandas / openpyxl
```

---

## Principales hallazgos

### Eficiencia de remoción de DBO

| Planta | DBO entrada media (mg/L) | DBO salida media (mg/L) | Eficiencia (%) | Cumplimiento (%) |
|---|---|---|---|---|
| Planta Norte | 275.8 | 36.6 | 86.65 | 16.9 |
| Planta Centro | 285.2 | 35.9 | 87.51 | 22.7 |
| Planta Sur | 278.8 | 36.1 | 87.10 | 29.6 |

> **Nota:** El porcentaje de cumplimiento normativo se refiere a la fracción de registros donde el efluente satisface el límite de DBO establecido. La Planta Sur presenta el mayor cumplimiento relativo, mientras que la Planta Norte muestra la tasa más baja.

### Correlaciones relevantes

- **Caudal vs Energía de aireación:** rho = 0.848 (correlación fuerte y significativa). A mayor caudal, el sistema demanda más energía, lo que es coherente con el diseño operativo.
- **DBO entrada vs DBO salida:** rho = 0.751 (fuerte y significativa). Cargas contaminantes más altas en el afluente se asocian consistentemente con valores más elevados en el efluente tratado.
- **Caudal vs DBO entrada:** rho = 0.061 (no significativa). El caudal de entrada no predice la concentración de carga contaminante, lo que indica variabilidad independiente entre ambas variables.

### Calidad de los datos

- Completitud: 100% en todas las variables. No se detectaron registros nulos ni duplicados.
- Outliers: presencia puntual en caudal (2), energía (3) y lodos (2), dentro de rangos operacionalmente plausibles.
- Normalidad: la DBO de entrada sigue distribución normal (Shapiro-Wilk p=0.75), mientras que la DBO de salida y la eficiencia no la siguen (p<0.05), lo que justifica el uso de estadísticos robustos como la correlación de Spearman.

---

## Dependencias y entorno

```
Python 3.10+
pandas >= 1.5
numpy >= 1.23
scipy >= 1.9
matplotlib >= 3.6
seaborn >= 0.12
openpyxl >= 3.0
joblib >= 1.2
```

Instalar con:

```bash
pip install -r requirements.txt
```

Ejecutar el análisis completo:

```bash
python analisis_aqualimpia.py
```

---

## Limitaciones identificadas

1. El dataset cubre un solo trimestre (julio–octubre 2025), lo que limita el análisis de tendencias estacionales de largo plazo.
2. La variable `cumplimiento_norma` es binaria y no especifica el margen de incumplimiento, dificultando la priorización de acciones correctivas por severidad.
3. No se dispone de información sobre mantenimientos programados ni eventos de falla mecánica, variables que podrían explicar picos de DBO de salida.
4. La ausencia de datos sobre temperatura del afluente impide controlar el efecto estacional sobre la actividad biológica del tratamiento.

---

## Referencias

- McKinney, W. (2022). *Python for Data Analysis* (3.a ed.). O'Reilly Media.
- Harris, C. R., et al. (2020). Array programming with NumPy. *Nature*, 585, 357–362.
- Virtanen, P., et al. (2020). SciPy 1.0. *Nature Methods*, 17, 261–272.
- Joblib Development Team. (2023). *Joblib: running Python functions as pipeline jobs*. https://joblib.readthedocs.io
