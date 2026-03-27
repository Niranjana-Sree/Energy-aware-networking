"""Energy consumption analysis and visualization"""
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path

# Set style
sns.set_style("whitegrid")
plt.rcParams['figure.figsize'] = (12, 8)

def load_data():
    """Load simulation results"""
    audit_df = pd.read_csv('data/raw/orchestrator_audit.csv')
    node_df = pd.read_csv('data/raw/node_logs.csv')
    return audit_df, node_df

def analyze_total_energy(audit_df):
    """Calculate total energy consumption"""
    total_energy = audit_df['energy_cost'].sum()
    avg_energy_per_task = audit_df['energy_cost'].mean()
    
    print(f"\n{'='*60}")
    print(f"TOTAL ENERGY CONSUMPTION ANALYSIS")
    print(f"{'='*60}")
    print(f"Total Energy Consumed: {total_energy:.2f} Joules")
    print(f"Average Energy per Task: {avg_energy_per_task:.4f} Joules")
    print(f"Total Tasks: {len(audit_df)}")
    print(f"{'='*60}\n")
    
    return total_energy, avg_energy_per_task

def plot_energy_by_node(audit_df):
    """Visualize energy consumption per node"""
    node_energy = audit_df.groupby('assigned_node')['energy_cost'].agg(['sum', 'count', 'mean'])
    node_energy = node_energy.sort_values('sum', ascending=False)
    
    fig, axes = plt.subplots(2, 2, figsize=(16, 12))
    
    # 1. Pie chart - Total energy distribution
    axes[0, 0].pie(node_energy['sum'], labels=node_energy.index, autopct='%1.1f%%', startangle=90)
    axes[0, 0].set_title('Energy Distribution by Node', fontsize=14, fontweight='bold')
    
    # 2. Bar chart - Total energy per node
    axes[0, 1].bar(node_energy.index, node_energy['sum'], color='steelblue')
    axes[0, 1].set_xlabel('Node ID', fontsize=12)
    axes[0, 1].set_ylabel('Total Energy (Joules)', fontsize=12)
    axes[0, 1].set_title('Total Energy Consumption by Node', fontsize=14, fontweight='bold')
    axes[0, 1].tick_params(axis='x', rotation=45)
    
    # 3. Task count vs Energy
    axes[1, 0].scatter(node_energy['count'], node_energy['sum'], s=200, alpha=0.6, color='coral')
    for idx, row in node_energy.iterrows():
        axes[1, 0].annotate(idx, (row['count'], row['sum']), fontsize=10)
    axes[1, 0].set_xlabel('Number of Tasks', fontsize=12)
    axes[1, 0].set_ylabel('Total Energy (Joules)', fontsize=12)
    axes[1, 0].set_title('Tasks vs Energy Consumption', fontsize=14, fontweight='bold')
    
    # 4. Average energy per task
    axes[1, 1].barh(node_energy.index, node_energy['mean'], color='mediumseagreen')
    axes[1, 1].set_xlabel('Avg Energy per Task (Joules)', fontsize=12)
    axes[1, 1].set_ylabel('Node ID', fontsize=12)
    axes[1, 1].set_title('Energy Efficiency by Node', fontsize=14, fontweight='bold')
    
    plt.tight_layout()
    plt.savefig('data/reports/energy_by_node.png', dpi=300, bbox_inches='tight')
    print("✅ Saved: data/reports/energy_by_node.png")
    plt.close()

def plot_energy_over_time(audit_df):
    """Plot cumulative energy consumption over time"""
    audit_df = audit_df.sort_values('t_assign_ts')
    audit_df['cumulative_energy'] = audit_df['energy_cost'].cumsum()
    
    plt.figure(figsize=(14, 6))
    plt.plot(audit_df['t_assign_ts'], audit_df['cumulative_energy'], linewidth=2, color='darkblue')
    plt.xlabel('Simulation Time (seconds)', fontsize=12)
    plt.ylabel('Cumulative Energy (Joules)', fontsize=12)
    plt.title('Energy Consumption Over Time', fontsize=14, fontweight='bold')
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig('data/reports/energy_over_time.png', dpi=300, bbox_inches='tight')
    print("✅ Saved: data/reports/energy_over_time.png")
    plt.close()

def plot_energy_efficiency_metrics(audit_df):
    """Analyze energy efficiency"""
    fig, axes = plt.subplots(1, 2, figsize=(14, 5))
    
    # 1. Energy vs Execution Time
    axes[0].scatter(audit_df['exec_time_actual_s'], audit_df['energy_cost'], alpha=0.5, color='purple')
    axes[0].set_xlabel('Execution Time (seconds)', fontsize=12)
    axes[0].set_ylabel('Energy Cost (Joules)', fontsize=12)
    axes[0].set_title('Energy vs Execution Time', fontsize=14, fontweight='bold')
    axes[0].grid(True, alpha=0.3)
    
    # 2. Energy distribution histogram
    axes[1].hist(audit_df['energy_cost'], bins=30, color='teal', edgecolor='black', alpha=0.7)
    axes[1].set_xlabel('Energy Cost (Joules)', fontsize=12)
    axes[1].set_ylabel('Frequency', fontsize=12)
    axes[1].set_title('Energy Cost Distribution', fontsize=14, fontweight='bold')
    axes[1].grid(True, alpha=0.3, axis='y')
    
    plt.tight_layout()
    plt.savefig('data/reports/energy_efficiency.png', dpi=300, bbox_inches='tight')
    print("✅ Saved: data/reports/energy_efficiency.png")
    plt.close()

def generate_energy_report(audit_df):
    """Generate comprehensive energy report"""
    report = []
    report.append("\n" + "="*80)
    report.append("ENERGY CONSUMPTION REPORT")
    report.append("="*80)
    
    # Overall statistics
    total_energy = audit_df['energy_cost'].sum()
    avg_energy = audit_df['energy_cost'].mean()
    std_energy = audit_df['energy_cost'].std()
    min_energy = audit_df['energy_cost'].min()
    max_energy = audit_df['energy_cost'].max()
    
    report.append(f"\nOverall Statistics:")
    report.append(f"  Total Energy: {total_energy:.2f} J")
    report.append(f"  Average: {avg_energy:.4f} J")
    report.append(f"  Std Dev: {std_energy:.4f} J")
    report.append(f"  Min: {min_energy:.4f} J")
    report.append(f"  Max: {max_energy:.4f} J")
    
    # Per-node statistics
    node_stats = audit_df.groupby('assigned_node').agg({
        'energy_cost': ['sum', 'mean', 'count']
    }).round(4)
    
    report.append(f"\nPer-Node Energy Consumption:")
    report.append(f"  {'Node':<10} {'Total (J)':<15} {'Avg (J)':<15} {'Tasks':<10}")
    report.append(f"  {'-'*50}")
    
    for node, row in node_stats.iterrows():
        total = row[('energy_cost', 'sum')]
        avg = row[('energy_cost', 'mean')]
        count = int(row[('energy_cost', 'count')])
        report.append(f"  {node:<10} {total:<15.2f} {avg:<15.4f} {count:<10}")
    
    report.append("\n" + "="*80 + "\n")
    
    # Save report
    report_text = '\n'.join(report)
    Path('data/reports/energy_report.txt').write_text(report_text)
    print(report_text)
    print("✅ Saved: data/reports/energy_report.txt")

def main():
    """Run complete energy analysis"""
    print("\n🔋 Starting Energy Analysis...\n")
    
    # Load data
    audit_df, node_df = load_data()
    
    # Remove rows with missing energy data
    audit_df = audit_df.dropna(subset=['energy_cost'])
    
    # Run analyses
    analyze_total_energy(audit_df)
    plot_energy_by_node(audit_df)
    plot_energy_over_time(audit_df)
    plot_energy_efficiency_metrics(audit_df)
    generate_energy_report(audit_df)
    
    print("\n✅ Energy analysis complete!\n")

if __name__ == '__main__':
    main()
