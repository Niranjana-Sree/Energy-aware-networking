"""
node_model.py - Fog Node Model for IoMT Scheduler
Represents a single fog node with queue, execution, and state tracking
"""

from typing import List, Optional, Dict
from dataclasses import dataclass, field
from simulator.schemas import Task, NodeSnapshot
from simulator.utils import update_ema_reliability
import random


class FogNode:
    """Represents a single fog computing node"""
    
    def __init__(self, node_id: str, cpu_capacity: float, 
                 initial_battery: float = 1.0, initial_state: str = 'active'):
        """
        Initialize fog node
        
        Args:
            node_id: Unique node identifier
            cpu_capacity: CPU capacity (1.0=small, 2.5=medium, 4.0=large)
            initial_battery: Starting battery level (0.0 to 1.0)
            initial_state: 'active', 'quarantine', or 'offline'
        """
        self.node_id = node_id
        self.cpu_capacity = cpu_capacity
        self.battery_level = initial_battery
        self.state = initial_state
        
        # Task tracking
        self.task_queue: List[Task] = []
        self.current_task: Optional[Task] = None
        self.tasks_completed = 0
        self.tasks_successful = 0
        
        # Reliability tracking
        self.success_rate = 0.0
        self.reliability_score = 0.5 if initial_state == 'quarantine' else 0.8
        self.recent_failures = 0
        
        # Performance metrics
        self.cpu_load = 0.0
        self.rtt_ms = random.uniform(10, 50)  # Simulated network RTT
        self.uptime_s = 0.0
        
        # Execution tracking
        self.task_start_time = None
        self.task_remaining_time = 0.0
                
        # New node warm-up tracking
        self.is_new = True  # New nodes start in quarantine
        self.warmup_tasks_completed = 0
        self.warmup_threshold = 5  # Number of tasks before graduating

        
    def enqueue(self, task: Task):
        """Add task to node's queue"""
        self.task_queue.append(task)
        self._update_cpu_load()
        
    def get_queue_delay(self) -> float:
        """
        Estimate total waiting time in queue
        
        Returns:
            Estimated queue delay in seconds
        """
        total_time = 0.0
        
        # Add remaining time of current task
        if self.current_task:
            total_time += self.task_remaining_time
            
        # Add estimated time for all queued tasks
        for task in self.task_queue:
            exec_time_s = task.est_exec_time_ms / 1000.0
            # Adjust for node speed
            adjusted_time = exec_time_s / self.cpu_capacity
            total_time += adjusted_time
            
        return total_time
    
    def start_next_task(self, current_time: float) -> Optional[Task]:
        """
        Start executing next task from queue
        
        Args:
            current_time: Current simulation time
            
        Returns:
            Task that started execution, or None if queue empty
        """
        if len(self.task_queue) == 0:
            return None
            
        # Get next task from queue
        task = self.task_queue.pop(0)
        self.current_task = task
        
        # Calculate actual execution time (with variance)
        base_exec_s = task.est_exec_time_ms / 1000.0
        speed_factor = self.cpu_capacity
        variance = random.uniform(0.8, 1.2)
        
        self.task_remaining_time = (base_exec_s / speed_factor) * variance
        self.task_start_time = current_time
        
        # Update task timing
        task.t_start = current_time
        
        self._update_cpu_load()
        return task
    
    def tick(self, dt: float, current_time: float) -> Optional[Dict]:
        """
        Advance node simulation by time step
        
        Args:
            dt: Time step in seconds
            current_time: Current simulation time
            
        Returns:
            Dictionary with task completion info, or None
        """
        self.uptime_s += dt
        
        # If no task running, try to start next one
        if self.current_task is None:
            self.start_next_task(current_time)
            
        # If still no task, nothing to do
        if self.current_task is None:
            self.cpu_load = 0.0
            return None
            
        # Execute current task
        self.task_remaining_time -= dt
        
        # Consume battery (simple model)
        battery_drain = (self.cpu_capacity * dt) / 10000.0
        self.battery_level = max(0.0, self.battery_level - battery_drain)
        
        # Check if task completed
        if self.task_remaining_time <= 0:
            return self._complete_task(current_time)
            
        return None
    
    def _complete_task(self, current_time: float) -> Dict:
        """
        Complete current task and update statistics
        
        Args:
            current_time: Current simulation time
            
        Returns:
            Dictionary with completion info
        """
        task = self.current_task
        task.t_end = current_time
        
        # Simulate random failures (1% failure rate)
        p_fail = 0.01
        random_failure = random.random() < p_fail
        
        # Check deadline
        finished_in_time = task.t_end <= task.deadline_ts
        
        # Determine success
        success = (not random_failure) and finished_in_time
        task.success = success
        
        # Update statistics
        self.tasks_completed += 1
        if success:
            self.tasks_successful += 1
            self.recent_failures = max(0, self.recent_failures - 1)
        else:
            self.recent_failures += 1
            
        # Update success rate
        self.success_rate = self.tasks_successful / self.tasks_completed
        
        # Update EMA reliability
        self.reliability_score = update_ema_reliability(
            self.reliability_score, 
            success, 
            alpha=0.1
        )
        
        # Check quarantine promotion
        self._check_promotion()
                
        # Track warm-up progress for new nodes
        if self.is_new:
            self.warmup_tasks_completed += 1
            if self.warmup_tasks_completed >= self.warmup_threshold:
                self.is_new = False
                print(f"✅ Node {self.node_id} completed warm-up period ({self.warmup_tasks_completed} tasks)")

        
        # Prepare completion info
        completion_info = {
            'task': task,
            'success': success,
            'finished_in_time': finished_in_time,
            'exec_time_actual_s': task.t_end - task.t_start
        }
        
        # Clear current task
        self.current_task = None
        self.task_start_time = None
        self.task_remaining_time = 0.0
        
        # Update CPU load
        self._update_cpu_load()
        
        # Try to start next task
        self.start_next_task(current_time)
        
        return completion_info
    
    def preempt_current_task(self) -> Optional[Task]:
        """
        Preempt currently running task and return it to queue
        
        Returns:
            Preempted task
        """
        if self.current_task is None:
            return None
            
        task = self.current_task
        task.preempted = True
        
        # Return task to front of queue
        self.task_queue.insert(0, task)
        
        # Clear current task
        self.current_task = None
        self.task_start_time = None
        self.task_remaining_time = 0.0
        
        self._update_cpu_load()
        return task
    
    def _check_promotion(self):
        """Check if quarantine node should be promoted to active"""
        if self.state == 'quarantine':
            # Promotion criteria
            if self.tasks_completed >= 20 and self.reliability_score >= 0.8:
                self.state = 'active'
                print(f"Node {self.node_id} promoted to active state")
                
        elif self.state == 'active':
            # Demotion criteria
            if self.reliability_score < 0.6:
                self.state = 'quarantine'
                print(f"Node {self.node_id} demoted to quarantine state")
    
    def _update_cpu_load(self):
        """Update CPU load based on queue and current task"""
        total_tasks = len(self.task_queue)
        if self.current_task:
            total_tasks += 1
            
        # Normalize by capacity (rough estimate)
        self.cpu_load = min(1.0, total_tasks / (self.cpu_capacity * 2))
    
    def get_snapshot(self, current_time: float) -> NodeSnapshot:
        """
        Get current node state snapshot
        
        Args:
            current_time: Current simulation time
            
        Returns:
            NodeSnapshot object
        """
        return NodeSnapshot(
            node_id=self.node_id,
            snapshot_ts=current_time,
            cpu_load=self.cpu_load,
            battery_level=self.battery_level,
            queue_length=len(self.task_queue),
            success_rate=self.success_rate,
            completed_tasks=self.tasks_completed,
            tasks_successful=self.tasks_successful,
            rtt_ms=self.rtt_ms,
            uptime_s=self.uptime_s,
            node_state=self.state,
            cpu_capacity=self.cpu_capacity,
            recent_failures=self.recent_failures,
            reliability_score=self.reliability_score
        )
    
    def __repr__(self):
        return (f"FogNode({self.node_id}, cpu={self.cpu_capacity}, "
                f"battery={self.battery_level:.2f}, state={self.state}, "
                f"queue={len(self.task_queue)})")
