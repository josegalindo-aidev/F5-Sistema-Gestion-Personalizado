-- ---------------------------------------------------------------------------------
-- INSTRUCCIONES:
-- 1. Tener MySQL Server instalado y en funcionamiento.
-- 2. Abrir el terminal desde la carpeta del proyecto.
-- 3. En Windows, ejecutar: chcp 65001
-- 4. Conectarse: mysql --default-character-set=utf8mb4 -u root -p
-- 5. Introducir la contraseña personal de MySQL.
-- 6. Ejecutar: SOURCE schema.sql;
-- 7. Ejecutar: SOURCE seed.sql;
--
-- Solo es necesario inicializar la base de datos una vez.
-- No es necesario utilizar MySQL Workbench.
-- --------------------------------------------------------------------------------

SET NAMES utf8mb4;

USE restaurante;

-- -----------------------------------------------------
-- Datos iniciales de roles
-- -----------------------------------------------------

INSERT INTO roles (tipo_roles)
VALUES
    ('cliente'),
    ('empleado'),
    ('admin')
ON DUPLICATE KEY UPDATE tipo_roles = roles.tipo_roles;


-- -----------------------------------------------------
-- Datos iniciales de platos
-- -----------------------------------------------------

INSERT INTO platos (plato_id, nombre_plato, tipo, precio)
VALUES
    (1, 'Ensalada mixta', 'entrante', 3.50),
    (2, 'Patatas fritas', 'entrante', 2.50),
    (3, 'Croquetas', 'entrante', 4.00),
    (4, 'Gazpacho', 'entrante', 3.00),

    (5, 'Hamburguesa', 'principal', 7.50),
    (6, 'Pizza margarita', 'principal', 8.00),
    (7, 'Pollo asado', 'principal', 8.50),
    (8, 'Pasta boloñesa', 'principal', 7.00),

    (9, 'Helado', 'postre', 2.50),
    (10, 'Flan', 'postre', 2.00),
    (11, 'Tarta de chocolate', 'postre', 3.50),
    (12, 'Yogur', 'postre', 1.50),

    (13, 'Agua', 'bebida', 1.00),
    (14, 'Coca-Cola', 'bebida', 2.00),
    (15, 'Fanta', 'bebida', 2.00),
    (16, 'Zumo de naranja', 'bebida', 2.50)
ON DUPLICATE KEY UPDATE plato_id = platos.plato_id;


-- -----------------------------------------------------
-- Datos iniciales de menus
-- -----------------------------------------------------

INSERT INTO menus
    (menu_id, nombre_menu, entrante, principal,
     postre, bebida, menu_precio, menu_activo)
VALUES
    (1, 'Menú clásico',       2, 5,  9, 14, 12.50, 1),
    (2, 'Menú italiano',      1, 6, 10, 15, 13.50, 1),
    (3, 'Menú mediterráneo',  4, 7, 12, 13, 12.00, 1),
    (4, 'Menú casero',        3, 8, 10, 13, 12.50, 1),
    (5, 'Menú especial',      3, 7, 11, 16, 16.50, 1),
    (6, 'Menú económico',     2, 8, 12, 13, 10.50, 1)
ON DUPLICATE KEY UPDATE menu_id = menus.menu_id;




