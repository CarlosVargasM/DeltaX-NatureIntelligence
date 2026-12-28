# Monitoreo visual agrícola — DeltaX, 28-12-2026

## Decisión de arquitectura
DeltaX-Leaf redirige a DeltaX-NatureIntelligence; su módulo existente de comparación de hojas y el motor compartido de PeopleOps quedan intactos. Crop Monitor consume el contrato del motor compartido y agrega análisis por captura/zona, conteos y fusión explícita de sensores. No crea otro motor de satélite, taxonomía o catálogo de territorios. No fija países, cultivos, fechas ni zonas; los ejemplos son configuraciones marcadas, no mediciones. No se incorporan datasets de imágenes, pesos, credenciales o fotos de fincas al repositorio.

## Evaluación de opciones
| Proyecto/fuente primaria | Capacidad | Decisión |
|---|---|---|
| [Meta SAM 3](https://ai.meta.com/research/sam3), [modelo y acceso](https://huggingface.co/facebook/sam3) | segmentación por conceptos, imágenes/video | Reutilizar PeopleOps/vision/run.py para capturas y máscaras. Licencia propia; autorización privada y revisión necesarias. Seguimiento de video no implementado aquí. |
| [DINOv3](https://github.com/facebookresearch/dinov3) | embeddings y comparación visual | Mantener Leaf; no interpretar similitud como enfermedad o probabilidad. |
| [RF-DETR](https://github.com/roboflow/RF-DETR), [entrenamiento](https://rfdetr.roboflow.com/latest/learn/train/) | detector/segmentador rápido; modelos especializados finetuned | Adaptador opcional local; variante Apache-2.0 revisada, checkpoint agrícola explícito y hash. No usar pesos COCO como detector agrícola universal. No incluir Plus/licencias PML por defecto. |
| [Ultralytics YOLO](https://docs.ultralytics.com/), [licencias](https://www.ultralytics.com/license) | detección, segmentación, seguimiento | Alternativa; no incorporar automáticamente AGPL/Enterprise sin revisión de distribución. |
| [ByteTrack](https://github.com/FoundationVision/ByteTrack) | seguimiento de objetos en video, MIT | Candidato para cámara móvil/stream; no confundir ID temporal con identidad física. Validar IDF1/HOTA, oclusión y reconteo. |
| [PlantCV](https://github.com/danforthcenter/plantcv) | fenotipado: color, forma y medidas | Candidato, MPL-2.0; primera implementación propia calcula descriptores RGB transparentes, sin sustituir segmentación especializada. |
| [OpenCV](https://github.com/opencv/opencv), [ONNX](https://github.com/onnx/onnx) | captura y eventual despliegue optimizado | Captura USB opcional; evaluar exportación y latencia antes de prometer ejecución móvil. |

## Datasets candidatos y derechos
La licencia del código no equivale a la de imágenes ni pesos. Verificar términos de cada versión, procedencia de las anotaciones, permisos, conservación y atribución antes de descargar/entrenar; no publicar datos de terreno.
- [Croppie CGIAR](https://huggingface.co/datasets/rgautroncgiar/croppie_coffee_ug): conteo de cerezas de café Arábica/Robusta y posible evaluación de madurez. Confirmar licencia exacta y derecho de uso de imágenes.
- [BRACOL](https://data.mendeley.com/datasets/yy2k5y8mxg), CC BY 4.0 según catálogo NLM: café arábica; roya, minador, manchas, severidad.
- [RoCoLe](https://data.mendeley.com/datasets/c5yvn32dzg/2), CC BY 4.0: café robusta, 1.560 fotos con roya y ácaro rojo, anotaciones de segmentación y severidad. No extrapolar a arábica.
- [Rob2Pheno](https://doi.org/10.4121/13173422.v3), CC BY 4.0: tomates RGB-D en invernaderos con instancias anotadas.
- [tomatOD](https://github.com/up2metric/tomatOD): localización y grado de madurez de tomate; confirmar licencia y separación de plantas/escenas.
- [UdeA TomatoDataset](https://github.com/parregoces/UdeA_TomatoDataset): mediciones agronómicas/sensores y rendimiento por tratamientos de tomate de Colombia; revisar licencia.
- [Cacao pod diseases](https://doi.org/10.6084/m9.figshare.31294003.v1), CC BY 4.0 según catálogo NLM: mazorcas sanas y categorías de patógenos; validación en otras geografías.
- [Moniliophthora Cacao Multispectral](https://zenodo.org/records/20836148): imágenes multiespectrales red edge/RGN y etiquetas COCO/YOLO para moniliasis; revisar licencia y sensores compatibles. No usar con RGB como si tuviéramos bandas NIR.
- [BLADE](https://data.mendeley.com/datasets/w7ytz3twjv/2): características de hojas de banano, Sigatoka y Cordana; revisar licencia, disponibilidad de imágenes originales y transferencia a América Latina.
- [PlantVillage](https://github.com/spMohanty/PlantVillage-Dataset): referencia de enfermedad foliar con 54.306 imágenes; evitar evaluación únicamente en fondos controlados.
- [PlantDoc](https://github.com/pratikkayal/PlantDoc-Object-Detection-Dataset): benchmark de enfermedad visual en escenas más diversas; revisar condiciones de las fotos de origen.
- [Global Wheat Head Detection](https://www.global-wheat.com/gwhd.html): detección de espigas en múltiples regiones; revisar versión de datos.
- [NeSTCount](https://zenodo.org/records/21636487): identidad de frutos en secuencias de cámara móvil, múltiples cultivos. Revisar acceso a fotogramas y licencia.

## Sensores y validez
RGB: presencia visible, *posible* anomalía cromática, conteo por fotograma, fracción del encuadre. No certifica hidratación, NPK, patógeno, salud ni madurez. Medición VWC requiere sensor calibrado al sustrato, timestamp, identificación y unidad. Umbral por cultivo/sustrato/etapa configurado por agrónomo; jamás universal. Temperatura térmica, microclima (temperatura, humedad/VPD, radiación y conductividad) y multiespectral son futuros canales específicos. La detección de déficits de N vs agua puede requerir información multiespectral y térmica; ver [estudio experimental](https://doi.org/10.3390/rs70303232) y [agua en arroz, termografía](https://doi.org/10.1186/s40529-025-00452-4). N se valida con análisis foliar y calibración; VWC no equivale a estado hídrico del tejido.

## Pruebas de aceptación
1. Detección externa: fotos independientes por finca, planta, fecha, dispositivo, variedad, iluminación y cultivo; anotación exhaustiva por especialista. Separar estas unidades en train/val/test, sin fotos casi duplicadas entre conjuntos.
2. Comparar SAM 3, RF-DETR agrícola, eventualmente YOLO compatible, con mAP50-95, precisión/recall por clase, MAE de conteo y falsas omisiones. El benchmark incluido calcula precisión/recall y MAE a un IoU fijo; COCO mAP es posterior.
3. Validar fenotipado contra máscaras de lesión y medidas con escala. Evaluar error por iluminancia; descriptores RGB no son severidad.
4. Sensores: contrastar calibración gravimétrica, ubicación y sincronía; probar fallos, datos vencidos y desconectados.
5. Madurez: etiquetas de cosecha de campo y variedad; diagnóstico: confirmación experta/laboratorio; test de generalización por país.
6. Video: evaluación de IDs, oclusiones, cambios de cámara y conteo único; las capturas actuales no cumplen este objetivo. Medir FPS, latencia p95, memoria y energía en PC, Pi y móvil; no atribuir velocidades de COCO al campo.
7. Integrar observaciones numéricas y fuente en registros territoriales de DeltaX por ID existente tras definir su contrato de intercambio; sin escribir MRV/EE desde este módulo.

Estado: integración de código local, entradas JSON, pruebas sintéticas. No se descargaron datasets ni checkpoints, no se midió precisión agrícola ni ejecutó inferencia Meta/RF-DETR en este entorno. El repositorio ya contenía instrucciones de autorización Meta, que permanecen vigentes.

### Extensión de captura continua
El módulo stream ofrece monitoreo periódico con intervalo elegido por operador, reutilización de instancia RF-DETR y registros JSONL. No guarda imágenes por defecto. Se probó el procesamiento y borrado de capturas temporales con un detector de prueba; sigue pendiente la prueba end-to-end de cámara y modelos reales, y el tracking multiobjeto.
