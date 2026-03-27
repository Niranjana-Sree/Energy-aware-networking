"""
TRUE RIEGO Scheduler - Slack-based heuristic scheduling
No ML models, pure mathematical urgency calculation
"""
from typing import List, Optional
import random

class RIEGOSchedulerFixed:
    def __init__(self):
        self.name = "RIEGO_TRUE"
        print("🟡 >>> USING TRUE RIEGO SCHEDULER (SLACK HEURISTIC ONLY) <<<")
        
    def schedule_task(self, task, nodes, current_time):
        """RIEGO: Select node based on slack urgency heuristic"""
        
        # Get active nodes
        active = [n for n in nodes if n.state == 'active']
        
        if not active:
            return None, "no_nodes_available", 0.0, None
        
        # Calculate slack (time until deadline)
        slack = task.deadline_ts - current_time - (task.est_exec_time_ms / 1000.0)
        
        # RIEGO heuristic: Urgency = 1 / (slack + epsilon)
        # Higher urgency → needs faster/less loaded node
        epsilon = 0.1
        urgency = 1.0 / (slack + epsilon)
        
        # Sort nodes by: (1) queue length, (2) CPU capacity (higher is better)
        # High urgency tasks get priority to low-queue, high-capacity nodes
        if urgency > 0.5:  # High urgency
            candidates = sorted(active, key=lambda n: (len(n.task_queue), -n.cpu_capacity))
        else:  # Low urgency - balance load
            candidates = sorted(active, key=lambda n: len(n.task_queue))
        
        selected = candidates[0]
        
        priority_age = urgency  # Use urgency as priority
        
        return selected, "riego_slack_heuristic", priority_age, slack
