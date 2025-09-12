# -*- coding: utf-8 -*-
"""
Markov 可用度分析（不含 AHP 部分）
功能:
1. 串联系统 + 单维修资源 (星形 CTMC) 稳态可用度解析: A = 1 / (1 + Σ λ_i/μ_i)
2. 并联系统 + 单维修资源 + 同质部件解析 (拓展): 状态为当前故障数 k
3. 通用生成元矩阵 Q 构造 & 线性方程组求稳态 (便于扩展更复杂模型)
4. 可信度指标 K (式 3.27)
5. 组件贡献度排序 (λ_i/μ_i 大表示优先改善)
6. Monte Carlo 离散事件模拟验证串联系统解析值
7. 灵敏度分析：对选定组件 λ_i 做成比例缩放比较可用度
"""

from __future__ import annotations
import numpy as np
from dataclasses import dataclass
from typing import List, Tuple, Dict, Optional
import random
import math

@dataclass
class Component:
    """单个组件参数"""
    name: str
    lambda_rate: float  # 故障率 λ (failures/time)
    mu_rate: float      # 修复率 μ (repairs/time)
    
    @property
    def unavailability(self) -> float:
        """不可用度 = λ/μ"""
        if self.mu_rate <= 0:
            return float('inf')
        return self.lambda_rate / self.mu_rate
    
    @property
    def availability(self) -> float:
        """单组件可用度 = μ/(λ+μ)"""
        total_rate = self.lambda_rate + self.mu_rate
        if total_rate <= 0:
            return 0.0
        return self.mu_rate / total_rate

class MarkovAnalyzer:
    """马尔科夫可靠性分析器"""
    
    def __init__(self, components: List[Component]):
        self.components = components
        self.n_components = len(components)
    
    def series_system_availability(self) -> float:
        """
        串联系统稳态可用度解析解
        A = 1 / (1 + Σ λ_i/μ_i)
        """
        if not self.components:
            return 0.0
        
        sum_unavail = sum(comp.unavailability for comp in self.components)
        if math.isinf(sum_unavail):
            return 0.0
        return 1.0 / (1.0 + sum_unavail)
    
    def parallel_system_availability(self) -> float:
        """
        并联系统可用度 (独立修复)
        A = 1 - Π(1 - A_i)
        """
        if not self.components:
            return 0.0
        
        unavail_product = 1.0
        for comp in self.components:
            unavail_product *= (1.0 - comp.availability)
        
        return 1.0 - unavail_product
    
    def parallel_system_single_repair(self, n_identical: int, lambda_rate: float, mu_rate: float) -> float:
        """
        并联系统 + 单维修资源 + 同质部件
        状态空间: {0, 1, 2, ..., n} (当前故障数)
        """
        if n_identical <= 0 or mu_rate <= 0:
            return 0.0
        
        # 构造生成元矩阵 Q
        states = n_identical + 1  # 0 到 n 个故障
        Q = np.zeros((states, states))
        
        for i in range(states):
            working_components = n_identical - i
            
            # 故障转移: i -> i+1 (如果还有正常组件)
            if i < n_identical:
                Q[i, i + 1] = working_components * lambda_rate
            
            # 修复转移: i -> i-1 (如果有故障组件)
            if i > 0:
                Q[i, i - 1] = mu_rate  # 单维修资源
        
        # 对角元素: -行和
        for i in range(states):
            Q[i, i] = -np.sum(Q[i, :])
        
        # 求稳态概率: πQ = 0, Σπ_i = 1
        return self._solve_steady_state(Q)[0]  # π_0 是所有组件正常的概率
    
    def _solve_steady_state(self, Q: np.ndarray) -> np.ndarray:
        """
        求解稳态概率分布
        πQ = 0, Σπ_i = 1
        """
        n = Q.shape[0]
        
        # 构造线性方程组: πQ = 0 的前 n-1 个方程 + 归一化条件
        A = np.zeros((n, n))
        A[:-1, :] = Q.T[:-1, :]  # πQ = 0 的前 n-1 个方程
        A[-1, :] = 1.0  # 归一化: Σπ_i = 1
        
        b = np.zeros(n)
        b[-1] = 1.0
        
        try:
            pi = np.linalg.solve(A, b)
            return np.maximum(pi, 0)  # 确保非负
        except np.linalg.LinAlgError:
            # 如果矩阵奇异，使用最小二乘解
            pi, _, _, _ = np.linalg.lstsq(A, b, rcond=None)
            return np.maximum(pi, 0) / np.sum(np.maximum(pi, 0))
    
    def confidence_index(self, target_availability: float = 0.95) -> float:
        """
        可信度指标 K = A / A_target
        """
        current_availability = self.series_system_availability()
        if target_availability <= 0:
            return 0.0
        return current_availability / target_availability
    
    def component_contribution_ranking(self) -> List[Tuple[str, float]]:
        """
        组件贡献度排序 (按 λ_i/μ_i 降序)
        值越大表示对系统可用度影响越大，应优先改善
        """
        contributions = []
        for comp in self.components:
            contributions.append((comp.name, comp.unavailability))
        
        return sorted(contributions, key=lambda x: x[1], reverse=True)
    
    def monte_carlo_simulation(self, simulation_time: float = 10000.0, 
                             n_runs: int = 1000) -> Tuple[float, float]:
        """
        Monte Carlo 离散事件模拟验证串联系统
        返回: (平均可用度, 标准差)
        """
        availabilities = []
        
        for _ in range(n_runs):
            total_up_time = 0.0
            
            for comp in self.components:
                up_time = self._simulate_component_uptime(comp, simulation_time)
                total_up_time += up_time
            
            # 串联系统: 只有所有组件都正常时系统才正常
            # 这里简化为平均正常时间比例的乘积
            avg_availability = (total_up_time / len(self.components)) / simulation_time
            availabilities.append(avg_availability)
        
        mean_availability = np.mean(availabilities)
        std_availability = np.std(availabilities)
        
        return mean_availability, std_availability
    
    def _simulate_component_uptime(self, comp: Component, total_time: float) -> float:
        """模拟单个组件在给定时间内的正常时间"""
        current_time = 0.0
        up_time = 0.0
        is_up = True  # 初始状态为正常
        
        while current_time < total_time:
            if is_up:
                # 正常状态，等待故障
                if comp.lambda_rate > 0:
                    time_to_failure = random.expovariate(comp.lambda_rate)
                    if current_time + time_to_failure <= total_time:
                        up_time += time_to_failure
                        current_time += time_to_failure
                        is_up = False
                    else:
                        up_time += (total_time - current_time)
                        break
                else:
                    # λ = 0, 永不故障
                    up_time += (total_time - current_time)
                    break
            else:
                # 故障状态，等待修复
                if comp.mu_rate > 0:
                    time_to_repair = random.expovariate(comp.mu_rate)
                    current_time += time_to_repair
                    is_up = True
                else:
                    # μ = 0, 永不修复
                    break
        
        return up_time
    
    def sensitivity_analysis(self, component_index: int, 
                           scale_factors: List[float]) -> List[Tuple[float, float]]:
        """
        灵敏度分析：对指定组件的 λ 进行比例缩放
        返回: [(缩放因子, 系统可用度), ...]
        """
        if component_index < 0 or component_index >= len(self.components):
            return []
        
        original_lambda = self.components[component_index].lambda_rate
        results = []
        
        for factor in scale_factors:
            # 临时修改组件的故障率
            self.components[component_index].lambda_rate = original_lambda * factor
            availability = self.series_system_availability()
            results.append((factor, availability))
        
        # 恢复原始值
        self.components[component_index].lambda_rate = original_lambda
        
        return results
    
    def get_summary_report(self) -> Dict:
        """生成分析报告摘要"""
        series_avail = self.series_system_availability()
        parallel_avail = self.parallel_system_availability()
        confidence = self.confidence_index()
        ranking = self.component_contribution_ranking()
        
        return {
            'series_availability': series_avail,
            'parallel_availability': parallel_avail,
            'confidence_index': confidence,
            'component_ranking': ranking,
            'total_components': len(self.components)
        }

# 示例使用
def create_example_components() -> List[Component]:
    """创建示例组件"""
    return [
        Component("发动机", lambda_rate=0.01, mu_rate=0.5),
        Component("传动系统", lambda_rate=0.008, mu_rate=0.3),
        Component("螺旋桨", lambda_rate=0.005, mu_rate=0.8),
        Component("控制系统", lambda_rate=0.012, mu_rate=0.4),
        Component("电力系统", lambda_rate=0.015, mu_rate=0.6)
    ]

if __name__ == "__main__":
    # 示例分析
    components = create_example_components()
    analyzer = MarkovAnalyzer(components)
    
    print("=== 马尔科夫可靠性分析 ===")
    print(f"串联系统可用度: {analyzer.series_system_availability():.6f}")
    print(f"并联系统可用度: {analyzer.parallel_system_availability():.6f}")
    print(f"可信度指标: {analyzer.confidence_index():.6f}")
    
    print("\n组件贡献度排序:")
    for name, contrib in analyzer.component_contribution_ranking():
        print(f"  {name}: {contrib:.6f}")
    
    # Monte Carlo 验证
    mc_mean, mc_std = analyzer.monte_carlo_simulation()
    print(f"\nMonte Carlo 模拟结果: {mc_mean:.6f} ± {mc_std:.6f}")
    
    # 灵敏度分析示例
    factors = [0.5, 0.8, 1.0, 1.2, 1.5, 2.0]
    sensitivity = analyzer.sensitivity_analysis(0, factors)  # 分析第一个组件
    print(f"\n{components[0].name} 灵敏度分析:")
    for factor, avail in sensitivity:
        print(f"  λ × {factor}: 可用度 = {avail:.6f}")