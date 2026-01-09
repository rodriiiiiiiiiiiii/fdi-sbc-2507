# AI Coding Agent Instructions for fdi-sbc-2507

Welcome to the **Sistema Experto Culinario** project! This document provides essential guidelines for AI coding agents to be productive in this codebase. The project is a modular expert system for reasoning about culinary knowledge, including allergies, dietary restrictions, ingredients, recipes, and pantry management.

---

## 📂 **Big Picture Architecture**

### **Key Components:**
1. **Knowledge Base (`kb/`)**
   - Contains facts and production rules.
   - Example: `kb/KB.txt` includes culinary knowledge domains like allergies, recipes, and pantry management.

2. **Inference Engine (`sbc/`)**
   - Core logic for forward/backward chaining, fuzzy logic, and rule processing.
   - Key files:
     - `engine.py`: Implements inference mechanisms.
     - `unify.py`: Handles triplet unification.
     - `cli.py`: Provides a command-line interface for interacting with the system.

3. **Documentation (`doc/`)**
   - Technical and user documentation for the system.
   - Example: `doc/engine.md` explains the inference engine.

4. **Tests (`tests/`)**
   - Unit and integration tests for all major components.
   - Example: `tests/test_engine.py` tests the inference engine.

---

## ⚙️ **Developer Workflows**

### **Running the CLI**
- Command: `uv run -m sbc.cli`
- Purpose: Launches the interactive CLI for querying and managing the knowledge base.

### **Testing**
- Command: `pytest`
- Location: Tests are in the `tests/` directory.
- Example: `tests/test_engine.py` validates the inference engine.

### **Debugging**
- Use `print` statements or Python debuggers (e.g., `pdb`) in `sbc/` files.
- Focus on `engine.py` for inference logic issues.

---

## 📏 **Project-Specific Conventions**

1. **Knowledge Base Format:**
   - Facts and rules are stored in plain text files (e.g., `kb/KB.txt`).
   - Follow the structure defined in `doc/KB.md`.

2. **Coding Style:**
   - Use Python 3.10+ features (e.g., structural pattern matching).
   - Follow PEP 8 guidelines.

3. **Testing:**
   - Place all test files in `tests/`.
   - Use `pytest` for running tests.

---

## 🔗 **Integration Points**

1. **Knowledge Base (`kb/`)**
   - Ensure compatibility with the inference engine.
   - Test new rules using `tests/`.

2. **CLI (`sbc/cli.py`)**
   - Extend commands by modifying `cli.py`.
   - Document new commands in `doc/cli.md`.

3. **Inference Engine (`sbc/engine.py`)**
   - Add new reasoning methods or logic here.
   - Update `tests/test_engine.py` to cover changes.

---

## 🛠️ **Examples**

### **Adding a New Rule to the Knowledge Base**
1. Edit `kb/KB.txt` to include the new rule.
2. Test the rule using the CLI:
   ```bash
   uv run -m sbc.cli
   ```
3. Validate with `pytest`.

### **Extending the CLI**
1. Add a new command in `sbc/cli.py`.
2. Document the command in `doc/cli.md`.
3. Write tests in `tests/test_cli_integration.py`.

---

For further details, refer to the [README.md](../README.md) and module-specific documentation in `doc/`.