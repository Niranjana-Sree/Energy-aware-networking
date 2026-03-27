#!/usr/bin/env python3
"""
Generate visualizations from simulation results.
Saves charts to figures/ directory.
"""

import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import os

# Set style
sns.set_style("whitegrid")
plt.rcParams['figure.figsize'] = (10, 6)
plt.rcParams['font.size'] = 10

# Create figures directory
os.makedirs('figures', exist_ok=True)

# Load data
print("Loading simulation data...")
audit = pd.read_csv('data/raw/orchestrator_audit.csv')
tasks = pd.read_csv('data/raw/tasks.csv')
nodes = pd.read_csv('data/raw/node_logs.csv')

print(f"Loaded {len(audit)} audit records, {len(tasks)} tasks, {len(nodes)} node snapshots\n")

# ============================================================
# 1. Task Distribution Across Nodes
# ============================================================
print("Generating Chart 1: Task Distribution...")
fig, ax = plt.subplots()
task_dist = audit['assigned_node'].value_counts().sort_index()
ax.bar(task_dist.index, task_dist.values, color='steelblue', alpha=0.8)
ax.set_xlabel('Node ID')
ax.set_ylabel('Number of Tasks')
ax.set_title('Task Distribution Across Fog Nodes')
ax.grid(axis='y', alpha=0.3)
plt.xticks(rotation=45)
plt.tight_layout()
plt.savefig('figures/1_task_distribution.png', dpi=300, bbox_inches='tight')
plt.close()
print("  ✅ Saved: figures/1_task_distribution.png")

# ============================================================
# 2. Success Rate by Node
# ============================================================
print("Generating Chart 2: Success Rates...")
fig, ax = plt.subplots()
success_by_node = audit.groupby('assigned_node')['success_flag'].agg(['sum', 'count'])
success_by_node['rate'] = success_by_node['sum'] / success_by_node['count'] * 100
ax.bar(success_by_node.index, success_by_node['rate'], color='forestgreen', alpha=0.8)
ax.set_xlabel('Node ID')
ax.set_ylabel('Success Rate (%)')
ax.set_title('Task Success Rate by Node')
ax.set_ylim([90, 101])
ax.axhline(y=95, color='red', linestyle='--', linewidth=1, alpha=0.5, label='95% threshold')
ax.legend()
ax.grid(axis='y', alpha=0.3)
plt.xticks(rotation=45)
plt.tight_layout()
plt.savefig('figures/2_success_rates.png', dpi=300, bbox_inches='tight')
plt.close()
print("  ✅ Saved: figures/2_success_rates.png")

# ============================================================
# 3. Assignment Reasons Breakdown
# ============================================================
print("Generating Chart 3: Assignment Reasons...")
fig, ax = plt.subplots()
assignment_reasons = audit['assignment_reason'].value_counts()
colors = ['#3498db', '#e74c3c', '#2ecc71', '#f39c12']
wedges, texts, autotexts = ax.pie(
    assignment_reasons.values, 
    labels=assignment_reasons.index,
    autopct='%1.1f%%',
    startangle=90,
    colors=colors[:len(assignment_reasons)]
)
ax.set_title('Assignment Strategy Distribution')
plt.setp(autotexts, size=9, weight="bold")
plt.tight_layout()
plt.savefig('figures/3_assignment_reasons.png', dpi=300, bbox_inches='tight')
plt.close()
print("  ✅ Saved: figures/3_assignment_reasons.png")

# ============================================================
# 4. Priority Age Distribution
# ============================================================
print("Generating Chart 4: Priority Distribution...")
fig, ax = plt.subplots()
priority_bins = pd.cut(audit['priority_age'], 
                       bins=[0, 0.4, 0.6, 0.8, 1.0], 
                       labels=['Low\n(0-0.4)', 'Medium\n(0.4-0.6)', 
                               'High\n(0.6-0.8)', 'Critical\n(0.8-1.0)'])
priority_dist = priority_bins.value_counts().sort_index()
ax.bar(range(len(priority_dist)), priority_dist.values, 
       color=['#95a5a6', '#3498db', '#e67e22', '#e74c3c'], alpha=0.8)
ax.set_xticks(range(len(priority_dist)))
ax.set_xticklabels(priority_dist.index)
ax.set_ylabel('Number of Tasks')
ax.set_title('Task Priority Distribution (with Aging)')
ax.grid(axis='y', alpha=0.3)
plt.tight_layout()
plt.savefig('figures/4_priority_distribution.png', dpi=300, bbox_inches='tight')
plt.close()
print("  ✅ Saved: figures/4_priority_distribution.png")

# ============================================================
# 5. Slack Time Distribution
# ============================================================
print("Generating Chart 5: Slack Time Distribution...")
fig, ax = plt.subplots()
slack_bins = pd.cut(audit['slack_s'], 
                    bins=[0, 1, 5, 20, 100, 600],
                    labels=['<1s', '1-5s', '5-20s', '20-100s', '>100s'])
slack_dist = slack_bins.value_counts().sort_index()
ax.bar(range(len(slack_dist)), slack_dist.values, color='darkorange', alpha=0.8)
ax.set_xticks(range(len(slack_dist)))
ax.set_xticklabels(slack_dist.index)
ax.set_ylabel('Number of Tasks')
ax.set_title('Slack Time Distribution')
ax.grid(axis='y', alpha=0.3)
plt.tight_layout()
plt.savefig('figures/5_slack_distribution.png', dpi=300, bbox_inches='tight')
plt.close()
print("  ✅ Saved: figures/5_slack_distribution.png")

# ============================================================
# 6. Node CPU Load Over Time
# ============================================================
print("Generating Chart 6: CPU Load Over Time...")
fig, ax = plt.subplots(figsize=(12, 6))
# Sample every 100 snapshots for readability
sampled_nodes = nodes[nodes.index % 100 == 0]
for node_id in sorted(sampled_nodes['node_id'].unique()):
    node_data = sampled_nodes[sampled_nodes['node_id'] == node_id]
    ax.plot(node_data['snapshot_ts'], node_data['cpu_load'], 
            label=node_id, alpha=0.7, linewidth=1.5)
ax.set_xlabel('Simulation Time (seconds)')
ax.set_ylabel('CPU Load')
ax.set_title('Node CPU Load Over Time')
ax.legend(bbox_to_anchor=(1.05, 1), loc='upper left', fontsize=8)
ax.grid(alpha=0.3)
plt.tight_layout()
plt.savefig('figures/6_cpu_load_timeline.png', dpi=300, bbox_inches='tight')
plt.close()
print("  ✅ Saved: figures/6_cpu_load_timeline.png")

# ============================================================
# 7. Reliability Score Evolution
# ============================================================
print("Generating Chart 7: Reliability Evolution...")
fig, ax = plt.subplots(figsize=(12, 6))
sampled_nodes = nodes[nodes.index % 100 == 0]
for node_id in sorted(sampled_nodes['node_id'].unique()):
    node_data = sampled_nodes[sampled_nodes['node_id'] == node_id]
    ax.plot(node_data['snapshot_ts'], node_data['reliability_score'], 
            label=node_id, alpha=0.7, linewidth=1.5)
ax.set_xlabel('Simulation Time (seconds)')
ax.set_ylabel('Reliability Score')
ax.set_title('Node Reliability Score Evolution')
ax.legend(bbox_to_anchor=(1.05, 1), loc='upper left', fontsize=8)
ax.grid(alpha=0.3)
plt.tight_layout()
plt.savefig('figures/7_reliability_evolution.png', dpi=300, bbox_inches='tight')
plt.close()
print("  ✅ Saved: figures/7_reliability_evolution.png")

# ============================================================
# Summary Statistics
# ============================================================
print("\n" + "="*60)
print("VISUALIZATION SUMMARY")
print("="*60)
print(f"Total tasks: {len(audit)}")
print(f"Nodes: {audit['assigned_node'].nunique()}")
print(f"Overall success rate: {audit['success_flag'].mean()*100:.2f}%")
print(f"Deadline miss rate: {(audit['finished_in_time']==False).sum()/len(audit)*100:.2f}%")
print(f"\nAll visualizations saved to 'figures/' directory")
print("="*60)
