# Referencia Técnica y Guía de Troubleshooting

Este documento sirve como manual de referencia para el mantenimiento del sistema y la rápida resolución de problemas durante su operación en distintos entornos.

## 1. Referencia Técnica de Funciones (Caché)

El sistema utiliza decoradores de Streamlit para optimizar la carga en RAM, algo indispensable dado el tamaño de los modelos de visión y la lectura en bucle de archivos Excel.

* **`@st.cache_resource -> cargar_modelo()`**:
  Carga los pesos de `best.pt` en la memoria global de la GPU/CPU. Solo se ejecuta una vez por sesión para evitar cuellos de botella severos en la inferencia cada vez que se sube un nuevo documento.

* **`@st.cache_data -> cargar_excels()`**:
  Itera sobre los 5 archivos `.xlsx` históricos regionales. Extrae estrictamente por índices (0, 1 y 2) para evadir errores en caso de que un usuario modifique el nombre de las columnas en el Excel. Posteriormente, estandariza la columna 0 a `Nombre_Doc`, garantizando que el cruce posterior (Match) funcione correctamente.

## 2. Guía de Resolución de Problemas

| Problema | Causa Probable | Solución | 
| :--- | :--- | :--- | 
| **`FileNotFoundError` al iniciar** | Las rutas en el código están establecidas de forma absoluta (`C:\Users\...`). | Cambiar la variable `BASE_DIR` en el código para utilizar rutas relativas con `os.getcwd()` o la librería `pathlib`. | 
| **La interfaz se congela al procesar** | El cálculo matricial de `directed_hausdorff` es intensivo. Si el recorte de la firma es muy grande, procesará demasiados puntos. | Verificar que el muestreo `puntos[::4]` siga activo en el código. Si los PDFs manejados son cada vez más complejos, aumentar el salto a `[::6]` o `[::8]` para reducir la carga de cálculo matricial sin afectar drásticamente la precisión. | 
| **Error al cargar los Excel Históricos** | Archivo corrupto o error de parseo en fórmulas debido a configuraciones regionales. | Validar que el archivo `.xlsx` no esté abierto por otro proceso. Asegurar firmemente que cualquier modificación manual en los Excels históricos utilice **punto y coma (;)** en sus fórmulas, conforme a la sintaxis regional requerida; de lo contrario Pandas fallará en la lectura. | 
| **Falsos positivos (Todo sale DUPLICADO)** | El umbral topológico es excesivamente permisivo/restrictivo o el modelo detectó texto colindante en vez de la firma en sí. | Ajustar el umbral evaluado en la línea `estado = "🚨 DUPLICADO" if score > 83`. Confirmar visualmente que el Bounding Box de YOLO no esté enmarcando ruido. | 