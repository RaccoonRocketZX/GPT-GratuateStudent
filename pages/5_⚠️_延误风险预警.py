"""
FR-5: 航班延误风险预警（M5）
基于机器学习二分类模型，预测航班是否会延误（≥30分钟）。
"""

import streamlit as st
import pandas as pd
import numpy as np
from utils.data_loader import DataLoader
from utils import chart_helpers as ch
from utils.model_trainer import train_model, load_trained_model, predict_delay_proba, TrainResult
from utils.feature_engineering import extract_label
from utils.ui_helpers import apply_app_chrome, render_info_panel

st.set_page_config(page_title="延误风险预警", page_icon="⚠️", layout="wide")
apply_app_chrome()
st.title("⚠️ 航班延误风险预警")

loader = DataLoader()
df = loader.load()

# 初始化 session_state
if "train_result" not in st.session_state:
    st.session_state.train_result = None

# ======================================================================
# Tab 布局
# ======================================================================
tab_train, tab_predict, tab_query = st.tabs(["🧠 模型训练", "📊 实时预警面板", "🔍 单航班查询"])

# ------------------------------------------------------------------
# 模型训练面板
# ------------------------------------------------------------------
with tab_train:
    st.subheader("模型训练")

    col_opt, col_dist = st.columns([1, 1])

    with col_opt:
        algorithm = st.selectbox("选择算法", ["RandomForest", "GradientBoosting"])
        train_btn = st.button("🚀 训练模型", type="primary")

    with col_dist:
        st.markdown("**样本类别分布**")
        labels = extract_label(df)
        st.plotly_chart(ch.class_distribution_pie(labels), use_container_width=True)

    if train_btn:
        with st.spinner("模型训练中，请稍候..."):
            result = train_model(df, algorithm)
            st.session_state.train_result = result
        st.success(f"✅ 训练完成！耗时 {result.train_time:.1f} 秒")

    # 展示训练结果
    result: TrainResult = st.session_state.train_result
    if result is not None:
        st.markdown("---")
        st.subheader("评估指标")

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("F1-Score (macro)", f"{result.f1:.4f}")
        m2.metric("AUC-ROC", f"{result.auc:.4f}")
        m3.metric("Precision", f"{result.precision:.4f}")
        m4.metric("Recall", f"{result.recall:.4f}")

        # 分类报告
        with st.expander("📄 详细分类报告"):
            st.code(result.report)

        # 可视化
        vis_col1, vis_col2 = st.columns(2)
        with vis_col1:
            st.plotly_chart(ch.confusion_matrix_heatmap(result.confusion), use_container_width=True)
        with vis_col2:
            st.plotly_chart(ch.roc_curve_plot(result.fpr, result.tpr, result.auc), use_container_width=True)

        # 特征重要性
        st.plotly_chart(
            ch.feature_importance_bar(result.feature_names, result.feature_importances.tolist()),
            use_container_width=True,
        )

# ------------------------------------------------------------------
# 实时预警面板
# ------------------------------------------------------------------
with tab_predict:
    st.subheader("实时预警面板")

    model = load_trained_model()
    if model is None:
        st.info("请先在 **模型训练** 标签页中训练模型。")
    else:
        # 预测
        proba = predict_delay_proba(model, df)
        df_pred = df[["航班号", "航空公司", "机型", "航班性质", "计划起飞", "天气状况", "空管压力指数"]].copy()
        df_pred["延误概率"] = np.round(proba, 3)
        df_pred["风险等级"] = df_pred["延误概率"].apply(ch.risk_level)
        df_pred = df_pred.sort_values("延误概率", ascending=False)

        # 筛选器
        col_f1, col_f2, col_f3 = st.columns(3)
        with col_f1:
            risk_filter = st.multiselect("风险等级筛选", ["高危", "中危", "正常"], default=["高危", "中危", "正常"])
        with col_f2:
            airline_pred_filter = st.multiselect("航司筛选", df["航空公司"].unique().tolist(),
                                                  default=df["航空公司"].unique().tolist(), key="pred_airline")
        with col_f3:
            prob_threshold = st.slider("概率阈值（仅显示 ≥ 该值）", 0.0, 1.0, 0.0, 0.05)

        mask = (
            df_pred["风险等级"].isin(risk_filter)
            & df_pred["航空公司"].isin(airline_pred_filter)
            & (df_pred["延误概率"] >= prob_threshold)
        )
        df_show = df_pred[mask]

        # 统计
        st.markdown(f"**共 {len(df_show)} 条航班** — "
                    f"🔴 高危 {(df_show['风险等级'] == '高危').sum()} · "
                    f"🟠 中危 {(df_show['风险等级'] == '中危').sum()} · "
                    f"🟢 正常 {(df_show['风险等级'] == '正常').sum()}")

        # 颜色标记表格
        def color_risk(row):
            color = ch.risk_color(row["风险等级"])
            return [f"background-color: {color}20" for _ in row]

        st.dataframe(
            df_show.style.apply(color_risk, axis=1),
            use_container_width=True, hide_index=True, height=500,
        )

# ------------------------------------------------------------------
# 单航班预警查询
# ------------------------------------------------------------------
with tab_query:
    st.subheader("单航班预警查询")

    model = load_trained_model()
    if model is None:
        st.info("请先在 **模型训练** 标签页中训练模型。")
    else:
        flight_select = st.selectbox("选择航班号", df["航班号"].tolist(), key="single_query")
        
        if flight_select:
            row_df = df[df["航班号"] == flight_select]
            if len(row_df) > 0:
                row = row_df.iloc[0]
                prob = predict_delay_proba(model, row_df)[0]
                level = ch.risk_level(prob)
                color = ch.risk_color(level)

                col_prob, col_info = st.columns([1, 2])

                with col_prob:
                    st.markdown(
                        f"<div style='text-align:center; padding:30px; "
                        f"background-color:{color}20; border-radius:15px; border:2px solid {color};'>"
                        f"<h1 style='color:{color}; margin:0;'>{prob:.1%}</h1>"
                        f"<h3 style='color:{color};'>延误概率 — {level}</h3></div>",
                        unsafe_allow_html=True,
                    )

                with col_info:
                    st.markdown("**航班信息**")
                    info = {
                        "航班号": row["航班号"],
                        "航空公司": row["航空公司"],
                        "机型": row["机型"],
                        "航班性质": row["航班性质"],
                        "计划起飞": row["计划起飞"],
                        "天气状况": row["天气状况"],
                        "空管压力指数": int(row["空管压力指数"]),
                        "停机位": row["停机位"],
                        "使用跑道": row["使用跑道"],
                    }
                    render_info_panel(info)

                # 特征贡献（基于特征重要性 × 特征值的近似方法）
                st.markdown("---")
                st.subheader("主要风险因素")
                if hasattr(model, "feature_importances_"):
                    from utils.feature_engineering import extract_features
                    feat_row = extract_features(row_df)
                    # 对齐列
                    if hasattr(model, "feature_names_in_"):
                        for c in model.feature_names_in_:
                            if c not in feat_row.columns:
                                feat_row[c] = 0
                        feat_row = feat_row[model.feature_names_in_]

                    importances = model.feature_importances_
                    feature_names = model.feature_names_in_ if hasattr(model, "feature_names_in_") else feat_row.columns.tolist()
                    contributions = importances * feat_row.values.flatten()[:len(importances)]
                    
                    contrib_df = pd.DataFrame({
                        "特征": feature_names,
                        "重要性": importances,
                        "当前值": feat_row.values.flatten()[:len(importances)],
                        "贡献度": contributions
                    }).sort_values("贡献度", ascending=False).head(10)

                    st.dataframe(contrib_df, use_container_width=True, hide_index=True)
