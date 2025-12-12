# ML-Driven Priority & Reliability-Aware Task Scheduling for IoMT

## Project Overview

A two-stage machine learning orchestration framework for Internet of Medical Things (IoMT) fog computing environments that combines:

- **ML-based Priority Prediction**: Decision Tree model for dynamic task prioritization
- **ML-based Reliability Prediction**: Random Forest model for node reliability scoring
- **Slack-aware Scheduling**: Deadline-driven task assignment with queue estimation
- **Preemptive Execution**: Safe preemption of low-priority tasks for critical workloads
- **Starvation Prevention**: Aging mechanism to prevent indefinite waiting
- **Safe Node Onboarding**: Quarantine system for new fog nodes

## Problem Statement

In IoMT-enabled hospitals, time-critical tasks (e.g., low SpO₂ alerts, bed pressure spikes) must be processed with strict deadlines. Existing fog schedulers are heuristic/energy-driven and do not reliably combine data-driven task prioritization, node reliability prediction, deadline slack awareness, preemption, and starvation prevention—leading to missed deadlines for high-risk tasks and inefficient energy use.

## Key Features

- **Two-stage ML pipeline**: Priority scoring + Reliability prediction
- **Aging-based starvation prevention**: Priority increases with waiting time
- **Preemption support**: High-priority tasks can preempt low-priority tasks
- **Quarantine mechanism**: New nodes earn trust through successful task completion
- **Energy-aware routing**: Low-priority tasks routed to energy-efficient nodes

## Tech Stack

- Python 3.10+
- SimPy (discrete-event simulation)
- scikit-learn (ML models)
- pandas, numpy (data processing)
- matplotlib, seaborn (visualization)
- MLflow (experiment tracking)

## Project Structure


cat > README.md << 'EOF'
# ML-Driven Priority & Reliability-Aware Task Scheduling for IoMT

## Project Overview

A two-stage machine learning orchestration framework for Internet of Medical Things (IoMT) fog computing environments that combines:

- **ML-based Priority Prediction**: Decision Tree model for dynamic task prioritization
- **ML-based Reliability Prediction**: Random Forest model for node reliability scoring
- **Slack-aware Scheduling**: Deadline-driven task assignment with queue estimation
- **Preemptive Execution**: Safe preemption of low-priority tasks for critical workloads
- **Starvation Prevention**: Aging mechanism to prevent indefinite waiting
- **Safe Node Onboarding**: Quarantine system for new fog nodes

## Problem Statement

In IoMT-enabled hospitals, time-critical tasks (e.g., low SpO₂ alerts, bed pressure spikes) must be processed with strict deadlines. Existing fog schedulers are heuristic/energy-driven and do not reliably combine data-driven task prioritization, node reliability prediction, deadline slack awareness, preemption, and starvation prevention—leading to missed deadlines for high-risk tasks and inefficient energy use.

## Key Features

- **Two-stage ML pipeline**: Priority scoring + Reliability prediction
- **Aging-based starvation prevention**: Priority increases with waiting time
- **Preemption support**: High-priority tasks can preempt low-priority tasks
- **Quarantine mechanism**: New nodes earn trust through successful task completion
- **Energy-aware routing**: Low-priority tasks routed to energy-efficient nodes

## Tech Stack

- Python 3.10+
- SimPy (discrete-event simulation)
- scikit-learn (ML models)
- pandas, numpy (data processing)
- matplotlib, seaborn (visualization)
- MLflow (experiment tracking)

## Project Structure

iomt-fog-scheduler/
├── simulator/ # Task generator and scheduling simulator
├── data/ # Generated datasets (tasks, node logs, audit trails)
├── ml/ # ML training and evaluation scripts
├── models/ # Saved ML models (.joblib)
├── notebooks/ # Jupyter notebooks for analysis
├── paper/ # Paper drafts and figures
├── backend/ # Optional FastAPI scheduler service
├── benchmarks/ # Baseline implementations (EDF, RIGEO, Random)
└── scripts/ # Automation and setup scripts


## Setup Instructions

(To be added in next steps)

## Reproducibility

(To be added after implementation)

## License

(To be determined)

## Author

(Your name/institution)
