"""
Generate Tables 2 & 3: ML vs RIEGO vs FCFS comparison
Uses actual simulation data from all three schedulers
"""
import pandas as pd
import numpy as np
from pathlib import Path

def generate_table2():
    """Table 2: Overall Performance Comparison"""
    print("\n" + "="*80)
    print("TABLE 2: ML vs RIEGO vs FCFS - MAIN RESULTS")
    print("="*80)
    
    # Load actual data from all three schedulers
    ml_audit = pd.read_csv('data/comparison/ml/orchestrator_audit.csv')
    riego_audit = pd.read_csv('data/comparison/riego/orchestrator_audit.csv')
    fcfs_audit = pd.read_csv('data/comparison/fcfs/orchestrator_audit.csv')
    
    # Calculate metrics for each scheduler
    def calc_metrics(audit_df, name):
        total = len(audit_df)
        successful = audit_df['success_flag'].sum()
        failed = total - successful
        success_rate = (successful / total) * 100
        deadline_misses = audit_df['finished_in_time'].eq(False).sum()
        miss_rate = (deadline_misses / total) * 100
        avg_exec = audit_df['exec_time_actual_s'].mean() * 1000  # to ms
        avg_slack = audit_df['slack_s'].mean()
        
        return {
            'Total Tasks': total,
            'Successful Tasks': successful,
            'Failed Tasks': failed,
            'Success Rate (%)': f'{success_rate:.2f}',
            'Deadline Misses': deadline_misses,
            'Miss Rate (%)': f'{miss_rate:.2f}',
            'Avg Exec Time (ms)': f'{avg_exec:.2f}',
            'Avg Slack (s)': f'{avg_slack:.2f}'
        }
    
    # Create comparison table
    data = {
        'Metric': [
            'Total Tasks',
            'Successful Tasks',
            'Failed Tasks',
            'Success Rate (%)',
            'Deadline Misses',
            'Miss Rate (%)',
            'Avg Exec Time (ms)',
            'Avg Slack (s)'
        ],
        'ML-Based (Proposed)': list(calc_metrics(ml_audit, 'ML').values()),
        'RIEGO': list(calc_metrics(riego_audit, 'RIEGO').values()),
        'FCFS': list(calc_metrics(fcfs_audit, 'FCFS').values())
    }
    
    df = pd.DataFrame(data)
    print("\n" + df.to_string(index=False))
    
    # Save
    Path('data/reports').mkdir(parents=True, exist_ok=True)
    df.to_csv('data/reports/table2_main_results.csv', index=False)
    
    # Generate LaTeX
    latex = r"""\begin{table*}[ht]
\centering
\caption{Comparative Performance Analysis: ML-Based vs RIEGO vs FCFS}
\label{tab:main_results}
\begin{tabular}{|l|c|c|c|}
\hline
\textbf{Metric} & \textbf{ML-Based} & \textbf{RIEGO} & \textbf{FCFS} \\
\hline
"""
    for _, row in df.iterrows():
        latex += f"{row['Metric']} & {row['ML-Based (Proposed)']} & {row['RIEGO']} & {row['FCFS']} \\\\\n"
    latex += r"""\hline
\end{tabular}
\end{table*}
"""
    
    with open('data/reports/table2_main_results.tex', 'w') as f:
        f.write(latex)
    
    print(f"\n✅ Saved: table2_main_results.csv + .tex")

def generate_table3():
    """Table 3: Reliability Impact"""
    print("\n" + "="*80)
    print("TABLE 3: RELIABILITY IMPACT (ML vs RIEGO vs FCFS)")
    print("="*80)
    
    # Load node logs and audit data
    ml_nodes = pd.read_csv('data/comparison/ml/node_logs.csv')
    riego_nodes = pd.read_csv('data/comparison/riego/node_logs.csv')
    fcfs_nodes = pd.read_csv('data/comparison/fcfs/node_logs.csv')
    
    ml_audit = pd.read_csv('data/comparison/ml/orchestrator_audit.csv')
    riego_audit = pd.read_csv('data/comparison/riego/orchestrator_audit.csv')
    fcfs_audit = pd.read_csv('data/comparison/fcfs/orchestrator_audit.csv')
    
    def calc_reliability_metrics(nodes_df, audit_df):
        # Get final node states
        final = nodes_df[nodes_df['snapshot_ts'] == nodes_df['snapshot_ts'].max()]
        avg_node_reliability = final['reliability_score'].mean()
        avg_node_success = final['success_rate'].mean() * 100
        
        # Task metrics
        failed = audit_df['success_flag'].eq(False).sum()
        total = len(audit_df)
        task_success = ((total - failed) / total) * 100
        
        # Assigned reliability
        avg_assigned = audit_df['assigned_node_reliability'].mean()
        
        return {
            'Avg Node Reliability': f'{avg_node_reliability:.3f}',
            'Avg Assigned Reliability': f'{avg_assigned:.3f}',
            'Node Success Rate (%)': f'{avg_node_success:.2f}',
            'Failed Tasks': failed,
            'Task Success Rate (%)': f'{task_success:.2f}'
        }
    
    # Create table
    ml_metrics = calc_reliability_metrics(ml_nodes, ml_audit)
    riego_metrics = calc_reliability_metrics(riego_nodes, riego_audit)
    fcfs_metrics = calc_reliability_metrics(fcfs_nodes, fcfs_audit)
    
    data = {
        'Scheduler': ['ML-Based (Proposed)', 'RIEGO', 'FCFS'],
        'Avg Node Reliability': [
            ml_metrics['Avg Node Reliability'],
            riego_metrics['Avg Node Reliability'],
            fcfs_metrics['Avg Node Reliability']
        ],
        'Avg Assigned Reliability': [
            ml_metrics['Avg Assigned Reliability'],
            riego_metrics['Avg Assigned Reliability'],
            fcfs_metrics['Avg Assigned Reliability']
        ],
        'Node Success Rate (%)': [
            ml_metrics['Node Success Rate (%)'],
            riego_metrics['Node Success Rate (%)'],
            fcfs_metrics['Node Success Rate (%)']
        ],
        'Failed Tasks': [
            ml_metrics['Failed Tasks'],
            riego_metrics['Failed Tasks'],
            fcfs_metrics['Failed Tasks']
        ],
        'Task Success Rate (%)': [
            ml_metrics['Task Success Rate (%)'],
            riego_metrics['Task Success Rate (%)'],
            fcfs_metrics['Task Success Rate (%)']
        ]
    }
    
    df = pd.DataFrame(data)
    print("\n" + df.to_string(index=False))
    
    # Save
    df.to_csv('data/reports/table3_reliability_impact.csv', index=False)
    
    # LaTeX
    latex = r"""\begin{table*}[ht]
\centering
\caption{Impact of Reliability-Aware Scheduling}
\label{tab:reliability_impact}
\begin{tabular}{|l|c|c|c|c|c|}
\hline
\textbf{Scheduler} & \textbf{Avg Node} & \textbf{Avg Assigned} & \textbf{Node Success} & \textbf{Failed} & \textbf{Task Success} \\
 & \textbf{Reliability} & \textbf{Reliability} & \textbf{Rate (\%)} & \textbf{Tasks} & \textbf{Rate (\%)} \\
\hline
"""
    for _, row in df.iterrows():
        latex += f"{row['Scheduler']} & {row['Avg Node Reliability']} & {row['Avg Assigned Reliability']} & {row['Node Success Rate (%)']} & {row['Failed Tasks']} & {row['Task Success Rate (%)']} \\\\\n"
    
    latex += r"""\hline
\end{tabular}
\end{table*}
"""
    
    with open('data/reports/table3_reliability_impact.tex', 'w') as f:
        f.write(latex)
    
    print(f"\n✅ Saved: table3_reliability_impact.csv + .tex")

def main():
    print("\n" + "="*80)
    print("📊 GENERATING COMPARISON TABLES")
    print("="*80)
    
    generate_table2()
    generate_table3()
    
    print("\n" + "="*80)
    print("✅ TABLES GENERATED!")
    print("="*80)
    print("\n📁 Files in data/reports/:")
    print("   📄 table2_main_results.csv + .tex")
    print("   📄 table3_reliability_impact.csv + .tex")
    print("\n✨ Ready for your paper!\n")

if __name__ == '__main__':
    main()
