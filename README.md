# Painel de contratações públicas

Dashboard Streamlit para explorar contratações públicas do Compras.gov.br.

## Publicar no Streamlit Community Cloud

1. Envie este repositório ao GitHub.
2. Acesse [Streamlit Community Cloud](https://share.streamlit.io/) e entre com a conta GitHub que tem acesso ao repositório.
3. Crie um app selecionando este repositório, a branch com as alterações e `app_dashboard.py` como arquivo principal.
4. Antes de publicar, confirme nas opções de compartilhamento que o app ficará restrito às pessoas autorizadas. Não presuma que a privacidade do repositório garante a privacidade do app: a tela de publicação do GitHub pode identificar o app como público.
5. Só depois de confirmar o acesso restrito, publique e use **Share** para convidar os analistas por e-mail. Eles precisarão entrar no Streamlit para acessar o painel.

Consulte a [documentação de compartilhamento](https://docs.streamlit.io/deploy/streamlit-community-cloud/share-your-app) e não publique se a privacidade necessária não estiver disponível.

O `requirements.txt` na raiz contém as dependências instaladas durante a publicação. Ao abrir o app, escolha o período na barra lateral e clique em **Buscar na API** para carregar os dados.

## Executar localmente

```powershell
python -m pip install -r requirements.txt
python -m streamlit run app_dashboard.py
```
