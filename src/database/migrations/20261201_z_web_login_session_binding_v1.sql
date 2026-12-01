BEGIN;
SET search_path TO stridebr, public;
ALTER TABLE sessoes_usuario ADD COLUMN IF NOT EXISTS dispositivo_persistente VARCHAR(48) REFERENCES web_dispositivos_persistentes(selector) ON DELETE SET NULL;
CREATE INDEX IF NOT EXISTS sessoes_dispositivo_persistente_idx ON sessoes_usuario(dispositivo_persistente) WHERE dispositivo_persistente IS NOT NULL;
COMMIT;
