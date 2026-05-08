import pandas as pd
import numpy as np
from datetime import datetime, timedelta

# 设置随机种子，确保每次生成的数据一致
np.random.seed(42)

def generate_airport_data(rows=1000):
    data = []
    airlines = ["中国国航", "南方航空", "东方航空", "海南航空", "春秋航空", "厦门航空"]
    aircraft_types = ["A320", "A321", "B737", "B738", "B787", "A350"]
    flight_natures = ["国内", "国际"]
    runways = ["01", "02L", "02R", "03"]
    gates = [f"G{i}" for i in range(101, 151)]
    weather_conditions = ["晴", "多云", "阴", "小雨", "雷雨"]

    start_date = datetime(2024, 5, 1, 6, 0)

    for i in range(rows):
        # 1. 基础信息
        airline = np.random.choice(airlines)
        flight_no = f"{airline[:2]}{np.random.randint(1000, 9999)}"
        ac_type = np.random.choice(aircraft_types)
        nature = np.random.choice(flight_natures, p=[0.8, 0.2])
        
        # 2. 时间节点计算 (核心逻辑)
        sched_dep = start_date + timedelta(minutes=np.random.randint(0, 1440))
        # 模拟延误风险：20%的概率出现显著延误
        delay_min = np.random.exponential(15) if np.random.random() > 0.2 else np.random.randint(60, 180)
        act_dep = sched_dep + timedelta(minutes=int(delay_min))
        
        # 地面运行指标
        pushback_time = act_dep
        taxi_out_time = np.random.randint(10, 35) # 滑出时间
        takeoff_time = pushback_time + timedelta(minutes=taxi_out_time)
        
        # 3. 资源分配
        gate = np.random.choice(gates)
        runway = np.random.choice(runways)
        
        # 4. 保障节点分析 (涉及资源分布及地面服务流程)
        # 假设在起飞前完成以下流程
        boarding_start = pushback_time - timedelta(minutes=np.random.randint(40, 60))
        cleaning_end = boarding_start - timedelta(minutes=5)
        fueling_end = cleaning_end - timedelta(minutes=10)

        # 5. 风险预警特征
        weather = np.random.choice(weather_conditions, p=[0.5, 0.2, 0.15, 0.1, 0.05])
        atc_score = np.random.randint(1, 10) # 空管压力评分

        data.append([
            flight_no, airline, ac_type, nature,
            sched_dep, act_dep, int(delay_min),
            pushback_time, takeoff_time, taxi_out_time,
            runway, gate, 
            fueling_end, cleaning_end, boarding_start,
            weather, atc_score
        ])

    columns = [
        "航班号", "航空公司", "机型", "航班性质",
        "计划起飞", "实际起飞", "延误时长",
        "推开时间", "起飞时间", "滑出时长",
        "使用跑道", "停机位",
        "加油完成", "保洁完成", "开始登机",
        "天气状况", "空管压力指数"
    ]
    
    df = pd.DataFrame(data, columns=columns)
    df.to_csv("airport_data.csv", index=False, encoding="utf-8-sig")
    print("✅ 模拟数据 airport_data.csv 已生成！")

if __name__ == "__main__":
    generate_airport_data()