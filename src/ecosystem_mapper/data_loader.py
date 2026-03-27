"""
数据加载模块 - data_loader.py
支持从 CSV/JSON/Excel 文件加载 HIS 转科记录
"""

from pathlib import Path
from typing import Dict, List, Optional

import pandas as pd


def load_transfer_data(file_path: str, column_mapping: Optional[Dict[str, str]] = None) -> pd.DataFrame:
    """
    从 CSV/JSON/Excel 文件加载转科记录

    Args:
        file_path: 数据文件路径
        column_mapping: 字段映射配置，如 {'patient_id': '患者ID', 'from_dept': '源科室'}

    Returns:
        标准化后的 DataFrame
    """
    path = Path(file_path)
    suffix = path.suffix.lower()

    if suffix == ".csv":
        df = pd.read_csv(file_path)
    elif suffix == ".json":
        df = pd.read_json(file_path)
    elif suffix in [".xlsx", ".xls", ".excel"]:
        df = pd.read_excel(file_path)
    else:
        raise ValueError(f"不支持的文件格式: {suffix}")

    if column_mapping:
        # column_mapping 是 {标准字段名: 实际列名}，需要反转用于重命名
        inverse_mapping = {v: k for k, v in column_mapping.items()}
        df = df.rename(columns=inverse_mapping)

    # 数据清洗
    df = _clean_data(df)

    return df


def _clean_data(df: pd.DataFrame) -> pd.DataFrame:
    """
    数据清洗：去重、缺失值处理、科室名称标准化
    """
    # 去除完全重复的行
    df = df.drop_duplicates()

    # 去除必要字段为空的行
    required_fields = ["patient_id", "from_dept", "to_dept", "transfer_time"]
    df = df.dropna(subset=required_fields)

    # 标准化科室名称（去除空格、统一格式）
    if "from_dept" in df.columns:
        df["from_dept"] = df["from_dept"].apply(standardize_department_name)
    if "to_dept" in df.columns:
        df["to_dept"] = df["to_dept"].apply(standardize_department_name)

    # 标准化日期格式
    if "transfer_time" in df.columns:
        df["transfer_time"] = pd.to_datetime(df["transfer_time"], errors="coerce")
        df = df.dropna(subset=["transfer_time"])

    return df


def standardize_department_name(dept_name: str) -> str:
    """
    科室名称标准化：去除空格、统一格式
    """
    if not isinstance(dept_name, str):
        return str(dept_name)
    # 去除首尾空格
    name = dept_name.strip()
    # 统一「内科」类格式（去除重复的科/室）
    return name


def validate_data(df: pd.DataFrame) -> bool:
    """
    验证数据：检查必要字段是否存在
    """
    required_fields = ["patient_id", "from_dept", "to_dept", "transfer_time"]
    for field in required_fields:
        if field not in df.columns:
            raise ValueError(f"缺少必要字段: {field}")
    return True


def filter_by_hospital(df: pd.DataFrame, hospital_id: Optional[str] = None) -> pd.DataFrame:
    """
    按院区过滤转科记录

    Args:
        df: 转科记录 DataFrame
        hospital_id: 院区 ID，如果为 None 则返回所有数据

    Returns:
        过滤后的 DataFrame
    """
    if hospital_id is None:
        return df

    if "hospital_id" not in df.columns:
        raise ValueError("数据中不包含 hospital_id 字段，无法按院区过滤")

    return df[df["hospital_id"] == hospital_id].copy()


def get_available_hospitals(df: pd.DataFrame) -> List[str]:
    """
    获取数据中所有可用的院区 ID 列表

    Args:
        df: 转科记录 DataFrame

    Returns:
        院区 ID 列表
    """
    if "hospital_id" not in df.columns:
        return []

    hospitals = df["hospital_id"].dropna().unique().tolist()
    return [str(h) for h in hospitals]
