# 机场运行效率分析与可视化系统

基于 Streamlit 构建的机场运行数据分析平台，涵盖航班统计、地面效能、停机位保障、航班管理与延误预警五大模块。

## 快速开始

```bash
pip install -r requirements.txt
streamlit run app.py
```

## 项目结构

```
airport-efficiency-system/
├── app.py                        # 主入口（首页概览）
├── pages/                        # 多页面模块
│   ├── 1_📈_航班统计分析.py
│   ├── 2_🛬_地面运行效能.py
│   ├── 3_🅿️_停机位与保障.py
│   ├── 4_📋_航班信息管理.py
│   └── 5_⚠️_延误风险预警.py
├── data/                         # 数据文件
│   ├── airport_data.csv
│   └── generate_data.py
├── models/                       # 模型文件（运行时生成）
├── utils/                        # 工具模块
│   ├── data_loader.py
│   ├── feature_engineering.py
│   ├── model_trainer.py
│   └── chart_helpers.py
└── requirements.txt
```

## 技术栈

- Python 3.9+ / Streamlit / Pandas / Plotly / Scikit-learn
