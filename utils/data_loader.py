"""
DataLoader — 数据加载抽象层
MVP 基于 CSV 读写，预留数据库/API 扩展接口。
"""

import os
import pandas as pd
import streamlit as st

# 数据文件的默认路径（相对于项目根目录）
_DEFAULT_CSV = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "airport_data.csv")

# 时间类型字段列表
_DATETIME_COLS = ["计划起飞", "实际起飞", "推开时间", "起飞时间", "加油完成", "保洁完成", "开始登机"]


class DataLoader:
    """数据加载抽象层 — MVP 基于 CSV，预留数据库/API 扩展。"""

    def __init__(self, csv_path: str = _DEFAULT_CSV):
        """初始化 DataLoader。

        Args:
            csv_path: CSV 数据文件的绝对路径。
        """
        self.csv_path = csv_path

    # ------------------------------------------------------------------
    # 读取
    # ------------------------------------------------------------------

    @st.cache_data(ttl=60)
    def load(_self) -> pd.DataFrame:
        """加载全量数据并进行基础清洗。

        Returns:
            清洗后的 DataFrame（时间已解析、延误负值已修正、派生字段已添加）。
        """
        df = pd.read_csv(_self.csv_path, encoding="utf-8-sig")

        # 解析时间字段
        for col in _DATETIME_COLS:
            if col in df.columns:
                df[col] = pd.to_datetime(df[col], errors="coerce")

        # 延误负值修正
        if "延误时长" in df.columns:
            neg_mask = df["延误时长"] < 0
            if neg_mask.any():
                df.loc[neg_mask, "延误时长"] = 0

        # 添加派生字段
        df = _self._add_derived_fields(df)
        return df

    # ------------------------------------------------------------------
    # 写入（CRUD）
    # ------------------------------------------------------------------

    def save(self, df: pd.DataFrame) -> None:
        """将 DataFrame 写回 CSV（覆盖）。

        Args:
            df: 要写回的完整 DataFrame。
        """
        df.to_csv(self.csv_path, index=False, encoding="utf-8-sig")
        # 清除缓存以确保下次加载获取最新数据
        self.load.clear()

    def add_record(self, record: dict) -> pd.DataFrame:
        """新增一条航班记录。

        Args:
            record: 字段名 → 值的字典。

        Returns:
            新增后的完整 DataFrame。
        """
        df = self.load()
        new_row = pd.DataFrame([record])
        # 解析时间字段
        for col in _DATETIME_COLS:
            if col in new_row.columns:
                new_row[col] = pd.to_datetime(new_row[col], errors="coerce")
        df = pd.concat([df, new_row], ignore_index=True)
        df = self._add_derived_fields(df)
        self.save(df)
        return df

    def update_record(self, index: int, updates: dict) -> pd.DataFrame:
        """更新指定索引的航班记录。

        Args:
            index: 行索引。
            updates: 要更新的字段名 → 值字典。

        Returns:
            更新后的完整 DataFrame。
        """
        df = self.load()
        for col, val in updates.items():
            if col in _DATETIME_COLS:
                val = pd.to_datetime(val, errors="coerce")
            df.at[index, col] = val
        df = self._add_derived_fields(df)
        self.save(df)
        return df

    def delete_record(self, index: int) -> pd.DataFrame:
        """删除指定索引的航班记录。

        Args:
            index: 行索引。

        Returns:
            删除后的完整 DataFrame。
        """
        df = self.load()
        df = df.drop(index=index).reset_index(drop=True)
        self.save(df)
        return df

    # ------------------------------------------------------------------
    # 派生字段
    # ------------------------------------------------------------------

    @staticmethod
    def _add_derived_fields(df: pd.DataFrame) -> pd.DataFrame:
        """添加 PRD §2.3 定义的派生字段。

        Args:
            df: 原始 DataFrame。

        Returns:
            添加派生字段后的 DataFrame。
        """
        if "延误时长" in df.columns:
            df["是否延误"] = (df["延误时长"] >= 30).astype(int)

        if "计划起飞" in df.columns and pd.api.types.is_datetime64_any_dtype(df["计划起飞"]):
            df["计划起飞小时"] = df["计划起飞"].dt.hour
            df["计划起飞时段"] = df["计划起飞小时"].apply(_hour_to_period)

        # 保障节点间隔（分钟）
        for src_a, src_b, target in [
            ("加油完成", "保洁完成", "加油_保洁间隔"),
            ("保洁完成", "开始登机", "保洁_登机间隔"),
            ("开始登机", "推开时间", "登机_推开间隔"),
            ("加油完成", "推开时间", "保障总时长"),
        ]:
            if src_a in df.columns and src_b in df.columns:
                df[target] = (df[src_b] - df[src_a]).dt.total_seconds() / 60

        return df

    # ------------------------------------------------------------------
    # 数据质量检查
    # ------------------------------------------------------------------

    @staticmethod
    def check_quality(df: pd.DataFrame) -> list[str]:
        """执行数据质量检查，返回警告信息列表。

        Args:
            df: 待检查的 DataFrame。

        Returns:
            警告信息字符串列表（无问题时为空列表）。
        """
        warnings = []
        missing = df.isnull().sum()
        missing_cols = missing[missing > 0]
        if not missing_cols.empty:
            detail = ", ".join(f"{c}({n})" for c, n in missing_cols.items())
            warnings.append(f"存在缺失值：{detail}")
        return warnings


def _hour_to_period(hour: int) -> str:
    """将小时转为时段标签。

    Args:
        hour: 0-23 的整数。

    Returns:
        时段字符串：早/午/晚/凌。
    """
    if 6 <= hour < 12:
        return "早"
    elif 12 <= hour < 18:
        return "午"
    elif 18 <= hour < 24:
        return "晚"
    else:
        return "凌"
