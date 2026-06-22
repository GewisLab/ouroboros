# Numeric And Tabular Contract

## Typical Sample Unit

- one row
- one time step
- one grouped entity record

## Common Minimum Requirements

- identifiable row semantics
- stable field meanings
- clear target variable if supervised
- known time ordering if forecasting is intended
- explicit handling of missing values

## Pre-Idea Risk Signals

- too few rows for the claimed task
- high missingness in important columns
- severe sparsity or zero inflation
- leakage between features and targets
- unstable or drifting distributions across time or source

## Conversion Warning

Before converting into another schema or training-ready structure, confirm:

- field typing
- unit consistency
- whether normalization is required
- whether categorical encoding assumptions are explicit
