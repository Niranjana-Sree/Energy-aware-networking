#!/bin/bash

# setup_env.sh - Environment setup script for IoMT Fog Scheduler

echo "================================================"
echo "IoMT Fog Scheduler - Environment Setup"
echo "================================================"

# Check Python version
echo "Checking Python version..."
python3 --version

if [ $? -ne 0 ]; then
    echo "ERROR: Python 3 is not installed. Please install Python 3.10 or higher."
    exit 1
fi

# Create virtual environment if it doesn't exist
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
    echo "Virtual environment created."
else
    echo "Virtual environment already exists."
fi

# Activate virtual environment
echo "Activating virtual environment..."
source venv/bin/activate

# Upgrade pip
echo "Upgrading pip..."
pip install --upgrade pip

# Install dependencies
echo "Installing dependencies from requirements.txt..."
pip install -r requirements.txt

if [ $? -eq 0 ]; then
    echo "================================================"
    echo "Setup completed successfully!"
    echo "Virtual environment is activated."
    echo "To activate later, run: source venv/bin/activate"
    echo "================================================"
else
    echo "ERROR: Failed to install dependencies."
    exit 1
fi
