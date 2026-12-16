from decimal import Decimal, InvalidOperation

import mysql.connector

from restaurante.core.exceptions import ConflictError, DatabaseError, NotFoundError, ValidationError
from restaurante.database.cleanup import limpiar_sin_interrumpir
from restaurante.database.connection import get_connection

# ============================================================
# MÓDULO 02 — GESTIÓN DE MENÚS
# ============================================================
#
# REGLAS GENERALES DEL MÓDULO:
# - Cada menú contiene exactamente cuatro platos:
#   entrante, principal, postre y bebida.
# - Cada componente debe pertenecer a su categoría.
# - Un mismo plato puede formar parte de varios menús.
# - El precio del menú es independiente de los precios
#   individuales de los platos.
# - Los clientes compran menús completos, no platos sueltos.
# - Las consultas de menús incluyen información de los platos
#   mediante JOIN para facilitar la integración con la API
#   y el Frontend.
#
# ============================================================


# ------------------------------------------------------------
# 02.01 — CONSULTA GENERAL DE MENÚS
# ------------------------------------------------------------


def ver_menus(menu_activo=None, limit=10, offset=0):
    """
    Consulta los menús con información completa de sus platos,
    filtrado opcional y paginación.

    PARÁMETROS:
        menu_activo (int/bool):
            1 = menús activos.
            0 = menús inactivos.
            None = todos los menús.

        limit (int):
            Número máximo de registros por consulta.
            Valor por defecto: 10.
            Rango permitido: 1 a 100.

        offset (int):
            Número de registros que se deben omitir.
            Valor por defecto: 0.

    RETORNO:
        dict:
            total: número total de menús filtrados.
            limit: límite solicitado.
            offset: desplazamiento solicitado.
            datos: lista de menús con sus cuatro platos.

        Cada componente del menú contiene:
            plato_id, nombre_plato y disponible.

        El precio del menú se devuelve como Decimal.

        Si no existen resultados, datos será una lista vacía.

    EXCEPCIONES:
        ValidationError: parámetros no válidos.
        DatabaseError: error interno de MySQL.

    INTEGRACIÓN CON API:
        Endpoint recomendado: GET /menus.

        La API recibe los parámetros HTTP y llama a esta
        función sin necesidad de realizar consultas SQL
        adicionales para obtener los nombres de los platos.

    RESTRICCIONES:
        Esta función únicamente consulta datos.
        No modifica el estado de los menús ni de los platos.
    """

    # 1. Validar los parámetros recibidos.

    if menu_activo is not None:
        if type(menu_activo) not in (int, bool) or menu_activo not in (0, 1):
            raise ValidationError("Estado del menú no válido.")

        menu_activo = int(menu_activo)

    if type(limit) is not int or not 1 <= limit <= 100:
        raise ValidationError("El límite debe estar entre 1 y 100.")

    if type(offset) is not int or offset < 0:
        raise ValidationError("El offset debe ser un entero no negativo.")

    # 2. Construir el filtro opcional.

    where = ""
    parametros = []

    if menu_activo is not None:
        where = " WHERE m.menu_activo = %s"
        parametros.append(menu_activo)

    # 3. Inicializar los recursos de conexión.

    conexion = None
    cursor = None

    try:
        # 4. Establecer la conexión a MySQL.

        conexion = get_connection()
        cursor = conexion.cursor(dictionary=True)

        # 5. Contar todos los menús que cumplen el filtro.
        # No se aplica paginación a esta consulta.

        sql_total = "SELECT COUNT(*) AS total FROM menus m" + where

        cursor.execute(sql_total, tuple(parametros))

        total = cursor.fetchone()["total"]

        # 6. Consultar los menús mediante cuatro JOIN.
        #
        # Alias de las tablas:
        # m = menú
        # e = entrante
        # p = principal
        # po = postre
        # b = bebida
        #
        # Se utilizan alias de columnas para evitar conflictos
        # entre los campos de los cuatro platos.

        sql_datos = (
            """
            SELECT
                m.menu_id,
                m.nombre_menu,
                m.menu_precio,
                m.menu_activo,

                e.plato_id AS entrante_id,
                e.nombre_plato AS entrante_nombre,
                e.disponible AS entrante_disponible,

                p.plato_id AS principal_id,
                p.nombre_plato AS principal_nombre,
                p.disponible AS principal_disponible,

                po.plato_id AS postre_id,
                po.nombre_plato AS postre_nombre,
                po.disponible AS postre_disponible,

                b.plato_id AS bebida_id,
                b.nombre_plato AS bebida_nombre,
                b.disponible AS bebida_disponible

            FROM menus m

            JOIN platos e ON m.entrante = e.plato_id
            JOIN platos p ON m.principal = p.plato_id
            JOIN platos po ON m.postre = po.plato_id
            JOIN platos b ON m.bebida = b.plato_id
        """
            + where
            + """
            ORDER BY m.menu_id
            LIMIT %s OFFSET %s
        """
        )

        cursor.execute(sql_datos, tuple(parametros + [limit, offset]))

        filas = cursor.fetchall()

        # 7. Organizar los resultados en diccionarios anidados.
        # Cada menú contiene cuatro diccionarios, uno por plato.

        menus = []

        for fila in filas:
            menu = {
                "menu_id": fila["menu_id"],
                "nombre_menu": fila["nombre_menu"],
                "entrante": {
                    "plato_id": fila["entrante_id"],
                    "nombre_plato": fila["entrante_nombre"],
                    "disponible": fila["entrante_disponible"],
                },
                "principal": {
                    "plato_id": fila["principal_id"],
                    "nombre_plato": fila["principal_nombre"],
                    "disponible": fila["principal_disponible"],
                },
                "postre": {
                    "plato_id": fila["postre_id"],
                    "nombre_plato": fila["postre_nombre"],
                    "disponible": fila["postre_disponible"],
                },
                "bebida": {
                    "plato_id": fila["bebida_id"],
                    "nombre_plato": fila["bebida_nombre"],
                    "disponible": fila["bebida_disponible"],
                },
                "menu_precio": fila["menu_precio"],
                "menu_activo": fila["menu_activo"],
            }

            menus.append(menu)

        # 8. Devolver los datos y la información de paginación.
        # Se mantiene el mismo formato utilizado en ver_platos().

        return {"total": total, "limit": limit, "offset": offset, "datos": menus}

    except mysql.connector.Error as e:
        # 9. Convertir el error de MySQL en una excepción
        # personalizada del proyecto.

        raise DatabaseError("No se han podido consultar los menús.") from e

    finally:
        # 10. Liberar los recursos utilizados.

        try:
            if cursor is not None:
                cursor.close()
        finally:
            if conexion is not None:
                conexion.close()


# ------------------------------------------------------------
# 02.02 — CONSULTA INDIVIDUAL DE UN MENÚ
# ------------------------------------------------------------


def ver_menu(menu_id):
    """
    Consulta un menú específico mediante su clave primaria,
    incluyendo la información de sus cuatro platos.

    PARÁMETROS:
        menu_id (int): identificador único del menú.
            Debe ser un número entero mayor que cero.

    RETORNO:
        dict: datos completos del menú.

        Cada componente (entrante, principal, postre y bebida)
        contiene un diccionario con:
            - plato_id
            - nombre_plato
            - disponible

        El precio del menú se devuelve como Decimal.

    REGLAS DE NEGOCIO:
        - Se permite consultar menús activos e inactivos.
        - La consulta no modifica ningún dato.
        - Se mantiene la misma estructura de datos que
          en la función ver_menus().

    EXCEPCIONES:
        ValidationError: identificador no válido.
        NotFoundError: el menú no existe.
        DatabaseError: error interno de MySQL.

    INTEGRACIÓN CON API:
        Endpoint recomendado: GET /menus/{menu_id}.
        Código HTTP recomendado en caso de éxito: 200.

        No requiere filtrado ni paginación, ya que
        menu_id identifica un único registro.
    """

    # 1. Validar el identificador recibido.

    if type(menu_id) is not int or menu_id <= 0:
        raise ValidationError("Identificador de menú no válido.")

    # 2. Inicializar los recursos de conexión.

    conexion = None
    cursor = None

    try:
        # 3. Establecer la conexión a MySQL.

        conexion = get_connection()
        cursor = conexion.cursor(dictionary=True)

        # 4. Consultar el menú y sus cuatro componentes.
        # Cada JOIN corresponde a una clave foránea
        # de la tabla menus hacia la tabla platos.

        sql = """
            SELECT
                m.menu_id,
                m.nombre_menu,
                m.menu_precio,
                m.menu_activo,

                e.plato_id AS entrante_id,
                e.nombre_plato AS entrante_nombre,
                e.disponible AS entrante_disponible,

                p.plato_id AS principal_id,
                p.nombre_plato AS principal_nombre,
                p.disponible AS principal_disponible,

                po.plato_id AS postre_id,
                po.nombre_plato AS postre_nombre,
                po.disponible AS postre_disponible,

                b.plato_id AS bebida_id,
                b.nombre_plato AS bebida_nombre,
                b.disponible AS bebida_disponible

            FROM menus m

            JOIN platos e ON m.entrante = e.plato_id
            JOIN platos p ON m.principal = p.plato_id
            JOIN platos po ON m.postre = po.plato_id
            JOIN platos b ON m.bebida = b.plato_id

            WHERE m.menu_id = %s
        """

        cursor.execute(sql, (menu_id,))

        # 5. Recuperar un único registro.

        fila = cursor.fetchone()

        if fila is None:
            raise NotFoundError("Menú no encontrado.")

        # 6. Construir el diccionario anidado.
        # Se conserva el formato utilizado en ver_menus()
        # para garantizar la coherencia entre las consultas.

        menu = {
            "menu_id": fila["menu_id"],
            "nombre_menu": fila["nombre_menu"],
            "entrante": {
                "plato_id": fila["entrante_id"],
                "nombre_plato": fila["entrante_nombre"],
                "disponible": fila["entrante_disponible"],
            },
            "principal": {
                "plato_id": fila["principal_id"],
                "nombre_plato": fila["principal_nombre"],
                "disponible": fila["principal_disponible"],
            },
            "postre": {
                "plato_id": fila["postre_id"],
                "nombre_plato": fila["postre_nombre"],
                "disponible": fila["postre_disponible"],
            },
            "bebida": {
                "plato_id": fila["bebida_id"],
                "nombre_plato": fila["bebida_nombre"],
                "disponible": fila["bebida_disponible"],
            },
            "menu_precio": fila["menu_precio"],
            "menu_activo": fila["menu_activo"],
        }

        # 7. Devolver los datos completos del menú.

        return menu

    except mysql.connector.Error as e:
        # 8. Gestionar los errores internos de MySQL.

        raise DatabaseError("No se ha podido consultar el menú.") from e

    finally:
        # 9. Liberar los recursos utilizados.

        try:
            if cursor is not None:
                cursor.close()
        finally:
            if conexion is not None:
                conexion.close()


# ------------------------------------------------------------
# 02.03 — CREACIÓN DE UN MENÚ
# ------------------------------------------------------------


def crear_menu(nombre_menu, entrante, principal, postre, bebida, menu_precio, menu_activo=0):
    """
    Crea un nuevo menú compuesto por cuatro platos.

    PARÁMETROS:
        nombre_menu (str): nombre del menú.
            Obligatorio, máximo 100 caracteres.

        entrante (int): ID del plato de tipo entrante.
        principal (int): ID del plato de tipo principal.
        postre (int): ID del plato de tipo postre.
        bebida (int): ID del plato de tipo bebida.

        menu_precio (Decimal): precio completo del menú.
            Debe ser mayor que cero.

        menu_activo (int/bool): estado del menú.
            0 = inactivo.
            1 = activo.
            Valor por defecto: 0.

    RETORNO:
        dict: datos completos del menú creado, incluyendo
        la información de sus cuatro platos.

        Se mantiene la misma estructura de retorno que
        en ver_menu() y ver_menus().

    REGLAS DE NEGOCIO:
        - Los cuatro platos deben existir.
        - Cada plato debe corresponder a su categoría.
        - Los cuatro platos deben estar disponibles,
          incluso si el menú se crea como inactivo.
        - Un plato puede formar parte de varios menús.
        - Se permite la existencia de menús con el mismo nombre.
        - El precio del menú es independiente de los precios
          individuales de sus componentes.
        - El menu_id se genera mediante AUTO_INCREMENT.

    EXCEPCIONES:
        ValidationError: parámetros o categorías no válidos.
        NotFoundError: alguno de los platos no existe.
        ConflictError: alguno de los platos no está disponible.
        DatabaseError: error interno de MySQL.

    INTEGRACIÓN CON API:
        Endpoint recomendado: POST /menus.
        Código HTTP recomendado en caso de éxito: 201.

    TRANSACCIONES:
        La comprobación de los platos y la creación del menú
        deben realizarse dentro de una misma transacción.

        Los platos se bloquean temporalmente mediante
        SELECT ... FOR UPDATE para evitar modificaciones
        concurrentes durante la creación del menú.
    """

    # 1. Validar y normalizar el nombre del menú.

    if not isinstance(nombre_menu, str):
        raise ValidationError("El nombre debe ser un texto.")

    nombre_menu = nombre_menu.strip()

    if not nombre_menu or len(nombre_menu) > 100:
        raise ValidationError("El nombre debe contener entre 1 y 100 caracteres.")

    # 2. Organizar los componentes del menú.
    # Cada clave representa la categoría esperada.
    # Cada valor representa el plato_id recibido.

    componentes = {"entrante": entrante, "principal": principal, "postre": postre, "bebida": bebida}

    # 3. Validar los identificadores de los cuatro platos.

    for categoria, plato_id in componentes.items():
        if type(plato_id) is not int or plato_id <= 0:
            raise ValidationError(f"Identificador de {categoria} no válido.")

    # 4. Convertir y validar el precio del menú.

    try:
        menu_precio = Decimal(str(menu_precio))
    except (InvalidOperation, ValueError):
        raise ValidationError("Precio del menú no válido.") from None

    if not menu_precio.is_finite() or not 0 < menu_precio <= Decimal("99999999.99"):
        raise ValidationError("Precio del menú fuera del rango permitido.")

    if menu_precio != menu_precio.quantize(Decimal("0.01")):
        raise ValidationError("El precio no puede tener más de dos decimales.")

    menu_precio = menu_precio.quantize(Decimal("0.01"))

    # 5. Validar el estado inicial del menú.

    if type(menu_activo) not in (int, bool) or menu_activo not in (0, 1):
        raise ValidationError("Estado del menú no válido.")

    menu_activo = int(menu_activo)

    # 6. Inicializar los recursos de conexión.

    conexion = None
    cursor = None

    try:
        # 7. Establecer la conexión e iniciar una transacción.

        conexion = get_connection()
        conexion.start_transaction()
        cursor = conexion.cursor(dictionary=True)

        # 8. Consultar y bloquear los platos seleccionados.
        #
        # Se bloquean siguiendo el orden de plato_id
        # para reducir el riesgo de interbloqueos.

        platos = {}

        for plato_id in sorted(set(componentes.values())):
            cursor.execute(
                """
                SELECT plato_id, nombre_plato, tipo, disponible
                FROM platos
                WHERE plato_id = %s
                FOR UPDATE
                """,
                (plato_id,),
            )

            plato = cursor.fetchone()

            if plato is None:
                raise NotFoundError(f"Plato {plato_id} no encontrado.")

            platos[plato_id] = plato

        # 9. Validar la categoría y disponibilidad
        # de cada componente del menú.

        for categoria, plato_id in componentes.items():
            plato = platos[plato_id]

            if plato["tipo"] != categoria:
                raise ValidationError(
                    f"El plato {plato_id} no corresponde a la categoría {categoria}."
                )

            if plato["disponible"] != 1:
                raise ConflictError(f"El plato {plato_id} no está disponible.")

        # 10. Insertar el nuevo menú.

        sql = """
            INSERT INTO menus (
                nombre_menu,
                entrante,
                principal,
                postre,
                bebida,
                menu_precio,
                menu_activo
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """

        cursor.execute(
            sql, (nombre_menu, entrante, principal, postre, bebida, menu_precio, menu_activo)
        )

        # 11. Recuperar el identificador generado.

        menu_id = cursor.lastrowid

        # 12. Construir el diccionario de retorno.
        # Se reutilizan los datos de los platos consultados
        # dentro de la misma transacción.

        menu = {
            "menu_id": menu_id,
            "nombre_menu": nombre_menu,
            "menu_precio": menu_precio,
            "menu_activo": menu_activo,
        }

        for categoria, plato_id in componentes.items():
            plato = platos[plato_id]

            menu[categoria] = {
                "plato_id": plato["plato_id"],
                "nombre_plato": plato["nombre_plato"],
                "disponible": plato["disponible"],
            }

        # 13. Confirmar la transacción.

        conexion.commit()

        return menu

    except (ValidationError, NotFoundError, ConflictError):
        # 14. Revertir la transacción ante errores de negocio.

        if conexion is not None:
            conexion.rollback()

        raise

    except mysql.connector.Error as e:
        # 15. Revertir la transacción ante errores de MySQL.

        if conexion is not None:
            conexion.rollback()

        raise DatabaseError("No se ha podido crear el menú.") from e

    finally:
        # 16. Liberar los recursos utilizados.

        try:
            if cursor is not None:
                limpiar_sin_interrumpir(cursor.close, "cerrar el cursor")
        finally:
            if conexion is not None:
                limpiar_sin_interrumpir(conexion.close, "cerrar la conexión")


# ------------------------------------------------------------
# 02.04 — ACTUALIZACIÓN PARCIAL DE UN MENÚ
# ------------------------------------------------------------


def actualizar_menu(
    menu_id,
    nombre_menu=None,
    entrante=None,
    principal=None,
    postre=None,
    bebida=None,
    menu_precio=None,
    menu_activo=None,
):
    """
    Actualiza parcialmente los datos de un menú existente.

    PARÁMETROS:
        menu_id (int): identificador único del menú.
        nombre_menu (str): nuevo nombre del menú.
        entrante (int): nuevo ID del entrante.
        principal (int): nuevo ID del plato principal.
        postre (int): nuevo ID del postre.
        bebida (int): nuevo ID de la bebida.
        menu_precio (Decimal): nuevo precio del menú.
        menu_activo (int/bool): nuevo estado del menú.

        Los parámetros opcionales con valor None conservan
        su valor actual.

    RETORNO:
        dict: datos completos del menú actualizado,
        incluyendo la información de sus cuatro platos.

    REGLAS DE NEGOCIO:
        - El menu_id no se puede modificar.
        - Debe proporcionarse al menos un campo para actualizar.
        - Se permite modificar el nombre, precio y estado.
        - No se permite modificar la composición de un menú
          que ya esté referenciado en pedido_menu.
        - Los nuevos platos deben existir, corresponder a
          su categoría y estar disponibles.
        - Para activar un menú, sus cuatro platos deben
          estar disponibles.
        - Se permite desactivar un menú en cualquier momento.
        - Los cambios de precio no afectan a los importes
          históricos almacenados en pedido_menu.
        - Para cambiar la composición de un menú vendido,
          se debe desactivar el menú antiguo y crear uno nuevo.

    EXCEPCIONES:
        ValidationError: parámetros o categorías no válidos.
        NotFoundError: menú o plato inexistente.
        ConflictError: conflicto con pedidos existentes,
            disponibilidad o modificación concurrente.
        DatabaseError: error interno de MySQL.

    INTEGRACIÓN CON API:
        Endpoint recomendado: PATCH /menus/{menu_id}.
        Código HTTP recomendado en caso de éxito: 200.

    TRANSACCIONES:
        Las comprobaciones y la actualización se realizan
        dentro de una misma transacción.

        Se bloquean primero los platos y después el menú,
        siguiendo un orden compatible con la gestión
        de disponibilidad de los platos.
    """

    # 1. Validar el identificador del menú.

    if type(menu_id) is not int or menu_id <= 0:
        raise ValidationError("Identificador de menú no válido.")

    # 2. Preparar los campos que se modificarán.

    cambios = {}

    # 2.1. Validar el nombre.

    if nombre_menu is not None:
        if not isinstance(nombre_menu, str):
            raise ValidationError("El nombre debe ser un texto.")

        nombre_menu = nombre_menu.strip()

        if not nombre_menu or len(nombre_menu) > 100:
            raise ValidationError("El nombre debe contener entre 1 y 100 caracteres.")

        cambios["nombre_menu"] = nombre_menu

    # 2.2. Validar los identificadores de los componentes.

    componentes_nuevos = {
        "entrante": entrante,
        "principal": principal,
        "postre": postre,
        "bebida": bebida,
    }

    for categoria, plato_id in componentes_nuevos.items():
        if plato_id is not None:
            if type(plato_id) is not int or plato_id <= 0:
                raise ValidationError(f"Identificador de {categoria} no válido.")

            cambios[categoria] = plato_id

    # 2.3. Validar el precio del menú.

    if menu_precio is not None:
        try:
            menu_precio = Decimal(str(menu_precio))
        except (InvalidOperation, ValueError):
            raise ValidationError("Precio del menú no válido.") from None

        if not menu_precio.is_finite() or not 0 < menu_precio <= Decimal("99999999.99"):
            raise ValidationError("Precio del menú fuera del rango permitido.")

        if menu_precio != menu_precio.quantize(Decimal("0.01")):
            raise ValidationError("El precio no puede tener más de dos decimales.")

        cambios["menu_precio"] = menu_precio.quantize(Decimal("0.01"))

    # 2.4. Validar el estado del menú.

    if menu_activo is not None:
        if type(menu_activo) not in (int, bool) or menu_activo not in (0, 1):
            raise ValidationError("Estado del menú no válido.")

        cambios["menu_activo"] = int(menu_activo)

    # 3. Comprobar que se proporciona algún campo.

    if not cambios:
        raise ValidationError("Debe proporcionar al menos un campo para actualizar.")

    # 4. Inicializar los recursos de conexión.

    conexion = None
    cursor = None

    try:
        # 5. Establecer la conexión e iniciar la transacción.

        conexion = get_connection()
        conexion.start_transaction()
        cursor = conexion.cursor(dictionary=True)

        # 6. Consultar la composición actual del menú.

        cursor.execute(
            """
            SELECT *
            FROM menus
            WHERE menu_id = %s
            """,
            (menu_id,),
        )

        menu_inicial = cursor.fetchone()

        if menu_inicial is None:
            raise NotFoundError("Menú no encontrado.")

        # 7. Determinar los componentes finales.
        # Los componentes no proporcionados conservan
        # sus identificadores originales.

        categorias = ("entrante", "principal", "postre", "bebida")

        componentes_finales = {
            categoria: cambios.get(categoria, menu_inicial[categoria]) for categoria in categorias
        }

        # 8. Bloquear los platos de la composición original
        # y de la nueva composición.
        #
        # Se utiliza un orden ascendente de plato_id
        # para reducir el riesgo de interbloqueos.

        ids_platos = sorted(
            set(menu_inicial[c] for c in categorias) | set(componentes_finales.values())
        )

        platos = {}

        for plato_id in ids_platos:
            cursor.execute(
                """
                SELECT plato_id, nombre_plato, tipo, disponible
                FROM platos
                WHERE plato_id = %s
                FOR UPDATE
                """,
                (plato_id,),
            )

            plato = cursor.fetchone()

            if plato is None:
                raise NotFoundError(f"Plato {plato_id} no encontrado.")

            platos[plato_id] = plato

        # 9. Bloquear el menú y comprobar su estado actual.
        # Si otro proceso ha cambiado su composición,
        # se cancela la operación para evitar inconsistencias.

        cursor.execute(
            """
            SELECT *
            FROM menus
            WHERE menu_id = %s
            FOR UPDATE
            """,
            (menu_id,),
        )

        menu_actual = cursor.fetchone()

        if menu_actual is None:
            raise NotFoundError("Menú no encontrado.")

        if any(menu_actual[c] != menu_inicial[c] for c in categorias):
            raise ConflictError(
                "El menú ha sido modificado por otro proceso. Vuelva a intentar la operación."
            )

        # 10. Detectar cambios reales en la composición.

        cambio_composicion = any(componentes_finales[c] != menu_actual[c] for c in categorias)

        # 11. Proteger la composición de los menús vendidos.
        #
        # pedido_menu conserva el precio histórico,
        # pero no una copia de la composición del menú.
        #
        # Por este motivo, no se permite cambiar los platos
        # de un menú que ya esté asociado a un pedido.

        if cambio_composicion:
            cursor.execute(
                """
                SELECT pedido_id
                FROM pedido_menu
                WHERE menu_id = %s
                LIMIT 1
                FOR UPDATE
                """,
                (menu_id,),
            )

            if cursor.fetchone() is not None:
                raise ConflictError(
                    "No se puede modificar la composición de un menú asociado a un pedido."
                )

        # 12. Determinar el estado final del menú.

        estado_final = cambios.get("menu_activo", menu_actual["menu_activo"])

        # 13. Validar la categoría y disponibilidad
        # de los componentes finales.

        for categoria, plato_id in componentes_finales.items():
            plato = platos[plato_id]

            if plato["tipo"] != categoria:
                raise ValidationError(
                    f"El plato {plato_id} no corresponde a la categoría {categoria}."
                )

            # Un plato nuevo debe estar disponible.
            # Un menú activo debe tener todos sus platos
            # disponibles.

            plato_nuevo = plato_id != menu_actual[categoria]

            if (plato_nuevo or estado_final == 1) and plato["disponible"] != 1:
                raise ConflictError(f"El plato {plato_id} no está disponible.")

        # 14. Construir dinámicamente la sentencia UPDATE.
        #
        # Los nombres de los campos proceden únicamente
        # de las claves definidas y validadas anteriormente.
        # Los valores se pasan mediante parámetros SQL.

        campos = [f"{campo} = %s" for campo in cambios]

        parametros = list(cambios.values())
        parametros.append(menu_id)

        sql = "UPDATE menus SET " + ", ".join(campos) + " WHERE menu_id = %s"

        cursor.execute(sql, tuple(parametros))

        # 15. Recuperar los datos actualizados.

        cursor.execute(
            """
            SELECT *
            FROM menus
            WHERE menu_id = %s
            """,
            (menu_id,),
        )

        fila = cursor.fetchone()

        # 16. Construir el diccionario de retorno.
        # Se mantiene el mismo formato que ver_menu(),
        # ver_menus() y crear_menu().

        menu = {
            "menu_id": fila["menu_id"],
            "nombre_menu": fila["nombre_menu"],
            "menu_precio": fila["menu_precio"],
            "menu_activo": fila["menu_activo"],
        }

        for categoria in categorias:
            plato = platos[fila[categoria]]

            menu[categoria] = {
                "plato_id": plato["plato_id"],
                "nombre_plato": plato["nombre_plato"],
                "disponible": plato["disponible"],
            }

        # 17. Confirmar la transacción.

        conexion.commit()

        return menu

    except (ValidationError, NotFoundError, ConflictError):
        # 18. Revertir los cambios ante errores de negocio.

        if conexion is not None:
            conexion.rollback()

        raise

    except mysql.connector.Error as e:
        # 19. Revertir los cambios ante errores de MySQL.

        if conexion is not None:
            conexion.rollback()

        raise DatabaseError("No se ha podido actualizar el menú.") from e

    finally:
        # 20. Liberar los recursos utilizados.

        try:
            if cursor is not None:
                limpiar_sin_interrumpir(cursor.close, "cerrar el cursor")
        finally:
            if conexion is not None:
                limpiar_sin_interrumpir(conexion.close, "cerrar la conexión")


# ------------------------------------------------------------
# 02.05 — ELIMINACIÓN DE UN MENÚ
# ------------------------------------------------------------


def eliminar_menu(menu_id):
    """
    Elimina físicamente un menú de la base de datos.

    PARÁMETROS:
        menu_id (int): identificador único del menú.
            Debe ser un número entero mayor que cero.

    RETORNO:
        dict: datos completos del menú eliminado,
        incluyendo la información de sus cuatro platos.

        Se mantiene la misma estructura de retorno que
        en ver_menu(), crear_menu() y actualizar_menu().

    REGLAS DE NEGOCIO:
        - Solo se permite eliminar menús que no estén
          referenciados por ningún pedido.
        - No se permite eliminar un menú asociado a
          pedido_menu, independientemente del estado
          del pedido.
        - Se permite eliminar menús activos e inactivos
          siempre que no tengan referencias en pedidos.
        - La eliminación es física y definitiva.
        - Los platos que componen el menú no se eliminan.
        - No se permite eliminar pedidos ni detalles
          históricos como consecuencia de esta operación.
        - Para suspender temporalmente la venta de un menú,
          utilizar:
              actualizar_menu(menu_id, menu_activo=0)

    EXCEPCIONES:
        ValidationError: identificador no válido.
        NotFoundError: el menú no existe.
        ConflictError: el menú está asociado a un pedido.
        DatabaseError: error interno de MySQL.

    INTEGRACIÓN CON API:
        Endpoint recomendado: DELETE /menus/{menu_id}.
        Código HTTP recomendado en caso de éxito: 200.

    TRANSACCIONES:
        La consulta, la comprobación de referencias y la
        eliminación se realizan en una misma transacción.

        Se utiliza SELECT ... FOR UPDATE para bloquear
        temporalmente el menú durante la operación.

        En caso de error, los cambios no confirmados
        se revierten mediante rollback().
    """

    # 1. Validar el identificador recibido.

    if type(menu_id) is not int or menu_id <= 0:
        raise ValidationError("Identificador de menú no válido.")

    # 2. Inicializar los recursos de conexión.

    conexion = None
    cursor = None

    try:
        # 3. Establecer la conexión e iniciar una transacción.

        conexion = get_connection()
        conexion.start_transaction()
        cursor = conexion.cursor(dictionary=True)

        # 4. Consultar y bloquear el menú antes de eliminarlo.

        cursor.execute(
            """
            SELECT *
            FROM menus
            WHERE menu_id = %s
            FOR UPDATE
            """,
            (menu_id,),
        )

        fila = cursor.fetchone()

        if fila is None:
            raise NotFoundError("Menú no encontrado.")

        # 5. Comprobar si el menú está asociado a algún pedido.
        #
        # La tabla pedido_menu conserva la relación entre
        # los pedidos y los menús adquiridos.
        #
        # Basta con encontrar una referencia para impedir
        # la eliminación del menú.

        cursor.execute(
            """
            SELECT pedido_id
            FROM pedido_menu
            WHERE menu_id = %s
            LIMIT 1
            FOR UPDATE
            """,
            (menu_id,),
        )

        if cursor.fetchone() is not None:
            raise ConflictError("No se puede eliminar un menú asociado a un pedido.")

        # 6. Construir el diccionario con los datos del menú.
        # Conservamos esta información antes de eliminarlo.

        menu = {
            "menu_id": fila["menu_id"],
            "nombre_menu": fila["nombre_menu"],
            "menu_precio": fila["menu_precio"],
            "menu_activo": fila["menu_activo"],
        }

        # 7. Recuperar la información de los cuatro platos.
        # Se mantiene el formato de diccionario anidado
        # utilizado en las demás funciones de este módulo.

        categorias = ("entrante", "principal", "postre", "bebida")

        for categoria in categorias:
            cursor.execute(
                """
                SELECT plato_id, nombre_plato, disponible
                FROM platos
                WHERE plato_id = %s
                """,
                (fila[categoria],),
            )

            menu[categoria] = cursor.fetchone()

        # 8. Eliminar únicamente el registro de la tabla menus.
        # Los platos que lo componen permanecen en la
        # base de datos.

        cursor.execute(
            """
            DELETE FROM menus
            WHERE menu_id = %s
            """,
            (menu_id,),
        )

        # 9. Confirmar la transacción.

        conexion.commit()

        # 10. Devolver los datos completos del menú eliminado.

        return menu

    except (NotFoundError, ConflictError):
        # 11. Revertir la transacción ante errores de negocio.

        if conexion is not None:
            conexion.rollback()

        raise

    except mysql.connector.Error as e:
        # 12. Revertir la transacción ante errores de MySQL.

        if conexion is not None:
            conexion.rollback()

        # El error 1451 indica que una clave foránea
        # impide eliminar el registro referenciado.

        if e.errno == 1451:
            raise ConflictError("No se puede eliminar un menú referenciado.") from e

        raise DatabaseError("No se ha podido eliminar el menú.") from e

    finally:
        # 13. Liberar los recursos utilizados.

        try:
            if cursor is not None:
                limpiar_sin_interrumpir(cursor.close, "cerrar el cursor")
        finally:
            if conexion is not None:
                limpiar_sin_interrumpir(conexion.close, "cerrar la conexión")
