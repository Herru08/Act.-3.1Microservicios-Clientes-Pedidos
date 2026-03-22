CREATE DATABASE IF NOT EXISTS clientes_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE clientes_db;
CREATE TABLE IF NOT EXISTS clientes (
    id INT AUTO_INCREMENT PRIMARY KEY,
    nombre VARCHAR(120) NOT NULL,
    email VARCHAR(200) NOT NULL UNIQUE,
    telefono VARCHAR(20),
    direccion VARCHAR(300),
    activo BOOLEAN DEFAULT TRUE,
    creado_en DATETIME DEFAULT CURRENT_TIMESTAMP,
    actualizado_en DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
INSERT IGNORE INTO clientes (nombre, email, telefono, direccion) VALUES
    ('Ana García', 'ana.garcia@example.com', '+52-999-123-4567', 'Calle 60 #123, Mérida'),
    ('Luis Martínez', 'luis.martinez@example.com', '+52-981-234-5678', 'Av. Resurgimiento #456, Campeche'),
    ('María López', 'maria.lopez@example.com', '+52-938-345-6789', 'Periférico #789, Cd. del Carmen');
