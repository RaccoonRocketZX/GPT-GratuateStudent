"""
model_trainer — 模型训练与评估模块
实现 RandomForestClassifier + GradientBoostingClassifier 的训练、评估、持久化。
"""

import os
import time
import joblib
import numpy as np
import pandas as pd
from dataclasses import dataclass, field

from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.model_selection import train_test_split, GridSearchCV
from sklearn.metrics import (
    f1_score, roc_auc_score, precision_score, recall_score,
    confusion_matrix, roc_curve, classification_report,
)

from utils.feature_engineering import extract_features, extract_label

# 模型保存路径
_MODEL_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "models")
_MODEL_PATH = os.path.join(_MODEL_DIR, "delay_model.pkl")

# 参数网格
_RF_PARAM_GRID = {
    "n_estimators": [100, 200],
    "max_depth": [5, 10, None],
    "min_samples_split": [2, 5],
}

_GB_PARAM_GRID = {
    "n_estimators": [100, 200],
    "max_depth": [3, 5],
    "min_samples_split": [2, 5],
    "learning_rate": [0.05, 0.1],
}


@dataclass
class TrainResult:
    """训练结果封装。"""
    model_name: str = ""
    model: object = None
    f1: float = 0.0
    auc: float = 0.0
    precision: float = 0.0
    recall: float = 0.0
    confusion: np.ndarray = field(default_factory=lambda: np.zeros((2, 2)))
    fpr: np.ndarray = field(default_factory=lambda: np.array([]))
    tpr: np.ndarray = field(default_factory=lambda: np.array([]))
    feature_names: list = field(default_factory=list)
    feature_importances: np.ndarray = field(default_factory=lambda: np.array([]))
    train_time: float = 0.0
    report: str = ""
    y_test: np.ndarray = field(default_factory=lambda: np.array([]))
    y_pred: np.ndarray = field(default_factory=lambda: np.array([]))
    y_proba: np.ndarray = field(default_factory=lambda: np.array([]))


def train_model(df: pd.DataFrame, algorithm: str = "RandomForest") -> TrainResult:
    """训练延误预测模型。

    Args:
        df: 包含原始字段的完整 DataFrame。
        algorithm: 算法选择 — "RandomForest" 或 "GradientBoosting"。

    Returns:
        TrainResult 对象，包含模型、指标、可视化数据。
    """
    result = TrainResult(model_name=algorithm)
    start = time.time()

    # 特征与标签
    X = extract_features(df)
    y = extract_label(df)
    result.feature_names = X.columns.tolist()

    # 数据切分
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, stratify=y, random_state=42
    )

    # 选择算法与参数网格
    if algorithm == "GradientBoosting":
        base_model = GradientBoostingClassifier(random_state=42)
        param_grid = _GB_PARAM_GRID
    else:
        base_model = RandomForestClassifier(random_state=42, class_weight="balanced")
        param_grid = _RF_PARAM_GRID

    # GridSearchCV
    grid = GridSearchCV(
        base_model, param_grid, cv=3, scoring="f1_macro",
        n_jobs=-1, refit=True,
    )
    grid.fit(X_train, y_train)
    best_model = grid.best_estimator_

    # 预测
    y_pred = best_model.predict(X_test)
    y_proba = best_model.predict_proba(X_test)[:, 1]

    # 评估指标
    result.model = best_model
    result.f1 = f1_score(y_test, y_pred, average="macro")
    result.auc = roc_auc_score(y_test, y_proba)
    result.precision = precision_score(y_test, y_pred, zero_division=0)
    result.recall = recall_score(y_test, y_pred, zero_division=0)
    result.confusion = confusion_matrix(y_test, y_pred)
    result.fpr, result.tpr, _ = roc_curve(y_test, y_proba)
    result.feature_importances = best_model.feature_importances_
    result.train_time = time.time() - start
    result.report = classification_report(y_test, y_pred, target_names=["正常", "延误"])
    result.y_test = np.array(y_test)
    result.y_pred = y_pred
    result.y_proba = y_proba

    # 持久化模型
    os.makedirs(_MODEL_DIR, exist_ok=True)
    joblib.dump(best_model, _MODEL_PATH)

    return result


def load_trained_model():
    """加载已训练的模型。

    Returns:
        模型对象，若文件不存在返回 None。
    """
    if os.path.exists(_MODEL_PATH):
        return joblib.load(_MODEL_PATH)
    return None


def predict_delay_proba(model, df: pd.DataFrame) -> np.ndarray:
    """对航班数据进行延误概率预测。

    Args:
        model: 已训练的分类器。
        df: 包含原始字段的 DataFrame。

    Returns:
        延误概率数组（正样本概率）。
    """
    X = extract_features(df)
    # 确保特征列与训练时一致（处理可能缺失的 One-Hot 列）
    train_cols = model.feature_names_in_ if hasattr(model, "feature_names_in_") else X.columns
    for col in train_cols:
        if col not in X.columns:
            X[col] = 0
    X = X[train_cols]
    return model.predict_proba(X)[:, 1]
