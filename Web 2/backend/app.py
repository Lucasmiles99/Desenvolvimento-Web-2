from flask import Flask, request, jsonify
from models import db, Empresa, EmpresaConflito, Usuario, AdminEmpresas, Noticia
from auth import hash_password, verify_password, generate_token, jwt_required
import os

app = Flask(__name__)
DB_PATH = os.path.join(os.path.dirname(__file__), 'multi_tenant.db')
app.config['SQLALCHEMY_DATABASE_URI'] = f"sqlite:///{DB_PATH}"
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)

@app.route('/setup', methods=['POST'])
def setup():
    """
    Use uma vez para criar o DB e inserir dados exemplo.
    Body JSON: {
      "create_sample_users": true
    }
    """
    with app.app_context():
        db.create_all()
        # cria empresas se não existirem
        if Empresa.query.count() == 0:
            e1 = Empresa(nome='Empresa A'); e2 = Empresa(nome='Empresa B'); e3 = Empresa(nome='Empresa C')
            db.session.add_all([e1,e2,e3]); db.session.commit()
            # conflito A <-> B
            db.session.add(EmpresaConflito(empresa_id=e1.id, conflito_com_id=e2.id))
            db.session.add(EmpresaConflito(empresa_id=e2.id, conflito_com_id=e1.id))
            db.session.commit()
        if request.json and request.json.get('create_sample_users'):
            # cria usuários: adminA (admin de Empresa A), userA (comum), adminB
            from auth import hash_password
            if Usuario.query.filter_by(email='adminA@example.com').first() is None:
                ea = Empresa.query.filter_by(nome='Empresa A').first()
                eb = Empresa.query.filter_by(nome='Empresa B').first()
                ua = Usuario(nome='Admin A', email='adminA@example.com', senha_hash=hash_password('senha123'), empresa_id=ea.id, is_admin=True)
                uba = Usuario(nome='User A', email='userA@example.com', senha_hash=hash_password('senha123'), empresa_id=ea.id, is_admin=False)
                ub = Usuario(nome='Admin B', email='adminB@example.com', senha_hash=hash_password('senha123'), empresa_id=eb.id, is_admin=True)
                db.session.add_all([ua, uba, ub])
                db.session.commit()
                # admin A pode administrar Empresa A (registro)
                db.session.add(AdminEmpresas(usuario_id=ua.id, empresa_id=ea.id))
                db.session.add(AdminEmpresas(usuario_id=ub.id, empresa_id=eb.id))
                db.session.commit()
        return jsonify({'status':'ok'})

@app.route('/login', methods=['POST'])
def login():
    """
    Body: { "empresa": "Empresa A", "email": "...", "senha":"..." }
    """
    data = request.json
    if not data: return jsonify({'error':'dados ausentes'}),400
    empresa_nome = data.get('empresa'); email = data.get('email'); senha = data.get('senha')
    if not (empresa_nome and email and senha):
        return jsonify({'error':'empresa, email e senha obrigatórios'}),400
    empresa = Empresa.query.filter_by(nome=empresa_nome).first()
    if not empresa: return jsonify({'error':'empresa inválida'}),400
    user = Usuario.query.filter_by(email=email, empresa_id=empresa.id).first()
    if not user:
        return jsonify({'error':'usuario não encontrado para essa empresa'}),401
    from auth import verify_password
    if not verify_password(senha, user.senha_hash):
        return jsonify({'error':'senha inválida'}),401
    token = generate_token(user.id, user.empresa_id, bool(user.is_admin))
    return jsonify({'token': token, 'user': {'id': user.id, 'nome': user.nome, 'empresa_id': user.empresa_id, 'is_admin': user.is_admin}})

# endpoint público: listar notícias (visível a todos)
@app.route('/noticias', methods=['GET'])
def listar_noticias_publicas():
    noticias = Noticia.query.order_by(Noticia.criado_em.desc()).all()
    out = []
    for n in noticias:
        empresa = Empresa.query.get(n.empresa_id)
        out.append({'id':n.id, 'titulo':n.titulo, 'conteudo':n.conteudo, 'empresa': empresa.nome if empresa else None, 'criado_em': n.criado_em.isoformat()})
    return jsonify(out)

# criar notícia (somente autenticado; só pode criar para a sua própria empresa)
@app.route('/noticias', methods=['POST'])
@jwt_required
def criar_noticia():
    user = request.user
    data = request.json or {}
    titulo = data.get('titulo'); conteudo = data.get('conteudo'); empresa_id_body = data.get('empresa_id')
    # valida: empresa_id no body deve ser igual ao da token (não pode criar p/ outra empresa)
    if empresa_id_body and int(empresa_id_body) != int(user['empresa_id']):
        return jsonify({'error':'não pode criar notícia para outra empresa'}),403
    if not (titulo and conteudo):
        return jsonify({'error':'título e conteúdo obrigatórios'}),400
    noticia = Noticia(titulo=titulo, conteudo=conteudo, empresa_id=user['empresa_id'])
    db.session.add(noticia); db.session.commit()
    return jsonify({'status':'ok','id':noticia.id})

# criar usuário (apenas admins; apenas para empresas que o admin administra)
@app.route('/usuarios', methods=['POST'])
@jwt_required
def criar_usuario():
    user = request.user
    if not user.get('is_admin'):
        return jsonify({'error':'somente administradores podem criar usuários'}),403
    data = request.json or {}
    nome = data.get('nome'); email = data.get('email'); senha = data.get('senha'); empresa_id = data.get('empresa_id'); is_admin = bool(data.get('is_admin', False))
    if not (nome and email and senha and empresa_id):
        return jsonify({'error':'nome, email, senha e empresa_id são obrigatórios'}),400
    # verificar se este admin tem permissão para administrar a empresa_id
    allowed = AdminEmpresas.query.filter_by(usuario_id=user['sub'], empresa_id=empresa_id).first()
    if not allowed:
        return jsonify({'error':'você não tem permissão para criar usuário nesta empresa'}),403
    # criar
    from auth import hash_password
    if Usuario.query.filter_by(email=email).first():
        return jsonify({'error':'email já em uso'}),400
    novo = Usuario(nome=nome, email=email, senha_hash=hash_password(senha), empresa_id=empresa_id, is_admin=is_admin)
    db.session.add(novo); db.session.commit()
    # se is_admin e for administrador de mesma empresa, também insere admin_empresas
    if is_admin:
        db.session.add(AdminEmpresas(usuario_id=novo.id, empresa_id=empresa_id))
        db.session.commit()
    return jsonify({'status':'ok','id':novo.id})

# rota utilitária: verificar conflito entre empresas (recebe empresa_a_id e empresa_b_id)
@app.route('/empresas/<int:empresa_id>/conflitos', methods=['GET'])
def listar_conflitos(empresa_id):
    confl = EmpresaConflito.query.filter_by(empresa_id=empresa_id).all()
    ids = [c.conflito_com_id for c in confl]
    empresas = Empresa.query.filter(Empresa.id.in_(ids)).all()
    return jsonify([{'id':e.id,'nome':e.nome} for e in empresas])