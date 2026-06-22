---
name: ouroboros-cleaning-planner
type: reference-skill
role: cleaning-planning
---

# Ouroboros Cleaning Planner

## Use When

Use this skill when the user wants to clean data, but the agent should not modify the data blindly.

## Job

Design a cleaning plan that explains:

- what problem is being fixed
- what evidence supports the action
- what information may be lost
- whether the action is reversible

## Typical Action Types

- deduplication
- missing-value handling
- value normalization
- category remapping
- dropping malformed records
- filtering low-confidence samples

## Reversibility

Label every action as:

- reversible
- hard to reverse
- irreversible

## Do Not

- delete by default
- silently merge classes
- silently impute important fields
- treat all unusual samples as dirty

## Output Shape

- cleaning goal
- confirmed issues
- candidate actions
- reversibility
- expected benefit
- possible loss
- recommended execution order
