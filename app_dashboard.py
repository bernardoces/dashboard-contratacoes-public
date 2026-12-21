"""Painel de contratações públicas (Compras.gov.br, Módulo 07, Lei 14.133/2021).

Como rodar:
    pip install -r requirements.txt
    streamlit run app_dashboard.py

O usuário informa o período; o app chama os 6 endpoints, aplica o tratamento
do script de análise e mostra o painel.
"""
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, timedelta

import pandas as pd
import requests
import streamlit as st

BASE = "https://dadosabertos.compras.gov.br/modulo-contratacoes"
HEADERS = {"accept": "*/*",
           "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                         "AppleWebKit/537.36 (KHTML, like Gecko) "
                         "Chrome/120.0 Safari/537.36"}
EP1 = "1_consultarContratacoes_PNCP_14133"
EP11 = "1.1_consultarContratacoes_PNCP_14133_Id"
EP2 = "2_consultarItensContratacoes_PNCP_14133"
EP21 = "2.1_consultarItensContratacoes_PNCP_14133_Id"
EP3 = "3_consultarResultadoItensContratacoes_PNCP_14133"
EP31 = "3.1_consultarResultadoItensContratacoes_PNCP_14133_Id"


# ----------------------------- coleta -----------------------------
def get_json(url, params, erros, tentativas=4):
    """GET com retry (timeout e 5xx). Erros 4xx são registrados sem repetir."""
    ultimo = ""
    for t in range(tentativas):
        try:
            r = requests.get(url, params=params, headers=HEADERS, timeout=90)
            if 400 <= r.status_code < 500:
                ultimo = f"HTTP {r.status_code}: {r.text[:200]}"
                break
            r.raise_for_status()
            return r.json()
        except (requests.RequestException, ValueError) as e:
            ultimo = str(e)
            time.sleep(2 ** t)
    erros.append(f"{url.rsplit('/', 1)[-1]} {params}: {ultimo}")
    return None


def registros(j):
    if j is None:
        return []
    if isinstance(j, list):
        return j
    return j.get("resultado", []) or []


def listar(endpoint, params, tam_pag, max_registros, erros):
    """Endpoint de listagem paginado (1, 2 e 3)."""
    dados, pag, total = [], 1, 1
    while pag <= total and len(dados) < max_registros:
        j = get_json(f"{BASE}/{endpoint}",
                     {**params, "pagina": pag, "tamanhoPagina": tam_pag}, erros)
        if j is None:
            break
        dados += registros(j)
        total = j.get("totalPaginas", 1) if isinstance(j, dict) else 1
        pag += 1
    return pd.DataFrame(dados)


def detalhar_um(endpoint, id_compra, erros):
    """Endpoints .1_Id: busca pelo idCompra (trata paginação, se houver)."""
    url = f"{BASE}/{endpoint}"
    base = {"tipo": "idCompra", "codigo": id_compra}
    j = get_json(url, base, erros)
    dados = registros(j)
    total = j.get("totalPaginas", 1) if isinstance(j, dict) else 1
    for pag in range(2, (total or 1) + 1):
        dados += registros(get_json(url, {**base, "pagina": pag}, erros))
    return dados


def detalhar(endpoint, ids, erros, workers=4, progresso=None):
    saida = []
    with ThreadPoolExecutor(workers) as ex:
        futs = [ex.submit(detalhar_um, endpoint, i, erros) for i in ids]
        for k, f in enumerate(as_completed(futs), 1):
            saida += f.result()
            if progresso:
                progresso(k, len(futs))
    return pd.DataFrame(saida)


# --------------------------- tratamento ---------------------------
def datas(df):
    for c in [c for c in df.columns if c.startswith("data")]:
        df[c] = pd.to_datetime(df[c], errors="coerce")
    return df


def processar(c, i, r):
    """Limpeza, junção e colunas calculadas (mesma lógica do script)."""
    c = datas(c.drop_duplicates("idCompra").copy())
    c["tem_resultado"] = (c["existeResultado"].fillna(False).astype(bool)
                          if "existeResultado" in c else False)
    c["economia_pct"] = float("nan")
    ok = (c["tem_resultado"] & (c["valorTotalEstimado"] > 0)
          & c["valorTotalHomologado"].notna())
    c.loc[ok, "economia_pct"] = ((c["valorTotalEstimado"] - c["valorTotalHomologado"])
                                 / c["valorTotalEstimado"] * 100)
    if {"dataEncerramentoPropostaPncp", "dataAberturaPropostaPncp"} <= set(c.columns):
        c["dias_propostas"] = (c["dataEncerramentoPropostaPncp"]
                               - c["dataAberturaPropostaPncp"]).dt.days

    if i.empty:
        i = pd.DataFrame(columns=["idCompraItem", "numeroControlePNCPCompra",
                                  "descricaoResumida", "materialOuServico",
                                  "valorUnitarioEstimado", "valorTotal",
                                  "tipoBeneficioNome"])
    i = i.drop_duplicates("idCompraItem").copy()

    if r.empty:
        r = pd.DataFrame(columns=["idCompraItem", "nomeRazaoSocialFornecedor",
                                  "porteFornecedorNome", "tipoPessoa",
                                  "valorUnitarioHomologado", "valorTotalHomologado"])
    r = datas(r.copy())
    if "sequencialResultado" in r:
        r = r.drop_duplicates(["idCompraItem", "sequencialResultado"])
    if "tipoPessoa" in r:  # privacidade: pessoa física não aparece nominalmente
        pf = r["tipoPessoa"] == "PF"
        r.loc[pf, "nomeRazaoSocialFornecedor"] = "PESSOA FÍSICA (omitido)"
    r = r.drop(columns=["niFornecedor"], errors="ignore")
    r = r.merge(i[["idCompraItem", "valorUnitarioEstimado"]],
                on="idCompraItem", how="left", suffixes=("_api", ""))
    r["desconto_pct"] = float("nan")
    ok = (r["valorUnitarioEstimado"] > 0) & (r["valorUnitarioHomologado"] > 0)
    r.loc[ok, "desconto_pct"] = ((r["valorUnitarioEstimado"] - r["valorUnitarioHomologado"])
                                 / r["valorUnitarioEstimado"] * 100)
    r.loc[~r["desconto_pct"].between(-100, 100), "desconto_pct"] = float("nan")
    return c, i, r


def validar_amostra(c, det):
    """Compara valores do endpoint 1 com o 1.1. Retorna (taxa de igualdade, n)."""
    if det.empty:
        return None
    m = c.drop_duplicates("idCompra").merge(det.drop_duplicates("idCompra"),
                                            on="idCompra", suffixes=("_a", "_b"))
    if m.empty:
        return None
    taxas = []
    for k in ["valorTotalEstimado", "valorTotalHomologado"]:
        a, b = m[f"{k}_a"], m[f"{k}_b"]
        taxas.append(((a == b) | (a.isna() & b.isna())).mean())
    return float(sum(taxas) / len(taxas)), len(m)


def carregar(ini, fim, uf, mods, max_compras, tam_pag, validar, barra, erros):
    ini, fim = ini.isoformat(), fim.isoformat()
    partes = []
    for cod in mods:
        p = {"dataPublicacaoPncpInicial": ini, "dataPublicacaoPncpFinal": fim,
             "codigoModalidade": cod, "contratacaoExcluida": "false"}
        if uf:
            p["unidadeOrgaoUfSigla"] = uf
        partes.append(listar(EP1, p, tam_pag, max_compras, erros))
    partes = [p for p in partes if not p.empty]
    if not partes:
        return None
    c = (pd.concat(partes, ignore_index=True)
         .drop_duplicates("idCompra").head(max_compras))
    ids = c["idCompra"].dropna().tolist()

    barra.progress(0.15, text="Itens de cada compra (endpoint 2.1)...")
    i = detalhar(EP21, ids, erros, progresso=lambda k, n: barra.progress(
        0.15 + 0.35 * k / n, text=f"Itens (2.1): {k}/{n} compras"))
    r = detalhar(EP31, ids, erros, progresso=lambda k, n: barra.progress(
        0.50 + 0.35 * k / n, text=f"Resultados (3.1): {k}/{n} compras"))

    barra.progress(0.88, text="Volume disponível (endpoints 2 e 3) e validação (1.1)...")
    v2 = get_json(f"{BASE}/{EP2}", {"dataInclusaoPncpInicial": ini,
                                    "dataInclusaoPncpFinal": fim, "bps": "false",
                                    "pagina": 1, "tamanhoPagina": 10}, erros)
    v3 = get_json(f"{BASE}/{EP3}", {"dataResultadoPncpInicial": ini,
                                    "dataResultadoPncpFinal": fim,
                                    "pagina": 1, "tamanhoPagina": 10}, erros)
    volume = {"itens_api": (v2 or {}).get("totalRegistros") if isinstance(v2, dict) else None,
              "res_api": (v3 or {}).get("totalRegistros") if isinstance(v3, dict) else None}
    val = None
    if validar:
        det = detalhar(EP11, ids[:10], erros)
        val = validar_amostra(c, det)

    c, i, r = processar(c, i, r)
    barra.progress(1.0, text="Pronto")
    return {"c": c, "i": i, "r": r, "volume": volume, "validacao": val,
            "erros": erros, "periodo": (ini, fim)}


# ----------------------------- painel -----------------------------
def brl(v):
    if v is None or pd.isna(v):
        return "—"
    if abs(v) >= 1e6:
        return f"R$ {v / 1e6:,.1f} mi".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {v:,.0f}".replace(",", ".")


def csv(df):
    return df.to_csv(index=False).encode("utf-8-sig")


def mostrar(d):
    c, i, r = d["c"], d["i"], d["r"]
    cr = c[c["economia_pct"].notna()]
    est, hom = cr["valorTotalEstimado"].sum(), cr["valorTotalHomologado"].sum()
    pond = (1 - hom / est) * 100 if est else float("nan")

    abas = st.tabs(["Visão geral", "Economia e disputa", "Órgãos e leis",
                    "Itens", "Fornecedores", "Dados e qualidade", "Endpoints"])

    with abas[0]:
        a, b, k = st.columns(3)
        a.metric("Compras publicadas", f"{len(c)}")
        b.metric("Com resultado", f"{c['tem_resultado'].mean():.1%}".replace(".", ","))
        k.metric("Economia ponderada", f"{pond:.1f}%".replace(".", ","))
        a, b, k = st.columns(3)
        a.metric("Estimado (com resultado)", brl(est))
        b.metric("Homologado (mesmas compras)", brl(hom))
        k.metric("Economia mediana por compra",
                 f"{cr['economia_pct'].median():.1f}%".replace(".", ","))
        st.subheader("Publicações por dia")
        dia = c["dataPublicacaoPncp"].dt.date.value_counts().sort_index()
        st.bar_chart(dia)
        sem = c[~c["tem_resultado"]]
        st.caption(f"{len(sem)} compras sem resultado somam {brl(sem['valorTotalEstimado'].sum())} "
                   "estimados e ficam fora do cálculo de economia.")

    with abas[1]:
        st.subheader("Economia por modo de disputa")
        g = (cr.groupby("modoDisputaNomePncp")["economia_pct"]
             .agg(compras="count", mediana="median", media="mean").round(1))
        st.dataframe(g, use_container_width=True)
        if not g.empty:
            st.bar_chart(g["mediana"])
        st.caption("Mediana de (estimado − homologado) / estimado, só compras com resultado.")
        if "modalidadeNome" in cr:
            st.subheader("Valor por modalidade")
            st.dataframe(c.groupby("modalidadeNome")[["valorTotalEstimado", "valorTotalHomologado"]]
                         .sum().round(0), use_container_width=True)

    with abas[2]:
        st.subheader("Órgãos com maior valor homologado")
        top = (cr.groupby("orgaoEntidadeRazaoSocial")["valorTotalHomologado"]
               .sum().nlargest(10))
        st.bar_chart(top, horizontal=True)
        if "amparoLegalNome" in c:
            st.subheader("Fundamento legal mais usado")
            st.bar_chart(c["amparoLegalNome"].value_counts().head(8), horizontal=True)

    with abas[3]:
        if i.empty:
            st.info("A API não retornou itens para estas compras.")
        else:
            a, b = st.columns(2)
            a.subheader("Material ou serviço")
            a.bar_chart(i["materialOuServico"].value_counts())
            if "tipoBeneficioNome" in i:
                b.subheader("Benefício ME/EPP")
                b.bar_chart(i["tipoBeneficioNome"].value_counts(), horizontal=True)
            st.subheader("Maiores itens por valor estimado")
            t = i.nlargest(10, "valorTotal")[["descricaoResumida", "valorTotal"]].copy()
            t["descricaoResumida"] = t["descricaoResumida"].astype(str).str[:90]
            st.dataframe(t, use_container_width=True, hide_index=True)

    with abas[4]:
        if r.empty:
            st.info("A API não retornou resultados por item para estas compras.")
        else:
            st.warning(f"Base de apenas {len(r)} resultados por item: leia como indicativo.")
            a, b = st.columns(2)
            a.subheader("Porte do fornecedor")
            a.bar_chart(r["porteFornecedorNome"].value_counts())
            b.subheader("Maiores fornecedores")
            b.bar_chart(r.groupby("nomeRazaoSocialFornecedor")["valorTotalHomologado"]
                        .sum().nlargest(8), horizontal=True)
            st.caption(f"Resultados com desconto calculável: {int(r['desconto_pct'].notna().sum())}.")

    with abas[5]:
        lig_i = i["numeroControlePNCPCompra"].isin(c["numeroControlePNCP"]).mean() if len(i) else 0
        lig_r = r["idCompraItem"].isin(i["idCompraItem"]).mean() if len(r) else 0
        st.write(f"**Compras com itens:** {i['numeroControlePNCPCompra'].nunique() if len(i) else 0} de {len(c)}")
        st.write(f"**Itens ligados a contratações:** {lig_i:.1%}")
        st.write(f"**Resultados ligados a itens:** {lig_r:.1%}")
        v = d["volume"]
        st.write(f"**Volume na API no período:** itens (endpoint 2, por data de inclusão) = {v['itens_api']}; "
                 f"resultados (endpoint 3, por data do resultado) = {v['res_api']}")
        if d["validacao"]:
            taxa, n = d["validacao"]
            st.write(f"**Validação endpoint 1 × 1.1:** {taxa:.0%} de igualdade em {n} compras")
        if d["erros"]:
            with st.expander(f"{len(d['erros'])} requisições falharam"):
                st.write("\n".join(d["erros"][:20]))
        st.download_button("Baixar contratacoes.csv", csv(c), "contratacoes.csv")
        st.download_button("Baixar itens.csv", csv(i), "itens.csv")
        st.download_button("Baixar resultados.csv", csv(r), "resultados.csv")

    with abas[6]:
        st.markdown(f"""
| Endpoint | Uso neste painel |
|---|---|
| `{EP1}` | Define o universo (período de publicação, UF, modalidade) |
| `{EP11}` | Valida uma amostra de 10 compras contra o endpoint 1 |
| `{EP2}` | Volume de itens disponíveis no período (por data de inclusão) |
| `{EP21}` | Itens de cada compra, buscados por `idCompra` |
| `{EP3}` | Volume de resultados disponíveis no período (por data do resultado) |
| `{EP31}` | Resultados por item de cada compra, buscados por `idCompra` |

Ligação: resultados → itens por `idCompraItem`; itens → contratações por `numeroControlePNCPCompra`.
""")


def main():
    st.set_page_config(page_title="Painel de contratações públicas", layout="wide")
    st.title("Painel de contratações públicas")
    st.caption("Compras.gov.br, Módulo 07 (Lei 14.133/2021). Informe o período e clique em buscar.")

    with st.sidebar:
        st.header("Filtros")
        hoje = date.today()
        periodo = st.date_input("Período de publicação",
                                value=(hoje - timedelta(days=6), hoje))
        uf = st.text_input("UF (vazio = todas)", "DF").strip()
        modalidades = st.text_input("Códigos de modalidade (separados por vírgula)", "6")
        max_compras = st.number_input("Limite de compras", 50, 5000, 300, step=50)
        tam_pag = st.selectbox("Registros por página da API", [10, 15, 20, 50], index=0)
        validar = st.checkbox("Validar amostra no endpoint 1.1", value=True)
        buscar = st.button("Buscar na API", type="primary")

    if buscar:
        if not (isinstance(periodo, (tuple, list)) and len(periodo) == 2):
            st.warning("Selecione a data inicial e a data final.")
            return
        mods = [int(x) for x in modalidades.replace(" ", "").split(",") if x.isdigit()]
        if not mods:
            st.warning("Informe ao menos um código de modalidade (ex.: 6).")
            return
        erros = []
        barra = st.progress(0.0, text="Buscando contratações (endpoint 1)...")
        dados = carregar(periodo[0], periodo[1], uf.lower() or None, mods,
                         int(max_compras), int(tam_pag), validar, barra, erros)
        barra.empty()
        if dados is None:
            st.error("A API não retornou contratações para esses filtros.")
            if erros:
                st.code("\n".join(erros[:5]))
            st.session_state.pop("dados", None)
            return
        st.session_state["dados"] = dados

    if "dados" not in st.session_state:
        st.info("Escolha o período na barra lateral e clique em **Buscar na API**.")
        return
    mostrar(st.session_state["dados"])


if __name__ == "__main__":
    main()
