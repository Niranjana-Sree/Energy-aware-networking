"""
process.py - Data Processing for ML Training
Prepares feature datasets from simulation CSVs
"""

import pandas as pd
import numpy as np
import json
from pathlib import Path


def load_simulation_data():
    """Load all simulation CSV files"""
    print("Loading simulation data...")
    
    tasks_df = pd.read_csv("data/raw/tasks.csv")
    audit_df = pd.read_csv("data/raw/orchestrator_audit.csv")
    nodes_df = pd.read_csv("data/raw/node_logs.csv")
    
    print(f"  Tasks: {len(tasks_df)} rows")
    print(f"  Audit logs: {len(audit_df)} rows")
    print(f"  Node snapshots: {len(nodes_df)} rows")
    
    return tasks_df, audit_df, nodes_df


def create_priority_features(tasks_df):
    """
    Create feature dataset for Priority Model (Decision Tree)
    
    Features: task characteristics that predict priority
    Label: priority_score (ground truth)
    """
    print("\nCreating priority model features...")
    
    features = []
    
    for idx, task in tasks_df.iterrows():
        # Parse bundle summary JSON
        bundle = json.loads(task['bundle_summary_json'])
        
        # Extract features
        feature_row = {
            'task_id': task['task_id'],
            
            # Task type (one-hot encoded)
            'type_emergency': 1 if task['task_type'] == 'emergency' else 0,
            'type_vitals': 1 if task['task_type'] == 'vitals' else 0,
            'type_environmental': 1 if task['task_type'] == 'environmental' else 0,
            'type_admin': 1 if task['task_type'] == 'admin' else 0,
            
            # Bundle summary values
            'max_pressure': bundle.get('max_pressure', 0) or 0,
            'min_spo2': bundle.get('min_spo2', 100) or 100,
            'max_heart_rate': bundle.get('max_heart_rate', 0) or 0,
            'motion_flag': 1 if bundle.get('motion_flag', False) else 0,
            'temp_celsius': bundle.get('temp_celsius', 22) or 22,
            
            # Priority hint from gateway (one-hot)
            'hint_high': 1 if task['priority_hint'] == 'HIGH' else 0,
            'hint_medium': 1 if task['priority_hint'] == 'MEDIUM' else 0,
            'hint_low': 1 if task['priority_hint'] == 'LOW' else 0,
            
            # Task characteristics
            'est_exec_time_ms': task['est_exec_time_ms'],
            'task_size_kb': task['task_size_kb'],
            'ttl_seconds': task['ttl_seconds'],
            'propagation_delay_s': task['propagation_delay_s'],
            
            # Label (what we want to predict)
            'priority_score': task['priority_score'],
            'priority_label': task['priority_label']
        }
        
        features.append(feature_row)
    
    priority_df = pd.DataFrame(features)
    print(f"  Created {len(priority_df)} feature rows with {len(priority_df.columns)} columns")
    
    return priority_df


def create_reliability_features(tasks_df, audit_df, nodes_df):
    """
    Create feature dataset for Reliability Model (Random Forest)
    
    Features: node snapshot + task characteristics
    Label: success (task completed successfully)
    """
    print("\nCreating reliability model features...")
    
    # Merge tasks with audit logs to get assignment info
    merged = pd.merge(
        tasks_df,
        audit_df,
        on='task_id',
        how='inner'
    )
    
    # Filter only completed tasks (have success outcome)
    completed = merged[merged['success_flag'].notna()].copy()
    
    print(f"  Found {len(completed)} completed tasks with outcomes")
    
    features = []
    
    for idx, row in completed.iterrows():
        # Find nearest node snapshot at assignment time
        node_id = row['assigned_node']
        assign_time = row['t_assign_ts']
        
        # Get node snapshot closest to assignment time
        node_snapshots = nodes_df[
            (nodes_df['node_id'] == node_id) &
            (nodes_df['snapshot_ts'] <= assign_time)
        ].sort_values('snapshot_ts', ascending=False)
        
        if len(node_snapshots) == 0:
            # No snapshot available, skip
            continue
        
        node_snapshot = node_snapshots.iloc[0]
        
        # Create feature row
        feature_row = {
            'task_id': row['task_id'],
            
            # Node state at assignment time
            'cpu_load': node_snapshot['cpu_load'],
            'battery_level': node_snapshot['battery_level'],
            'queue_length': node_snapshot['queue_length'],
            'success_rate': node_snapshot['success_rate'],
            'tasks_completed': node_snapshot['completed_tasks'],
            'reliability_score': node_snapshot['reliability_score'],
            'rtt_ms': node_snapshot['rtt_ms'],
            'uptime_s': node_snapshot['uptime_s'],
            'cpu_capacity': node_snapshot['cpu_capacity'],
            'recent_failures': node_snapshot['recent_failures'],
            
            # Node state (one-hot)
            'state_active': 1 if node_snapshot['node_state'] == 'active' else 0,
            'state_quarantine': 1 if node_snapshot['node_state'] == 'quarantine' else 0,
            
            # Task characteristics
            'est_exec_time_ms': row['est_exec_time_ms'],
            'task_size_kb': row['task_size_kb'],
            'priority_score': row['priority_score'],
            'slack_s': row['slack_s'] if pd.notna(row['slack_s']) else 0,
            
            # Label (what we want to predict)
            'success': 1 if row['success_flag'] == True else 0
        }
        
        features.append(feature_row)
    
    reliability_df = pd.DataFrame(features)
    print(f"  Created {len(reliability_df)} feature rows with {len(reliability_df.columns)} columns")
    
    return reliability_df


def main():
    """Main processing pipeline"""
    print("="*60)
    print("ML Feature Preparation - Phase C")
    print("="*60)
    
    # Create output directory
    Path("data/processed").mkdir(parents=True, exist_ok=True)
    
    # Load data
    tasks_df, audit_df, nodes_df = load_simulation_data()
    
    # Create priority features
    priority_features = create_priority_features(tasks_df)
    priority_output = "data/processed/priority_features.csv"
    priority_features.to_csv(priority_output, index=False)
    print(f"\n✅ Saved priority features to {priority_output}")
    
    # Create reliability features
    reliability_features = create_reliability_features(tasks_df, audit_df, nodes_df)
    reliability_output = "data/processed/reliability_features.csv"
    reliability_features.to_csv(reliability_output, index=False)
    print(f"✅ Saved reliability features to {reliability_output}")
    
    # Summary statistics
    print("\n" + "="*60)
    print("Feature Preparation Complete!")
    print("="*60)
    print(f"\nPriority Model Dataset:")
    print(f"  Rows: {len(priority_features)}")
    print(f"  Features: {len(priority_features.columns) - 3}")  # Exclude task_id, label columns
    print(f"  Label distribution:")
    print(priority_features['priority_label'].value_counts())
    
    print(f"\nReliability Model Dataset:")
    print(f"  Rows: {len(reliability_features)}")
    print(f"  Features: {len(reliability_features.columns) - 2}")  # Exclude task_id, label
    print(f"  Success rate: {reliability_features['success'].mean()*100:.2f}%")


if __name__ == "__main__":
    main()
