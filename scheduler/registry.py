"""
Scheduler registry: map scheduler name -> class
"""

from .ml_scheduler import MLScheduler
from .riego_scheduler import RiegoScheduler
from .fcfs_scheduler import FCFSScheduler

SCHEDULER_REGISTRY = {
    "ml": MLScheduler,
    "riego": RiegoScheduler,
    "fcfs": FCFSScheduler,
}
