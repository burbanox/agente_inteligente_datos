CREATE TABLE IF NOT EXISTS ventas (
    id SERIAL PRIMARY KEY,
    vendedor VARCHAR(100),
    sede VARCHAR(100),
    producto VARCHAR(100),
    cantidad INT,
    precio NUMERIC(12,2),
    fecha DATE
);

TRUNCATE TABLE ventas;



COPY ventas(id, vendedor, sede, producto, cantidad, precio, fecha)
FROM '/docker-entrypoint-initdb.d/data/ventas_ejemplo.csv'
DELIMITER ','
CSV HEADER;
