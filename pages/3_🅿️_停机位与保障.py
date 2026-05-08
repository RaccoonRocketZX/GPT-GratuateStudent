"""
FR-3: 停机位资源利用与保障节点分析（M3）
停机位资源分布热力与地面服务流程节点效率评估。
"""

import streamlit as st
import numpy as np
from utils.data_loader import DataLoader
from utils import chart_helpers as ch
from utils.ui_helpers import apply_app_chrome

st.set_page_config(page_title="停机位与保障", page_icon="🅿️", layout="wide")
apply_app_chrome()
st.title("🅿️ 停机位资源利用与保障节点分析")

loader = DataLoader()
df = loader.load()

# ======================================================================
# 停机位资源分布
# ======================================================================
st.subheader("停机位资源分布")

# 指标卡片
gate_counts = df["停机位"].value_counts()
col1, col2, col3 = st.columns(3)
col1.metric("机位平均使用次数", f"{gate_counts.mean():.1f}")
col2.metric("最繁忙机位", f"{gate_counts.idxmax()}（{gate_counts.max()} 次）")
col3.metric("最空闲机位", f"{gate_counts.idxmin()}（{gate_counts.min()} 次）")

chart_col1, chart_col2 = st.columns(2)
with chart_col1:
    st.plotly_chart(ch.gate_usage_top20(df), use_container_width=True)
with chart_col2:
    st.plotly_chart(ch.gate_hour_heatmap(df), use_container_width=True)

# ======================================================================
# 保障节点时序分析
# ======================================================================
st.markdown("---")
st.subheader("保障节点时序分析")

# 指标卡片
node_cols = {"加油_保洁间隔": "加油→保洁", "保洁_登机间隔": "保洁→登机",
             "登机_推开间隔": "登机→推开", "保障总时长": "保障总时长"}
metric_cols = st.columns(len(node_cols))
for i, (col_name, label) in enumerate(node_cols.items()):
    if col_name in df.columns:
        metric_cols[i].metric(f"平均{label}", f"{df[col_name].mean():.1f} 分钟")

# 箱线图
st.plotly_chart(ch.service_node_boxplot(df), use_container_width=True)

# 瓶颈识别
if "保障总时长" in df.columns:
    p90 = np.percentile(df["保障总时长"].dropna(), 90)
    bottleneck = df[df["保障总时长"] > p90][["航班号", "航空公司", "停机位", "保障总时长"]].copy()
    bottleneck["保障总时长"] = bottleneck["保障总时长"].round(1)
    st.warning(f"以下航班保障总时长超过 P90（{p90:.0f} 分钟），存在潜在瓶颈：")
    st.dataframe(bottleneck.sort_values("保障总时长", ascending=False), use_container_width=True, hide_index=True)

# 单航班甘特图
st.markdown("---")
st.subheader("单航班保障时间轴")
flight_list = df["航班号"].tolist()
selected_flight = st.selectbox("选择航班号", ["--"] + flight_list)
if selected_flight != "--":
    row = df[df["航班号"] == selected_flight].iloc[0]
    st.plotly_chart(ch.flight_gantt(row), use_container_width=True)
