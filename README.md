# Código de análisis — asistente híbrido para reservar citas

Código en Python que reproduce las tablas y figuras de un estudio de series temporales interrumpidas, retrospectivo, sobre un asistente híbrido (flujo determinista más un modelo de lenguaje) para reservar citas en una clínica privada de Chiclayo, Perú.

## Qué contiene

- `analisis/preparar_datos.py`: convierte los Excel originales de la clínica en tablas limpias.
- `analisis/analisis_reservas.py`: análisis estadístico (modelo de tiempo de vida acelerado log-normal, series de control, bootstrap por bloques de días).
- `analisis/diccionario_datos.csv`: definición de cada columna de las tablas de entrada.
- `analisis/requirements.txt` y `analisis/pip_freeze.txt`: dependencias y versiones exactas usadas (Python 3.13.15).
- `resultados/`: tablas (CSV), figuras y `resultados.md` que produce el análisis.

## Qué NO contiene

**No se incluyen datos de pacientes ni los Excel originales.** Los archivos de `resultados/` son agregados (tablas resumen). Los datos de la clínica no se pueden publicar.

## Cómo ejecutarlo

Requiere los Excel originales de la clínica (solicítelos a los autores; la entrega depende de la autorización de la clínica).

```bash
pip install -r analisis/requirements.txt
python analisis/preparar_datos.py --origen datos_clinica --destino datos
python analisis/analisis_reservas.py analizar --datos datos \
  --inicio-pre 2026-08-05 --fin-pre 2026-09-15 \
  --inicio-post 2026-09-20 --fin-post 2026-10-31 \
  --bootstrap 200 --semilla 2026 --salida resultados
```

El análisis tarda cerca de un minuto. El resultado debe coincidir con `resultados/resultados.md`.

## Licencia

MIT (ver `LICENSE`).
