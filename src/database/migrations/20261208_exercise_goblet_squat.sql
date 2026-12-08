BEGIN;
SET search_path TO stridebr, public;

UPDATE exercicios
SET equipamento = 'halteres'
WHERE idexercicio = 'eg_26978d3c277458a9c2' AND idusuario IS NULL;

INSERT INTO exercicios_aliases (idexercicio, alias, alias_normalizado, idioma, seguro)
SELECT idexercicio, 'Goblet Squat', 'goblet squat', 'en', TRUE
FROM exercicios
WHERE idexercicio = 'eg_26978d3c277458a9c2' AND idusuario IS NULL
ON CONFLICT (idexercicio, alias_normalizado) DO NOTHING;

COMMIT;
