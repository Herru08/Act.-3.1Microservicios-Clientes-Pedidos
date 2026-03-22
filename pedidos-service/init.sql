CREATE TABLE IF NOT EXISTS pedidos (
    id              SERIAL PRIMARY KEY,
    cliente_id      INTEGER NOT NULL,
    descripcion     TEXT NOT NULL,
    cantidad        INTEGER DEFAULT 1,
    precio_unitario NUMERIC(10,2) NOT NULL,
    total           NUMERIC(10,2) NOT NULL,
    estado          VARCHAR(20) DEFAULT 'pendiente'
                    CHECK (estado IN ('pendiente','confirmado','en_proceso','enviado','entregado','cancelado')),
    notas           TEXT,
    creado_en       TIMESTAMP DEFAULT NOW(),
    actualizado_en  TIMESTAMP DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_pedidos_cliente ON pedidos(cliente_id);
INSERT INTO pedidos (cliente_id, descripcion, cantidad, precio_unitario, total, estado) VALUES
    (1, 'Laptop Dell XPS 15', 1, 25999.00, 25999.00, 'confirmado'),
    (2, 'Monitor LG 27" 4K',  1, 12499.00, 12499.00, 'pendiente')
ON CONFLICT DO NOTHING;
