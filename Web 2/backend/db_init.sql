PRAGMA foreign_keys=ON;

CREATE TABLE empresa (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nome TEXT NOT NULL UNIQUE
);

-- tabela que registra conflitos entre empresas (simétrica)
CREATE TABLE empresa_conflito (
    empresa_id INTEGER NOT NULL,
    conflito_com_id INTEGER NOT NULL,
    PRIMARY KEY (empresa_id, conflito_com_id),
    FOREIGN KEY (empresa_id) REFERENCES empresa(id) ON DELETE CASCADE,
    FOREIGN KEY (conflito_com_id) REFERENCES empresa(id) ON DELETE CASCADE
);

CREATE TABLE usuario (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nome TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    senha_hash TEXT NOT NULL,
    empresa_id INTEGER NOT NULL,
    is_admin INTEGER NOT NULL DEFAULT 0,
    FOREIGN KEY (empresa_id) REFERENCES empresa(id)
);

-- tabela que determina para quais empresas um administrador é autorizado (pode administrar múltiplas)
CREATE TABLE admin_empresas (
    usuario_id INTEGER NOT NULL,
    empresa_id INTEGER NOT NULL,
    PRIMARY KEY (usuario_id, empresa_id),
    FOREIGN KEY (usuario_id) REFERENCES usuario(id),
    FOREIGN KEY (empresa_id) REFERENCES empresa(id)
);

CREATE TABLE noticia (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    titulo TEXT NOT NULL,
    conteudo TEXT NOT NULL,
    empresa_id INTEGER NOT NULL,
    criado_em DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (empresa_id) REFERENCES empresa(id)
);

-- dados de exemplo
INSERT INTO empresa (nome) VALUES ('Empresa A'), ('Empresa B'), ('Empresa C');

-- marcar conflito entre Empresa A (id=1) e Empresa B (id=2)
INSERT INTO empresa_conflito (empresa_id, conflito_com_id) VALUES (1,2), (2,1);

-- vamos criar 3 usuários:
-- senha: "senha123" -> hash gerado no backend (aqui só para referência)
-- mas você pode usar a rota /setup_hash para gerar.
