#!/usr/bin/env python3
"""
ML-Based IoMT Task Scheduler - FIXED VERSION
Dynamically adjusts weights based on task urgency (slack)
"""

import joblib
import numpy as np
import pandas as pd
from typing import Dict, List, Tuple

class MLScheduler:
    """ML-based scheduler with dynamic slack-aware weighting."""
    
    def __init__(self):
        """Load trained ML models and feature names."""
        print("Initializing ML Scheduler...")
        
        self.priority_model = joblib.load("models/priority_dt.joblib")
        self.reliability_model = joblib.load("models/reliability_rf.joblib")
        
        with open("models/priority_features.txt", 'r') as f:
            self.priority_features = [line.strip() for line in f]
        
        with open("models/reliability_features.txt", 'r') as f:
            self.reliability_features = [line.strip() for line in f]
        
        print(f"  ✅ Priority model loaded ({len(self.priority_features)} features)")
        print(f"  ✅ Reliability model loaded ({len(self.reliability_features)} features)")
    
    def score_to_label(self, score: float) -> str:
        if score >= 0.9:
            return "Critical"
        elif score >= 0.7:
            return "High"
        elif score >= 0.4:
            return "Medium"
        else:
            return "Low"
    
    def predict_priority(self, task: Dict) -> Tuple[float, str]:
        features = []
        for feat in self.priority_features:
            features.append(task.get(feat, 0))
        
        X = np.array(features).reshape(1, -1)
        priority_score = float(self.priority_model.predict(X)[0])
        priority_label = self.score_to_label(priority_score)
        
        return priority_score, priority_label
    
    def predict_reliability(self, node: Dict, task: Dict) -> float:
        features = []
        for feat in self.reliability_features:
            if feat in node:
                features.append(node[feat])
            elif feat in task:
                features.append(task[feat])
            else:
                features.append(0)
        
        X = np.array(features).reshape(1, -1)
        proba = self.reliability_model.predict_proba(X)[0][1]
        return float(proba)
    
    def schedule_task(self, task, nodes: List, current_time: float) -> tuple:
        """
        FIXED: Dynamic slack-aware scheduling.
        """
        from simulator.utils import calculate_slack
        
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
        
        priority_score, priority_label = self.predict_priority(task_dict)
        
        waiting_time = current_time - task.arrival_time_ts
        alpha = 0.0005
        priority_age = min(1.0, priority_score + alpha * waiting_time)
        
        time_until_deadline = task.deadline_ts - current_time
        est_exec_s = task.est_exec_time_ms / 1000.0
        initial_slack = time_until_deadline - est_exec_s - task.propagation_delay_s
        
        if initial_slack <= 0.5:
            urgency = 1.0
        elif initial_slack <= 2.0:
            urgency = 0.8
        elif initial_slack <= 5.0:
            urgency = 0.5
        else:
            urgency = 0.2
        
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
        
        best_node = None
        best_score = -1
        
        for i, node in enumerate(nodes):
            if node.state not in ['active', 'quarantine']:
                continue
            
            reliability = self.predict_reliability(nodes_dict[i], task_dict)
            
            cpu_available = 1.0 - node.cpu_load
            battery_score = node.battery_level
            queue_score = 1.0 - min(len(node.task_queue) / 10.0, 1.0)
            speed_score = node.cpu_capacity / 4.0
            
            if urgency >= 0.8:
                score = (0.4 * speed_score + 
                        0.4 * reliability + 
                        0.2 * queue_score)
            elif urgency >= 0.5:
                score = (0.35 * reliability + 
                        0.30 * speed_score + 
                        0.35 * ((cpu_available + queue_score) / 2.0))
            else:
                score = (0.4 * queue_score + 
                        0.3 * cpu_available + 
                        0.3 * battery_score)
            
            if score > best_score:
                best_score = score
                best_node = node
        
        if best_node is None:
            return None, "no_nodes_available", priority_age, None
        
        queue_delay = best_node.get_queue_delay()
        slack = calculate_slack(
            task.deadline_ts,
            current_time,
            task.est_exec_time_ms / 1000.0,
            task.propagation_delay_s,
            queue_delay
        )
        
        if urgency >= 0.8:
            reason = "ml_urgent_fast_reliable"
        elif urgency >= 0.5:
            reason = "ml_balanced"
        else:
            reason = "ml_load_balance"
        
        return best_node, reason, priority_age, slack
