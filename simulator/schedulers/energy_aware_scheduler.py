"""
Energy-Aware Multi-Objective Scheduler
Balances energy consumption, reliability, and deadline constraints
"""
from typing import List, Optional
import numpy as np
from simulator.schemas import Task
from simulator.node_model import FogNode

class EnergyAwareScheduler:
    """Multi-objective scheduler optimizing energy, reliability, and deadlines"""
    
    def __init__(self, 
                 energy_weight: float = 0.4,
                 reliability_weight: float = 0.3,
                 slack_weight: float = 0.3):
        """Initialize scheduler with objective weights"""
        total = energy_weight + reliability_weight + slack_weight
        self.w_energy = energy_weight / total
        self.w_reliability = reliability_weight / total
        self.w_slack = slack_weight / total
        
        print(f"  ⚡ Energy-Aware Scheduler initialized")
        print(f"     Weights: Energy={self.w_energy:.2f}, "
              f"Reliability={self.w_reliability:.2f}, Slack={self.w_slack:.2f}")
    
    def select_node(self, task: Task, available_nodes: List[FogNode], 
                    current_time: float) -> Optional[FogNode]:
        """Select optimal node using multi-objective scoring"""
        if not available_nodes:
            return None
        
        scores = []
        for node in available_nodes:
            score = self._calculate_node_score(task, node, current_time)
            scores.append((node, score))
        
        scores.sort(key=lambda x: x[1], reverse=True)
        return scores[0][0] if scores[0][1] > 0 else None
    
    def _calculate_node_score(self, task: Task, node: FogNode, 
                              current_time: float) -> float:
        """Calculate multi-objective score for node"""
        energy_score = self._calculate_energy_score(node)
        reliability_score = node.reliability_score
        slack_score = self._calculate_slack_score(task, node, current_time)
        
        if slack_score <= 0:
            return 0
        
        total_score = (self.w_energy * energy_score +
                      self.w_reliability * reliability_score +
                      self.w_slack * slack_score)
        
        return total_score
    
    def _calculate_energy_score(self, node: FogNode) -> float:
        """Calculate energy efficiency score - lower CPU capacity = higher score"""
        estimated_power = 2.0 + (node.cpu_capacity * 3.25)
        
        max_power = 20.0
        min_power = 2.0
        
        normalized_power = (estimated_power - min_power) / (max_power - min_power)
        energy_score = 1.0 - normalized_power
        
        battery_bonus = node.battery_level * 0.2
        
        return max(0.0, min(1.0, energy_score + battery_bonus))
    
    def _calculate_slack_score(self, task: Task, node: FogNode, 
                               current_time: float) -> float:
        """Calculate slack time score"""
        # Convert est_exec_time_ms to seconds and adjust for node capacity
        exec_time_estimate = (task.est_exec_time_ms / 1000.0) / node.cpu_capacity
        
        # Calculate slack with queue delay
        queue_delay = node.get_queue_delay()
        time_to_deadline = task.deadline_ts - current_time
        slack = time_to_deadline - exec_time_estimate - task.propagation_delay_s - queue_delay
        
        if slack < 0:
            return 0.0
        
        # Normalize slack using sigmoid (diminishing returns after 10s)
        slack_score = 1.0 / (1.0 + np.exp(-slack / 5.0))
        return slack_score
    
    def get_assignment_reason(self, task: Task, node: FogNode, 
                              current_time: float) -> str:
        """Generate human-readable assignment reason"""
        energy_score = self._calculate_energy_score(node)
        reliability_score = node.reliability_score
        slack_score = self._calculate_slack_score(task, node, current_time)
        
        return (f"energy_aware(E={energy_score:.2f}, "
                f"R={reliability_score:.2f}, S={slack_score:.2f})")
    
    def schedule_task(self, task, nodes: List, current_time: float) -> tuple:
        """Adapter method for simulation compatibility"""
        from simulator.utils import calculate_slack
        
        available_nodes = [n for n in nodes if n.state in ['active', 'quarantine']]
        
        if not available_nodes:
            return None, "no_nodes_available", None, None
        
        selected_node = self.select_node(task, available_nodes, current_time)
        
        if selected_node is None:
            return None, "deadline_cannot_be_met", None, None
        
        # Calculate slack using the correct signature
        queue_delay = selected_node.get_queue_delay()
        slack = calculate_slack(
            task.deadline_ts,
            current_time,
            task.est_exec_time_ms / 1000.0,
            task.propagation_delay_s,
            queue_delay
        )
        
        priority_age = task.priority_score
        assignment_reason = self.get_assignment_reason(task, selected_node, current_time)
        
        return selected_node, assignment_reason, priority_age, slack
