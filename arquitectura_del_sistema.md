# Arquitectura del Sistema

A continuación se detalla el flujo de datos y la arquitectura técnica del Sistema de Análisis de Duplicidad de Firmas. El siguiente diagrama de flujo ilustra la interacción entre la interfaz de usuario, el motor de preprocesamiento, la inferencia del modelo YOLO y el cruce de datos con la base de almacenamiento local.

```mermaid
graph TD
    %% Definición de Estilos (Seguros para cualquier plataforma)
    classDef ui fill:#2b5797,color:#fff,stroke:#1d3a63
    classDef data fill:#00a300,color:#fff,stroke:#006b00
    classDef alert fill:#b91d47,color:#fff,stroke:#7b132f
    classDef ok fill:#1e7145,color:#fff,stroke:#144b2e

    subgraph Fase 1: Interfaz y Preprocesamiento
        A[🖥️ UI: Streamlit]:::ui -->|Sube PDF| B(PyMuPDF: Extracción)
        B -->|Última página| C[OpenCV: Conversión a Imagen]
    end

    subgraph Fase 2: Inferencia YOLO
        C --> D{🧠 Modelo YOLO best.pt}
        D -->|No detecta firma| E[Parada / Error]:::alert
        D -->|Detecta firma| F[Extracción de ROI Bounding Box]
        F --> G[Umbralización y Contornos]
    end

    subgraph Fase 3: Motor de Comparación
        G -->|Muestreo de Puntos| H((Distancia Hausdorff))
        I[(💾 Pickles Regionales)]:::data -.->|Carga topologías base| H
        
        %% Corrección: Uso de sintaxis de comillas para evitar que el > rompa la flecha
        H -->|"Score Mayor a 83%"| J[🚨 DUPLICADO]:::alert
        H -->|"Score Menor o Igual"| K[🟢 ÚNICA]:::ok
    end

    subgraph Fase 4: Cruce Histórico
        %% Corrección: Conexión directa y separada para que Miro no se confunda
        J --> L{Cruce Pandas}
        K --> L
        M[(📊 Excels Históricos)]:::data -.->|Lectura Índices 0,1,2| L
        L -->|Match por Nombre_Doc| N[💻 Renderizado de DataFrame Final]:::ui
    end
```