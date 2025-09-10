import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go

# Config
st.set_page_config(page_title="Simulador de Despesa com Pessoal (LRF)", layout="wide")
st.title("📊 Simulador de Despesa com Pessoal (LRF) - Limites Máximo/Prudencial/Alerta")

# ------------------ Funções utilitárias ------------------
def fmt_r(x):
    try:
        return f"R$ {x:,.2f}"
    except:
        return "-"

def calc_limits(rcl_adj, max_pct, prud_factor, alert_factor):
    limite_max = rcl_adj * max_pct
    limite_prud = limite_max * prud_factor
    limite_alert = limite_max * alert_factor
    return limite_max, limite_prud, limite_alert

def compute_adjustments(rcl, desp, max_pct, prud_factor, alert_factor):
    res = {}
    names = ["Máximo", "Prudencial", "Alerta"]
    factors = [1.0, prud_factor, alert_factor]
    for name, f in zip(names, factors):
        limite = rcl * max_pct * f
        if desp > limite:
            reduce_R = desp - limite
            reduce_pct = (reduce_R / desp * 100) if desp else np.nan
        else:
            reduce_R = 0.0
            reduce_pct = 0.0
        denom = max_pct * f
        if denom > 0:
            rcl_needed = desp / denom
            rcl_increase_R = max(0.0, rcl_needed - rcl)
            rcl_increase_pct = (rcl_increase_R / rcl * 100) if rcl else np.nan
        else:
            rcl_increase_R = np.nan
            rcl_increase_pct = np.nan
        res[name] = {
            "limite": limite,
            "reduce_R": reduce_R,
            "reduce_pct": reduce_pct,
            "rcl_increase_R": rcl_increase_R,
            "rcl_increase_pct": rcl_increase_pct
        }
    return res

# ------------------ Sidebar ------------------
st.sidebar.header("⚙️ Entradas e Simulações")

rcl_atual = st.sidebar.number_input("RCL ajustada (Atual) (R$)", value=36273923688.14, format="%.2f", min_value=0.0)
desp_atual = st.sidebar.number_input("Despesa com Pessoal (Atual) (R$)", value=15127218477.20, format="%.2f", min_value=0.0)

max_pct = st.sidebar.slider("Limite Máximo (% RCL)", 0.0, 1.0, 0.49, 0.01)
prud_factor = st.sidebar.slider("Fator Prudencial", 0.0, 1.0, 0.95, 0.01)
alert_factor = st.sidebar.slider("Fator Alerta", 0.0, 1.0, 0.90, 0.01)

st.sidebar.markdown("---")
st.sidebar.subheader("🎯 Simulação")

sim_type = st.sidebar.selectbox("Tipo de simulação", (
    "Nenhuma",
    "Aumento despesa (%)", "Aumento despesa (R$)",
    "Redução despesa (%)", "Redução despesa (R$)",
    "Aumento receita (%)", "Aumento receita (R$)",
    "Redução receita (%)", "Redução receita (R$)"
))
sim_val = st.sidebar.number_input("Valor da simulação", value=0.0, format="%.2f")

# ------------------ Cálculos ------------------
rcl = {"atual": rcl_atual, "sim": rcl_atual}
desp = {"atual": desp_atual, "sim": desp_atual}

if sim_type == "Aumento despesa (%)":
    desp["sim"] = desp_atual * (1 + sim_val/100.0)
elif sim_type == "Aumento despesa (R$)":
    desp["sim"] = desp_atual + sim_val
elif sim_type == "Redução despesa (%)":
    desp["sim"] = desp_atual * (1 - sim_val/100.0)
elif sim_type == "Redução despesa (R$)":
    desp["sim"] = max(0.0, desp_atual - sim_val)
elif sim_type == "Aumento receita (%)":
    rcl["sim"] = rcl_atual * (1 + sim_val/100.0)
elif sim_type == "Aumento receita (R$)":
    rcl["sim"] = rcl_atual + sim_val
elif sim_type == "Redução receita (%)":
    rcl["sim"] = rcl_atual * (1 - sim_val/100.0)
elif sim_type == "Redução receita (R$)":
    rcl["sim"] = max(0.0, rcl_atual - sim_val)

lim_atual = calc_limits(rcl["atual"], max_pct, prud_factor, alert_factor)
lim_sim = calc_limits(rcl["sim"], max_pct, prud_factor, alert_factor)

ajustes = compute_adjustments(rcl["sim"], desp["sim"], max_pct, prud_factor, alert_factor)

# ------------------ Dashboard ------------------
st.header("📌 Visão rápida")
col1, col2 = st.columns([2, 1])

with col1:
    pct_atual = (desp["atual"] / lim_atual[0] * 100) if lim_atual[0] else np.nan
    pct_sim = (desp["sim"] / lim_sim[0] * 100) if lim_sim[0] else np.nan
    fig_g = go.Figure(go.Indicator(
        mode="gauge+number+delta",
        value=pct_sim,
        delta={'reference': pct_atual},
        title={'text': "Simulado % do Limite Máximo"},
        gauge={'axis': {'range': [0, 120]}}
    ))
    st.plotly_chart(fig_g, use_container_width=True)

with col2:
    st.markdown("### Ajustes necessários")
    rows = []
    for nome in ["Máximo", "Prudencial", "Alerta"]:
        a = ajustes[nome]
        rows.append({
            "Limite": nome,
            "Reduzir despesa": f"{fmt_r(a['reduce_R'])} ({a['reduce_pct']:.2f}%)" if a["reduce_R"] > 0 else "-",
            "Aumentar RCL": f"{fmt_r(a['rcl_increase_R'])} ({a['rcl_increase_pct']:.2f}%)" if a["rcl_increase_R"] > 0 else "-"
        })
    st.table(pd.DataFrame(rows))

st.markdown("---")
st.header("📊 Dashboards — Atual vs Simulado")

# Despesa vs Receita (scatter com limites)
fig_sc = go.Figure()
fig_sc.add_trace(go.Scatter(x=[rcl["atual"]], y=[desp["atual"]], mode="markers+text", text=["Atual"], marker=dict(size=12, color="blue")))
fig_sc.add_trace(go.Scatter(x=[rcl["sim"]], y=[desp["sim"]], mode="markers+text", text=["Simulado"], marker=dict(size=12, color="orange")))
fig_sc.add_hline(y=lim_sim[0], line=dict(color="red", dash="dash"), annotation_text="Limite Máx (Simulado)")
fig_sc.add_hline(y=lim_sim[1], line=dict(color="orange", dash="dot"), annotation_text="Limite Prud (Simulado)")
fig_sc.add_hline(y=lim_sim[2], line=dict(color="green", dash="dot"), annotation_text="Limite Alerta (Simulado)")
fig_sc.update_layout(height=420, xaxis_title="RCL Ajustada", yaxis_title="Despesa com Pessoal")
st.plotly_chart(fig_sc, use_container_width=True)
