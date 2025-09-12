#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Test script for reliability analysis application functionality
"""

import sys
import os
os.environ['QT_QPA_PLATFORM'] = 'offscreen'

from PyQt5.QtWidgets import QApplication, QTableWidgetItem
from main_window import MainWindow, AhpTab, MarkovTab
from ahp import AHPAnalyzer, create_example_ahp
from markov import MarkovAnalyzer, create_example_components
import numpy as np

def test_ahp_functionality():
    """Test AHP functionality"""
    print("=== Testing AHP Functionality ===")
    
    # Test AHP module directly
    ahp = create_example_ahp()
    final_weights = ahp.calculate_final_weights()
    summary = ahp.get_analysis_summary()
    
    print(f"✓ AHP module works - Final weights shape: {final_weights.shape}")
    print(f"✓ Ranking generated: {len(summary['ranking'])} items")
    print(f"✓ Consistency check available: {summary['consistency']['overall_consistency']}")
    
    # Test AHP GUI tab
    app = QApplication.instance() or QApplication(sys.argv)
    ahp_tab = AhpTab()
    
    # Test fill_example method 
    ahp_tab.fill_example()
    print("✓ AHP Tab fill_example method works")
    
    # Test calculate_weights method
    ahp_tab.calculate_weights()
    print("✓ AHP Tab calculate_weights method works")
    
    # Verify results are displayed
    results_text = ahp_tab.results_text.toPlainText()
    assert "最终综合权重" in results_text, "Final weights should be displayed"
    assert "一致性检验" in results_text, "Consistency check should be displayed"
    print("✓ AHP results properly displayed")
    
    return True

def test_markov_functionality():
    """Test Markov functionality"""
    print("\n=== Testing Markov Functionality ===")
    
    # Test Markov module directly
    components = create_example_components()
    analyzer = MarkovAnalyzer(components)
    
    series_avail = analyzer.series_system_availability()
    parallel_avail = analyzer.parallel_system_availability()
    confidence = analyzer.confidence_index()
    ranking = analyzer.component_contribution_ranking()
    
    print(f"✓ Series system availability: {series_avail:.6f}")
    print(f"✓ Parallel system availability: {parallel_avail:.6f}")
    print(f"✓ Confidence index: {confidence:.6f}")
    print(f"✓ Component ranking: {len(ranking)} items")
    
    # Test Monte Carlo simulation
    mc_mean, mc_std = analyzer.monte_carlo_simulation(simulation_time=1000, n_runs=100)
    print(f"✓ Monte Carlo simulation works: {mc_mean:.6f} ± {mc_std:.6f}")
    
    # Test Markov GUI tab
    app = QApplication.instance() or QApplication(sys.argv)
    markov_tab = MarkovTab()
    
    # Test fill_example method
    markov_tab.fill_example()
    print("✓ Markov Tab fill_example method works")
    
    # Test analyze_system method
    markov_tab.analyze_system()
    print("✓ Markov Tab analyze_system method works")
    
    # Verify results are displayed
    results_text = markov_tab.results_text.toPlainText()
    assert "马尔科夫可靠性分析" in results_text, "Markov analysis should be displayed"
    assert "组件贡献度排序" in results_text, "Component ranking should be displayed"
    print("✓ Markov results properly displayed")
    
    return True

def test_ui_layout():
    """Test UI layout and components"""
    print("\n=== Testing UI Layout ===")
    
    app = QApplication.instance() or QApplication(sys.argv)
    main_window = MainWindow()
    
    # Test main window properties
    assert main_window.windowTitle() == "可靠性分析系统 - AHP & 马尔科夫分析"
    print("✓ Main window title correct")
    
    # Test tab widget
    tab_widget = main_window.findChild(type(main_window.ahp_tab.parent().parent()))
    assert tab_widget is not None, "Tab widget should exist"
    print("✓ Tab widget exists")
    
    # Test AHP tab layout
    ahp_tab = main_window.ahp_tab
    assert hasattr(ahp_tab, 'fill_example'), "AHP tab should have fill_example method"
    assert hasattr(ahp_tab, 'calculate_weights'), "AHP tab should have calculate_weights method"
    print("✓ AHP tab has required methods")
    
    # Test Markov tab layout  
    markov_tab = main_window.markov_tab
    assert hasattr(markov_tab, 'fill_example'), "Markov tab should have fill_example method"
    assert hasattr(markov_tab, 'analyze_system'), "Markov tab should have analyze_system method"
    print("✓ Markov tab has required methods")
    
    return True

def test_chart_positioning():
    """Test chart positioning (right side)"""
    print("\n=== Testing Chart Positioning ===")
    
    app = QApplication.instance() or QApplication(sys.argv)
    
    # Test AHP tab chart
    ahp_tab = AhpTab()
    ahp_splitter = ahp_tab.findChildren(type(ahp_tab.layout().itemAt(0).widget()))[0]
    sizes = ahp_splitter.sizes()
    assert len(sizes) == 2, "Should have two panels"
    assert sizes[1] > sizes[0], "Right panel (chart) should be larger"
    print(f"✓ AHP chart positioned correctly - Left: {sizes[0]}, Right: {sizes[1]}")
    
    # Test Markov tab chart
    markov_tab = MarkovTab() 
    markov_splitter = markov_tab.findChildren(type(markov_tab.layout().itemAt(0).widget()))[0]
    sizes = markov_splitter.sizes()
    assert len(sizes) == 2, "Should have two panels"
    assert sizes[1] > sizes[0], "Right panel (chart) should be larger"
    print(f"✓ Markov chart positioned correctly - Left: {sizes[0]}, Right: {sizes[1]}")
    
    return True

def run_all_tests():
    """Run all functionality tests"""
    print("Starting comprehensive functionality tests...\n")
    
    try:
        test_ahp_functionality()
        test_markov_functionality() 
        test_ui_layout()
        test_chart_positioning()
        
        print("\n" + "="*50)
        print("🎉 ALL TESTS PASSED! 🎉")
        print("✓ AHP analysis working correctly")
        print("✓ Markov analysis working correctly") 
        print("✓ UI layout properly structured")
        print("✓ Charts positioned on the right")
        print("✓ All required methods implemented")
        print("✓ Results properly displayed")
        print("="*50)
        
        return True
        
    except Exception as e:
        print(f"\n❌ TEST FAILED: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)