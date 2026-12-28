"""Cria o dados.json do painel. Instalar: pip install yfinance pandas lxml requests"""
import io, json, datetime
import pandas as pd, requests, yfinance as yf

html = requests.get("https://en.wikipedia.org/wiki/List_of_S%26P_500_companies",
                    headers={"User-Agent": "Mozilla/5.0"}, timeout=30).text
sp = pd.read_html(io.StringIO(html))[0]
sp["t"] = sp["Symbol"].str.replace(".", "-", regex=False)
etfs = "XLK XLV XLF XLI XLY XLP XLC XLE XLB XLRE XLU".split()

px = yf.download(list(sp.t) + etfs + ["SPY"], period="1y", auto_adjust=True)["Close"]
px = px.dropna(how="all").ffill()

def ret(n):  # retorno em % nos últimos n dias de bolsa
    return (px.iloc[-1] / px.iloc[-1 - n] - 1) * 100

media = px.rolling(50).mean().iloc[-1]
sp = sp[sp.t.map(media.notna()).fillna(False)].copy()
sp["acima"] = sp.t.map(px.iloc[-1] > media)

def pct(col):
    g = sp.groupby(col).acima.agg(["mean", "count"])
    return g[g["count"] >= 3].sort_values(["mean", "count"], ascending=False)

m1, m3 = ret(21), ret(63)

def melhores(setor):  # 3 mais fortes a 3 meses, entre as que estão acima da média de 50 dias
    ts = [t for t in sp[(sp["GICS Sector"] == setor) & sp.acima].t if pd.notna(m3[t]) and pd.notna(m1[t])]
    nomes = dict(zip(sp.t, sp["Security"]))
    return [{"ticker": t, "nome": nomes[t], "preco": float(px[t].iloc[-1]),
             "rel": float(m3[t] - m3["SPY"]), "m1": float(m1[t])}
            for t in sorted(ts, key=lambda t: m3[t], reverse=True)[:3]]

setores = [{"nome": n, "pct": round(r["mean"] * 100), "top": melhores(n)}
           for n, r in pct("GICS Sector").iterrows()]
industrias = [{"nome": n, "pct": round(r["mean"] * 100)}
              for n, r in pct("GICS Sub-Industry").head(10).iterrows()]

top = sp[sp["GICS Sub-Industry"].isin([i["nome"] for i in industrias])]
acoes = [{"ticker": x.t, "industria": x["GICS Sub-Industry"],
          "rel": float(m3[x.t] - m3["SPY"]), "m1": float(m1[x.t])}
         for _, x in top.iterrows() if pd.notna(m3[x.t])]
acoes = sorted(acoes, key=lambda a: a["rel"], reverse=True)[:10]

dados = {
    "data": str(px.index[-1].date()),
    "spy": [float(v) for v in px["SPY"].tail(126)],
    "setores": setores,
    "etfs": [{"ticker": t, "d1": float(ret(1)[t]), "s1": float(ret(5)[t]),
              "m1": float(m1[t]), "m3": float(m3[t])} for t in etfs],
    "industrias": industrias,
    "acoes": acoes,
}
with open("dados.json", "w", encoding="utf-8") as f:
    json.dump(dados, f, allow_nan=False)
print("dados.json criado, dados de", dados["data"])
