# Scripts
Colocar utilidades reproducibles. Documentar propósito, parámetros y efectos. No almacenar secretos.

## informe_pruebas.py

**Propósito:** ejecuta las pruebas unitarias, de integración y JavaScript y genera un informe de cumplimiento: pruebas superadas por suite, cobertura combinada de líneas y ramas, detalle por capa y veredicto.

```bash
python scripts/informe_pruebas.py
```

Requiere las dependencias de desarrollo (`pip install -e ".[dev]"`) y, para la integración, Docker en marcha. Las pruebas JavaScript usan Node 22 o posterior; sin él se ejecutan en Docker (imagen `node:22-alpine`, sin red). Si no hay ninguno de los dos, el veredicto es `INCOMPLETO`.

| Parámetro | Efecto |
|---|---|
| `--bd temporal` | Por defecto. Crea un MySQL 8.4 desechable en Docker, carga `schema.sql` y `seed.sql` y lo elimina al terminar. |
| `--bd entorno` | Usa la base configurada en `.env`. Necesita los datos de `seed.sql`. Las pruebas que borran datos se omiten (veredicto `NO CUMPLE`) salvo que definas `PRUEBAS_BD_DESECHABLE=1`. |
| `--solo unit` / `--solo integration` / `--solo javascript` | Ejecuta una sola suite; el veredicto queda como incompleto. |
| `--salida CARPETA` | Cambia el destino de los informes (por defecto, `informes/`). |

**Efectos:** escribe `informe_pruebas.json` e `informe_pruebas.md`, que Git ignora. Puede descargar la imagen `mysql:8.4` la primera vez.

**Veredicto y código de salida:** `CUMPLE` (0) si se ejecutan las tres suites, pasan todas las pruebas sin omisiones y la cobertura combinada alcanza `fail_under`; `NO CUMPLE` (1) si hay pruebas sin superar o falta cobertura; `INCOMPLETO` (2) si alguna suite no se ha ejecutado. La cobertura solo mide el código Python.
