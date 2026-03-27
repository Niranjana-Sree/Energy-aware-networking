#!/usr/bin/env python3
"""
ML-Based IoMT Task Scheduler.
Uses trained Decision Tree (priority) and Random Forest (reliability) models.

Phase F: Intelligent task routing based on ML predictions.
"""

import joblib
import numpy as np
import pandas as pd
from typing import Dict, List, Tuple

class MLScheduler:
    """ML-based scheduler for IoMT tasks."""
    
    def __init__(self):
        """Load trained ML models and feature names."""
        print("Initializing ML Scheduler...")
        
        # Load models
        self.priority_model = joblib.load("models/priority_dt.joblib")
        self.reliability_model = joblib.load("models/reliability_rf.joblib")
        
        # Load feature names
        with open("models/priority_features.txt", 'r') as f:
            self.priority_features = [line.strip() for line in f]
        
        with open("models/reliability_features.txt", 'r') as f:
            self.reliability_features = [line.strip() for line in f]
        
        print(f"  ✅ Priority model loaded ({len(self.priority_features)} features)")
        print(f"  ✅ Reliability model loaded ({len(self.reliability_features)} features)")
    
        
    def score_to_label(self, score: float) -> str:
        """
        Convert continuous priority score to categorical label.
        Used for logging and display purposes only.
        
        Args:
            score: Priority score [0, 1]
        
        Returns:
            Priority label: Critical/High/Medium/Low
        """
        if score >= 0.9:
            return "Critical"
        elif score >= 0.7:
            return "High"
        elif score >= 0.4:
            return "Medium"
        else:
            return "Low"

    
    def predict_priority(self, task: Dict) -> Tuple[float, str]:
        """
        Predict task priority using Decision Tree Regressor.
        
        Args:
            task: Task dictionary with features
        
        Returns:
            (priority_score, priority_label)
        """
        # Extract features in correct order
        features = []
        for feat in self.priority_features:
            features.append(task.get(feat, 0))
        
        X = np.array(features).reshape(1, -1)
        
        # Predict continuous priority score [0, 1]
        priority_score = float(self.priority_model.predict(X)[0])
        
        # Convert score to label (for logging/display only)
        priority_label = self.score_to_label(priority_score)
        
        return priority_score, priority_label

   
    
    def predict_reliability(self, node: Dict, task: Dict) -> float:
        """
        Predict node reliability for this task using Random Forest.
        
        Args:
            node: Node state dictionary
            task: Task dictionary
        
        Returns:
            reliability_probability (0-1, higher = more reliable)
        """
        # Combine node state + task features
        features = []
        for feat in self.reliability_features:
            if feat in node:
                features.append(node[feat])
            elif feat in task:
                features.append(task[feat])
            else:
                features.append(0)
        
        X = np.array(features).reshape(1, -1)
        
        # Predict probability of success
        reliability_prob = self.reliability_model.predict_proba(X)[0][1]
        
        return reliability_prob
    
    def compute_node_score(self, node: Dict, task: Dict, 
                             priority_weight: float = 0.3,
                             reliability_weight: float = 0.4,
                             resource_weight: float = 0.3) -> float:
        """
        Compute overall score for node-task pair.
        
        Score = w1*priority + w2*reliability + w3*resources
        
        Args:
            node: Node state
            task: Task to schedule
            priority_weight: Weight for priority score
            reliability_weight: Weight for reliability score
            resource_weight: Weight for resource score
        
        Returns:
            Overall score (0-1, higher = better match)
        """
        # Get reliability prediction
        reliability = self.predict_reliability(node, task)
        
        # Resource score (normalized)
        cpu_available = 1.0 - node.get('cpu_load', 0.5)
        battery_available = node.get('battery_level', 0.5)
        queue_free = 1.0 - min(node.get('queue_length', 0) / 10.0, 1.0)
        
        resource_score = (cpu_available + battery_available + queue_free) / 3.0
        
        # Priority urgency (higher priority tasks need more resources)
                # Priority urgency (use continuous score directly)
        priority_score, priority_label = self.predict_priority(task)
        priority_urgency = priority_score  # Already in [0, 1] range

        
        # Combined score
        score = (priority_weight * priority_urgency +
                reliability_weight * reliability +
                resource_weight * resource_score)
        
        return score
    
    def select_node(self, task: Dict, nodes: List[Dict]) -> Tuple[int, Dict]:
        """
        Select best node for task using ML models.
        
        Args:
            task: Task to schedule
            nodes: List of available node states
        
        Returns:
            (node_id, selection_metadata)
        """
        # Predict task priority first
        priority_score, priority_label = self.predict_priority(task)

        
        # Score each node
        node_scores = []
        for gw in nodes:
            # Skip quarantined nodes
            if gw.get('state_quarantine', 0) == 1:
                node_scores.append(-1)
                continue
            
            score = self.compute_node_score(gw, task)
            node_scores.append(score)
        
        # Select node with highest score
        best_idx = np.argmax(node_scores)
        best_score = node_scores[best_idx]
        
        # Get reliability prediction for selected node
        reliability = self.predict_reliability(nodes[best_idx], task)
        
        metadata = {
            'node_id': best_idx,
            'priority_label': priority_label,
            'priority_score': priority_score,
            'reliability': reliability,
            'score': best_score,
            'num_candidates': len(nodes)
        }

        
        return best_idx, metadata
    def schedule_task(self, task, nodes: List, current_time: float) -> tuple:
        """
        Adapter method for simulation compatibility.
        Converts task object to dict, calls ML prediction, returns simulation format.
        
        Args:
            task: Task object from simulator
            nodes: List of FogNode objects
            current_time: Current simulation time
            
        Returns:
            (selected_node, assignment_reason, priority_age, slack)
        """
        from simulator.utils import calculate_slack
        
        # Convert task to dictionary format for ML model
        task_dict = {
            'type_emergency': 1 if task.task_type == 'emergency' else 0,
            'type_vitals': 1 if task.task_type == 'vitals' else 0,
            'type_environmental': 1 if task.task_type == 'environmental' else 0,
            'type_admin': 1 if task.task_type == 'admin' else 0,
            'motion_flag': getattr(task, 'motion_flag', 0),
            'temp_celsius': getattr(task, 'temp_celsius', 0),
            'hint_high': getattr(task, 'hint_high', 0),
            'hint_medium': getattr(task, 'hint_medium', 0),
            'hint_low': getattr(task, 'hint_low', 0),
            'est_exec_time_ms': task.est_exec_time_ms,
            'task_size_kb': task.task_size_kb,
            'ttl_seconds': task.ttl_seconds,
            'propagation_delay_s': task.propagation_delay_s
        }
        
        # Convert nodes to dictionary format
        nodes_dict = []
        for node in nodes:
            node_dict = {
                'node_id': node.node_id,
                'cpu_capacity': node.cpu_capacity,
                'cpu_load': node.cpu_load,
                'battery_level': node.battery_level,
                'reliability_score': node.reliability_score,
                'state': node.state,
                'queue_length': len(node.task_queue),
                'tasks_completed': node.tasks_completed,
                'success_rate': node.success_rate,
                'state_active': 1 if node.state == 'active' else 0,
                'state_quarantine': 1 if node.state == 'quarantine' else 0,
                'state_offline': 1 if node.state == 'offline' else 0,
                'is_new': 1 if node.is_new else 0
            }
            nodes_dict.append(node_dict)
        
        # Predict priority using ML
        priority_score, priority_label = self.predict_priority(task_dict)
        
        # Calculate aged priority (starvation prevention)
        waiting_time = current_time - task.arrival_time_ts
        alpha = 0.0005
        priority_age = min(1.0, priority_score + alpha * waiting_time)
        
        # Select best node using ML predictions
        best_node = None
        best_score = -1
        
        for i, node in enumerate(nodes):
            # Skip unavailable nodes
            if node.state not in ['active', 'quarantine']:
                continue
            
            # Predict reliability for this node-task pair
            reliability = self.predict_reliability(nodes_dict[i], task_dict)
            
            # Calculate resource availability
            cpu_available = 1.0 - node.cpu_load
            battery_score = node.battery_level
            queue_score = 1.0 - min(len(node.task_queue) / 10.0, 1.0)
            resource_score = (cpu_available + battery_score + queue_score) / 3.0
            
            # Weighted scoring (ML-driven)
            score = (0.3 * priority_age + 
                    0.4 * reliability + 
                    0.3 * resource_score)
            
            if score > best_score:
                best_score = score
                best_node = node
        
        if best_node is None:
            return None, "no_nodes_available", priority_age, None
        
        # Calculate slack for selected node
        queue_delay = best_node.get_queue_delay()
        slack = calculate_slack(
            task.deadline_ts,
            current_time,
            task.est_exec_time_ms / 1000.0,
            task.propagation_delay_s,
            queue_delay
        )
        
        # Assignment reason based on priority
        if priority_age >= 0.8:
            reason = "ml_high_priority_reliable"
        else:
            reason = "ml_balanced_assignment"
        
        return best_node, reason, priority_age, slack

    
    def schedule_batch(self, tasks: List[Dict], nodes: List[Dict]) -> pd.DataFrame:
        """
        Schedule a batch of tasks to nodes.
        
        Args:
            tasks: List of task dictionaries
            nodes: List of node state dictionaries
        
        Returns:
            DataFrame with scheduling results
        """
        results = []
        
        for task in tasks:
            gw_id, metadata = self.select_node(task, nodes)
            
            result = {
                'task_id': task.get('task_id', -1),
                'assigned_node': gw_id,
                'priority_label': metadata['priority_label'],
                'priority_score': metadata['priority_score'],
                'reliability': metadata['reliability'],
                'score': metadata['score']
            }

            results.append(result)
        
        return pd.DataFrame(results)


def test_scheduler():
    """Test the ML scheduler with sample data."""
    print("="*60)
    print("Testing ML Scheduler")
    print("="*60)
    
    # Initialize scheduler
    scheduler = MLScheduler()
    
    # Load sample tasks and nodes from CSV
    print("\nLoading sample data...")
    tasks_df = pd.read_csv("data/processed/priority_features.csv").head(10)
    nodes_df = pd.read_csv("data/processed/reliability_features.csv").head(5)
    
    # Convert to list of dicts
    tasks = tasks_df.to_dict('records')
    nodes = nodes_df.to_dict('records')
    
    print(f"  Loaded {len(tasks)} tasks")
    print(f"  Loaded {len(nodes)} nodes")
    
    # Schedule tasks
    print("\nScheduling tasks...")
    results = scheduler.schedule_batch(tasks, nodes)
    
    print("\nScheduling Results:")
    print(results.to_string(index=False))
    
    print("\n" + "="*60)
    print("Test Complete!")
    print("="*60)


if __name__ == "__main__":
    test_scheduler()

