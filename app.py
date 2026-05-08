"""
机场运行效率分析与可视化系统 - 首页概览（Dashboard）
FR-0: 一屏展示机场运行全景 KPI
"""

import streamlit as st

from utils import chart_helpers as ch
from utils.data_loader import DataLoader
from utils.ui_helpers import apply_app_chrome

st.set_page_config(
    page_title="机场运行效率分析系统",
    page_icon="📊",
    layout="wide",
)

apply_app_chrome()

st.title("📊 机场运行效率分析系统")
st.markdown("---")

# ------------------------------------------------------------------
# 数据加载与质量检查
# ------------------------------------------------------------------
loader = DataLoader()
df = loader.load()

warnings = DataLoader.check_quality(df)
for w in warnings:
    st.warning(w)

# ------------------------------------------------------------------
# 时段筛选器
# ------------------------------------------------------------------
period = st.selectbox("选择时段", ["全天", "早(06-12)", "午(12-18)", "晚(18-24)", "夜(00-06)"])
period_map = {"早(06-12)": "早", "午(12-18)": "午", "晚(18-24)": "晚", "夜(00-06)": "夜"}

if period != "全天":
    df_filtered = df[df["计划起飞时段"] == period_map[period]]
else:
    df_filtered = df

# ------------------------------------------------------------------
# KPI 卡片
# ------------------------------------------------------------------
col1, col2, col3, col4 = st.columns(4)

total_flights = len(df_filtered)
avg_delay = df_filtered["延误时长"].mean() if total_flights > 0 else 0
delay_rate = df_filtered["是否延误"].mean() * 100 if total_flights > 0 else 0
avg_taxi = df_filtered["滑出时长"].mean() if total_flights > 0 else 0

col1.metric("总航班数", f"{total_flights}")
col2.metric("平均延误时长", f"{avg_delay:.1f} 分钟")
col3.metric("延误率(≥30min)", f"{delay_rate:.1f}%")
col4.metric("平均滑出时长", f"{avg_taxi:.1f} 分钟")

# ------------------------------------------------------------------
# 图表
# ------------------------------------------------------------------
st.markdown("---")
chart_col1, chart_col2 = st.columns(2)

with chart_col1:
    st.plotly_chart(ch.delay_trend_line(df_filtered), use_container_width=True)

with chart_col2:
    st.plotly_chart(ch.airline_flight_count_bar(df_filtered), use_container_width=True)

st.caption("数据来源：airport_data.csv · 模拟数据仅供演示")
