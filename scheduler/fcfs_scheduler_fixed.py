"""
TRUE FCFS Scheduler - Pure First-Come-First-Served
No intelligence, no priority, no reliability - just arrival order
"""
from typing import List, Optional, Tuple

class FCFSSchedulerFixed:
    def __init__(self):
        self.name = "FCFS_TRUE"
        print("🔴 >>> USING TRUE FCFS SCHEDULER (NO INTELLIGENCE) <<<")
        
    def schedule_task(self, task, nodes, current_time):
        """Pure FCFS: pick first available node, ignore everything else"""
        
        # Get active nodes with capacity
        available = [n for n in nodes if n.state == 'active' and len(n.task_queue) < 20]
        
        if not available:
            return None, "no_nodes_available", 0.0, None
        
        # FCFS: Just pick the first one (no sorting, no intelligence)
        selected = available[0]
        
        priority_age = task.priority_score  # Not used in decision
        slack = task.deadline_ts - current_time - (task.est_exec_time_ms / 1000.0)
        
        return selected, "fcfs_fifo", priority_age, slack
