# -*- coding: utf-8 -*-
"""
Main window for the reliability analysis application.
Contains AHP and Markov analysis tabs with proper UI layout.
"""

import sys
import numpy as np
from PyQt5.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
                            QTabWidget, QGroupBox, QLabel, QLineEdit, QPushButton,
                            QTableWidget, QTableWidgetItem, QTextEdit, QSplitter,
                            QSpinBox, QDoubleSpinBox, QComboBox, QMessageBox,
                            QGridLayout, QScrollArea, QFrame)
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QFont
import matplotlib.pyplot as plt
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
import matplotlib
import os

# Set matplotlib backend based on environment
if os.environ.get('QT_QPA_PLATFORM') == 'offscreen':
    matplotlib.use('Agg')
else:
    matplotlib.use('Qt5Agg')

from ahp import AHPAnalyzer, create_example_ahp
from markov import MarkovAnalyzer, Component, create_example_components

class MplCanvas(FigureCanvas):
    """Matplotlib canvas widget"""
    
    def __init__(self, parent=None, width=6, height=4, dpi=100):
        self.fig = Figure(figsize=(width, height), dpi=dpi, facecolor='white')
        self.axes = self.fig.add_subplot(111)
        super(MplCanvas, self).__init__(self.fig)
        self.setParent(parent)
        
    def clear_plot(self):
        """Clear the plot"""
        self.axes.clear()
        self.draw()

class AhpTab(QWidget):
    """AHP Analysis Tab"""
    
    def __init__(self):
        super().__init__()
        self.ahp_analyzer = AHPAnalyzer()
        self.init_ui()
        
    def init_ui(self):
        """Initialize AHP tab UI"""
        layout = QHBoxLayout()
        
        # Left panel for controls
        left_panel = QWidget()
        left_layout = QVBoxLayout()
        
        # Criteria setup group
        criteria_group = QGroupBox("准则层设置")
        criteria_layout = QVBoxLayout()
        
        # Criteria input
        self.criteria_input = QLineEdit("安全性,可靠性,经济性")
        criteria_layout.addWidget(QLabel("准则名称 (用逗号分隔):"))
        criteria_layout.addWidget(self.criteria_input)
        
        # Criteria matrix table
        self.criteria_table = QTableWidget(3, 3)
        self.criteria_table.setHorizontalHeaderLabels(["准则1", "准则2", "准则3"])
        self.criteria_table.setVerticalHeaderLabels(["准则1", "准则2", "准则3"])
        self.criteria_table.setMaximumHeight(150)
        criteria_layout.addWidget(QLabel("准则比较矩阵:"))
        criteria_layout.addWidget(self.criteria_table)
        
        criteria_group.setLayout(criteria_layout)
        left_layout.addWidget(criteria_group)
        
        # Alternatives setup group
        alternatives_group = QGroupBox("方案层设置")
        alt_layout = QVBoxLayout()
        
        self.alternatives_input = QLineEdit("方案A,方案B,方案C")
        alt_layout.addWidget(QLabel("方案名称 (用逗号分隔):"))
        alt_layout.addWidget(self.alternatives_input)
        
        # Current criterion selection
        self.criterion_combo = QComboBox()
        alt_layout.addWidget(QLabel("当前准则:"))
        alt_layout.addWidget(self.criterion_combo)
        
        # Alternative matrix table
        self.alternative_table = QTableWidget(3, 3)
        self.alternative_table.setHorizontalHeaderLabels(["方案1", "方案2", "方案3"])
        self.alternative_table.setVerticalHeaderLabels(["方案1", "方案2", "方案3"])
        self.alternative_table.setMaximumHeight(150)
        alt_layout.addWidget(QLabel("方案比较矩阵:"))
        alt_layout.addWidget(self.alternative_table)
        
        alternatives_group.setLayout(alt_layout)
        left_layout.addWidget(alternatives_group)
        
        # Control buttons
        button_layout = QHBoxLayout()
        self.fill_example_btn = QPushButton("填充示例")
        self.calculate_btn = QPushButton("计算权重")
        button_layout.addWidget(self.fill_example_btn)
        button_layout.addWidget(self.calculate_btn)
        left_layout.addLayout(button_layout)
        
        # Results text area
        self.results_text = QTextEdit()
        self.results_text.setMaximumHeight(200)
        left_layout.addWidget(QLabel("计算结果:"))
        left_layout.addWidget(self.results_text)
        
        left_panel.setLayout(left_layout)
        left_panel.setMaximumWidth(400)
        
        # Right panel for chart
        right_panel = QWidget()
        right_layout = QVBoxLayout()
        
        chart_group = QGroupBox("权重可视化")
        chart_layout = QVBoxLayout()
        
        self.ahp_canvas = MplCanvas(parent=self, width=6, height=5)
        chart_layout.addWidget(self.ahp_canvas)
        
        chart_group.setLayout(chart_layout)
        right_layout.addWidget(chart_group)
        
        right_panel.setLayout(right_layout)
        
        # Add panels to splitter
        splitter = QSplitter(Qt.Horizontal)
        splitter.addWidget(left_panel)
        splitter.addWidget(right_panel)
        splitter.setSizes([400, 600])  # Adjust sizes: left smaller, right larger
        
        layout.addWidget(splitter)
        self.setLayout(layout)
        
        # Connect signals
        self.fill_example_btn.clicked.connect(self.fill_example)
        self.calculate_btn.clicked.connect(self.calculate_weights)
        self.criterion_combo.currentTextChanged.connect(self.on_criterion_changed)
        
        # Initialize with example data
        self.fill_example()
        
    def fill_example(self):
        """Fill example data"""
        try:
            # Create example AHP
            ahp_example = create_example_ahp()
            
            # Set criteria
            criteria_names = ["安全性", "可靠性", "经济性"]
            self.criteria_input.setText(",".join(criteria_names))
            self.update_criteria_table(criteria_names)
            
            # Fill criteria matrix
            criteria_matrix = np.array([
                [1.0, 2.0, 3.0],
                [0.5, 1.0, 2.0],
                [1/3, 0.5, 1.0]
            ])
            
            for i in range(3):
                for j in range(3):
                    item = QTableWidgetItem(str(criteria_matrix[i, j]))
                    self.criteria_table.setItem(i, j, item)
            
            # Set alternatives
            alt_names = ["方案A", "方案B", "方案C"]
            self.alternatives_input.setText(",".join(alt_names))
            self.update_alternatives_table(alt_names)
            
            # Update criterion combo
            self.criterion_combo.clear()
            self.criterion_combo.addItems(criteria_names)
            
            # Store matrices for each criterion
            self.alt_matrices = {
                "安全性": np.array([
                    [1.0, 1/2, 1/3],
                    [2.0, 1.0, 1/2],
                    [3.0, 2.0, 1.0]
                ]),
                "可靠性": np.array([
                    [1.0, 3.0, 2.0],
                    [1/3, 1.0, 1/2],
                    [1/2, 2.0, 1.0]
                ]),
                "经济性": np.array([
                    [1.0, 1/4, 1/2],
                    [4.0, 1.0, 3.0],
                    [2.0, 1/3, 1.0]
                ])
            }
            
            # Show first criterion matrix
            self.on_criterion_changed("安全性")
            
        except Exception as e:
            QMessageBox.warning(self, "错误", f"填充示例数据时出错: {str(e)}")
    
    def update_criteria_table(self, criteria_names):
        """Update criteria table"""
        n = len(criteria_names)
        self.criteria_table.setRowCount(n)
        self.criteria_table.setColumnCount(n)
        self.criteria_table.setHorizontalHeaderLabels(criteria_names)
        self.criteria_table.setVerticalHeaderLabels(criteria_names)
        
    def update_alternatives_table(self, alt_names):
        """Update alternatives table"""
        n = len(alt_names)
        self.alternative_table.setRowCount(n)
        self.alternative_table.setColumnCount(n)
        self.alternative_table.setHorizontalHeaderLabels(alt_names)
        self.alternative_table.setVerticalHeaderLabels(alt_names)
    
    def on_criterion_changed(self, criterion_name):
        """Handle criterion selection change"""
        if hasattr(self, 'alt_matrices') and criterion_name in self.alt_matrices:
            matrix = self.alt_matrices[criterion_name]
            n = matrix.shape[0]
            
            for i in range(n):
                for j in range(n):
                    item = QTableWidgetItem(str(matrix[i, j]))
                    self.alternative_table.setItem(i, j, item)
    
    def calculate_weights(self):
        """Calculate AHP weights"""
        try:
            # Parse criteria names
            criteria_text = self.criteria_input.text().strip()
            if not criteria_text:
                QMessageBox.warning(self, "错误", "请输入准则名称")
                return
                
            criteria_names = [name.strip() for name in criteria_text.split(',')]
            
            # Parse alternatives names
            alt_text = self.alternatives_input.text().strip()
            if not alt_text:
                QMessageBox.warning(self, "错误", "请输入方案名称")
                return
                
            alt_names = [name.strip() for name in alt_text.split(',')]
            
            # Get criteria matrix
            n_criteria = len(criteria_names)
            criteria_matrix = np.zeros((n_criteria, n_criteria))
            
            for i in range(n_criteria):
                for j in range(n_criteria):
                    item = self.criteria_table.item(i, j)
                    if item:
                        try:
                            criteria_matrix[i, j] = float(item.text())
                        except ValueError:
                            criteria_matrix[i, j] = 1.0 if i == j else 0.0
                    else:
                        criteria_matrix[i, j] = 1.0 if i == j else 0.0
            
            # Set up AHP analyzer
            self.ahp_analyzer = AHPAnalyzer()
            success = self.ahp_analyzer.set_criteria(criteria_names, criteria_matrix)
            if not success:
                QMessageBox.warning(self, "错误", "准则设置失败")
                return
            
            self.ahp_analyzer.set_alternatives(alt_names)
            
            # Get alternative matrices
            if hasattr(self, 'alt_matrices'):
                for i, criterion_name in enumerate(criteria_names):
                    if criterion_name in self.alt_matrices:
                        matrix = self.alt_matrices[criterion_name]
                        self.ahp_analyzer.set_alternative_comparison(i, matrix)
            
            # Calculate final weights
            final_weights = self.ahp_analyzer.calculate_final_weights()
            
            if final_weights is None:
                QMessageBox.warning(self, "错误", "权重计算失败")
                return
            
            # Display results
            summary = self.ahp_analyzer.get_analysis_summary()
            self.display_results(summary)
            self.plot_weights(summary)
            
        except Exception as e:
            QMessageBox.critical(self, "错误", f"计算过程中出错: {str(e)}")
    
    def display_results(self, summary):
        """Display calculation results"""
        result_text = "=== AHP 分析结果 ===\n\n"
        
        # Criteria weights
        if summary['criteria_weights']:
            result_text += "准则权重:\n"
            for name, weight in summary['criteria_weights'].items():
                result_text += f"  {name}: {weight:.4f}\n"
        
        # Alternative weights under each criterion
        result_text += "\n各准则下的方案权重:\n"
        for criterion, weights in summary['alternative_weights'].items():
            result_text += f"\n{criterion}:\n"
            for alt_name, weight in weights.items():
                result_text += f"  {alt_name}: {weight:.4f}\n"
        
        # Final weights
        if summary['final_weights']:
            result_text += "\n最终综合权重:\n"
            for name, weight in summary['final_weights'].items():
                result_text += f"  {name}: {weight:.4f}\n"
        
        # Ranking
        if summary['ranking']:
            result_text += "\n方案排序:\n"
            for i, (name, weight) in enumerate(summary['ranking'], 1):
                result_text += f"  {i}. {name}: {weight:.4f}\n"
        
        # Consistency check
        consistency = summary['consistency']
        result_text += "\n一致性检验:\n"
        if consistency['criteria_consistency']:
            cr = consistency['criteria_consistency']['CR']
            status = "通过" if cr < 0.1 else "不通过"
            result_text += f"  准则层 CR: {cr:.4f} ({status})\n"
        
        for criterion, info in consistency['alternatives_consistency'].items():
            cr = info['CR']
            status = "通过" if cr < 0.1 else "不通过"
            result_text += f"  {criterion} CR: {cr:.4f} ({status})\n"
        
        self.results_text.setPlainText(result_text)
    
    def plot_weights(self, summary):
        """Plot weight visualization"""
        self.ahp_canvas.axes.clear()
        
        if not summary['final_weights']:
            self.ahp_canvas.draw()
            return
        
        names = list(summary['final_weights'].keys())
        weights = list(summary['final_weights'].values())
        
        # Create bar plot
        bars = self.ahp_canvas.axes.bar(names, weights, color=['#4a90e2', '#7bb3f0', '#a4c8e1'])
        
        # Add value labels on bars
        for bar, weight in zip(bars, weights):
            height = bar.get_height()
            self.ahp_canvas.axes.text(bar.get_x() + bar.get_width()/2., height + 0.01,
                                    f'{weight:.3f}', ha='center', va='bottom')
        
        self.ahp_canvas.axes.set_ylabel('权重')
        self.ahp_canvas.axes.set_title('AHP 最终权重分布')
        self.ahp_canvas.axes.set_ylim(0, max(weights) * 1.2)
        
        # Rotate x-axis labels if needed
        plt.setp(self.ahp_canvas.axes.get_xticklabels(), rotation=45, ha='right')
        
        self.ahp_canvas.fig.tight_layout()
        self.ahp_canvas.draw()

class MarkovTab(QWidget):
    """Markov Analysis Tab"""
    
    def __init__(self):
        super().__init__()
        self.markov_analyzer = None
        self.init_ui()
        
    def init_ui(self):
        """Initialize Markov tab UI"""
        layout = QHBoxLayout()
        
        # Left panel for controls
        left_panel = QWidget()
        left_layout = QVBoxLayout()
        
        # Component input group
        components_group = QGroupBox("组件参数设置")
        comp_layout = QVBoxLayout()
        
        # Component table
        self.component_table = QTableWidget(5, 3)
        self.component_table.setHorizontalHeaderLabels(["组件名称", "故障率(λ)", "修复率(μ)"])
        self.component_table.setMaximumHeight(200)
        comp_layout.addWidget(self.component_table)
        
        components_group.setLayout(comp_layout)
        left_layout.addWidget(components_group)
        
        # Analysis options group
        options_group = QGroupBox("分析选项")
        options_layout = QVBoxLayout()
        
        self.system_type_combo = QComboBox()
        self.system_type_combo.addItems(["串联系统", "并联系统", "并联系统(单维修)"])
        options_layout.addWidget(QLabel("系统类型:"))
        options_layout.addWidget(self.system_type_combo)
        
        # Simulation parameters
        sim_layout = QGridLayout()
        sim_layout.addWidget(QLabel("仿真时间:"), 0, 0)
        self.sim_time_spin = QDoubleSpinBox()
        self.sim_time_spin.setRange(100, 100000)
        self.sim_time_spin.setValue(10000)
        sim_layout.addWidget(self.sim_time_spin, 0, 1)
        
        sim_layout.addWidget(QLabel("仿真次数:"), 1, 0)
        self.sim_runs_spin = QSpinBox()
        self.sim_runs_spin.setRange(100, 10000)
        self.sim_runs_spin.setValue(1000)
        sim_layout.addWidget(self.sim_runs_spin, 1, 1)
        
        options_layout.addLayout(sim_layout)
        options_group.setLayout(options_layout)
        left_layout.addWidget(options_group)
        
        # Control buttons
        button_layout = QHBoxLayout()
        self.fill_example_btn = QPushButton("填充示例")
        self.analyze_btn = QPushButton("开始分析")
        self.simulate_btn = QPushButton("Monte Carlo")
        button_layout.addWidget(self.fill_example_btn)
        button_layout.addWidget(self.analyze_btn)
        button_layout.addWidget(self.simulate_btn)
        left_layout.addLayout(button_layout)
        
        # Results text area
        self.results_text = QTextEdit()
        self.results_text.setMaximumHeight(200)
        left_layout.addWidget(QLabel("分析结果:"))
        left_layout.addWidget(self.results_text)
        
        left_panel.setLayout(left_layout)
        left_panel.setMaximumWidth(400)
        
        # Right panel for chart
        right_panel = QWidget()
        right_layout = QVBoxLayout()
        
        chart_group = QGroupBox("可靠性分析图表")
        chart_layout = QVBoxLayout()
        
        self.markov_canvas = MplCanvas(parent=self, width=6, height=5)
        chart_layout.addWidget(self.markov_canvas)
        
        chart_group.setLayout(chart_layout)
        right_layout.addWidget(chart_group)
        
        right_panel.setLayout(right_layout)
        
        # Add panels to splitter
        splitter = QSplitter(Qt.Horizontal)
        splitter.addWidget(left_panel)
        splitter.addWidget(right_panel)
        splitter.setSizes([400, 600])
        
        layout.addWidget(splitter)
        self.setLayout(layout)
        
        # Connect signals
        self.fill_example_btn.clicked.connect(self.fill_example)
        self.analyze_btn.clicked.connect(self.analyze_system)
        self.simulate_btn.clicked.connect(self.run_simulation)
        
        # Fill example data
        self.fill_example()
    
    def fill_example(self):
        """Fill example component data"""
        example_components = create_example_components()
        
        for i, comp in enumerate(example_components):
            self.component_table.setItem(i, 0, QTableWidgetItem(comp.name))
            self.component_table.setItem(i, 1, QTableWidgetItem(str(comp.lambda_rate)))
            self.component_table.setItem(i, 2, QTableWidgetItem(str(comp.mu_rate)))
    
    def get_components_from_table(self):
        """Get components from table"""
        components = []
        
        for i in range(self.component_table.rowCount()):
            name_item = self.component_table.item(i, 0)
            lambda_item = self.component_table.item(i, 1)
            mu_item = self.component_table.item(i, 2)
            
            if name_item and lambda_item and mu_item:
                try:
                    name = name_item.text().strip()
                    lambda_rate = float(lambda_item.text())
                    mu_rate = float(mu_item.text())
                    
                    if name and lambda_rate >= 0 and mu_rate > 0:
                        components.append(Component(name, lambda_rate, mu_rate))
                except ValueError:
                    continue
        
        return components
    
    def analyze_system(self):
        """Analyze system reliability"""
        try:
            components = self.get_components_from_table()
            if not components:
                QMessageBox.warning(self, "错误", "请输入有效的组件数据")
                return
            
            self.markov_analyzer = MarkovAnalyzer(components)
            system_type = self.system_type_combo.currentText()
            
            # Calculate availability based on system type
            if system_type == "串联系统":
                availability = self.markov_analyzer.series_system_availability()
            elif system_type == "并联系统":
                availability = self.markov_analyzer.parallel_system_availability()
            else:  # 并联系统(单维修)
                # Use first component parameters for homogeneous system
                if components:
                    availability = self.markov_analyzer.parallel_system_single_repair(
                        len(components), components[0].lambda_rate, components[0].mu_rate)
                else:
                    availability = 0.0
            
            # Get analysis summary
            summary = self.markov_analyzer.get_summary_report()
            
            # Display results
            self.display_markov_results(summary, availability, system_type)
            
            # Plot results
            self.plot_markov_analysis()
            
        except Exception as e:
            QMessageBox.critical(self, "错误", f"分析过程中出错: {str(e)}")
    
    def run_simulation(self):
        """Run Monte Carlo simulation"""
        if not self.markov_analyzer:
            QMessageBox.warning(self, "警告", "请先进行系统分析")
            return
        
        try:
            sim_time = self.sim_time_spin.value()
            sim_runs = self.sim_runs_spin.value()
            
            mean_avail, std_avail = self.markov_analyzer.monte_carlo_simulation(
                simulation_time=sim_time, n_runs=sim_runs)
            
            result_text = self.results_text.toPlainText()
            result_text += f"\n\n=== Monte Carlo 仿真结果 ===\n"
            result_text += f"仿真时间: {sim_time}\n"
            result_text += f"仿真次数: {sim_runs}\n"
            result_text += f"平均可用度: {mean_avail:.6f}\n"
            result_text += f"标准差: {std_avail:.6f}\n"
            result_text += f"95%置信区间: [{mean_avail-1.96*std_avail:.6f}, {mean_avail+1.96*std_avail:.6f}]"
            
            self.results_text.setPlainText(result_text)
            
        except Exception as e:
            QMessageBox.critical(self, "错误", f"仿真过程中出错: {str(e)}")
    
    def display_markov_results(self, summary, availability, system_type):
        """Display Markov analysis results"""
        result_text = "=== 马尔科夫可靠性分析 ===\n\n"
        
        result_text += f"系统类型: {system_type}\n"
        result_text += f"组件数量: {summary['total_components']}\n\n"
        
        result_text += f"串联系统可用度: {summary['series_availability']:.6f}\n"
        result_text += f"并联系统可用度: {summary['parallel_availability']:.6f}\n"
        result_text += f"当前系统可用度: {availability:.6f}\n\n"
        
        result_text += f"可信度指标 (K): {summary['confidence_index']:.6f}\n\n"
        
        result_text += "组件贡献度排序 (λ/μ):\n"
        for name, contrib in summary['component_ranking']:
            result_text += f"  {name}: {contrib:.6f}\n"
        
        self.results_text.setPlainText(result_text)
    
    def plot_markov_analysis(self):
        """Plot Markov analysis results"""
        if not self.markov_analyzer:
            return
        
        self.markov_canvas.axes.clear()
        
        # Get component ranking
        ranking = self.markov_analyzer.component_contribution_ranking()
        
        if not ranking:
            self.markov_canvas.draw()
            return
        
        names = [item[0] for item in ranking]
        contribs = [item[1] for item in ranking]
        
        # Create horizontal bar plot
        y_pos = np.arange(len(names))
        bars = self.markov_canvas.axes.barh(y_pos, contribs, 
                                          color=['#ff6b6b', '#4ecdc4', '#45b7d1', '#96ceb4', '#ffeaa7'])
        
        # Add value labels
        for i, (bar, contrib) in enumerate(zip(bars, contribs)):
            width = bar.get_width()
            self.markov_canvas.axes.text(width + max(contribs) * 0.01, bar.get_y() + bar.get_height()/2,
                                       f'{contrib:.4f}', ha='left', va='center')
        
        self.markov_canvas.axes.set_yticks(y_pos)
        self.markov_canvas.axes.set_yticklabels(names)
        self.markov_canvas.axes.set_xlabel('贡献度 (λ/μ)')
        self.markov_canvas.axes.set_title('组件可靠性贡献度分析')
        
        # Invert y-axis to show highest contributor at top
        self.markov_canvas.axes.invert_yaxis()
        
        self.markov_canvas.fig.tight_layout()
        self.markov_canvas.draw()

class MainWindow(QMainWindow):
    """Main application window"""
    
    def __init__(self):
        super().__init__()
        self.init_ui()
        
    def init_ui(self):
        """Initialize main window UI"""
        self.setWindowTitle("可靠性分析系统 - AHP & 马尔科夫分析")
        self.setGeometry(100, 100, 1200, 800)
        
        # Create central widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Create layout
        layout = QVBoxLayout()
        
        # Create tab widget
        tab_widget = QTabWidget()
        
        # Add tabs
        self.ahp_tab = AhpTab()
        self.markov_tab = MarkovTab()
        
        tab_widget.addTab(self.ahp_tab, "AHP 层次分析")
        tab_widget.addTab(self.markov_tab, "马尔科夫分析")
        
        layout.addWidget(tab_widget)
        central_widget.setLayout(layout)
        
        # Set window icon and status
        self.statusBar().showMessage("就绪")

if __name__ == '__main__':
    import sys
    from PyQt5.QtWidgets import QApplication
    
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())