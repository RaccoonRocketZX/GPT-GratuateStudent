"""
FR-4: 航班信息综合管理（M4）
多条件查询、航班详情展示、计划维护（CRUD）。
"""

import streamlit as st
import pandas as pd
from utils.data_loader import DataLoader
from utils import chart_helpers as ch
from utils.ui_helpers import apply_app_chrome, render_info_panel

st.set_page_config(page_title="航班信息管理", page_icon="📋", layout="wide")
apply_app_chrome()
st.title("📋 航班信息综合管理")

loader = DataLoader()
df = loader.load()

# 初始化操作日志
if "crud_log" not in st.session_state:
    st.session_state.crud_log = []

# ======================================================================
# 侧边栏 — 多条件筛选器（7 个维度）
# ======================================================================
st.sidebar.header("多条件查询")

flight_no_search = st.sidebar.text_input("航班号模糊搜索")
airline_filter = st.sidebar.multiselect("航空公司", df["航空公司"].unique().tolist(), default=df["航空公司"].unique().tolist())
ac_type_filter = st.sidebar.multiselect("机型", df["机型"].unique().tolist(), default=df["机型"].unique().tolist())
nature_filter = st.sidebar.selectbox("航班性质", ["全部", "国内", "国际"])

date_col = df["计划起飞"].dt.date
date_range = st.sidebar.date_input("计划起飞日期范围", value=(date_col.min(), date_col.max()))

delay_status = st.sidebar.selectbox("延误状态", ["全部", "正常(<30min)", "延误(≥30min)"])
weather_filter = st.sidebar.multiselect("天气状况", df["天气状况"].unique().tolist(), default=df["天气状况"].unique().tolist())

# ------------------------------------------------------------------
# 应用筛选
# ------------------------------------------------------------------
mask = (
    df["航空公司"].isin(airline_filter)
    & df["机型"].isin(ac_type_filter)
    & df["天气状况"].isin(weather_filter)
)

if flight_no_search:
    mask &= df["航班号"].str.contains(flight_no_search, na=False)

if nature_filter != "全部":
    mask &= df["航班性质"] == nature_filter

if isinstance(date_range, tuple) and len(date_range) == 2:
    mask &= (date_col >= date_range[0]) & (date_col <= date_range[1])

if delay_status == "正常(<30min)":
    mask &= df["是否延误"] == 0
elif delay_status == "延误(≥30min)":
    mask &= df["是否延误"] == 1

df_filtered = df[mask].copy()

# ======================================================================
# Tab 布局
# ======================================================================
tab_query, tab_add, tab_log = st.tabs(["📋 查询与详情", "➕ 新增航班", "📝 操作日志"])

# ------------------------------------------------------------------
# 查询结果 + 详情 + 编辑/删除
# ------------------------------------------------------------------
with tab_query:
    st.subheader(f"查询结果（共 {len(df_filtered)} 条）")

    # 分页
    page_size = 20
    total_pages = max(1, (len(df_filtered) - 1) // page_size + 1)
    page = st.number_input("页码", min_value=1, max_value=total_pages, value=1, step=1)
    start_idx = (page - 1) * page_size
    page_df = df_filtered.iloc[start_idx: start_idx + page_size]

    display_cols = ["航班号", "航空公司", "机型", "航班性质", "计划起飞", "延误时长", "停机位", "使用跑道", "天气状况"]
    st.dataframe(page_df[display_cols], use_container_width=True, hide_index=True)

    # CSV 导出
    csv_data = df_filtered.to_csv(index=False, encoding="utf-8-sig").encode("utf-8-sig")
    st.download_button("📥 导出查询结果为 CSV", csv_data, "查询结果.csv", "text/csv")

    # 航班详情
    st.markdown("---")
    st.subheader("航班详情")
    detail_flight = st.selectbox("选择航班号查看详情", ["--"] + df_filtered["航班号"].tolist(), key="detail_select")

    if detail_flight != "--":
        row = df[df["航班号"] == detail_flight].iloc[0]
        row_idx = df[df["航班号"] == detail_flight].index[0]

        col_info, col_timeline = st.columns(2)

        with col_info:
            st.markdown("**基础信息**")
            info_data = {
                "航班号": row["航班号"], "航空公司": row["航空公司"],
                "机型": row["机型"], "航班性质": row["航班性质"],
                "延误时长": f"{row['延误时长']} 分钟",
                "滑出时长": f"{row['滑出时长']} 分钟",
                "使用跑道": row["使用跑道"], "停机位": row["停机位"],
                "天气状况": row["天气状况"],
                "空管压力指数": row["空管压力指数"],
            }
            render_info_panel(info_data)

        with col_timeline:
            st.markdown("**保障时间轴**")
            st.plotly_chart(ch.flight_gantt(row), use_container_width=True)

        # 编辑模式
        st.markdown("---")
        with st.expander("✏️ 编辑此航班"):
            with st.form(f"edit_form_{detail_flight}"):
                new_nature = st.selectbox("航班性质", ["国内", "国际"], index=0 if row["航班性质"] == "国内" else 1)
                new_gate = st.text_input("停机位", value=str(row["停机位"]))
                new_runway = st.selectbox("使用跑道", df["使用跑道"].unique().tolist(),
                                          index=df["使用跑道"].unique().tolist().index(row["使用跑道"]))
                submitted = st.form_submit_button("保存修改")
                if submitted:
                    updates = {"航班性质": new_nature, "停机位": new_gate, "使用跑道": new_runway}
                    loader.update_record(row_idx, updates)
                    st.session_state.crud_log.append(f"[编辑] {detail_flight}: {updates}")
                    st.success(f"航班 {detail_flight} 已更新！")
                    st.rerun()

        # 删除
        with st.expander("🗑️ 删除此航班"):
            st.warning(f"确认要删除航班 **{detail_flight}** 吗？此操作不可撤销。")
            if st.button(f"确认删除 {detail_flight}", type="primary"):
                loader.delete_record(row_idx)
                st.session_state.crud_log.append(f"[删除] {detail_flight}")
                st.success(f"航班 {detail_flight} 已删除！")
                st.rerun()

# ------------------------------------------------------------------
# 新增航班
# ------------------------------------------------------------------
with tab_add:
    st.subheader("新增航班")
    with st.form("add_flight_form"):
        col_a, col_b, col_c = st.columns(3)
        with col_a:
            new_flight_no = st.text_input("航班号 *")
            new_airline = st.selectbox("航空公司 *", df["航空公司"].unique().tolist())
        with col_b:
            new_ac_type = st.selectbox("机型 *", df["机型"].unique().tolist())
            new_flight_nature = st.selectbox("航班性质 *", ["国内", "国际"])
        with col_c:
            new_sched_date = st.date_input("计划起飞日期 *")
            new_sched_time = st.time_input("计划起飞时间 *")

        col_d, col_e, col_f = st.columns(3)
        with col_d:
            new_gate = st.selectbox("停机位", df["停机位"].unique().tolist())
        with col_e:
            new_runway = st.selectbox("使用跑道 ", df["使用跑道"].unique().tolist())
        with col_f:
            new_weather = st.selectbox("天气状况", df["天气状况"].unique().tolist())
            new_atc = st.number_input("空管压力指数", min_value=1, max_value=9, value=5)

        add_submitted = st.form_submit_button("提交新增", type="primary")
        if add_submitted:
            if not new_flight_no:
                st.error("航班号为必填项！")
            else:
                sched_dep = pd.Timestamp.combine(new_sched_date, new_sched_time)
                record = {
                    "航班号": new_flight_no,
                    "航空公司": new_airline,
                    "机型": new_ac_type,
                    "航班性质": new_flight_nature,
                    "计划起飞": sched_dep,
                    "实际起飞": pd.NaT,
                    "延误时长": 0,
                    "推开时间": pd.NaT,
                    "起飞时间": pd.NaT,
                    "滑出时长": 0,
                    "使用跑道": new_runway,
                    "停机位": new_gate,
                    "加油完成": pd.NaT,
                    "保洁完成": pd.NaT,
                    "开始登机": pd.NaT,
                    "天气状况": new_weather,
                    "空管压力指数": new_atc,
                }
                loader.add_record(record)
                st.session_state.crud_log.append(f"[新增] {new_flight_no}")
                st.success(f"航班 {new_flight_no} 已成功新增！")
                st.rerun()

# ------------------------------------------------------------------
# 操作日志
# ------------------------------------------------------------------
with tab_log:
    st.subheader("本次会话操作日志")
    if st.session_state.crud_log:
        for i, log in enumerate(st.session_state.crud_log, 1):
            st.text(f"{i}. {log}")
    else:
        st.info("暂无操作记录。")
