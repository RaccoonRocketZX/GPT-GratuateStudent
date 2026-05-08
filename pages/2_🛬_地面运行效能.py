"""
FR-2: 地面运行效能评估（M2）
滑行过程效率与跑道利用情况分析。
"""

import streamlit as st
import numpy as np
from utils.data_loader import DataLoader
from utils import chart_helpers as ch
from utils.ui_helpers import apply_app_chrome

st.set_page_config(page_title="地面运行效能", page_icon="🛬", layout="wide")
apply_app_chrome()
st.title("🛬 地面运行效能评估")

loader = DataLoader()
df = loader.load()

# ------------------------------------------------------------------
# 侧边栏筛选器
# ------------------------------------------------------------------
st.sidebar.header("筛选条件")
runways = st.sidebar.multiselect("选择跑道", df["使用跑道"].unique().tolist(), default=df["使用跑道"].unique().tolist())
hour_range = st.sidebar.slider("计划起飞小时范围", 0, 23, (0, 23))

df_f = df[df["使用跑道"].isin(runways)]
df_f = df_f[(df_f["计划起飞小时"] >= hour_range[0]) & (df_f["计划起飞小时"] <= hour_range[1])]

# ======================================================================
# 滑行效能
# ======================================================================
st.subheader("滑行效能")

# 指标卡片
col1, col2, col3, col4 = st.columns(4)
if len(df_f) > 0:
    col1.metric("平均滑出时长", f"{df_f['滑出时长'].mean():.1f} 分钟")
    col2.metric("最大滑出时长", f"{df_f['滑出时长'].max()} 分钟")
    col3.metric("P90 滑出时长", f"{np.percentile(df_f['滑出时长'], 90):.0f} 分钟")
    col4.metric("标准差", f"{df_f['滑出时长'].std():.1f}")
else:
    for c in [col1, col2, col3, col4]:
        c.metric("--", "无数据")

# 图表
group_by = st.radio("箱线图分组方式", ["航空公司", "使用跑道"], horizontal=True)
chart_a, chart_b = st.columns(2)

with chart_a:
    st.plotly_chart(ch.taxi_out_boxplot(df_f, group_by), use_container_width=True)

with chart_b:
    st.plotly_chart(ch.taxi_vs_atc_scatter(df_f), use_container_width=True)

# ======================================================================
# 跑道利用分析
# ======================================================================
st.markdown("---")
st.subheader("跑道利用分析")

col_r1, col_r2 = st.columns(2)
with col_r1:
    st.plotly_chart(ch.runway_usage_bar(df_f), use_container_width=True)
with col_r2:
    st.plotly_chart(ch.runway_nature_bar(df_f), use_container_width=True)

st.plotly_chart(ch.runway_hour_heatmap(df_f), use_container_width=True)
