"""
feature_engineering — 特征工程模块
仅使用 PRD §3.7.2 定义的 9 个起飞前 60 分钟可得特征。
⚠️ 禁止使用事后字段：实际起飞、延误时长、推开时间、起飞时间、滑出时长、加油完成、保洁完成、开始登机。
"""

import pandas as pd
import numpy as np

# 天气有序编码映射
WEATHER_MAP = {"晴": 0, "多云": 1, "阴": 2, "小雨": 3, "雷雨": 4}

# 时段编码映射
PERIOD_MAP = {"早": 0, "午": 1, "晚": 2, "凌": 3}

# 停机位分桶边界
GATE_BINS = [(101, 120, 0), (121, 140, 1), (141, 150, 2)]

# 事后字段（严禁作为特征）
_FORBIDDEN_COLS = {"实际起飞", "延误时长", "推开时间", "起飞时间", "滑出时长",
                   "加油完成", "保洁完成", "开始登机"}


def extract_features(df: pd.DataFrame) -> pd.DataFrame:
    """从原始 DataFrame 提取模型特征矩阵（不含标签）。

    Args:
        df: 包含原始字段的 DataFrame。

    Returns:
        仅含特征列的 DataFrame（已编码）。
    """
    feat = pd.DataFrame(index=df.index)

    # 1. 航空公司编码（One-Hot）
    airline_dummies = pd.get_dummies(df["航空公司"], prefix="航司")
    feat = pd.concat([feat, airline_dummies], axis=1)

    # 2. 机型编码（One-Hot）
    ac_dummies = pd.get_dummies(df["机型"], prefix="机型")
    feat = pd.concat([feat, ac_dummies], axis=1)

    # 3. 航班性质（二值编码）
    feat["航班性质_国际"] = (df["航班性质"] == "国际").astype(int)

    # 4. 计划起飞小时
    if pd.api.types.is_datetime64_any_dtype(df["计划起飞"]):
        feat["计划起飞小时"] = df["计划起飞"].dt.hour
    elif "计划起飞小时" in df.columns:
        feat["计划起飞小时"] = df["计划起飞小时"]

    # 5. 计划起飞时段
    if "计划起飞时段" in df.columns:
        feat["计划起飞时段"] = df["计划起飞时段"].map(PERIOD_MAP).fillna(0).astype(int)
    elif pd.api.types.is_datetime64_any_dtype(df["计划起飞"]):
        feat["计划起飞时段"] = df["计划起飞"].dt.hour.apply(_hour_to_period_code)

    # 6. 天气状况有序编码
    feat["天气编码"] = df["天气状况"].map(WEATHER_MAP).fillna(0).astype(int)

    # 7. 空管压力指数（原值）
    feat["空管压力指数"] = df["空管压力指数"].astype(int)

    # 8. 停机位区域分桶
    feat["停机位区域"] = df["停机位"].apply(_gate_to_bucket)

    # 9. 使用跑道（One-Hot）
    rwy_dummies = pd.get_dummies(df["使用跑道"], prefix="跑道")
    feat = pd.concat([feat, rwy_dummies], axis=1)

    # 安全检查：确保没有事后字段混入
    leaked = set(feat.columns) & _FORBIDDEN_COLS
    if leaked:
        raise ValueError(f"特征工程检测到禁用的事后字段：{leaked}")

    return feat


def extract_label(df: pd.DataFrame, threshold: int = 30) -> pd.Series:
    """提取二分类标签。

    Args:
        df: 包含延误时长字段的 DataFrame。
        threshold: 延误阈值（分钟），默认 30。

    Returns:
        0/1 标签 Series。
    """
    return (df["延误时长"] >= threshold).astype(int)


def get_feature_names(df: pd.DataFrame) -> list[str]:
    """返回特征列名列表（用于模型可解释性展示）。

    Args:
        df: 原始 DataFrame（用于推断 One-Hot 列名）。

    Returns:
        特征名列表。
    """
    return extract_features(df).columns.tolist()


def _hour_to_period_code(hour: int) -> int:
    """小时 → 时段编码。"""
    if 6 <= hour < 12:
        return 0  # 早
    elif 12 <= hour < 18:
        return 1  # 午
    elif 18 <= hour < 24:
        return 2  # 晚
    return 3  # 凌


def _gate_to_bucket(gate: str) -> int:
    """停机位 → 区域分桶编码。"""
    try:
        num = int("".join(filter(str.isdigit, str(gate))))
    except ValueError:
        return 0
    for low, high, code in GATE_BINS:
        if low <= num <= high:
            return code
    return 0
