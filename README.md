# Painel de contratações públicas

Dashboard Streamlit para explorar contratações públicas do Compras.gov.br. O app é público e oferece duas formas de acesso.

## 1. Acessar pelo site

Abra o [Painel de contratações públicas](https://dashboard-contratacoes-fsqtqgopedf82ljwcdctha.streamlit.app/) no navegador. Como o app é público, qualquer pessoa com o link pode visualizar o painel sem entrar no Streamlit.

Para administrar o app, entre no [Streamlit Community Cloud](https://share.streamlit.io/) com a conta GitHub usada na publicação. O login permite gerenciar o app; não é necessário para visualizar este painel público.

No painel, escolha o período na barra lateral e clique em **Buscar na API** para carregar os dados.

## 2. Baixar e executar no computador

1. Abra o [repositório público no GitHub](https://github.com/bernardoces/dashboard-contratacoes-public).
2. Clique em **Code** e depois em **Download ZIP**.
3. Extraia o ZIP e abra um terminal na pasta extraída.
4. Instale o Python 3.14 e execute os comandos correspondentes ao seu sistema operacional.

### Windows (PowerShell)

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m streamlit run app_dashboard.py
```

### macOS ou Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app_dashboard.py
```

Depois de iniciar, abra o endereço local exibido no terminal (normalmente `http://localhost:8501`). O computador precisa de acesso à internet para consultar a API do Compras.gov.br.

## Dependências

As bibliotecas necessárias estão listadas em `requirements.txt` e são instaladas pelo comando `pip install -r requirements.txt`.
