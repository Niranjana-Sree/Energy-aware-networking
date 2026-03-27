#!/usr/bin/env python3
"""
Generate visualizations from simulation results.
Creates publication-quality plots for research paper.
"""

import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import numpy as np

# Set style
sns.set_style("whitegrid")
plt.rcParams['figure.dpi'] = 300
plt.rcParams['font.size'] = 10

def plot_success_rate_over_time():
    """Plot success rate as simulation progresses."""
    df = pd.read_csv('data/simulation_results.csv')
    
    # Calculate rolling success rate (window=10 tasks)
    df['rolling_success'] = df['success'].rolling(window=10, min_periods=1).mean()
    
    plt.figure(figsize=(10, 5))
    plt.plot(df.index, df['rolling_success'] * 100, linewidth=2, color='#2E86AB')
    plt.axhline(y=df['success'].mean() * 100, color='red', linestyle='--', 
                label=f'Average: {df["success"].mean()*100:.1f}%', linewidth=2)
    plt.xlabel('Task Number', fontsize=12)
    plt.ylabel('Success Rate (%)', fontsize=12)
    plt.title('Task Success Rate Over Time (10-Task Moving Average)', 
              fontsize=14, fontweight='bold')
    plt.legend(fontsize=11)
    plt.grid(alpha=0.3)
    plt.tight_layout()
    plt.savefig('paper/figs/success_rate_over_time.png', dpi=300, bbox_inches='tight')
    plt.close()
    print("✅ Saved: paper/figs/success_rate_over_time.png")


def plot_gateway_utilization():
    """Plot gateway utilization and success rates."""
    df = pd.read_csv('data/simulation_results.csv')
    
    gw_stats = df.groupby('gateway_id').agg({
        'success': ['count', 'sum', 'mean']
    }).reset_index()
    gw_stats.columns = ['gateway_id', 'total_tasks', 'successful_tasks', 'success_rate']
    
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5))
    
    # Plot 1: Task distribution
    bars1 = ax1.bar(gw_stats['gateway_id'], gw_stats['total_tasks'], 
                    color='#A23B72', alpha=0.8)
    ax1.set_xlabel('Gateway ID', fontsize=12)
    ax1.set_ylabel('Number of Tasks', fontsize=12)
    ax1.set_title('Task Distribution Across Gateways', fontsize=13, fontweight='bold')
    ax1.set_xticks(range(5))
    
    # Add value labels on bars
    for bar in bars1:
        height = bar.get_height()
        ax1.text(bar.get_x() + bar.get_width()/2., height,
                f'{int(height)}', ha='center', va='bottom', fontsize=10)
    
    # Plot 2: Success rates
    bars2 = ax2.bar(gw_stats['gateway_id'], gw_stats['success_rate'] * 100,
                    color='#18A558', alpha=0.8)
    ax2.set_xlabel('Gateway ID', fontsize=12)
    ax2.set_ylabel('Success Rate (%)', fontsize=12)
    ax2.set_title('Success Rate by Gateway', fontsize=13, fontweight='bold')
    ax2.set_xticks(range(5))
    ax2.set_ylim(0, 100)
    
    # Add value labels
    for bar in bars2:
        height = bar.get_height()
        ax2.text(bar.get_x() + bar.get_width()/2., height,
                f'{height:.1f}%', ha='center', va='bottom', fontsize=10)
    
    plt.tight_layout()
    plt.savefig('paper/figs/gateway_performance.png', dpi=300, bbox_inches='tight')
    plt.close()
    print("✅ Saved: paper/figs/gateway_performance.png")


def plot_priority_analysis():
    """Plot priority distribution and success rates."""
    df = pd.read_csv('data/simulation_results.csv')
    
    priority_stats = df.groupby('priority').agg({
        'success': ['count', 'sum', 'mean']
    }).reset_index()
    priority_stats.columns = ['priority', 'total_tasks', 'successful_tasks', 'success_rate']
    
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5))
    
    # Plot 1: Priority distribution pie chart
    colors = ['#FF6B6B', '#4ECDC4']
    ax1.pie(priority_stats['total_tasks'], labels=priority_stats['priority'],
            autopct='%1.1f%%', colors=colors, startangle=90,
            textprops={'fontsize': 11, 'fontweight': 'bold'})
    ax1.set_title('Task Priority Distribution', fontsize=13, fontweight='bold')
    
    # Plot 2: Success rate by priority
    bars = ax2.bar(priority_stats['priority'], priority_stats['success_rate'] * 100,
                   color=['#FF6B6B', '#4ECDC4'], alpha=0.8)
    ax2.set_xlabel('Priority Level', fontsize=12)
    ax2.set_ylabel('Success Rate (%)', fontsize=12)
    ax2.set_title('Success Rate by Priority', fontsize=13, fontweight='bold')
    ax2.set_ylim(0, 100)
    
    # Add value labels
    for bar in bars:
        height = bar.get_height()
        ax2.text(bar.get_x() + bar.get_width()/2., height,
                f'{height:.1f}%', ha='center', va='bottom', fontsize=11)
    
    plt.tight_layout()
    plt.savefig('paper/figs/priority_analysis.png', dpi=300, bbox_inches='tight')
    plt.close()
    print("✅ Saved: paper/figs/priority_analysis.png")


def plot_resource_utilization():
    """Plot CPU and battery utilization over time."""
    df = pd.read_csv('data/simulation_results.csv')
    
    # Rolling averages
    df['cpu_rolling'] = df['cpu_load'].rolling(window=10, min_periods=1).mean()
    df['battery_rolling'] = df['battery_level'].rolling(window=10, min_periods=1).mean()
    
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 8))
    
    # CPU utilization
    ax1.plot(df.index, df['cpu_rolling'] * 100, linewidth=2, color='#E63946', label='CPU Load')
    ax1.axhline(y=80, color='orange', linestyle='--', label='Warning Threshold (80%)', linewidth=1.5)
    ax1.fill_between(df.index, df['cpu_rolling'] * 100, alpha=0.3, color='#E63946')
    ax1.set_ylabel('CPU Load (%)', fontsize=12)
    ax1.set_title('Gateway CPU Utilization Over Time', fontsize=13, fontweight='bold')
    ax1.legend(fontsize=10)
    ax1.grid(alpha=0.3)
    ax1.set_ylim(0, 100)
    
    # Battery level
    ax2.plot(df.index, df['battery_rolling'] * 100, linewidth=2, color='#06FFA5', label='Battery Level')
    ax2.axhline(y=20, color='red', linestyle='--', label='Critical Threshold (20%)', linewidth=1.5)
    ax2.fill_between(df.index, df['battery_rolling'] * 100, alpha=0.3, color='#06FFA5')
    ax2.set_xlabel('Task Number', fontsize=12)
    ax2.set_ylabel('Battery Level (%)', fontsize=12)
    ax2.set_title('Gateway Battery Level Over Time', fontsize=13, fontweight='bold')
    ax2.legend(fontsize=10)
    ax2.grid(alpha=0.3)
    ax2.set_ylim(0, 100)
    
    plt.tight_layout()
    plt.savefig('paper/figs/resource_utilization.png', dpi=300, bbox_inches='tight')
    plt.close()
    print("✅ Saved: paper/figs/resource_utilization.png")


def print_summary_statistics():
    """Print summary statistics."""
    df = pd.read_csv('data/simulation_results.csv')
    
    print("\n" + "="*60)
    print("SIMULATION SUMMARY STATISTICS")
    print("="*60)
    print(f"\nOverall Performance:")
    print(f"  Total tasks: {len(df)}")
    print(f"  Successful: {df['success'].sum()} ({df['success'].mean()*100:.1f}%)")
    print(f"  Failed: {len(df) - df['success'].sum()} ({(1-df['success'].mean())*100:.1f}%)")
    print(f"  Average reliability prediction: {df['reliability_pred'].mean():.4f}")
    print(f"  Average scheduling score: {df['score'].mean():.4f}")
    
    print(f"\nResource Utilization:")
    print(f"  Average CPU load: {df['cpu_load'].mean()*100:.1f}%")
    print(f"  Peak CPU load: {df['cpu_load'].max()*100:.1f}%")
    print(f"  Average battery level: {df['battery_level'].mean()*100:.1f}%")
    print(f"  Minimum battery level: {df['battery_level'].min()*100:.1f}%")
    
    print(f"\nPriority Breakdown:")
    for priority in df['priority'].unique():
        subset = df[df['priority'] == priority]
        print(f"  {priority}: {len(subset)} tasks, {subset['success'].mean()*100:.1f}% success")
    
    print(f"\nGateway Performance:")
    for gw_id in sorted(df['gateway_id'].unique()):
        subset = df[df['gateway_id'] == gw_id]
        print(f"  Gateway {gw_id}: {len(subset)} tasks, {subset['success'].mean()*100:.1f}% success")
    
    print("\n" + "="*60)


if __name__ == "__main__":
    print("="*60)
    print("Generating Simulation Visualizations")
    print("="*60)
    
    plot_success_rate_over_time()
    plot_gateway_utilization()
    plot_priority_analysis()
    plot_resource_utilization()
    print_summary_statistics()
    
    print("\n" + "="*60)
    print("All visualizations generated successfully!")
    print("="*60)

