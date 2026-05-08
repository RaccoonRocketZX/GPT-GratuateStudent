"""
FR-1: 航班运行多维度统计分析（M1）
航司规模、延误分布、机型结构、航班性质四个维度交互式统计。
"""

import streamlit as st
import pandas as pd
from utils.data_loader import DataLoader
from utils import chart_helpers as ch
from utils.ui_helpers import apply_app_chrome

st.set_page_config(page_title="航班统计分析", page_icon="📈", layout="wide")
apply_app_chrome()
st.title("📈 航班运行多维度统计分析")

loader = DataLoader()
df = loader.load()

# ------------------------------------------------------------------
# 侧边栏筛选器
# ------------------------------------------------------------------
st.sidebar.header("筛选条件")
weather_filter = st.sidebar.multiselect("天气状况", df["天气状况"].unique().tolist(), default=df["天气状况"].unique().tolist())
nature_filter = st.sidebar.multiselect("航班性质", df["航班性质"].unique().tolist(), default=df["航班性质"].unique().tolist())

df_f = df[df["天气状况"].isin(weather_filter) & df["航班性质"].isin(nature_filter)]

# ======================================================================
# Tab 布局
# ======================================================================
tab1, tab2, tab3, tab4 = st.tabs(["航司规模", "延误分析", "机型分析", "航班性质对比"])

# ------------------------------------------------------------------
# 3.3.1 航司规模分析
# ------------------------------------------------------------------
with tab1:
    st.subheader("航司规模分析")
    st.plotly_chart(ch.airline_scale_stacked_bar(df_f), use_container_width=True)

    # 航司汇总表
    summary = df_f.groupby("航空公司").agg(
        航班量=("航班号", "count"),
        平均延误=("延误时长", "mean"),
        延误率=("是否延误", "mean"),
        主力机型=("机型", lambda x: x.mode().iloc[0] if not x.mode().empty else "-"),
    ).reset_index()
    summary["平均延误"] = summary["平均延误"].round(1)
    summary["延误率"] = (summary["延误率"] * 100).round(1).astype(str) + "%"
    st.dataframe(summary, use_container_width=True, hide_index=True)

    # 下钻
    selected_airline = st.selectbox("选择航司查看航班明细", ["--"] + df_f["航空公司"].unique().tolist())
    if selected_airline != "--":
        st.dataframe(
            df_f[df_f["航空公司"] == selected_airline][["航班号", "机型", "航班性质", "计划起飞", "延误时长", "天气状况"]],
            use_container_width=True, hide_index=True,
        )

# ------------------------------------------------------------------
# 3.3.2 延误分析
# ------------------------------------------------------------------
with tab2:
    st.subheader("延误分析")

    col_a, col_b = st.columns(2)
    with col_a:
        st.plotly_chart(ch.delay_distribution_hist(df_f), use_container_width=True)
    with col_b:
        st.plotly_chart(ch.delay_rate_by_airline(df_f), use_container_width=True)

    st.plotly_chart(ch.delay_heatmap(df_f), use_container_width=True)

# ------------------------------------------------------------------
# 3.3.3 机型分析
# ------------------------------------------------------------------
with tab3:
    st.subheader("机型分析")

    col_pie, col_tbl = st.columns(2)
    with col_pie:
        st.plotly_chart(ch.aircraft_type_pie(df_f), use_container_width=True)
    with col_tbl:
        ac_stats = df_f.groupby("机型").agg(
            航班量=("航班号", "count"),
            平均延误=("延误时长", "mean"),
            平均滑出=("滑出时长", "mean"),
        ).reset_index()
        ac_stats["平均延误"] = ac_stats["平均延误"].round(1)
        ac_stats["平均滑出"] = ac_stats["平均滑出"].round(1)
        st.dataframe(ac_stats, use_container_width=True, hide_index=True)

# ------------------------------------------------------------------
# 3.3.4 航班性质对比
# ------------------------------------------------------------------
with tab4:
    st.subheader("国内 vs 国际航班对比")
    st.plotly_chart(ch.flight_nature_comparison(df_f), use_container_width=True)
