# LockStream API

A small, event-sourced backend service implementing a strict OpenAPI-driven domain model

## Setup & Execution

**1. Environment Configuration**
```bash
python3.11 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

```

**2. Running the Server**

```bash
uvicorn api.main:app --reload

```

*Please refer to the `DECISIONS.md` file for a detailed breakdown of trade-offs, design choices, and timebox constraints.*
