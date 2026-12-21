# Painel de contratações públicas

Dashboard Streamlit para explorar contratações públicas do Compras.gov.br. O app é público e oferece duas formas de acesso.

## 1. Acessar pelo site

### Visualizar em uma janela anônima

1. Abra uma janela anônima/privada no navegador. Nela, você começa sem estar conectado ao Streamlit.
2. Acesse [Streamlit Community Cloud](https://share.streamlit.io/), clique em **Sign in** e entre ou crie uma conta usando uma das opções de autenticação exibidas.
3. Depois do login, cole o [link direto do painel](https://dashboard-contratacoes-public-9rjjsobrkfkez4iwi9e6gw.streamlit.app/) na barra de endereço e pressione **Enter**.
4. Se o painel não aparecer na lista **My apps**, abra-o pelo link direto acima. Essa lista pode mostrar apenas apps que sua conta administra; isso não impede o acesso ao app público.
5. Na barra lateral **Filtros**, escolha o período de publicação. Você também pode informar uma UF (deixe em branco para incluir todas), códigos de modalidade separados por vírgula, o limite de compras e o tamanho das páginas consultadas na API.
6. Se quiser, mantenha marcada a opção de validar uma amostra no endpoint 1.1. Clique em **Buscar na API** para carregar os dados; a busca só começa depois desse clique.
7. Explore as abas do painel. Na aba **Dados e qualidade**, use os botões de download para baixar `contratacoes.csv`, `itens.csv` e `resultados.csv`.

O app está configurado como **público e pesquisável**, sem lista de e-mails autorizados. No entanto, o Streamlit Community Cloud pode redirecionar visitantes sem sessão para a tela de login. Nesse caso, é necessário entrar em uma conta Streamlit; essa autenticação é exigida pela plataforma, não por uma lista de pessoas autorizadas pelo app.

### Para entrar na conta Streamlit

Para administrar o app, acesse [Streamlit Community Cloud](https://share.streamlit.io/) e entre com a conta vinculada à publicação. Fazer login não torna o app privado: o app continua configurado como público e pesquisável.

## 2. Baixar e executar no computador

1. Abra o [repositório público no GitHub](https://github.com/bernardoces/dashboard-contratacoes-public).
2. Clique no botão verde **Code** e escolha **Download ZIP**. Não é necessário entrar no GitHub para baixar este repositório público.
3. Quando o download terminar, localize o arquivo ZIP (normalmente na pasta **Downloads**) e extraia-o.
4. Instale o Python 3.14, se ainda não estiver instalado. O instalador está em [python.org/downloads](https://www.python.org/downloads/). No Windows, marque a opção para adicionar Python ao PATH durante a instalação.
5. Abra um terminal **dentro da pasta extraída**, aquela que contém `app_dashboard.py` e `requirements.txt`. No Windows, abra essa pasta no Explorador de Arquivos, clique com o botão direito e escolha **Abrir no Terminal**.
6. Crie um ambiente Python isolado para instalar as dependências e inicie o painel com os comandos abaixo.

### Windows (PowerShell ou Terminal)

```powershell
py -3.14 --version
py -3.14 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m streamlit run app_dashboard.py
```

Se o PowerShell bloquear a ativação do ambiente, não é necessário mudar a política de segurança. Execute os comandos usando diretamente o Python do ambiente:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app_dashboard.py
```

### macOS ou Linux

```bash
python3 --version
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app_dashboard.py
```

Quando o Streamlit iniciar, o terminal exibirá um endereço local. Abra `http://localhost:8501` no navegador do mesmo computador. Para encerrar o painel, volte ao terminal e pressione **Ctrl+C**.

O acesso local funciona apenas no computador em que o comando está rodando; para compartilhar com outras pessoas, envie o link público do site. O computador precisa de conexão com a internet para consultar a API do Compras.gov.br.

## Dependências

As bibliotecas necessárias estão listadas em `requirements.txt` e são instaladas pelo comando `pip install -r requirements.txt`. Não é preciso instalar pandas, requests ou Streamlit separadamente.
