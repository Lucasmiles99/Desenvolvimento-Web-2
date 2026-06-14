import streamlit as st
import requests
import os

API_URL = os.environ.get('API_URL', 'http://localhost:5000')

def login_ui():
    st.title("Login Multi-Tenant")
    empresa = st.text_input("Empresa")
    email = st.text_input("Email")
    senha = st.text_input("Senha", type="password")
    if st.button("Entrar"):
        r = requests.post(f"{API_URL}/login", json={"empresa":empresa, "email":email, "senha":senha})
        if r.status_code==200:
            data = r.json()
            st.session_state['token'] = data['token']
            st.session_state['user'] = data['user']
            st.success("Logado")
        else:
            st.error(r.json().get('error','erro'))

def listar_noticias_publicas():
    st.header("Notícias Públicas")
    r = requests.get(f"{API_URL}/noticias")
    if r.status_code==200:
        for n in r.json():
            st.subheader(f"{n['titulo']} — {n['empresa']}")
            st.write(n['conteudo'])
            st.caption(n['criado_em'])
    else:
        st.write("Erro ao carregar notícias")

def painel_usuario():
    user = st.session_state['user']
    st.header(f"Painel — {user['nome']} ({user['empresa_id']})")
    # criar notícia
    st.subheader("Criar notícia")
    titulo = st.text_input("Título", key='t1')
    conteudo = st.text_area("Conteúdo", key='c1')
    if st.button("Salvar notícia"):
        token = st.session_state.get('token')
        headers = {'Authorization': f'Bearer {token}'}
        r = requests.post(f"{API_URL}/noticias", json={'titulo':titulo,'conteudo':conteudo}, headers=headers)
        if r.status_code==200:
            st.success("Notícia criada")
        else:
            st.error(r.json().get('error','erro'))

    # admin: criar usuário
    if user.get('is_admin'):
        st.subheader("Criar usuário (admin)")
        nome = st.text_input("Nome do novo usuário", key='nuser_name')
        email = st.text_input("Email do novo usuário", key='nuser_email')
        senha = st.text_input("Senha", type="password", key='nuser_password')
        empresa_id = st.number_input("Empresa ID (apenas empresas nas quais você é admin)", min_value=1, step=1, key='nuser_empid')
        is_admin = st.checkbox("Criar como admin?", key='nuser_isadm')
        if st.button("Criar usuário"):
            token = st.session_state.get('token')
            headers = {'Authorization': f'Bearer {token}'}
            payload = {'nome':nome, 'email':email, 'senha':senha, 'empresa_id':empresa_id, 'is_admin':is_admin}
            r = requests.post(f"{API_URL}/usuarios", json=payload, headers=headers)
            if r.status_code==200:
                st.success("Usuário criado")
            else:
                st.error(r.json().get('error','erro'))

def main():
    if 'token' not in st.session_state:
        login_ui()
    else:
        st.sidebar.button("Logout", on_click=lambda: st.session_state.clear())
        listar_noticias_publicas()
        painel_usuario()

if __name__ == "__main__":
    main()