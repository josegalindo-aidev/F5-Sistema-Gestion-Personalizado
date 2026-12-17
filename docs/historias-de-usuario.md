# Historias de usuario

Cada historia indica su tarjeta en el [tablero Kanban](https://github.com/users/josegalindo-aidev/projects/2/views/1). Los criterios marcados están implementados.

## Cliente

### HU-01 · Registro e inicio de sesión (tarjeta 10)
Como cliente, quiero registrarme e iniciar sesión para poder hacer pedidos.

- [x] El registro es público y la contraseña tiene entre 15 y 128 caracteres.
- [x] No se admiten dos cuentas con el mismo correo.
- [x] La sesión caduca y cada rol ve solo sus opciones.

### HU-02 · Consultar los menús (tarjeta 10)
Como cliente, quiero consultar los menús disponibles para elegir qué pedir.

- [x] Solo se muestran los menús activos, con precio y componentes.
- [x] El listado está paginado.

### HU-03 · Pedir y pagar (tarjeta 34)
Como cliente, quiero pedir un menú y pagarlo para que el personal lo atienda.

- [x] El importe lo calcula el servidor.
- [x] No se puede pedir un menú inactivo o con platos no disponibles.
- [x] El pago es simulado y un pedido no se puede pagar dos veces.
- [x] Un cliente solo accede a sus propios pedidos.

### HU-04 · Seguir mi pedido (tarjeta 35)
Como cliente, quiero recibir un aviso cuando acepten y terminen mi pedido para saber cuándo recogerlo.

- [x] El aviso llega sin recargar la página.
- [x] Solo lo recibe el cliente del pedido.

## Personal

### HU-05 · Atender pedidos (tarjetas 34 y 35)
Como empleado, quiero ver los pedidos pagados, reclamarlos y finalizarlos para organizar el trabajo.

- [x] Los pedidos pagados aparecen sin recargar la página.
- [x] Dos empleados no pueden reclamar el mismo pedido.
- [x] El empleado consulta sus pedidos en curso y los finaliza.

## Administración

### HU-06 · Gestionar la carta (tarjeta 8)
Como administrador, quiero dar de alta, cambiar y retirar platos y menús para mantener la oferta al día.

- [x] Solo un administrador puede modificar la carta.
- [x] Los datos no válidos se rechazan con un mensaje de error.

### HU-07 · Gestionar personas (tarjeta 8)
Como administrador, quiero gestionar clientes y empleados para controlar quién usa el sistema.

- [x] Alta, consulta, cambio y baja por la API.
- [x] Listados con filtros y paginación.

### HU-08 · Cerrar la caja (tarjeta 36)
Como administrador, quiero consultar el cierre de caja de un día para cuadrar los cobros.

- [x] Se puede elegir la fecha.
- [x] Solo accede un administrador.

### HU-09 · Exportar datos (tarjeta 36)
Como administrador, quiero descargar los datos en CSV para analizarlos fuera del sistema.

- [x] Solo accede un administrador.

## Equipo de desarrollo

### HU-10 · Comprobar la calidad (tarjetas 9 y 37)
Como desarrollador, quiero pruebas automatizadas y un informe de cobertura para integrar cambios con confianza.

- [x] Pruebas unitarias y de integración en la CI.
- [x] El informe exige una cobertura mínima del 90 %.

### HU-11 · Preparar el entorno (tarjeta 38)
Como desarrollador, quiero levantar la aplicación y su base de datos con un solo comando para empezar a trabajar rápido.

- [ ] Un solo comando arranca la base de datos y la aplicación (fuera de esta entrega).
- [x] Las pruebas usan una base de datos desechable.

### HU-12 · Registrar la actividad (tarjeta 41)
Como responsable del sistema, quiero un registro de peticiones y errores para diagnosticar fallos.

- [x] Se escribe en consola y en `log/app.log`.
- [x] No registra cuerpos, parámetros de consulta ni tokens.

## Pendientes

### HU-13 · Caché de respuestas (tarjeta 42)
Como usuario, quiero que los listados respondan más rápido para no esperar en las consultas repetidas.

- [ ] Las consultas frecuentes se guardan en caché.
- [ ] La caché se invalida al cambiar los datos.

### HU-14 · Completar mi experiencia de cliente (tarjeta 43)
Como cliente, quiero un carrito, mi historial, mi perfil y elegir cómo pagar para gestionar mis pedidos desde la web.

- [ ] Carrito con varios menús.
- [ ] Historial de pedidos y perfil.
- [ ] Elección entre efectivo y tarjeta.

### HU-15 · Administrar desde la web (tarjeta 43)
Como administrador, quiero pantallas de gestión para no depender de la documentación de la API.

- [ ] Pantallas de platos, menús, clientes y empleados.
