BEGIN;
SET search_path TO stridebr, public;

CREATE TABLE IF NOT EXISTS web_dispositivos_persistentes (
    selector VARCHAR(48) PRIMARY KEY,
    idusuario VARCHAR(36) NOT NULL REFERENCES usuarios(idusuario) ON DELETE CASCADE,
    segredo_hash CHAR(64) NOT NULL,
    anterior_hash CHAR(64),
    anterior_ate TIMESTAMPTZ,
    sessao_versao INTEGER NOT NULL,
    sessao_hash CHAR(64),
    criado_em TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    ultimo_uso_em TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    rotacionado_em TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    inativo_expira_em TIMESTAMPTZ NOT NULL,
    absoluto_expira_em TIMESTAMPTZ NOT NULL,
    revogado_em TIMESTAMPTZ,
    user_agent VARCHAR(500),
    CHECK (inativo_expira_em <= absoluto_expira_em)
);
CREATE INDEX IF NOT EXISTS web_dispositivos_usuario_idx ON web_dispositivos_persistentes(idusuario);

COMMIT;
