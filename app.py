import os
import re
import cv2
import fitz  # PyMuPDF
import pickle
import numpy as np
import pandas as pd
import time
import streamlit as st
from ultralytics import YOLO
from scipy.spatial.distance import directed_hausdorff

# --- CONFIGURACIÓN DE LA PÁGINA ---
st.set_page_config(page_title="Sistema Forense de Firmas", page_icon="🔬", layout="wide")

# 1. RUTAS ABSOLUTAS
BASE_DIR = r"C:\Users\NSaavedra\Documents\CFMs"
PATH_MODELO = rf"{BASE_DIR}\best.pt"

MAPA_REGIONES = {
    "HUANCAVELICA": rf"{BASE_DIR}\BANCO_HUELLAS_HUANCAVELICA.pkl",
    "AYACUCHO": rf"{BASE_DIR}\BANCO_HUELLAS_AYACUCHO.pkl",
    "AMAZONAS": rf"{BASE_DIR}\BANCO_HUELLAS_AMAZONAS.pkl",
    "APURIMAC": rf"{BASE_DIR}\BANCO_HUELLAS_APURIMAC.pkl",
    "CUSCO": rf"{BASE_DIR}\BANCO_HUELLAS_CUSCO.pkl"
}
MAPA_EXCELS = {
    "HUANCAVELICA": rf"{BASE_DIR}\HISTORICO_HUANCAVELICA.xlsx",
    "AYACUCHO": rf"{BASE_DIR}\HISTORICO_AYACUCHO.xlsx",
    "AMAZONAS": rf"{BASE_DIR}\HISTORICO_AMAZONAS.xlsx",
    "APURIMAC": rf"{BASE_DIR}\HISTORICO_APURIMAC.xlsx",
    "CUSCO": rf"{BASE_DIR}\HISTORICO_CUSCO.xlsx"
}
MAPA_PREFIJOS = {"HC": "HUANCAVELICA", "AY": "AYACUCHO", "AM": "AMAZONAS", "AP": "APURIMAC", "CU": "CUSCO"}

# --- CACHÉ Y CARGA ---
@st.cache_resource
def cargar_modelo(): return YOLO(PATH_MODELO)

@st.cache_data
def cargar_excels():
    datos = {}
    for region, path_excel in MAPA_EXCELS.items():
        if os.path.exists(path_excel):
            try:
                # Leemos sin encabezados específicos para usar los índices 0, 1, 2
                df = pd.read_excel(path_excel, header=0)
                # Renombramos columna 0 a "Nombre_Doc" para el match
                df = df.rename(columns={df.columns[0]: "Nombre_Doc"})
                df["Nombre_Doc"] = df["Nombre_Doc"].astype(str).str.strip()
                datos[region] = df
            except Exception as e: st.error(f"Error {region}: {e}")
    return datos

model_yolo = cargar_modelo()
DATOS_EXCEL = cargar_excels()

# --- INTERFAZ ---
st.title("👑 Sistema Forense Integrado")
col1, col2, col3 = st.columns([1, 1, 2])
with col1: mes_seleccionado = st.selectbox("📅 Mes:", ['Enero', 'Febrero', 'Marzo', 'Abril', 'Mayo', 'Junio', 'Julio', 'Agosto', 'Septiembre', 'Octubre', 'Noviembre', 'Diciembre'], index=6)
with col2: anio_seleccionado = st.selectbox("📆 Año:", ['2023', '2024', '2025', '2026', '2027'], index=3)
with col3: archivo_pdf = st.file_uploader("Subir PDF", type=['pdf'])

if archivo_pdf is not None and st.button("🔍 Iniciar Escaneo"):
    with st.spinner('Procesando...'):
        tiempo_inicio = time.time()
        # [Lógica de procesamiento PDF e IA - Mantenida igual]
        doc = fitz.open(stream=archivo_pdf.read(), filetype="pdf")
        pix = doc.load_page(len(doc)-1).get_pixmap(matrix=fitz.Matrix(2.0, 2.0))
        img = cv2.imdecode(np.frombuffer(pix.tobytes("png"), np.uint8), cv2.IMREAD_COLOR)
        res = model_yolo(img, conf=0.50, verbose=False)[0]
        
        if not res.boxes: st.error("No se detectó firma."); st.stop()
        x1, y1, x2, y2 = map(int, res.boxes[0].xyxy[0])
        puntos = cv2.findNonZero(cv2.threshold(cv2.resize(cv2.cvtColor(img[y1:y2, x1:x2], cv2.COLOR_BGR2GRAY), (300, 150)), 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)[1]).reshape(-1, 2)
        
        resultados = []
        for reg, path in MAPA_REGIONES.items():
            for arch, d in pickle.load(open(path, 'rb')).items():
                dist = max(directed_hausdorff(puntos[::4], d["puntos"][::4])[0], directed_hausdorff(d["puntos"][::4], puntos[::4])[0])
                score = round(max(0, 100 - (dist * 1.5)), 2)
                
                # --- EXTRACCIÓN POR ÍNDICES 0, 1, 2 ---
                fila = DATOS_EXCEL.get(reg, pd.DataFrame())
                fila = fila[fila["Nombre_Doc"] == arch.replace("_f_0.png", "").strip()]
                
                mes, anio = (str(fila.iloc[0, 1]).strip(), str(int(float(fila.iloc[0, 2])))) if not fila.empty else ("N/A", "N/A")
                
                resultados.append({"Región": reg, "ID": d["nodo_id"], "Mes": mes, "Año": anio, "Similitud": score, "Estado": "🚨 CLON" if score >= 80 else "🟢 Única"})

        df_res = pd.DataFrame(resultados).sort_values(by="Similitud", ascending=False)
        st.dataframe(df_res, use_container_width=True)