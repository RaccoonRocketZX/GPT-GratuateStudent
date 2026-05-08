"""
chart_helpers — 图表封装函数
所有 Plotly 图表的生成逻辑集中在此，页面文件仅做调用。
"""

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots


# ======================================================================
# 通用样式
# ======================================================================

_PLOTLY_TEMPLATE = "plotly_white"
_COLOR_SEQUENCE = px.colors.qualitative.Set2
_RISK_COLORS = {"高危": "#e74c3c", "中危": "#f39c12", "正常": "#2ecc71"}


def _base_layout(fig: go.Figure, title: str) -> go.Figure:
    """为图表应用统一外观。"""
    fig.update_layout(
        title=dict(text=title, x=0.5),
        template=_PLOTLY_TEMPLATE,
        margin=dict(l=40, r=40, t=60, b=40),
        font=dict(size=13),
    )
    return fig


# ======================================================================
# FR-0 首页概览
# ======================================================================

def kpi_metric(label: str, value, delta=None, delta_color="normal") -> dict:
    """构造 KPI 卡片所需数据。"""
    return dict(label=label, value=value, delta=delta, delta_color=delta_color)


def delay_trend_line(df: pd.DataFrame) -> go.Figure:
    """按小时的延误趋势折线图。"""
    hourly = df.groupby("计划起飞小时")["延误时长"].mean().reset_index()
    fig = px.line(hourly, x="计划起飞小时", y="延误时长",
                  markers=True, labels={"计划起飞小时": "小时", "延误时长": "平均延误(分钟)"})
    return _base_layout(fig, "各小时平均延误趋势")


def airline_flight_count_bar(df: pd.DataFrame) -> go.Figure:
    """航司航班量柱状图。"""
    counts = df["航空公司"].value_counts().reset_index()
    counts.columns = ["航空公司", "航班量"]
    fig = px.bar(counts, x="航班量", y="航空公司", orientation="h",
                 color="航空公司", color_discrete_sequence=_COLOR_SEQUENCE,
                 labels={"航班量": "航班架次"})
    return _base_layout(fig, "各航司航班量")


# ======================================================================
# FR-1 航班统计分析（M1）
# ======================================================================

def airline_scale_stacked_bar(df: pd.DataFrame) -> go.Figure:
    """航司规模 — 按航班性质堆叠水平柱状图。"""
    ct = df.groupby(["航空公司", "航班性质"]).size().reset_index(name="航班量")
    fig = px.bar(ct, x="航班量", y="航空公司", color="航班性质", orientation="h",
                 barmode="stack", color_discrete_sequence=_COLOR_SEQUENCE,
                 labels={"航班量": "航班架次"})
    return _base_layout(fig, "航司规模（按航班性质）")


def delay_distribution_hist(df: pd.DataFrame) -> go.Figure:
    """延误时长分布直方图（bin=15min），标注 30min 阈值线。"""
    fig = px.histogram(df, x="延误时长", nbins=max(1, int(df["延误时长"].max() / 15)),
                       labels={"延误时长": "延误时长(分钟)", "count": "航班数"},
                       color_discrete_sequence=["#3498db"])
    fig.add_vline(x=30, line_dash="dash", line_color="red",
                  annotation_text="30min 阈值", annotation_position="top right")
    return _base_layout(fig, "延误时长分布")


def delay_rate_by_airline(df: pd.DataFrame) -> go.Figure:
    """各航司延误率（≥30min）柱状图。"""
    rate = df.groupby("航空公司")["是否延误"].mean().reset_index()
    rate.columns = ["航空公司", "延误率"]
    rate["延误率"] = (rate["延误率"] * 100).round(1)
    fig = px.bar(rate, x="航空公司", y="延误率",
                 color="航空公司", color_discrete_sequence=_COLOR_SEQUENCE,
                 labels={"延误率": "延误率(%)"}, text="延误率")
    fig.update_traces(textposition="outside")
    return _base_layout(fig, "各航司延误率")


def delay_heatmap(df: pd.DataFrame) -> go.Figure:
    """小时 × 天气 延误热力图。"""
    pivot = df.pivot_table(index="天气状况", columns="计划起飞小时",
                           values="延误时长", aggfunc="mean").fillna(0).round(1)
    fig = px.imshow(pivot, text_auto=True, aspect="auto",
                    labels=dict(x="小时", y="天气状况", color="平均延误(分钟)"),
                    color_continuous_scale="YlOrRd")
    return _base_layout(fig, "小时 × 天气 平均延误热力图")


def aircraft_type_pie(df: pd.DataFrame) -> go.Figure:
    """机型航班占比环形图。"""
    counts = df["机型"].value_counts().reset_index()
    counts.columns = ["机型", "航班量"]
    fig = px.pie(counts, values="航班量", names="机型", hole=0.4,
                 color_discrete_sequence=_COLOR_SEQUENCE)
    return _base_layout(fig, "各机型航班占比")


def flight_nature_comparison(df: pd.DataFrame) -> go.Figure:
    """国内 vs 国际分组对比柱状图。"""
    stats = df.groupby("航班性质").agg(
        航班量=("航班号", "count"),
        平均延误=("延误时长", "mean"),
        延误率=("是否延误", "mean"),
    ).reset_index()
    stats["延误率"] = (stats["延误率"] * 100).round(1)
    stats["平均延误"] = stats["平均延误"].round(1)

    fig = make_subplots(rows=1, cols=3, subplot_titles=["航班量", "平均延误(分钟)", "延误率(%)"])
    for i, col in enumerate(["航班量", "平均延误", "延误率"], 1):
        fig.add_trace(
            go.Bar(x=stats["航班性质"], y=stats[col], name=col,
                   marker_color=_COLOR_SEQUENCE[i], text=stats[col], textposition="outside"),
            row=1, col=i,
        )
    fig.update_layout(showlegend=False)
    return _base_layout(fig, "国内 vs 国际航班对比")


# ======================================================================
# FR-2 地面运行效能（M2）
# ======================================================================

def taxi_out_boxplot(df: pd.DataFrame, group_by: str = "航空公司") -> go.Figure:
    """滑出时长箱线图（按航司或跑道分组）。"""
    fig = px.box(df, x=group_by, y="滑出时长", color=group_by,
                 color_discrete_sequence=_COLOR_SEQUENCE,
                 labels={"滑出时长": "滑出时长(分钟)"})
    return _base_layout(fig, f"滑出时长分布（按{group_by}）")


def taxi_vs_atc_scatter(df: pd.DataFrame) -> go.Figure:
    """滑出时长 vs 空管压力散点图。"""
    fig = px.scatter(df, x="空管压力指数", y="滑出时长", color="天气状况",
                     color_discrete_sequence=_COLOR_SEQUENCE,
                     labels={"空管压力指数": "空管压力指数", "滑出时长": "滑出时长(分钟)"},
                     hover_data=["航班号", "使用跑道"])
    return _base_layout(fig, "滑出时长 vs 空管压力")


def runway_usage_bar(df: pd.DataFrame) -> go.Figure:
    """各跑道使用架次柱状图。"""
    counts = df["使用跑道"].value_counts().reset_index()
    counts.columns = ["跑道", "架次"]
    fig = px.bar(counts, x="跑道", y="架次", color="跑道",
                 color_discrete_sequence=_COLOR_SEQUENCE, text="架次")
    fig.update_traces(textposition="outside")
    return _base_layout(fig, "各跑道使用架次")


def runway_hour_heatmap(df: pd.DataFrame) -> go.Figure:
    """跑道 × 小时 使用热力图。"""
    pivot = df.pivot_table(index="使用跑道", columns="计划起飞小时",
                           values="航班号", aggfunc="count").fillna(0).astype(int)
    fig = px.imshow(pivot, text_auto=True, aspect="auto",
                    labels=dict(x="小时", y="跑道", color="架次"),
                    color_continuous_scale="Blues")
    return _base_layout(fig, "跑道使用时段分布")


def runway_nature_bar(df: pd.DataFrame) -> go.Figure:
    """跑道-航班性质交叉分析。"""
    ct = df.groupby(["使用跑道", "航班性质"]).size().reset_index(name="架次")
    fig = px.bar(ct, x="使用跑道", y="架次", color="航班性质", barmode="group",
                 color_discrete_sequence=_COLOR_SEQUENCE)
    return _base_layout(fig, "跑道-航班性质交叉分析")


# ======================================================================
# FR-3 停机位与保障节点（M3）
# ======================================================================

def gate_usage_top20(df: pd.DataFrame) -> go.Figure:
    """停机位使用频次 Top20 柱状图。"""
    counts = df["停机位"].value_counts().head(20).reset_index()
    counts.columns = ["停机位", "使用次数"]
    fig = px.bar(counts, x="使用次数", y="停机位", orientation="h",
                 color_discrete_sequence=["#2980b9"], text="使用次数")
    fig.update_traces(textposition="outside")
    fig.update_yaxes(categoryorder="total ascending")
    return _base_layout(fig, "停机位使用频次 Top20")


def gate_hour_heatmap(df: pd.DataFrame) -> go.Figure:
    """停机位 × 小时 使用热力图（仅 Top20 机位）。"""
    top_gates = df["停机位"].value_counts().head(20).index.tolist()
    sub = df[df["停机位"].isin(top_gates)]
    pivot = sub.pivot_table(index="停机位", columns="计划起飞小时",
                            values="航班号", aggfunc="count").fillna(0).astype(int)
    fig = px.imshow(pivot, text_auto=True, aspect="auto",
                    labels=dict(x="小时", y="停机位", color="使用次数"),
                    color_continuous_scale="Oranges")
    return _base_layout(fig, "停机位使用时段热力图（Top20）")


def service_node_boxplot(df: pd.DataFrame) -> go.Figure:
    """保障节点间隔箱线图。"""
    node_cols = ["加油_保洁间隔", "保洁_登机间隔", "登机_推开间隔", "保障总时长"]
    available = [c for c in node_cols if c in df.columns]
    if not available:
        return go.Figure()
    melted = df[available].melt(var_name="节点间隔", value_name="时长(分钟)")
    fig = px.box(melted, x="节点间隔", y="时长(分钟)", color="节点间隔",
                 color_discrete_sequence=_COLOR_SEQUENCE)
    return _base_layout(fig, "保障节点间隔分布")


def flight_gantt(row: pd.Series) -> go.Figure:
    """单航班保障流程甘特图/时间轴。"""
    nodes = [
        ("加油完成", row.get("加油完成")),
        ("保洁完成", row.get("保洁完成")),
        ("开始登机", row.get("开始登机")),
        ("推开", row.get("推开时间")),
        ("起飞", row.get("起飞时间")),
    ]
    valid = [(n, t) for n, t in nodes if pd.notna(t)]
    if len(valid) < 2:
        return go.Figure()

    tasks = []
    for i in range(len(valid) - 1):
        tasks.append(dict(
            Task=f"{valid[i][0]} → {valid[i + 1][0]}",
            Start=valid[i][1],
            Finish=valid[i + 1][1],
            Resource=valid[i][0],
        ))
    gantt_df = pd.DataFrame(tasks)
    fig = px.timeline(gantt_df, x_start="Start", x_end="Finish", y="Task",
                      color="Resource", color_discrete_sequence=_COLOR_SEQUENCE)
    fig.update_yaxes(autorange="reversed")
    return _base_layout(fig, f"航班 {row.get('航班号', '')} 保障时间轴")


# ======================================================================
# FR-5 延误预警（M5）
# ======================================================================

def confusion_matrix_heatmap(cm) -> go.Figure:
    """混淆矩阵热力图。"""
    labels = ["正常(<30min)", "延误(≥30min)"]
    fig = px.imshow(cm, text_auto=True, x=labels, y=labels,
                    labels=dict(x="预测值", y="真实值", color="数量"),
                    color_continuous_scale="Blues")
    return _base_layout(fig, "混淆矩阵")


def roc_curve_plot(fpr, tpr, auc_score: float) -> go.Figure:
    """ROC 曲线图。"""
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=fpr, y=tpr, mode="lines",
                             name=f"AUC = {auc_score:.3f}", line=dict(color="#3498db")))
    fig.add_trace(go.Scatter(x=[0, 1], y=[0, 1], mode="lines",
                             line=dict(dash="dash", color="gray"), showlegend=False))
    fig.update_layout(xaxis_title="假阳性率", yaxis_title="真阳性率")
    return _base_layout(fig, "ROC 曲线")


def feature_importance_bar(names: list, importances: list) -> go.Figure:
    """特征重要性柱状图。"""
    fi_df = pd.DataFrame({"特征": names, "重要性": importances})
    fi_df = fi_df.sort_values("重要性", ascending=True)
    fig = px.bar(fi_df, x="重要性", y="特征", orientation="h",
                 color_discrete_sequence=["#e67e22"], text_auto=".3f")
    return _base_layout(fig, "特征重要性")


def class_distribution_pie(labels: pd.Series) -> go.Figure:
    """正/负样本分布饼图。"""
    counts = labels.value_counts().reset_index()
    counts.columns = ["类别", "数量"]
    counts["类别"] = counts["类别"].map({0: "正常(<30min)", 1: "延误(≥30min)"})
    fig = px.pie(counts, values="数量", names="类别", hole=0.4,
                 color_discrete_sequence=["#2ecc71", "#e74c3c"])
    return _base_layout(fig, "样本类别分布")


def risk_level(prob: float) -> str:
    """将预测概率映射为风险等级。"""
    if prob >= 0.7:
        return "高危"
    elif prob >= 0.4:
        return "中危"
    return "正常"


def risk_color(level: str) -> str:
    """返回风险等级对应颜色。"""
    return _RISK_COLORS.get(level, "#95a5a6")
