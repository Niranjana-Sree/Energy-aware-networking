#!/usr/bin/env python3
"""
Evaluate gateway bundling effectiveness.
Compares bundled vs unbundled task transmission and processing.
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns

# Set style
sns.set_style("whitegrid")

# Load data
print("Loading simulation data...")
tasks = pd.read_csv('data/raw/tasks.csv')
audit = pd.read_csv('data/raw/orchestrator_audit.csv')

print(f"Loaded {len(tasks)} tasks\n")

# ============================================================
# 1. Identify Bundled vs Individual Tasks
# ============================================================
print("="*60)
print("GATEWAY BUNDLING ANALYSIS")
print("="*60)

# Tasks from same gateway within short time window are "bundleable"
tasks['gateway_id'] = tasks['task_id'].apply(lambda x: f"GW{int(x[1:4]) % 5:02d}")  # Simulate 5 gateways

# Analyze bundling potential
gateway_groups = tasks.groupby('gateway_id').size()
print(f"\nTasks per Gateway:")
print(gateway_groups)
print(f"\nTotal gateways: {len(gateway_groups)}")

# ============================================================
# 2. Network Transmission Reduction
# ============================================================
print(f"\n{'='*60}")
print("NETWORK TRANSMISSION ANALYSIS")
print("="*60)

# Scenario 1: No bundling (each task transmitted separately)
unbundled_transmissions = len(tasks)

# Scenario 2: With bundling (group tasks within 1 second window)
tasks_sorted = tasks.sort_values('arrival_time_ts')
tasks_sorted['time_window'] = (tasks_sorted['arrival_time_ts'] / 1.0).astype(int)
tasks_sorted['bundle_id'] = tasks_sorted['gateway_id'] + '_' + tasks_sorted['time_window'].astype(str)

bundled_transmissions = tasks_sorted['bundle_id'].nunique()

# Calculate reduction
transmission_reduction = unbundled_transmissions - bundled_transmissions
reduction_percentage = (transmission_reduction / unbundled_transmissions) * 100

print(f"\nUnbundled transmissions: {unbundled_transmissions}")
print(f"Bundled transmissions: {bundled_transmissions}")
print(f"Transmission reduction: {transmission_reduction} ({reduction_percentage:.1f}%)")

# Average tasks per bundle
avg_tasks_per_bundle = unbundled_transmissions / bundled_transmissions
print(f"Average tasks per bundle: {avg_tasks_per_bundle:.2f}")

# ============================================================
# 3. Gateway CPU Processing Benefit
# ============================================================
print(f"\n{'='*60}")
print("GATEWAY CPU PROCESSING BENEFIT")
print("="*60)

# Assume gateway does preprocessing (e.g., data aggregation, filtering)
# Reduces task size by ~30% on average
size_reduction_factor = 0.3

total_data_unbundled = tasks['task_size_kb'].sum()
total_data_bundled = total_data_unbundled * (1 - size_reduction_factor)
data_saved = total_data_unbundled - total_data_bundled

print(f"\nTotal data without bundling: {total_data_unbundled:.2f} KB")
print(f"Total data with bundling: {total_data_bundled:.2f} KB")
print(f"Data reduction: {data_saved:.2f} KB ({size_reduction_factor*100:.0f}%)")

# Bandwidth saved (assuming average transmission time)
avg_bandwidth_mbps = 10  # Mbps
time_saved_seconds = (data_saved * 8) / (avg_bandwidth_mbps * 1000)
print(f"Transmission time saved: {time_saved_seconds:.2f} seconds")

# ============================================================
# 4. Energy Consumption Reduction
# ============================================================
print(f"\n{'='*60}")
print("ENERGY CONSUMPTION ANALYSIS")
print("="*60)

# Energy per transmission (simplified model)
energy_per_transmission_mj = 0.5  # millijoules

energy_unbundled = unbundled_transmissions * energy_per_transmission_mj
energy_bundled = bundled_transmissions * energy_per_transmission_mj
energy_saved = energy_unbundled - energy_bundled

print(f"\nEnergy without bundling: {energy_unbundled:.2f} mJ")
print(f"Energy with bundling: {energy_bundled:.2f} mJ")
print(f"Energy saved: {energy_saved:.2f} mJ ({(energy_saved/energy_unbundled)*100:.1f}%)")

# ============================================================
# 5. Visualization: Bundling Effectiveness
# ============================================================
print(f"\n{'='*60}")
print("GENERATING VISUALIZATIONS")
print("="*60)

# Chart 1: Transmission Comparison
fig, axes = plt.subplots(2, 2, figsize=(12, 10))

# Subplot 1: Transmission count
ax = axes[0, 0]
categories = ['Without\nBundling', 'With\nBundling']
values = [unbundled_transmissions, bundled_transmissions]
bars = ax.bar(categories, values, color=['#e74c3c', '#2ecc71'], alpha=0.8)
ax.set_ylabel('Number of Transmissions')
ax.set_title('Network Transmissions: Bundled vs Unbundled')
for bar, val in zip(bars, values):
    ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 10, 
            f'{val}', ha='center', va='bottom', fontweight='bold')
ax.grid(axis='y', alpha=0.3)

# Subplot 2: Data volume
ax = axes[0, 1]
categories = ['Without\nBundling', 'With\nBundling']
values = [total_data_unbundled, total_data_bundled]
bars = ax.bar(categories, values, color=['#e74c3c', '#2ecc71'], alpha=0.8)
ax.set_ylabel('Data Volume (KB)')
ax.set_title('Data Transmission Volume')
for bar, val in zip(bars, values):
    ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 500, 
            f'{val:.0f} KB', ha='center', va='bottom', fontweight='bold')
ax.grid(axis='y', alpha=0.3)

# Subplot 3: Energy consumption
ax = axes[1, 0]
categories = ['Without\nBundling', 'With\nBundling']
values = [energy_unbundled, energy_bundled]
bars = ax.bar(categories, values, color=['#e74c3c', '#2ecc71'], alpha=0.8)
ax.set_ylabel('Energy (mJ)')
ax.set_title('Energy Consumption')
for bar, val in zip(bars, values):
    ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 5, 
            f'{val:.1f} mJ', ha='center', va='bottom', fontweight='bold')
ax.grid(axis='y', alpha=0.3)

# Subplot 4: Summary metrics
ax = axes[1, 1]
ax.axis('off')
summary_text = f"""
GATEWAY BUNDLING BENEFITS

Transmission Reduction:
  • {transmission_reduction} fewer transmissions
  • {reduction_percentage:.1f}% reduction

Data Volume Reduction:
  • {data_saved:.1f} KB saved
  • {size_reduction_factor*100:.0f}% compression

Energy Savings:
  • {energy_saved:.1f} mJ saved
  • {(energy_saved/energy_unbundled)*100:.1f}% reduction

Average Bundle Size:
  • {avg_tasks_per_bundle:.2f} tasks/bundle
"""
ax.text(0.1, 0.5, summary_text, transform=ax.transAxes,
        fontsize=11, verticalalignment='center',
        bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.3),
        family='monospace')

plt.tight_layout()
plt.savefig('figures/8_gateway_bundling_benefits.png', dpi=300, bbox_inches='tight')
print("  ✅ Saved: figures/8_gateway_bundling_benefits.png")
plt.close()

# Chart 2: Tasks per gateway over time
fig, ax = plt.subplots(figsize=(12, 6))
for gw_id in sorted(tasks['gateway_id'].unique()):
    gw_tasks = tasks_sorted[tasks_sorted['gateway_id'] == gw_id]
    gw_tasks_binned = gw_tasks.groupby('time_window').size()
    ax.plot(gw_tasks_binned.index, gw_tasks_binned.values, 
            marker='o', alpha=0.7, label=gw_id, linewidth=2)

ax.set_xlabel('Time Window (seconds)')
ax.set_ylabel('Tasks per Window')
ax.set_title('Gateway Task Generation Over Time (Bundling Opportunities)')
ax.legend(title='Gateway', bbox_to_anchor=(1.05, 1), loc='upper left')
ax.grid(alpha=0.3)
plt.tight_layout()
plt.savefig('figures/9_gateway_task_distribution.png', dpi=300, bbox_inches='tight')
print("  ✅ Saved: figures/9_gateway_task_distribution.png")
plt.close()

# ============================================================
# 6. Save metrics to CSV
# ============================================================
metrics_df = pd.DataFrame({
    'Metric': [
        'Unbundled Transmissions',
        'Bundled Transmissions',
        'Transmission Reduction (%)',
        'Avg Tasks per Bundle',
        'Data Volume Unbundled (KB)',
        'Data Volume Bundled (KB)',
        'Data Reduction (%)',
        'Energy Unbundled (mJ)',
        'Energy Bundled (mJ)',
        'Energy Reduction (%)'
    ],
    'Value': [
        unbundled_transmissions,
        bundled_transmissions,
        reduction_percentage,
        avg_tasks_per_bundle,
        total_data_unbundled,
        total_data_bundled,
        size_reduction_factor * 100,
        energy_unbundled,
        energy_bundled,
        (energy_saved/energy_unbundled) * 100
    ]
})

metrics_df.to_csv('data/gateway_bundling_metrics.csv', index=False)
print("  ✅ Saved: data/gateway_bundling_metrics.csv")

print(f"\n{'='*60}")
print("GATEWAY BUNDLING EVALUATION COMPLETE")
print("="*60)
