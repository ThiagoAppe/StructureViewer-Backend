# Project Branching & Versioning Strategy

## Overview

This repository includes a production snapshot (`v1-stable`) that reflects a working system built through iterative patching.

While functional, this state contains accumulated technical debt, lacks standardization, and requires refactoring before serving as a base for future development.

---

## Current Structure

### 🔖 `v1-stable` (Tag)

* Immutable snapshot of the production state
* Reliable rollback point
* Contains patch-based updates and unstructured code
* **Must not be modified**

---

### 🌿 Current Base Branch (Legacy State)

* This branch contains the codebase that was tagged as `v1-stable`
* Now considered **legacy**
* May be used only for **critical hotfixes**
* No new features or refactoring should be implemented here

---

### 🚧 `refactor/sanitization-v2` (Branch)

* Main development branch going forward

Purpose:

* Sanitize and standardize the codebase
* Remove patch-based logic
* Improve structure and maintainability
* Prepare the foundation for future development

---

## Development Rules

### ❌ Do NOT:

* Add new features to the legacy branch
* Continue patching the existing structure
* Use `v1-stable` as a development base

### ✅ Do:

* Work exclusively on `refactor/sanitization-v2`
* Apply consistent coding standards
* Refactor before extending functionality
* Prioritize clarity, structure, and maintainability

---

## Hotfix Strategy

If a production issue appears:

1. Apply the fix on the current base (legacy) branch
2. Keep the change minimal and isolated
3. Create a new tag (e.g. `v1.0.1`)
4. Optionally port the fix to `refactor/sanitization-v2`

---

## Goal

The objective is to promote `refactor/sanitization-v2` as the new stable version (`v2`) once:

* Code is fully sanitized
* Structure is consistent and well-defined
* Technical debt is significantly reduced

---

## Notes

This project is transitioning from a **patch-driven development model** to a **structured and maintainable architecture**.

Breaking changes are expected during the refactor process.
