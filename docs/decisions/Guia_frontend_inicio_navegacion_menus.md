# Guía de frontend: inicio, navegación y consulta de menús

**Destino previsto:** implementar en la rama de trabajo del sprint basada en `sprint/1` y después integrar mediante una PR dirigida a `sprint/1`.

**Objetivo:** acordar la experiencia, los límites técnicos y los criterios de aceptación antes de escribir la interfaz. Esta guía toma ideas útiles de `feature/docker-compose`, pero define la solución para la estructura y los contratos de `sprint/1`.

## 1. Contexto y decisiones de base

La aplicación sirve una interfaz estática desde `src/restaurante/web/` mediante FastAPI. La página actual `/web/` es la consulta de platos, y las pruebas de integración esperan que allí se carguen `styles.css` y `app.js`. La interfaz debe evolucionar de forma explícita para que Inicio, Platos y Menús tengan páginas y recursos coherentes.

Referencias vigentes:

- [Arquitectura de sprint/1](https://github.com/josegalindo-aidev/F5-Sistema-Gestion-Personalizado/blob/sprint/1/docs/architecture.md)
- [Flujo de trabajo y PR](https://github.com/josegalindo-aidev/F5-Sistema-Gestion-Personalizado/blob/sprint/1/docs/workflow.md)
- [Prueba de integración de la web actual](https://github.com/josegalindo-aidev/F5-Sistema-Gestion-Personalizado/blob/sprint/1/tests/integration/web/test_platos_web.py)
- [Contrato actual de consulta de platos](https://github.com/josegalindo-aidev/F5-Sistema-Gestion-Personalizado/blob/sprint/1/src/restaurante/api/routes/platos.py)

### Acuerdos técnicos para esta funcionalidad

1. La interfaz se mantiene en HTML, CSS y JavaScript estáticos. No se incorpora un framework ni un gestor de paquetes frontend para esta historia.
2. FastAPI sigue siendo el servidor de archivos y la frontera HTTP. El navegador no accede a MySQL ni contiene reglas de negocio.
3. Las páginas usan rutas coherentes: `/web/` para Inicio, `/web/platos.html` para Platos y `/web/menus.html` para Menús. La navegación común aparece en las tres.
4. Los recursos y endpoints conservan el esquema de rutas raíz usado actualmente (`/web/...`, `/menus`). Si el despliegue bajo un prefijo distinto pasa a ser requisito, se acordará antes de implementarlo.
5. Inicio es una página estática de orientación; no realiza consultas de datos al cargar.
6. Menús es una consulta de solo lectura. Esta historia no crea, modifica, activa, desactiva ni elimina menús.
7. La primera versión no depende de imágenes externas ni de asociaciones de imagen basadas solo en IDs. Se pueden añadir imágenes locales aprobadas en una historia posterior.
8. Los datos recibidos se insertan con APIs seguras del DOM (`createElement`, `textContent`); no se interpolan datos de la API con `innerHTML`.
9. Los nombres, etiquetas y mensajes visibles se presentan en español. Los nombres de archivos, variables y funciones siguen la convención vigente del código y se mantienen consistentes dentro de cada módulo.

### Decisión funcional asumida

La interfaz se considera un panel de consulta/gestión del restaurante. En Menús, la opción inicial será **Todos** y se ofrecerán filtros **Activos** e **Inactivos**. Cada tarjeta indicará claramente el estado del menú y la disponibilidad de sus componentes. La pantalla no debe insinuar que un menú inactivo se puede comprar.

La interfaz no implementa autorización. No debe tratar un control visual como frontera de seguridad. Si el producto requiere ocultar datos inactivos a clientes o proteger estas páginas por rol, hay que definirlo como requisito de autenticación/autorización antes de exponer la vista a esos usuarios.

## 2. Alcance

### Incluido

- Página de Inicio con identidad del sistema y accesos visibles a Platos y Menús.
- Navegación común, accesible por teclado, con indicación de página actual.
- Página de consulta de Menús con tarjetas, filtros de estado y paginación.
- Visualización de nombre, precio, estado y los cuatro componentes: entrante, principal, postre y bebida.
- Estado de disponibilidad de cada plato componente.
- Mensajes de carga, error y ausencia de resultados.
- Adaptación a móvil, tablet y escritorio.
- Pruebas de integración de páginas y recursos; pruebas del contrato API necesarias para que la pantalla de Menús funcione.

### Fuera de alcance

- Operaciones CRUD de menús o platos, cesta, pedidos y pagos.
- Inicio de sesión, autorización por rol y protección de páginas.
- Cambios del esquema de base de datos o de las reglas de negocio.
- Imágenes remotas, selección de fotografías o gestión de derechos de imagen.
- Rediseño funcional de la consulta de platos, salvo navegación compartida y los ajustes mínimos para integrarla con Inicio.

## 3. Mapa de páginas y navegación

| Ruta | Página | Responsabilidad |
|---|---|---|
| `/web/` | Inicio | Presentar el sistema y orientar a los módulos disponibles. |
| `/web/platos.html` | Platos | Mantener la consulta de platos existente. |
| `/web/menus.html` | Menús | Consultar menús y sus componentes. |

La barra de navegación debe:

- Tener un nombre accesible, por ejemplo `aria-label="Navegación principal"`.
- Usar enlaces reales (`<a href="...">`) para navegación, no controles simulados con elementos genéricos.
- Incluir Inicio, Platos y Menús en las tres páginas.
- Marcar la página actual con `aria-current="page"` y un estilo visual perceptible.
- Mantener foco visible al navegar con teclado y no depender solo del color para indicar el estado.

### Contenido de Inicio

- Encabezado con el nombre del sistema.
- Título breve que explique el propósito del panel.
- Una frase de contexto, sin prometer funciones que todavía no existen.
- Dos accesos principales: **Consultar platos** y **Consultar menús**.
- Si se muestran módulos futuros, deben identificarse como no disponibles y no parecer enlaces activos.
- No se debe duplicar en Inicio la tabla ni la lógica de consulta de platos.

## 4. Experiencia de consulta de menús

### Filtros y paginación

- Filtro `menu_activo`: valores vacíos (Todos), `1` (Activos) y `0` (Inactivos).
- Selector de cantidad por página con un rango compatible con el API; valores recomendados: 6, 10 y 20. El backend valida `limit` entre 1 y 100.
- Cada nueva consulta por filtro vuelve a `offset = 0`.
- Anterior y Siguiente cambian el offset por el `limit` actual y se desactivan en los límites o mientras carga.
- Mostrar total y página actual. Con cero resultados, mostrar un estado vacío claro y desactivar ambos controles.
- Al fallar una consulta, borrar o marcar los resultados anteriores para evitar que parezcan coincidir con los filtros nuevos.

### Tarjeta de menú

Cada tarjeta presenta la información en este orden:

1. Nombre del menú.
2. Precio formateado como moneda EUR con configuración regional española.
3. Estado del menú: Activo o Inactivo, con texto y estilo distinguibles.
4. Componentes en orden estable: Entrante, Principal, Postre y Bebida.
5. Para cada componente, nombre del plato y estado Disponible/No disponible.

Si falta un componente o un campo requerido, la interfaz debe mantener la página operativa y mostrar un valor alternativo comprensible; no debe lanzar una excepción que impida renderizar las demás tarjetas. La validación principal del contrato corresponde al API y sus pruebas.

Un menú puede estar activo y contener un plato que posteriormente haya dejado de estar disponible. Mostrar ambos estados por separado; no inferir uno del otro en el navegador.

## 5. Contrato HTTP requerido

En `sprint/1` ya existe el repositorio de menús con una función de consulta y un formato documentado, pero todavía no hay un router `/menus` registrado en `main.py`. La UI no debe considerarse completa hasta que el endpoint exista y esté probado.

### Endpoint esperado

```http
GET /menus?menu_activo=1&limit=6&offset=0
```

Parámetros:

| Parámetro | Tipo | Significado |
|---|---|---|
| `menu_activo` | entero opcional (`0` o `1`) | Filtra menús inactivos o activos. Ausente significa todos. |
| `limit` | entero | Elementos por página; válido entre 1 y 100. |
| `offset` | entero | Número de elementos a omitir; debe ser no negativo. |

Respuesta de éxito esperada:

```json
{
  "total": 1,
  "limit": 6,
  "offset": 0,
  "datos": [
    {
      "menu_id": 1,
      "nombre_menu": "Menú del día",
      "menu_precio": 12.5,
      "menu_activo": 1,
      "entrante": {"plato_id": 2, "nombre_plato": "Ensalada", "disponible": 1},
      "principal": {"plato_id": 5, "nombre_plato": "Pollo", "disponible": 1},
      "postre": {"plato_id": 9, "nombre_plato": "Fruta", "disponible": 1},
      "bebida": {"plato_id": 13, "nombre_plato": "Agua", "disponible": 1}
    }
  ]
}
```

El número de ejemplo no fija el tipo serializado del precio. El endpoint debe entregar JSON válido y el frontend debe formatear el importe sin asumir que llega como cadena o como número. `datos` debe ser siempre una lista, incluso cuando esté vacía.

### Errores

- Tratar respuestas HTTP no exitosas como errores, aunque `fetch` haya completado la petición.
- No asumir que toda respuesta de error contiene JSON. Comprobar el tipo de contenido o manejar el fallo de parseo y mostrar un mensaje genérico útil.
- Mostrar un mensaje comprensible y conservar detalles técnicos en consola solo cuando ayuden a depurar; no mostrar trazas ni SQL al usuario.
- La ruta debe traducir los errores de validación y base de datos según los patrones de las rutas existentes.

### Dependencia de integración y recomendación

La función `ver_menus` ya existe en `sprint/1`, pero la ruta HTTP no está registrada. La recomendación es tratar esta tarea como una **historia vertical completa**: incluir el router de solo lectura `GET /menus`, registrarlo en `main.py`, probar su contrato y conectar la interfaz en la misma PR. Así la PR entrega una consulta utilizable y no una pantalla que dependa de trabajo futuro. Coordinar la revisión de la ruta con la persona responsable del backend.

Si el alcance acordado del equipo exige separar la ruta de la UI, la PR de frontend debe depender explícitamente de la PR API y no declararse funcional hasta que `GET /menus` esté integrado en `sprint/1`.

No se deben simular datos de menús como sustituto silencioso de una API ausente en la versión integrada.

## 6. Estructura de archivos propuesta

```text
src/restaurante/web/
├── index.html       # Inicio
├── home.css         # Estilos específicos de Inicio
├── platos.html      # Vista actual de consulta de platos
├── styles.css       # Estilos existentes de Platos y reglas compartidas
├── app.js           # Lógica existente de consulta de platos
├── menus.html       # Vista de consulta de menús
├── menus.css        # Estilos específicos de tarjetas/filtros de Menús
└── menus.js         # Consulta, estados y paginación de Menús
```

La estructura puede simplificarse si la implementación resulta más clara con una hoja de estilos compartida. En ese caso, las reglas comunes deben tener nombres genéricos y las específicas de una página, prefijos claros (`.menu-*`, `.home-*`) para evitar efectos colaterales.

Antes de mover la página actual de platos fuera de `index.html`, actualizar la prueba de integración para comprobar cada ruta y sus recursos. FastAPI `StaticFiles(..., html=True)` resuelve `/web/` usando `index.html`; conservar ese comportamiento para Inicio.

## 7. Diseño visual y responsive

- Mantener una jerarquía tipográfica y una paleta consistente entre páginas; centralizar colores, espaciado y radios en variables CSS.
- Usar un ancho máximo legible y márgenes/padding adaptables.
- En escritorio, presentar tarjetas en una cuadrícula; en móvil, una columna.
- Los filtros y controles deben poder usarse en anchuras estrechas sin solaparse ni salir del viewport.
- La tabla existente de platos puede conservar desplazamiento horizontal si es necesario; Inicio y Menús no deben forzar ancho fijo.
- Definir estados `hover`, `focus-visible`, `disabled`, carga, error y vacío.
- No comunicar disponibilidad o estado exclusivamente con verde/rojo; incluir etiquetas textuales.
- Evitar animaciones que distraigan; respetar `prefers-reduced-motion` si se usan transiciones.

## 8. Accesibilidad y semántica

- Un `<main>` por documento; encabezados en orden lógico y un `<h1>` único que identifique la página.
- Asociar cada `<label>` con su control mediante `for` e `id`.
- Usar botones para acciones y enlaces para navegación.
- Anunciar mensajes dinámicos con `role="status"` o `aria-live="polite"`; errores importantes pueden usar `role="alert"` con moderación.
- El orden de tabulación debe seguir el orden visual y todos los controles deben funcionar con teclado.
- Mantener contraste legible y foco visible.
- Si en el futuro se añaden imágenes informativas, incluir texto alternativo útil; si son decorativas, `alt=""`.

## 9. Robustez y seguridad del cliente

- Construir parámetros con `URLSearchParams`, preservando el valor `0` como filtro válido.
- Evitar solicitudes duplicadas mientras una consulta está en curso y restaurar controles en `finally`.
- Validar que la respuesta tenga la forma esperada antes de acceder a `datos`, `total` y componentes.
- Formatear precio con `Intl.NumberFormat("es-ES", { style: "currency", currency: "EUR" })` o equivalente.
- Renderizar contenido externo solo como texto; el DOM no debe interpretar nombres ni mensajes de la API como HTML.
- No introducir secretos, tokens de acceso ni credenciales en JavaScript estático.
- No depender de llamadas a servicios externos para que Inicio o Menús se rendericen.

## 10. Criterios de aceptación

### Inicio y navegación

- `GET /web/` devuelve Inicio con código 200.
- Inicio enlaza a Platos y Menús y no hace una petición de datos al cargar.
- Las tres páginas cargan sus CSS y JavaScript requeridos desde `/web/...`.
- Cada enlace de navegación abre la página esperada; la página activa se identifica visual y semánticamente.
- La consulta existente de Platos sigue disponible en `/web/platos.html` con filtros, resultados y paginación funcionales.

### Menús

- `GET /web/menus.html` carga la interfaz sin errores de consola.
- La carga inicial consulta el endpoint integrado con `menu_activo` ausente, `limit` válido y `offset=0`.
- Cambiar el filtro envía `menu_activo=1`, `menu_activo=0` o lo omite para Todos y restablece el offset.
- La tarjeta muestra nombre, precio, estado y los cuatro componentes con su disponibilidad.
- La respuesta vacía, un fallo HTTP, una respuesta no JSON y una estructura inesperada producen estados comprensibles sin romper la página.
- La paginación respeta total, limit y offset; no permite avanzar o retroceder fuera de rango.
- Un menú inactivo o con un componente no disponible queda identificado claramente; la interfaz no lo presenta como comprable.

### Diseño y accesibilidad

- La interfaz puede navegarse con teclado y el foco es visible.
- Los estados dinámicos se anuncian a tecnologías de asistencia.
- No hay desbordamiento horizontal de la página completa en móvil; las tarjetas y filtros se reacomodan.
- Los controles conservan etiquetas visibles y estados legibles sin depender solo del color.

## 11. Validación y pruebas de la PR

Pruebas automatizadas a incorporar según el alcance:

- Prueba con `TestClient` para `/web/`, `/web/platos.html` y `/web/menus.html`.
- Comprobación de status 200 para cada hoja CSS y archivo JavaScript referenciado.
- Pruebas API de `GET /menus`: parámetros omitidos y explícitos, respuesta vacía, paginación y validación de parámetros.
- Pruebas frontend de lógica solo si ya existe un entorno de JavaScript aprobado por el equipo; no introducir uno únicamente por esta historia sin justificarlo.

Revisión manual en navegador:

- Escritorio y anchura móvil.
- Teclado: tabulación, foco, activación de enlaces y botones.
- Todos/Activos/Inactivos, vacío, error y páginas anterior/siguiente.
- Sin conexión a imágenes o recursos de terceros.

Seguir [el ciclo de pruebas del repositorio](https://github.com/josegalindo-aidev/F5-Sistema-Gestion-Personalizado/blob/sprint/1/docs/testing.md), ejecutar las comprobaciones exigidas por CI y reportar resultados reales en la PR. No afirmar validación manual si no se ha realizado.

## 12. Preparación de la PR

- Partir de la versión actualizada de `sprint/1`.
- Mantener la PR acotada a esta historia; indicar si incluye el endpoint `/menus` o depende de otra PR.
- El flujo del repositorio prescribe ramas `feature/<issue>-<descripcion>`. Si se mantiene el nombre corto `feature/web`, alinearlo con la convención del equipo antes de crear la rama.
- Describir las páginas/rutas añadidas, el contrato API, cómo probarlas y cualquier decisión pendiente.
- Incluir pruebas automatizadas pertinentes y documentación actualizada.
- Confirmar CI, Ruff y revisión de otra persona según la plantilla de PR.

## 13. Referencia de implementación previa

La rama `feature/docker-compose` sirve como referencia visual y de interacción para Inicio, tarjetas, estados de menús y paginación. Su implementación concreta no es el contrato de `sprint/1`: Inicio reemplaza la página raíz actual, Menús presupone un router no registrado en `sprint/1` y las imágenes se asocian a IDs o se descargan desde un servicio externo. La nueva implementación debe seguir los acuerdos de esta guía y la estructura vigente del sprint.
