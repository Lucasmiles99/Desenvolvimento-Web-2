from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()

class Empresa(db.Model):
    __tablename__ = 'empresa'
    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String, unique=True, nullable=False)

class EmpresaConflito(db.Model):
    __tablename__ = 'empresa_conflito'
    empresa_id = db.Column(db.Integer, db.ForeignKey('empresa.id'), primary_key=True)
    conflito_com_id = db.Column(db.Integer, db.ForeignKey('empresa.id'), primary_key=True)

class Usuario(db.Model):
    __tablename__ = 'usuario'
    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String, nullable=False)
    email = db.Column(db.String, unique=True, nullable=False)
    senha_hash = db.Column(db.String, nullable=False)
    empresa_id = db.Column(db.Integer, db.ForeignKey('empresa.id'), nullable=False)
    is_admin = db.Column(db.Boolean, default=False)

class AdminEmpresas(db.Model):
    __tablename__ = 'admin_empresas'
    usuario_id = db.Column(db.Integer, db.ForeignKey('usuario.id'), primary_key=True)
    empresa_id = db.Column(db.Integer, db.ForeignKey('empresa.id'), primary_key=True)

class Noticia(db.Model):
    __tablename__ = 'noticia'
    id = db.Column(db.Integer, primary_key=True)
    titulo = db.Column(db.String, nullable=False)
    conteudo = db.Column(db.Text, nullable=False)
    empresa_id = db.Column(db.Integer, db.ForeignKey('empresa.id'), nullable=False)
    criado_em = db.Column(db.DateTime, default=datetime.utcnow)