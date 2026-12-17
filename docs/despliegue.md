# Despliegue local y revisión

Procedimiento para levantar el proyecto tras clonar el repositorio y comprobar que funciona.
Los comandos son de PowerShell y se ejecutan desde la raíz del proyecto. En macOS o Linux,
sustituye `.\.venv\Scripts\python.exe` por `.venv/bin/python`.

## Requisitos

- Git.
- Python 3.11 o superior.
- MySQL Server 8.4 arrancado, y la contraseña de su usuario `root`.
- El puerto 8000 libre. Los avisos en tiempo real solo funcionan en ese puerto.

## Flujo completo

| Paso | Qué se hace | Cuándo | Resultado esperado |
|---|---|---|---|
| 1 | Clonar el repositorio | Primera vez | Carpeta del proyecto |
| 2 | Preparar Python | Primera vez y al actualizar | Dependencias instaladas |
| 3 | Crear la base de datos | Primera vez | Esquema y datos de ejemplo |
| 4 | Crear el usuario de MySQL | Primera vez | `restaurante_app` con permisos |
| 5 | Configurar `.env` | Primera vez | Contraseña y clave definidas |
| 6 | Crear las cuentas | Primera vez | Cuentas de prueba o primer administrador |
| 7 | Comprobar la instalación | Antes de arrancar | `LISTA` |
| 8 | Levantar la aplicación | Cada vez | Servidor en el puerto 8000 |
| 9 | Pasar el shake test | Tras arrancar | `SUPERADO` |
| 10 | Revisar a mano y anotar | Antes de entregar | Casillas marcadas y registro |

## Instalación

### 1. Clonar

```powershell
git clone https://github.com/josegalindo-aidev/F5-Sistema-Gestion-Personalizado.git
```

```powershell
cd F5-Sistema-Gestion-Personalizado
```

### 2. Entorno de Python

```powershell
python -m venv .venv
```

```powershell
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
```

Usa siempre `-e ".[dev]"`: `requirements.txt` no instala el propio proyecto.

### 3. Base de datos (solo la primera vez)

```powershell
$mysql = "C:\Program Files\MySQL\MySQL Server 8.4\bin\mysql.exe"
```

```powershell
& $mysql --default-character-set=utf8mb4 -u root -p -e "source database/schema.sql"
```

```powershell
& $mysql --default-character-set=utf8mb4 -u root -p -e "source database/seed.sql"
```

### 4. Usuario de la aplicación (solo la primera vez)

Entra en MySQL y ejecuta las dos sentencias con una contraseña propia:

```powershell
& $mysql -u root -p
```

```sql
CREATE USER 'restaurante_app'@'localhost' IDENTIFIED BY 'escribe_una_contraseña';
GRANT SELECT, INSERT, UPDATE, DELETE ON restaurante.* TO 'restaurante_app'@'localhost';
```

### 5. Configuración

```powershell
Copy-Item .env.example .env
```

Genera la clave de sesión:

```powershell
.\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_hex(32))"
```

En `.env`, escribe la contraseña del paso 4 en `DB_PASSWORD` y la clave generada en
`JWT_SECRET_KEY` (32 caracteres o más).

### 6. Cuentas (solo la primera vez)

La base recién creada no tiene ninguna cuenta. Elige **una** opción.

#### 6A. Equipo de desarrollo o pruebas

```powershell
.\.venv\Scripts\python.exe scripts\crear_cuentas_prueba.py
```

Escribe `si` para confirmar. Crea un administrador, un empleado y un cliente ficticios y deja
sus correos y contraseñas en `cuentas_prueba.json`, que Git ignora. Las contraseñas son
aleatorias y se generan en tu equipo. Los nombres y correos salen de
`cuentas_prueba.example.json`. Al repetirlo no se cambian las cuentas existentes.

#### 6B. Instalación con datos reales

No uses las cuentas de prueba. El script rechaza un `DB_HOST` que no sea local, pero no puede
saber si la base contiene datos reales. Crea solo el primer administrador:

```powershell
.\.venv\Scripts\python.exe -c "from getpass import getpass; from restaurante.repositories.empleados import registrar_empleado; print(registrar_empleado(input('Nombre: '), input('Apellido: '), input('Email: '), getpass('Contraseña (15-128 caracteres): '), rol='admin'))"
```

## Arranque

### 7. Comprobar la instalación

```powershell
.\.venv\Scripts\python.exe scripts\comprobar_instalacion.py
```

El resumen final cuenta y lista los errores (`FALLO`) y los avisos:

| Resultado | Qué hacer |
|---|---|
| `LISTA` | Continúa con el paso 8. |
| `LISTA CON AVISOS` | Puedes continuar, pero revisa cada aviso (por ejemplo, puerto 8000 ocupado o sin administrador: paso 6). |
| `NO LISTA` | Corrige los errores y vuelve a ejecutarlo. |

### 8. Levantar la aplicación

```powershell
.\.venv\Scripts\python.exe -m uvicorn restaurante.main:app
```

Deja esa terminal abierta. Se para con `Ctrl+C`. Tras cambiar `.env`, hay que reiniciarla.

### 9. Shake test

En otra terminal, con la aplicación levantada.

Con las cuentas de prueba (6A) no pide nada: toma el administrador de `cuentas_prueba.json`.

```powershell
.\.venv\Scripts\python.exe scripts\shake_test.py
```

En una instalación real (6B), indica el administrador; pedirá su contraseña:

```powershell
.\.venv\Scripts\python.exe scripts\shake_test.py --admin-email admin@ejemplo.com
```

| Resultado | Significado |
|---|---|
| `SUPERADO` | La aplicación responde, lee MySQL, inicia sesión y abre el canal en tiempo real. |
| `INCOMPLETO` | No hay cuentas de prueba ni administrador indicado: la sesión no se ha probado. |
| `NO SUPERADO` | Hay un fallo. Mira la línea marcada y `log/app.log`. |

Solo en una base de pruebas, añade `--completo` para recorrer un pedido (crear, pagar,
reclamar, finalizar y avisos). **Crea un cliente y un pedido que permanecen** y aparecen en el
cierre de caja.

### 10. Revisión manual

Abre <http://127.0.0.1:8000/web/> en dos pestañas, cada una con su sesión. Con las cuentas de
prueba, entra como cliente en una y como administrador o empleado en la otra, con los datos de
`cuentas_prueba.json`. Sin ellas, registra un cliente en `/web/register.html`.

- [ ] El cliente inicia sesión y ve los menús.
- [ ] El personal abre «Gestión de pedidos» y ve las notificaciones conectadas.
- [ ] El cliente realiza un pedido y lo paga; el personal recibe el aviso.
- [ ] El personal reclama y finaliza; el cliente recibe los dos avisos.
- [ ] El administrador ve el importe en «Cierre de caja» y exporta un CSV.
- [ ] Como cliente, `/web/cierre-caja.html` redirige.

## Registro de la revisión

Anota el resultado en la PR o en la entrega:

| Fecha | Commit (`git rev-parse --short HEAD`) | Equipo | Comprobación | Shake test | Revisión manual | Incidencias |
|---|---|---|---|---|---|---|
| | | | | | | |

## Uso diario

Con todo instalado, bastan los pasos 7, 8 y 9.

## Actualizar una instalación existente

```powershell
git pull
```

Repite los pasos 2, 7, 8 y 9. `schema.sql` no modifica tablas que ya existen: si cambia el
esquema hace falta una migración (ver [database.md](database.md)).

## Problemas frecuentes

| Síntoma | Causa habitual | Solución |
|---|---|---|
| Iniciar sesión responde 500 | `JWT_SECRET_KEY` vacía o de menos de 32 caracteres | Paso 5 y reiniciar |
| `No module named restaurante` | El proyecto no está instalado en `.venv` | Paso 2 |
| «Usuario o contraseña incorrectos» de MySQL | `DB_USER` o `DB_PASSWORD` | Pasos 4 y 5 |
| El catálogo sale vacío | Falta `seed.sql` | Paso 3 |
| No se puede entrar como administrador | No existe ninguno | Paso 6 |
| «ya existía con otra contraseña» | Se borró o cambió `cuentas_prueba.json` | Usa la contraseña anterior o cambia el correo en ese archivo y repite el paso 6A |
| Avisos en tiempo real desconectados | Puerto distinto de 8000 o falta `websockets` | Puerto 8000 y paso 2 |
| El puerto 8000 está ocupado | Otra copia de la aplicación abierta | Cerrarla |
| Un cambio en `.env` no se aplica | Aplicación sin reiniciar o variable ya definida en la terminal | Reiniciar o abrir otra terminal |
