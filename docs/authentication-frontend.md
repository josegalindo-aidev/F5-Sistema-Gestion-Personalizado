# Autenticación y autorización de la interfaz

## Estado en `sprint/2`

La web incluye registro autónomo de clientes, inicio y cierre de sesión, restauración de sesión, lectura de identidad, JWT en `sessionStorage`, control de caducidad y navegación adaptada a roles. La API valida los permisos en servidor; ocultar enlaces o bloquear una página en JavaScript no reemplaza dicha autorización.

El token de acceso tiene duración configurada con `JWT_ACCESS_TOKEN_EXPIRE_MINUTES`. No hay refresh token. El frontend debe adjuntar `Authorization: Bearer <token>` a las peticiones protegidas y cerrar/limpiar la sesión cuando el token ya no sea válido.

## Archivos

- `src/restaurante/web/auth.js`, `auth.css`, `login.html`, `register.html`: sesión, formularios y estilos de autenticación.
- `home.js`, `index.html`, `home.css`: inicio y navegación por rol.
- `menus.*`, `platos.html`, `app.js`, `styles.css`: catálogo y pantallas de consulta.
- `cierre-caja.html`, `cierre-caja.js`: acceso de interfaz para administración.
- `websocket.js`: cliente realtime.
- `demo_websocket.*`: panel de pruebas aislado, sin enlaces desde la aplicación.
- `pedidos.html`, `pedidos.js`: gestión de pedidos para empleados y administración.

Comprueba siempre qué archivos y rutas protege la versión actual. La interfaz incluye más módulos que una matriz de acceso puede resumir; la API `/docs` y las dependencias de cada router son la referencia de permisos efectivos.

## Integrar una página protegida

1. Cargar `auth.js` antes del script de la página.
2. Restaurar y validar la sesión, y comprobar roles permitidos antes de mostrar datos protegidos.
3. Enviar el JWT únicamente en la cabecera de las peticiones protegidas.
4. Tratar `401` como sesión inválida y `403` como permiso insuficiente; no mostrar trazas del servidor.
5. Añadir pruebas API de permisos y pruebas web/funcionales relevantes.

## Pruebas y límites

El repositorio tiene pruebas Python para rutas y recursos web. Pytest no ejecuta automáticamente pruebas JavaScript en navegador. No se documentan aquí conteos históricos de tests como estado actual; los resultados deben asociarse a un commit y a un comando. El almacenamiento `sessionStorage` persiste durante la sesión de pestaña y es accesible para JavaScript del mismo origen; no es una frontera contra XSS. No se debe guardar información secreta de usuario en el cliente.
