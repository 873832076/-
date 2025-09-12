# -*- coding: utf-8 -*-
"""
AHP (层次分析法) 算法实现
包含权重计算、一致性检验、最终权重合成等功能
"""

import numpy as np
from typing import List, Tuple, Dict, Optional
import math

class AHPAnalyzer:
    """AHP 层次分析法分析器"""
    
    # 随机一致性指标 RI (Random Index)
    RI_TABLE = {
        1: 0.00, 2: 0.00, 3: 0.58, 4: 0.90, 5: 1.12,
        6: 1.24, 7: 1.32, 8: 1.41, 9: 1.45, 10: 1.49
    }
    
    def __init__(self):
        self.criteria_matrix = None
        self.alternative_matrices = {}
        self.criteria_names = []
        self.alternative_names = []
        self.criteria_weights = None
        self.alternative_weights = {}
        self.final_weights = None
    
    def set_criteria(self, names: List[str], comparison_matrix: np.ndarray) -> bool:
        """
        设置准则层
        Args:
            names: 准则名称列表
            comparison_matrix: 准则层比较矩阵
        Returns:
            bool: 设置是否成功
        """
        if len(names) != comparison_matrix.shape[0] or comparison_matrix.shape[0] != comparison_matrix.shape[1]:
            return False
        
        self.criteria_names = names
        self.criteria_matrix = comparison_matrix
        self.criteria_weights = self.calculate_weights(comparison_matrix)
        return True
    
    def set_alternatives(self, names: List[str]) -> bool:
        """
        设置方案层
        Args:
            names: 方案名称列表
        Returns:
            bool: 设置是否成功
        """
        self.alternative_names = names
        return True
    
    def set_alternative_comparison(self, criterion_index: int, comparison_matrix: np.ndarray) -> bool:
        """
        设置某个准则下的方案比较矩阵
        Args:
            criterion_index: 准则索引
            comparison_matrix: 方案比较矩阵
        Returns:
            bool: 设置是否成功
        """
        if criterion_index < 0 or criterion_index >= len(self.criteria_names):
            return False
        
        if comparison_matrix.shape[0] != len(self.alternative_names) or \
           comparison_matrix.shape[1] != len(self.alternative_names):
            return False
        
        criterion_name = self.criteria_names[criterion_index]
        self.alternative_matrices[criterion_name] = comparison_matrix
        self.alternative_weights[criterion_name] = self.calculate_weights(comparison_matrix)
        return True
    
    def calculate_weights(self, matrix: np.ndarray) -> np.ndarray:
        """
        计算权重向量 (特征向量法)
        Args:
            matrix: 比较矩阵
        Returns:
            np.ndarray: 归一化权重向量
        """
        try:
            # 计算最大特征值对应的特征向量
            eigenvalues, eigenvectors = np.linalg.eig(matrix)
            max_index = np.argmax(eigenvalues.real)
            principal_eigenvector = eigenvectors[:, max_index].real
            
            # 归一化 (确保为正值)
            if np.sum(principal_eigenvector) < 0:
                principal_eigenvector = -principal_eigenvector
            
            weights = principal_eigenvector / np.sum(principal_eigenvector)
            return weights
        except:
            # 如果特征值计算失败，使用几何平均法
            n = matrix.shape[0]
            geometric_means = np.zeros(n)
            for i in range(n):
                product = np.prod(matrix[i, :])
                geometric_means[i] = np.power(product, 1.0/n)
            
            return geometric_means / np.sum(geometric_means)
    
    def calculate_consistency_ratio(self, matrix: np.ndarray) -> Tuple[float, float]:
        """
        计算一致性比率 CR
        Args:
            matrix: 比较矩阵
        Returns:
            Tuple[float, float]: (CI, CR)
        """
        n = matrix.shape[0]
        if n <= 2:
            return 0.0, 0.0
        
        try:
            # 计算最大特征值
            eigenvalues = np.linalg.eigvals(matrix)
            lambda_max = np.max(eigenvalues.real)
            
            # 计算一致性指标 CI
            CI = (lambda_max - n) / (n - 1)
            
            # 计算一致性比率 CR
            RI = self.RI_TABLE.get(n, 1.49)
            CR = CI / RI if RI > 0 else 0.0
            
            return CI, CR
        except:
            return float('inf'), float('inf')
    
    def calculate_final_weights(self) -> Optional[np.ndarray]:
        """
        计算最终权重 (合成权重)
        Returns:
            np.ndarray: 最终权重向量
        """
        if self.criteria_weights is None or not self.alternative_weights:
            return None
        
        n_alternatives = len(self.alternative_names)
        n_criteria = len(self.criteria_names)
        
        # 构造方案-准则权重矩阵
        weight_matrix = np.zeros((n_alternatives, n_criteria))
        
        for i, criterion_name in enumerate(self.criteria_names):
            if criterion_name in self.alternative_weights:
                weight_matrix[:, i] = self.alternative_weights[criterion_name]
        
        # 计算最终权重: W_final = W_alternatives × W_criteria
        self.final_weights = weight_matrix @ self.criteria_weights
        return self.final_weights
    
    def get_consistency_report(self) -> Dict:
        """
        获取一致性检验报告
        Returns:
            Dict: 包含各层一致性信息的字典
        """
        report = {
            'criteria_consistency': None,
            'alternatives_consistency': {},
            'overall_consistency': 'Unknown'
        }
        
        # 准则层一致性
        if self.criteria_matrix is not None:
            ci, cr = self.calculate_consistency_ratio(self.criteria_matrix)
            report['criteria_consistency'] = {
                'CI': ci,
                'CR': cr,
                'acceptable': cr < 0.1
            }
        
        # 方案层一致性
        all_acceptable = True
        for criterion_name, matrix in self.alternative_matrices.items():
            ci, cr = self.calculate_consistency_ratio(matrix)
            is_acceptable = cr < 0.1
            report['alternatives_consistency'][criterion_name] = {
                'CI': ci,
                'CR': cr,
                'acceptable': is_acceptable
            }
            if not is_acceptable:
                all_acceptable = False
        
        # 整体一致性
        if report['criteria_consistency'] and report['criteria_consistency']['acceptable'] and all_acceptable:
            report['overall_consistency'] = 'Acceptable'
        elif any([report['criteria_consistency'] and report['criteria_consistency']['acceptable'], 
                  any([v['acceptable'] for v in report['alternatives_consistency'].values()])]):
            report['overall_consistency'] = 'Partially Acceptable'
        else:
            report['overall_consistency'] = 'Not Acceptable'
        
        return report
    
    def get_ranking(self) -> List[Tuple[str, float]]:
        """
        获取方案排序结果
        Returns:
            List[Tuple[str, float]]: [(方案名, 权重), ...] 按权重降序排列
        """
        if self.final_weights is None:
            self.calculate_final_weights()
        
        if self.final_weights is None:
            return []
        
        ranking = []
        for i, name in enumerate(self.alternative_names):
            ranking.append((name, self.final_weights[i]))
        
        return sorted(ranking, key=lambda x: x[1], reverse=True)
    
    def get_analysis_summary(self) -> Dict:
        """
        获取完整的分析摘要
        Returns:
            Dict: 包含权重、排序、一致性等信息的摘要
        """
        summary = {
            'criteria_weights': None,
            'alternative_weights': {},
            'final_weights': None,
            'ranking': [],
            'consistency': self.get_consistency_report()
        }
        
        # 准则权重
        if self.criteria_weights is not None:
            summary['criteria_weights'] = {
                name: weight for name, weight in zip(self.criteria_names, self.criteria_weights)
            }
        
        # 方案权重 (各准则下)
        for criterion_name, weights in self.alternative_weights.items():
            summary['alternative_weights'][criterion_name] = {
                name: weight for name, weight in zip(self.alternative_names, weights)
            }
        
        # 最终权重
        if self.final_weights is not None:
            summary['final_weights'] = {
                name: weight for name, weight in zip(self.alternative_names, self.final_weights)
            }
        
        # 排序
        summary['ranking'] = self.get_ranking()
        
        return summary

def create_example_ahp() -> AHPAnalyzer:
    """创建一个AHP示例"""
    ahp = AHPAnalyzer()
    
    # 准则层: 安全性、可靠性、经济性
    criteria_names = ["安全性", "可靠性", "经济性"]
    criteria_matrix = np.array([
        [1.0, 2.0, 3.0],
        [0.5, 1.0, 2.0], 
        [1/3, 0.5, 1.0]
    ])
    
    ahp.set_criteria(criteria_names, criteria_matrix)
    
    # 方案层: 方案A、方案B、方案C
    alternative_names = ["方案A", "方案B", "方案C"]
    ahp.set_alternatives(alternative_names)
    
    # 安全性准则下的方案比较
    safety_matrix = np.array([
        [1.0, 1/2, 1/3],
        [2.0, 1.0, 1/2],
        [3.0, 2.0, 1.0]
    ])
    ahp.set_alternative_comparison(0, safety_matrix)
    
    # 可靠性准则下的方案比较
    reliability_matrix = np.array([
        [1.0, 3.0, 2.0],
        [1/3, 1.0, 1/2],
        [1/2, 2.0, 1.0]
    ])
    ahp.set_alternative_comparison(1, reliability_matrix)
    
    # 经济性准则下的方案比较
    economy_matrix = np.array([
        [1.0, 1/4, 1/2],
        [4.0, 1.0, 3.0],
        [2.0, 1/3, 1.0]
    ])
    ahp.set_alternative_comparison(2, economy_matrix)
    
    return ahp

if __name__ == "__main__":
    # 示例使用
    ahp = create_example_ahp()
    ahp.calculate_final_weights()
    
    summary = ahp.get_analysis_summary()
    
    print("=== AHP 层次分析法结果 ===")
    print("\n准则权重:")
    for name, weight in summary['criteria_weights'].items():
        print(f"  {name}: {weight:.4f}")
    
    print("\n各准则下的方案权重:")
    for criterion, weights in summary['alternative_weights'].items():
        print(f"\n  {criterion}:")
        for alt_name, weight in weights.items():
            print(f"    {alt_name}: {weight:.4f}")
    
    print("\n最终权重:")
    for name, weight in summary['final_weights'].items():
        print(f"  {name}: {weight:.4f}")
    
    print("\n排序结果:")
    for i, (name, weight) in enumerate(summary['ranking'], 1):
        print(f"  {i}. {name}: {weight:.4f}")
    
    print("\n一致性检验:")
    consistency = summary['consistency']
    if consistency['criteria_consistency']:
        cr = consistency['criteria_consistency']['CR']
        print(f"  准则层 CR: {cr:.4f} ({'通过' if cr < 0.1 else '不通过'})")
    
    for criterion, info in consistency['alternatives_consistency'].items():
        cr = info['CR']
        print(f"  {criterion} CR: {cr:.4f} ({'通过' if cr < 0.1 else '不通过'})")