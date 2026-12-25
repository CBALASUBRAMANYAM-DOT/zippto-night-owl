import pandas as pd, streamlit as st
st.set_page_config(page_title="Zippto Night Owl", layout="wide")

@st.cache_data
def load():
    d = pd.read_parquet("clean.parquet")
    h = d.ist.dt.hour
    d["band"] = pd.cut(h, [-1, 3, 11, 17, 23], labels=["00-04 night", "04-12", "12-18", "18-24"]).astype(str)
    d["week"] = d.ist.dt.to_period("W-SUN").dt.start_time.dt.date
    return d

d = load()
st.title("Zippto Night Owl")
since = st.sidebar.checkbox("Since launch only (28 Sep)", True)
if since:
    d = d[d.ist >= "2026-09-28"]
for col, label in [("city", "City"), ("band", "Hour band"), ("week", "Week starting"), ("experiment_group", "Experiment group")]:
    pick = st.sidebar.multiselect(label, sorted(d[col].unique()))
    if pick:
        d = d[d[col].isin(pick)]
if d.empty:
    st.info("No orders match these filters.")
    st.stop()

def kpis(g):
    per_cust = g.groupby("customer_id").size()
    return {"Orders": len(g), "GMV": g.gmv.sum(), "AOV": g.gmv.mean(), "Margin/order": g.margin.mean(),
            "Repeat %": 100 * (per_cust >= 2).mean(), "On-time %": 100 * g.on_time.mean()}

for box, (name, v) in zip(st.columns(6), kpis(d).items()):
    box.metric(name, f"{v:,.0f}" if name in ("Orders", "GMV") else f"{v:,.2f}")
st.caption("Margin in Rs, before refunds, including night store cost. Repeat % = customers with 2+ orders within the current selection.")

def table(by):
    return pd.DataFrame([{by: k, **kpis(g)} for k, g in d.groupby(by)]).set_index(by).round(2)

weekly = table("week")
metric = st.selectbox("Weekly trend", weekly.columns)
st.line_chart(weekly[metric])

st.subheader("Drill down: city, store, orders")
st.dataframe(table("city"))
city = st.selectbox("City", sorted(d.city.unique()))
d = d[d.city == city]
st.dataframe(table("store_id"))
store = st.selectbox("Store", sorted(d.store_id.unique()))
st.dataframe(d[d.store_id == store].sort_values("ist", ascending=False).head(500), hide_index=True)
