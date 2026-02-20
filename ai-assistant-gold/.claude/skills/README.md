# AI Assistant Skills

This directory contains skill definitions for the Silver-tier Functional AI Assistant project.

## Available Skills

### 1. inbox-processor.skill.md
Processes incoming items from various sources (Gmail, LinkedIn, etc.) and prepares them for the vault system. Extracts content, enriches metadata, and formats output for storage.

### 2. task-classifier.skill.md
Classifies tasks and items into categories (Email, Business, Study, Personal) with confidence scoring and priority assignment. Implements routing logic to appropriate vault directories.

### 3. plan-generator.skill.md
Generates structured plans with goals, steps, and timelines based on user requests or identified tasks. Creates Plan objects with state transition logic for tracking progress.

### 4. approval-checker.skill.md
Manages approval requests for actions that require human approval. Checks if actions need approval, creates approval requests, and tracks their status.

### 5. dashboard-updater.skill.md
Generates and updates the dashboard with current vault status, statistics, and visual indicators. Creates the Dashboard.md file reflecting the current state of the vault system.

## Usage
Each skill file contains detailed implementation, parameters, return values, and usage examples. The skills integrate with the existing vault system and can be used independently or in combination to build complex AI assistant behaviors.