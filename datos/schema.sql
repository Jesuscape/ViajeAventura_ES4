-- Esquema relacional de Viajes Aventura (SQLite)
-- La integridad referencial se activa en cada conexión con PRAGMA foreign_keys = ON
-- Los montos se guardan en pesos chilenos (enteros) y las fechas en formato ISO (AAAA-MM-DD)

CREATE TABLE IF NOT EXISTS usuario (
    id_usuario        INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre_usuario    TEXT NOT NULL UNIQUE,
    correo            TEXT NOT NULL UNIQUE,
    clave_hash        TEXT NOT NULL,
    rol               TEXT NOT NULL CHECK (rol IN ('ADMIN', 'AGENTE')),
    activo            INTEGER NOT NULL DEFAULT 1 CHECK (activo IN (0, 1)),
    intentos_fallidos INTEGER NOT NULL DEFAULT 0 CHECK (intentos_fallidos >= 0),
    bloqueado_hasta   TEXT,
    fecha_registro    TEXT NOT NULL
);

-- Clientes de la agencia (pasajeros). No inician sesión: los registra un agente de ventas (id_agente).
-- El RUT y el teléfono se guardan cifrados (Fernet); rut_indice es una huella HMAC que impide RUT repetidos
CREATE TABLE IF NOT EXISTS cliente (
    id_cliente       INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre_completo  TEXT NOT NULL,
    rut_cifrado      TEXT NOT NULL,
    rut_indice       TEXT NOT NULL UNIQUE,
    telefono_cifrado TEXT NOT NULL,
    id_agente        INTEGER NOT NULL,
    fecha_registro   TEXT NOT NULL,
    FOREIGN KEY (id_agente) REFERENCES usuario (id_usuario) ON DELETE RESTRICT
);

CREATE TABLE IF NOT EXISTS destino (
    id_destino  INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre      TEXT NOT NULL,
    pais        TEXT NOT NULL,
    descripcion TEXT,
    costo_base  INTEGER NOT NULL CHECK (costo_base > 0),
    UNIQUE (nombre, pais)
);

CREATE TABLE IF NOT EXISTS paquete (
    id_paquete        INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre            TEXT NOT NULL UNIQUE,
    fecha_inicio      TEXT NOT NULL,
    fecha_fin         TEXT NOT NULL,
    cupos_totales     INTEGER NOT NULL CHECK (cupos_totales > 0),
    cupos_disponibles INTEGER NOT NULL CHECK (cupos_disponibles >= 0 AND cupos_disponibles <= cupos_totales),
    descuento         INTEGER NOT NULL DEFAULT 0 CHECK (descuento BETWEEN 0 AND 30),
    CHECK (fecha_fin > fecha_inicio)
);

-- Tabla intermedia N:M (un paquete combina varios destinos y un destino puede estar en varios paquetes)
-- RESTRICT impide borrar un destino que todavía forma parte de un paquete
CREATE TABLE IF NOT EXISTS paquete_destino (
    id_paquete INTEGER NOT NULL,
    id_destino INTEGER NOT NULL,
    orden      INTEGER NOT NULL,
    PRIMARY KEY (id_paquete, id_destino),
    FOREIGN KEY (id_paquete) REFERENCES paquete (id_paquete) ON DELETE CASCADE,
    FOREIGN KEY (id_destino) REFERENCES destino (id_destino) ON DELETE RESTRICT
);

-- Una reserva la hace un agente de ventas (id_agente) para un cliente (id_cliente)
CREATE TABLE IF NOT EXISTS reserva (
    id_reserva        INTEGER PRIMARY KEY AUTOINCREMENT,
    id_agente         INTEGER NOT NULL,
    id_cliente        INTEGER NOT NULL,
    id_paquete        INTEGER NOT NULL,
    cantidad_personas INTEGER NOT NULL CHECK (cantidad_personas BETWEEN 1 AND 10),
    monto_total       INTEGER NOT NULL CHECK (monto_total > 0),
    fecha_reserva     TEXT NOT NULL,
    estado            TEXT NOT NULL DEFAULT 'CONFIRMADA' CHECK (estado IN ('CONFIRMADA', 'CANCELADA')),
    FOREIGN KEY (id_agente) REFERENCES usuario (id_usuario) ON DELETE RESTRICT,
    FOREIGN KEY (id_cliente) REFERENCES cliente (id_cliente) ON DELETE RESTRICT,
    FOREIGN KEY (id_paquete) REFERENCES paquete (id_paquete) ON DELETE RESTRICT
);

-- Bitácora de accesos para auditoría (nunca guarda claves)
CREATE TABLE IF NOT EXISTS registro_acceso (
    id_registro    INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre_usuario TEXT NOT NULL,
    fecha_hora     TEXT NOT NULL,
    resultado      TEXT NOT NULL CHECK (resultado IN ('EXITOSO', 'FALLIDO', 'BLOQUEADO'))
);

CREATE INDEX IF NOT EXISTS idx_reserva_agente ON reserva (id_agente);
CREATE INDEX IF NOT EXISTS idx_reserva_cliente ON reserva (id_cliente);
CREATE INDEX IF NOT EXISTS idx_paquete_destino_destino ON paquete_destino (id_destino);
