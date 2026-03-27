"""
Compare ML Scheduler vs Energy-Aware Scheduler
Runs both schedulers on the same workload and compares performance
"""
import subprocess
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path
import shutil
import time

sns.set_style("whitegrid")

def backup_results(scheduler_name):
    """Backup simulation results for a specific scheduler"""
    backup_dir = Path(f'data/comparison/{scheduler_name}')
    backup_dir.mkdir(parents=True, exist_ok=True)
    
    files = ['orchestrator_audit.csv', 'tasks.csv', 'node_logs.csv']
    for file in files:
        src = Path(f'data/raw/{file}')
        if src.exists():
            shutil.copy(src, backup_dir / file)
    
    print(f"  ✅ Backed up results to {backup_dir}")

def run_scheduler(scheduler_type, config):
    """Run simulation with specified scheduler"""
    print(f"\n{'='*70}")
    print(f"Running: {scheduler_type}")
    print(f"{'='*70}")
    
    # Modify run_simulation.py temporarily
    original_code = Path('simulator/run_simulation.py').read_text()
    
    if scheduler_type == "ML":
        modified_code = original_code.replace(
            'from simulator.schedulers.energy_aware_scheduler import EnergyAwareScheduler',
            'from scheduler.ml_scheduler import MLScheduler'
        ).replace(
            'EnergyAwareScheduler(',
            'MLScheduler('
        ).replace(
            'energy_weight=0.4,\n                reliability_weight=0.3,\n                slack_weight=0.3',
            ''
        )
    else:  # Energy-Aware (keep as is)
        modified_code = original_code
    
    # Write modified version
    Path('simulator/run_simulation.py').write_text(modified_code)
    
    # Run simulation
    start_time = time.time()
    result = subprocess.run(['python', '-m', 'simulator.run_simulation'], 
                          capture_output=True, text=True)
    elapsed = time.time() - start_time
    
    # Restore original code
    Path('simulator/run_simulation.py').write_text(original_code)
    
    print(result.stdout)
    if result.returncode != 0:
        print(f"ERROR: {result.stderr}")
        return None
    
    # Backup results
    backup_results(scheduler_type.lower())
    
    return elapsed

def analyze_results():
    """Compare results from both schedulers"""
    print(f"\n{'='*70}")
    print("COMPARATIVE ANALYSIS")
    print(f"{'='*70}\n")
    
    # Load results
    ml_audit = pd.read_csv('data/comparison/ml/orchestrator_audit.csv')
    ea_audit = pd.read_csv('data/comparison/energy_aware/orchestrator_audit.csv')
    
    results = {
        'Scheduler': ['ML-Based', 'Energy-Aware'],
        'Total Tasks': [len(ml_audit), len(ea_audit)],
        'Success Rate (%)': [
            (ml_audit['success_flag'].sum() / len(ml_audit)) * 100,
            (ea_audit['success_flag'].sum() / len(ea_audit)) * 100
        ],
        'Deadline Misses': [
            ml_audit['finished_in_time'].eq(False).sum(),
            ea_audit['finished_in_time'].eq(False).sum()
        ],
        'Total Energy (J)': [
            ml_audit['energy_cost'].sum(),
            ea_audit['energy_cost'].sum()
        ],
        'Avg Energy/Task (J)': [
            ml_audit['energy_cost'].mean(),
            ea_audit['energy_cost'].mean()
        ],
        'Avg Slack (s)': [
            ml_audit['slack_s'].mean(),
            ea_audit['slack_s'].mean()
        ]
    }
    
    df = pd.DataFrame(results)
    
    # Print comparison table
    print("\n📊 Performance Comparison:")
    print("="*80)
    print(df.to_string(index=False))
    print("="*80)
    
    # Calculate improvements
    energy_savings = ((results['Total Energy (J)'][0] - results['Total Energy (J)'][1]) / 
                     results['Total Energy (J)'][0]) * 100
    
    print(f"\n💡 Key Findings:")
    print(f"  • Energy Savings: {energy_savings:+.2f}%")
    print(f"  • Success Rate Difference: {results['Success Rate (%)'][1] - results['Success Rate (%)'][0]:+.2f}%")
    
    # Save comparison
    df.to_csv('data/comparison/summary.csv', index=False)
    print(f"\n✅ Saved comparison to data/comparison/summary.csv")
    
    return df, ml_audit, ea_audit

def create_visualizations(df, ml_audit, ea_audit):
    """Generate comparison charts"""
    fig, axes = plt.subplots(2, 2, figsize=(16, 12))
    
    # 1. Energy Comparison
    axes[0, 0].bar(['ML-Based', 'Energy-Aware'], 
                   df['Total Energy (J)'], 
                   color=['steelblue', 'green'])
    axes[0, 0].set_ylabel('Total Energy (Joules)', fontsize=12)
    axes[0, 0].set_title('Total Energy Consumption', fontsize=14, fontweight='bold')
    axes[0, 0].grid(True, alpha=0.3, axis='y')
    
    # 2. Success Rate Comparison
    axes[0, 1].bar(['ML-Based', 'Energy-Aware'], 
                   df['Success Rate (%)'], 
                   color=['coral', 'lightgreen'])
    axes[0, 1].set_ylabel('Success Rate (%)', fontsize=12)
    axes[0, 1].set_title('Task Success Rate', fontsize=14, fontweight='bold')
    axes[0, 1].set_ylim([95, 100])
    axes[0, 1].grid(True, alpha=0.3, axis='y')
    
    # 3. Energy Distribution (Box Plot)
    data = [ml_audit['energy_cost'].dropna(), ea_audit['energy_cost'].dropna()]
    axes[1, 0].boxplot(data, labels=['ML-Based', 'Energy-Aware'])
    axes[1, 0].set_ylabel('Energy per Task (Joules)', fontsize=12)
    axes[1, 0].set_title('Energy Distribution', fontsize=14, fontweight='bold')
    axes[1, 0].grid(True, alpha=0.3, axis='y')
    
    # 4. Node Utilization
    ml_nodes = ml_audit.groupby('assigned_node').size()
    ea_nodes = ea_audit.groupby('assigned_node').size()
    
    x = range(max(len(ml_nodes), len(ea_nodes)))
    width = 0.35
    
    axes[1, 1].bar([i - width/2 for i in range(len(ml_nodes))], 
                   ml_nodes.values, width, label='ML-Based', color='steelblue')
    axes[1, 1].bar([i + width/2 for i in range(len(ea_nodes))], 
                   ea_nodes.values, width, label='Energy-Aware', color='green')
    axes[1, 1].set_xlabel('Node ID', fontsize=12)
    axes[1, 1].set_ylabel('Tasks Assigned', fontsize=12)
    axes[1, 1].set_title('Node Utilization', fontsize=14, fontweight='bold')
    axes[1, 1].legend()
    axes[1, 1].grid(True, alpha=0.3, axis='y')
    
    plt.tight_layout()
    plt.savefig('data/comparison/scheduler_comparison.png', dpi=300, bbox_inches='tight')
    print(f"✅ Saved visualization to data/comparison/scheduler_comparison.png")
    plt.close()

def main():
    """Run complete comparison experiment"""
    print("\n🔬 Starting Scheduler Comparison Experiment\n")
    
    # Run both schedulers
    ml_time = run_scheduler("ML", {})
    ea_time = run_scheduler("Energy-Aware", {})
    
    # Analyze results
    df, ml_audit, ea_audit = analyze_results()
    
    # Create visualizations
    create_visualizations(df, ml_audit, ea_audit)
    
    print(f"\n{'='*70}")
    print("✅ Comparison Complete!")
    print(f"{'='*70}")
    print(f"\nResults saved in: data/comparison/")
    print(f"  • summary.csv - Performance metrics")
    print(f"  • scheduler_comparison.png - Visual comparison")
    print(f"  • ml/ - ML scheduler detailed results")
    print(f"  • energy_aware/ - Energy-aware scheduler detailed results\n")

if __name__ == '__main__':
    main()
