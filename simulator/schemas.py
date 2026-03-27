"""
schemas.py - Data structure definitions for IoMT Fog Scheduler
Defines the schema for tasks, nodes, and orchestrator audit logs
"""

from dataclasses import dataclass, field
from typing import Optional, Dict, List
from datetime import datetime
import json


@dataclass
class Task:
    """Represents a single task from IoMT gateway"""
    task_id: str
    arrival_time_iso: str
    arrival_time_ts: float
    task_type: str  # emergency, vitals, environmental, admin
    example_payload: str
    priority_label: str  # Critical, High, Medium, Low
    priority_score: float  # 0.0 to 1.0
    priority_hint: str  # HIGH, MEDIUM, LOW (from gateway)
    est_exec_time_ms: float
    task_size_kb: float
    ttl_seconds: float
    deadline_iso: str
    deadline_ts: float
    propagation_delay_s: float
    gateway_id: str
    provenance: str
    bundle_summary_json: str
    raw_readings_count: int
    
    # Runtime fields (set during scheduling)
    assigned_node: Optional[str] = None
    t_recv_orch: Optional[float] = None
    t_assign: Optional[float] = None
    t_start: Optional[float] = None
    t_end: Optional[float] = None
    success: Optional[bool] = None
    preempted: bool = False
    
    def to_dict(self) -> Dict:
        """Convert task to dictionary for CSV export"""
        return {
            'task_id': self.task_id,
            'arrival_time_iso': self.arrival_time_iso,
            'arrival_time_ts': self.arrival_time_ts,
            'task_type': self.task_type,
            'example_payload': self.example_payload,
            'priority_label': self.priority_label,
            'priority_score': self.priority_score,
            'priority_hint': self.priority_hint,
            'est_exec_time_ms': self.est_exec_time_ms,
            'task_size_kb': self.task_size_kb,
            'ttl_seconds': self.ttl_seconds,
            'deadline_iso': self.deadline_iso,
            'deadline_ts': self.deadline_ts,
            'propagation_delay_s': self.propagation_delay_s,
            'gateway_id': self.gateway_id,
            'provenance': self.provenance,
            'bundle_summary_json': self.bundle_summary_json,
            'raw_readings_count': self.raw_readings_count
        }


@dataclass
class NodeSnapshot:
    """Represents node state at a specific timestamp"""
    node_id: str
    snapshot_ts: float
    cpu_load: float  # 0.0 to 1.0
    battery_level: float  # 0.0 to 1.0
    queue_length: int
    success_rate: float  # tasks_successful / tasks_completed
    completed_tasks: int
    tasks_successful: int
    rtt_ms: float  # Round-trip time
    uptime_s: float
    node_state: str  # 'active', 'quarantine', 'offline'
    cpu_capacity: float  # Normalized units
    recent_failures: int = 0
    reliability_score: float = 0.5  # EMA-based reliability
    
    def to_dict(self) -> Dict:
        """Convert node snapshot to dictionary for CSV export"""
        return {
            'node_id': self.node_id,
            'snapshot_ts': self.snapshot_ts,
            'cpu_load': self.cpu_load,
            'battery_level': self.battery_level,
            'queue_length': self.queue_length,
            'success_rate': self.success_rate,
            'completed_tasks': self.completed_tasks,
            'tasks_successful': self.tasks_successful,
            'rtt_ms': self.rtt_ms,
            'uptime_s': self.uptime_s,
            'node_state': self.node_state,
            'cpu_capacity': self.cpu_capacity,
            'recent_failures': self.recent_failures,
            'reliability_score': self.reliability_score
        }


@dataclass
class OrchestratorAudit:
    """Audit log entry for task assignment and execution"""
    task_id: str
    t_recv_orch_iso: str
    t_recv_orch_ts: float
    t_assign_iso: Optional[str]
    t_assign_ts: Optional[float]
    assigned_node: Optional[str]
    assigned_node_reliability: Optional[float]
    assignment_reason: str
    t_start: Optional[float]
    t_end: Optional[float]
    exec_time_actual_s: Optional[float]
    success_flag: Optional[bool]
    finished_in_time: Optional[bool]
    preempted_flag: bool
    slack_s: Optional[float]  # Slack at assignment time
    priority_age: Optional[float]  # Priority after aging
    energy_cost: Optional[float] = None  # ADD THIS LINE - Energy consumed by task execution

    
    def to_dict(self) -> Dict:
        """Convert audit entry to dictionary for CSV export"""
        return {
            'task_id': self.task_id,
            't_recv_orch_iso': self.t_recv_orch_iso,
            't_recv_orch_ts': self.t_recv_orch_ts,
            't_assign_iso': self.t_assign_iso,
            't_assign_ts': self.t_assign_ts,
            'assigned_node': self.assigned_node,
            'assigned_node_reliability': self.assigned_node_reliability,
            'assignment_reason': self.assignment_reason,
            't_start': self.t_start,
            't_end': self.t_end,
            'exec_time_actual_s': self.exec_time_actual_s,
            'success_flag': self.success_flag,
            'finished_in_time': self.finished_in_time,
            'preempted_flag': self.preempted_flag,
            'slack_s': self.slack_s,
            'priority_age': self.priority_age,
            'energy_cost': self.energy_cost  
        }


@dataclass
class BundleSummary:
    """Summary statistics from gateway bundling"""
    max_pressure: Optional[float] = None
    min_spo2: Optional[int] = None
    max_heart_rate: Optional[int] = None
    motion_flag: bool = False
    temp_celsius: Optional[float] = None
    
    def to_json(self) -> str:
        """Convert to JSON string for storage"""
        return json.dumps({
            'max_pressure': self.max_pressure,
            'min_spo2': self.min_spo2,
            'max_heart_rate': self.max_heart_rate,
            'motion_flag': self.motion_flag,
            'temp_celsius': self.temp_celsius
        })
    
    @staticmethod
    def from_json(json_str: str) -> 'BundleSummary':
        """Create BundleSummary from JSON string"""
        data = json.loads(json_str)
        return BundleSummary(**data)
