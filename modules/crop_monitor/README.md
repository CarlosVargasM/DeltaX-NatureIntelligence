# DeltaX Crop Monitor

Monitoreo por captura de plantas, hojas, frutos y zonas. Complementa, no reemplaza, DeltaX-Leaf.
Los archivos de salida contienen resultados numéricos, evidencias de sensores y procedencia. No hay transmisión de imágenes ni activación automática de riego. No se guarda una imagen en el informe JSON.

## Ejecución
Desde la raíz de DeltaX-NatureIntelligence, Python 3.10+:
```bash
pip install -r modules/crop_monitor/requirements.txt
python -m unittest discover -s modules/crop_monitor/tests -p 'test_crop*.py' -v
python -m modules.crop_monitor.monitor --image /ruta/captura.jpg --vision-json /ruta/vision.json --config /ruta/config.json --captured-at 2026-12-28T12:00:00Z --output /ruta/informe.json
```
El JSON de visión debe ser `deltax-vision-v1`, con hash SHA-256 de la captura, width/height, segmentos con prompt, score, box normalizada xyxy y máscara binaria opcional de 64x64 (cuadro completo). Configurar prompt→categoría, ID de territorio/cámara, zonas y correspondencia física de sensores. Los centros que caigan en dos zonas no se asignan. El conteo nunca suma IDs entre capturas. La supresión de duplicados por IoU puede confundir frutos cercanos; ajustar y validar con fotos independientes.

### Capturar con webcam
```bash
pip install -r modules/crop_monitor/requirements-camera.txt
python -m modules.crop_monitor.capture --camera 0 --output /ruta/nueva.jpg
```
Usar el timestamp ISO mostrado por la captura para el análisis. No se sobrescriben archivos. No es un servicio de video continuo.

### Motor compartido SAM3
```bash
python -m modules.crop_monitor.monitor --image /ruta/captura.jpg --sam /ruta/snapshot-autorizado --peopleops /ruta/DeltaX-PeopleOps --authorization /ruta/privada/autorizacion.json --config /ruta/config.json --captured-at 2026-12-28T12:00:00Z --sensors /ruta/lecturas.json --output /ruta/informe.json
```
Instalar las dependencias del motor PeopleOps conforme a su documentación. Archivo privado de autorización: `model` = facebook/sam3; `authorized` = true; `license_revision`, `snapshot_revision` de la versión real. La declaración no demuestra la autorización: operador debe conservar evidencia y licencia fuera del repositorio. El hash de pesos es local, no verificación contra un checksum oficial. Cada captura arranca el engine compartido; aún no es seguimiento de baja latencia.

### RF-DETR alternativo
Instalar requirements-rf.txt en ambiente separado. Sustituir --sam y sus opciones por --rf-checkpoint /ruta/entrenado.pth --rf-manifest /ruta/manifest.json. El manifesto debe especificar sha256, revision, variant (nano/small/medium/large o seg- respectivos), license=Apache-2.0, rights_verified=true y classes (ID de clase a prompt exacto). Verificar licencia particular de pesos/dataset antes de usar; versiones Plus no aceptadas. Solo checkpoints agrícolas de confianza y comprobados; no se incluye un peso entrenado. API documentada RFDETR.from_checkpoint, pendiente de prueba real con pesos.
 
### Sensores
--sensors recibe arreglo de observaciones con sensor_id, zone_id, metric=soil_vwc, unit=percent_vwc, calibrated=true, quality=valid, value 0..100 y observed_at ISO con zona horaria. Configurar moisture_min_pct si existe un umbral agronómico validado para el sustrato y cultivo. El ejemplo deliberadamente no propone umbral ni simula una medición válida. Datos ausentes, conflictivos o caducados indican sin medición. No se infiere riego a partir de color.

### Dashboard
Abrir `dashboard.html` en un navegador local (si la política del navegador impide SHA-256 con file://, servir localmente con `python -m http.server --bind 127.0.0.1` desde el directorio del dashboard). Seleccionar la fotografía original y su JSON. No se envía información a ningún servidor ni se añade analítica. Se comprueba hash antes de dibujar. Conservar fotos fuera del repositorio público.

### Evaluar
`python -m modules.crop_monitor.benchmark --records /ruta/evaluacion.json --output /ruta/metricas.json`
Cada registro tiene ground_truth (image_sha256, evaluated_categories, objects con category y box) y report (resultado del monitor). Anotar todas las instancias de las categorías evaluadas. La prueba no certifica ni mediciones ni modelos.

[Investigación, opciones y validación](../../docs/crop-monitor-research.md).

### Monitoreo periódico real desde cámara USB
```bash
python -m modules.crop_monitor.stream --camera 0 --config /ruta/config.json --interval-seconds 10 --rf-checkpoint /ruta/entrenado.pth --rf-manifest /ruta/manifest.json --sensors /ruta/lecturas.json --output /ruta/observaciones.jsonl
```
También admite --sam con --peopleops y --authorization. El intervalo es elegido por operador, sin límite fijo de número de capturas; Ctrl-C detiene. RF-DETR mantiene el modelo cargado entre capturas; SAM usa el proceso compartido por captura. La operación requiere cámara y checkpoint reales. Cada resultado conserva el hash y no acumula fotos, que se procesan temporalmente y se eliminan. La latencia se registra en consola, no se promete FPS. Es monitoreo periódico de una cámara fija; aún no hay seguimiento de IDs de objetos ni conteo único en recorridos con cámara móvil.
