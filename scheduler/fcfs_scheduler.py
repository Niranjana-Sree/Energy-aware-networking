"""
fcfs_scheduler.py - First-Come-First-Serve Baseline Scheduler
"""

from typing import List, Optional
from simulator.schemas import Task
from simulator.node_model import FogNode


class FCFSScheduler:
    """
    First-Come-First-Serve Scheduler
    Simple baseline: assigns tasks to first available node
    """
    
    def __init__(self, nodes: List[FogNode]):
        self.nodes = nodes
        self.name = "FCFS"
    
    def select_node(self, task: Task) -> Optional[FogNode]:
        """Select first available node with sufficient resources"""
        # Sort by node_id for consistent FCFS order
        sorted_nodes = sorted(self.nodes, key=lambda n: n.node_id)
        
        for node in sorted_nodes:
            if node.state == 'active' and self._has_capacity(node, task):
                return node
        
        # No node available
        return None
    
    def _has_capacity(self, node: FogNode, task: Task) -> bool:
        """Check if node has sufficient capacity"""
        return (node.cpu_capacity - node.cpu_load >= task.est_exec_time_ms / 1000.0 and
                node.memory_available >= task.task_size_kb)
