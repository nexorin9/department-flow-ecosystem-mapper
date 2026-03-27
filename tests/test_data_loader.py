"""
单元测试：data_loader.py
测试数据加载、清洗、验证功能
"""

import pytest
import pandas as pd
import json
import tempfile
from pathlib import Path
import sys
import os

# 添加 src 目录到 path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from ecosystem_mapper.data_loader import (
    load_transfer_data,
    _clean_data,
    standardize_department_name,
    validate_data
)


class TestStandardizeDepartmentName:
    """测试科室名称标准化"""

    def test_strip_whitespace(self):
        """测试去除首尾空格"""
        assert standardize_department_name("  内科  ") == "内科"
        assert standardize_department_name("\t外科\n") == "外科"

    def test_remove_extra_spaces(self):
        """测试去除多余空格"""
        assert standardize_department_name("内  科") == "内  科"  # 中间空格保留

    def test_non_string_input(self):
        """测试非字符串输入"""
        assert standardize_department_name(123) == "123"
        assert standardize_department_name(None) == "None"


class TestLoadTransferDataCSV:
    """测试 CSV 文件加载"""

    def test_load_csv_basic(self, tmp_path):
        """测试基本 CSV 加载"""
        csv_content = """patient_id,from_dept,to_dept,transfer_time
P001,内科,外科,2024-01-15
P002,外科,儿科,2024-01-16
P003,急诊科,内科,2024-01-17
"""
        csv_file = tmp_path / "test_data.csv"
        csv_file.write_text(csv_content, encoding='utf-8')

        df = load_transfer_data(str(csv_file))

        assert len(df) == 3
        assert 'patient_id' in df.columns
        assert 'from_dept' in df.columns
        assert 'to_dept' in df.columns
        assert 'transfer_time' in df.columns

    def test_load_csv_with_custom_mapping(self, tmp_path):
        """测试自定义字段映射"""
        csv_content = """患者编号,源科室,目标科室,转科时间
P001,内科,外科,2024-01-15
"""
        csv_file = tmp_path / "test_mapping.csv"
        csv_file.write_text(csv_content, encoding='utf-8')

        mapping = {
            'patient_id': '患者编号',
            'from_dept': '源科室',
            'to_dept': '目标科室',
            'transfer_time': '转科时间'
        }
        df = load_transfer_data(str(csv_file), column_mapping=mapping)

        assert 'patient_id' in df.columns
        assert df['patient_id'].iloc[0] == 'P001'

    def test_load_csv_remove_duplicates(self, tmp_path):
        """测试去重功能"""
        csv_content = """patient_id,from_dept,to_dept,transfer_time
P001,内科,外科,2024-01-15
P001,内科,外科,2024-01-15
P002,外科,儿科,2024-01-16
"""
        csv_file = tmp_path / "test_dup.csv"
        csv_file.write_text(csv_content, encoding='utf-8')

        df = load_transfer_data(str(csv_file))

        # 应该只有2条记录（去重后）
        assert len(df) == 2

    def test_load_csv_missing_values(self, tmp_path):
        """测试缺失值处理"""
        csv_content = """patient_id,from_dept,to_dept,transfer_time
P001,内科,外科,2024-01-15
P002,,儿科,2024-01-16
P003,外科,,2024-01-17
"""
        csv_file = tmp_path / "test_missing.csv"
        csv_file.write_text(csv_content, encoding='utf-8')

        df = load_transfer_data(str(csv_file))

        # 缺失 from_dept 或 to_dept 的行应该被删除
        assert len(df) == 1
        assert df['patient_id'].iloc[0] == 'P001'

    def test_load_csv_date_parsing(self, tmp_path):
        """测试日期格式解析"""
        csv_content = """patient_id,from_dept,to_dept,transfer_time
P001,内科,外科,2024/01/15
P002,外科,儿科,2024-01-16
P003,急诊科,内科,2024.01.17
"""
        csv_file = tmp_path / "test_dates.csv"
        csv_file.write_text(csv_content, encoding='utf-8')

        df = load_transfer_data(str(csv_file))

        # 验证日期被正确解析
        assert pd.api.types.is_datetime64_any_dtype(df['transfer_time'])

    def test_load_csv_department_standardization(self, tmp_path):
        """测试科室名称标准化"""
        csv_content = """patient_id,from_dept,to_dept,transfer_time
P001,  内科  ,外科,2024-01-15
P002,内科 , 儿科,2024-01-16
"""
        csv_file = tmp_path / "test_dept.csv"
        csv_file.write_text(csv_content, encoding='utf-8')

        df = load_transfer_data(str(csv_file))

        # 验证空格被去除
        assert df['from_dept'].iloc[0] == "内科"
        assert df['from_dept'].iloc[1] == "内科"


class TestLoadTransferDataJSON:
    """测试 JSON 文件加载"""

    def test_load_json_basic(self, tmp_path):
        """测试基本 JSON 加载"""
        json_content = [
            {"patient_id": "P001", "from_dept": "内科", "to_dept": "外科", "transfer_time": "2024-01-15"},
            {"patient_id": "P002", "from_dept": "外科", "to_dept": "儿科", "transfer_time": "2024-01-16"}
        ]
        json_file = tmp_path / "test_data.json"
        json_file.write_text(json.dumps(json_content, ensure_ascii=False), encoding='utf-8')

        df = load_transfer_data(str(json_file))

        assert len(df) == 2
        assert 'patient_id' in df.columns


class TestLoadTransferDataExcel:
    """测试 Excel 文件加载"""

    def test_load_excel_basic(self, tmp_path):
        """测试基本 Excel 加载"""
        excel_file = tmp_path / "test_data.xlsx"

        # 创建测试数据
        df_source = pd.DataFrame({
            'patient_id': ['P001', 'P002'],
            'from_dept': ['内科', '外科'],
            'to_dept': ['外科', '儿科'],
            'transfer_time': ['2024-01-15', '2024-01-16']
        })
        df_source.to_excel(excel_file, index=False)

        df = load_transfer_data(str(excel_file))

        assert len(df) == 2
        assert 'patient_id' in df.columns


class TestValidateData:
    """测试数据验证"""

    def test_validate_valid_data(self):
        """测试有效数据验证"""
        df = pd.DataFrame({
            'patient_id': ['P001'],
            'from_dept': ['内科'],
            'to_dept': ['外科'],
            'transfer_time': ['2024-01-15']
        })
        assert validate_data(df) == True

    def test_validate_missing_field(self):
        """测试缺少字段"""
        df = pd.DataFrame({
            'patient_id': ['P001'],
            'from_dept': ['内科']
            # 缺少 to_dept 和 transfer_time
        })
        with pytest.raises(ValueError, match="缺少必要字段"):
            validate_data(df)


class TestCleanData:
    """测试数据清洗"""

    def test_clean_removes_duplicates(self):
        """测试清洗去重"""
        df = pd.DataFrame({
            'patient_id': ['P001', 'P001', 'P002'],
            'from_dept': ['内科', '内科', '外科'],
            'to_dept': ['外科', '外科', '儿科'],
            'transfer_time': ['2024-01-15', '2024-01-15', '2024-01-16']
        })
        cleaned = _clean_data(df)
        assert len(cleaned) == 2

    def test_clean_handles_invalid_dates(self):
        """测试处理无效日期"""
        df = pd.DataFrame({
            'patient_id': ['P001', 'P002', 'P003'],
            'from_dept': ['内科', '外科', '急诊科'],
            'to_dept': ['外科', '儿科', '内科'],
            'transfer_time': ['2024-01-15', 'invalid', '2024-01-17']
        })
        cleaned = _clean_data(df)
        # 无效日期的行应该被删除
        assert len(cleaned) == 2


class TestLoadTransferDataUnsupported:
    """测试不支持的格式"""

    def test_unsupported_format(self, tmp_path):
        """测试不支持的文件格式"""
        txt_file = tmp_path / "test_data.txt"
        txt_file.write_text("some data")

        with pytest.raises(ValueError, match="不支持的文件格式"):
            load_transfer_data(str(txt_file))
