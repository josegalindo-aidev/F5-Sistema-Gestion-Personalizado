# Frontend de autenticación y autorización

## 1. Objetivo

Integrar el sistema de autenticación existente con la interfaz web del restaurante, proporcionando una gestión centralizada de sesiones y una navegación adaptada a los roles de usuario.

La implementación reutiliza el Backend y las API de autenticación existentes, sin modificar el esquema de la base de datos ni los datos iniciales.

## 2. Funcionalidades implementadas

- Registro autónomo de clientes.
- Inicio de sesión mediante email y contraseña.
- Obtención y almacenamiento del JWT en `sessionStorage`.
- Recuperación y validación de la sesión.
- Identificación del usuario autenticado.
- Redirección según el rol.
- Control de acceso a las páginas.
- Navegación dinámica según los permisos.
- Cierre de sesión.
- Protección frente a la recuperación de páginas mediante el historial del navegador.
- Gestión de tokens caducados.
- Cierre automático de sesión al alcanzar la fecha de expiración del JWT.

## 3. Matriz de acceso del frontend

| Página | Cliente | Empleado | Admin |
|---|---|---|---|
| Inicio | Sí | Sí | Sí |
| Menús | Sí | Sí | Sí |
| Platos | No | Sí | Sí |
| Cierre de caja | No | No | Sí |

Las páginas de inicio de sesión y registro son de acceso público.

El registro autónomo está reservado a clientes. La creación de empleados y administradores debe realizarse mediante los mecanismos autorizados del Backend.

## 4. Estructura de archivos

### Nuevos archivos

- `auth.js`: gestión centralizada de autenticación, sesiones y roles.
- `auth.css`: estilos de las páginas de autenticación.
- `login.html`: formulario de inicio de sesión.
- `register.html`: formulario de registro.
- `home.js`: inicialización del inicio según el usuario autenticado.
- `cierre-caja.html`: estructura inicial de la página de cierre de caja.
- `cierre-caja.js`: protección de acceso exclusivo para administradores.

### Archivos adaptados

- `index.html`
- `home.css`
- `menus.html`
- `menus.js`
- `platos.html`
- `app.js`

También se ha actualizado la prueba de integración web correspondiente a la página de platos.

## 5. Integración de nuevas páginas

El archivo `auth.js` centraliza las funciones reutilizables de autenticación.

| Función | Responsabilidad |
|---|---|
| `getAccessToken()` | Recuperar el JWT almacenado. |
| `restoreSession()` | Recuperar y validar la sesión existente. |
| `requireAuth()` | Comprobar la autenticación y los roles permitidos. |
| `applyRoleVisibility()` | Adaptar la visibilidad de elementos según el rol. |
| `redirectByRole()` | Redirigir al usuario según su rol. |
| `logout()` | Eliminar la sesión local y volver al login. |
| `scheduleSessionExpiration()` | Programar el cierre automático de sesión. |

Las nuevas páginas protegidas deben cargar `auth.js` antes de su propio archivo JavaScript y utilizar `requireAuth()` antes de mostrar el contenido protegido.

Para restringir elementos de navegación se puede utilizar el atributo HTML `data-roles`, indicando los roles permitidos.

Las peticiones a endpoints protegidos deben incluir la cabecera `Authorization: Bearer` seguida del token de acceso.

## 6. Configuración de la sesión

La duración del JWT es configurable mediante la variable de entorno `JWT_ACCESS_TOKEN_EXPIRE_MINUTES`.

Durante el desarrollo se ha establecido localmente una duración de 15 minutos.

La expiración es absoluta, no depende del tiempo de inactividad del usuario. No se ha implementado un sistema de refresh tokens.

## 7. Validación y pruebas

### Pruebas funcionales manuales

- Registro e inicio de sesión.
- Rechazo de credenciales incorrectas.
- Identificación de los tres roles.
- Restricción de acceso a páginas según el rol.
- Navegación dinámica.
- Persistencia de sesión al recargar la página.
- Cierre de sesión.
- Protección del historial del navegador.
- Rechazo de JWT caducados.
- Cierre automático de sesión sin recargar la página.

### Pruebas automatizadas

| Herramienta | Resultado |
|---|---|
| Pytest | 30 passed in 2.51s |
| Ruff | All checks passed! |

Se ha actualizado la prueba de integración de la página de platos para reflejar su nueva estructura HTML y comprobar la disponibilidad de `auth.js`.

Las pruebas estáticas no sustituyen las pruebas funcionales de JavaScript en el navegador.

### Incidencia del entorno local

Durante la ejecución de Pytest en Windows se han observado mensajes relacionados con la carga de la extensión C de MySQL Connector (`0xc0000139`).

La ejecución de las pruebas ha finalizado correctamente. La causa de esta incidencia permanece pendiente de diagnóstico.

## 8. Trabajo pendiente de integración

- Aplicar las dependencias de autenticación y autorización existentes (`get_current_user` y `require_roles`) a los endpoints de negocio que lo requieran.
- Integrar la funcionalidad de cierre de caja.
- Aplicar el sistema de autenticación a las futuras páginas de gestión de pedidos y otras funcionalidades.

La restricción de acceso implementada en el frontend no sustituye la autorización en el servidor. Los permisos y las reglas de negocio deben verificarse siempre en el Backend y en las API.