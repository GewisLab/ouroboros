# Ouroboros Skill Suite Design

## Purpose

Ouroboros is a skill-first repository for dataset-first reasoning inside an external automated research system.
Its purpose is not to expose a CLI.
Its purpose is to help an agent quickly remember how to judge a dataset before judging an idea.
When needed, that judgment is written into a standard English workspace named `data_analysis/`.

## Problem Statement

Research systems often become idea-first by accident.
That creates a recurring failure mode:

- the idea looks strong
- the dataset looks available
- the actual data is too sparse, too small, too noisy, too imbalanced, or too structurally inconsistent
- downstream performance becomes disappointing for reasons that were visible before modeling

Ouroboros exists to push that judgment upstream.

## Repository Thesis

The correct order is:

1. inspect the data object
2. estimate scale and structure
3. examine sparsity, imbalance, and inconsistency
4. assess whether cleaning or normalization is required
5. convert formats only after source and target contracts are understood
6. write a pre-idea reference report
7. evaluate idea viability with data reality in view

## Covered Data Domains

Ouroboros is domain-agnostic. It does not maintain a fixed list of supported domains; instead it analyzes any dataset through its meta-attributes (see `contracts/meta-attribute-contract.md`). The README lists illustrative examples (Remote Sensing, Autonomous Driving, RF, Physics, CV, LLMs, Agents, Atmospheric Science, Optoelectronics, Electromagnetics) — these are examples, not an enumeration of supported scopes.

## Excluded Domains

This repository does not target biology, medicine, or life sciences.

## Design Principles

- evidence first
- schema before action
- data before idea
- anomaly is not automatically an error
- destructive cleaning must be explicit
- conversion requires target-contract checks
- pre-idea reporting must stay advisory
- specialists should be narrow and composable

## Skill Topology

The repository uses a `1 + 1 + 1 + 5 + 1` mental layout (8 operational skills total):

- 1 overview document (`ouroboros-system-overview`)
- 1 pre-idea analysis coordinator (`ouroboros-pre-idea-analysis`)
- 1 routing skill (`ouroboros-orchestrator`)
- 5 specialist work skills (`ouroboros-data-profiler`, `ouroboros-quality-auditor`, `ouroboros-cleaning-planner`, `ouroboros-format-normalizer`, `ouroboros-conversion-architect`)
- 1 boundary guard (`ouroboros-boundary-guard`)

The eight operational skills are:

- `ouroboros-pre-idea-analysis`
- `ouroboros-orchestrator`
- `ouroboros-data-profiler`
- `ouroboros-quality-auditor`
- `ouroboros-cleaning-planner`
- `ouroboros-format-normalizer`
- `ouroboros-conversion-architect`
- `ouroboros-boundary-guard`

## Why This Is Not A Single Giant Skill

A single giant skill creates three problems:

- task classification becomes fuzzy
- evidence and execution get mixed together
- the agent becomes overconfident because every task appears to fit one broad template

Splitting the repository into narrow skills creates stronger boundaries and cleaner handoff points.

## Output Discipline

All skills should prefer outputs with:

- task definition
- data object
- evidence
- findings
- risk and uncertainty
- next recommended action

Pre-idea tasks should also produce a stable artifact structure under `data_analysis/`.

## Idea Boundary

The repository is designed to support ideation, not replace it.
Dataset analysis may reveal bottlenecks, ceiling effects, and mismatch risks.
It must not overstep into categorical claims that an idea is good, bad, valid, or invalid.

## Success Criteria

The repository succeeds when an agent:

- checks the dataset before evaluating the research idea
- notices when data is not sufficient for the intended task
- identifies sparsity, imbalance, and quality risks early
- avoids premature or lossy conversion
- stays inside declared domain boundaries
