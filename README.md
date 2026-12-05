## Installation and Configuration

### Requirements

- Python 3
- pip
- Git
- A web browser such as Google Chrome

### Step 1: Create a virtual environment

Open a terminal in the project directory and run:

```bash
python3 -m venv .venv
```

Activate the virtual environment on macOS or Linux:

```bash
source .venv/bin/activate
```

For Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

### Step 2: Install dependencies

```bash
python -m pip install -r requirements.txt
```

### Step 3: Configure the Flask secret key

For macOS or Linux:

```bash
export FLASK_SECRET_KEY="$(python -c 'import secrets; print(secrets.token_hex(32))')"
```

For Windows PowerShell:

```powershell
$env:FLASK_SECRET_KEY = python -c "import secrets; print(secrets.token_hex(32))"
```

### Step 4: Initialise the database

```bash
python -m flask --app app init-db
```

### Step 5: Run the application

```bash
python -m flask --app app run --port 5001
```

Open the following URL in your browser:

http://127.0.0.1:5001

To stop the application, press Ctrl+C in the terminal.

## Test Accounts

The following accounts are intended for local demonstration
and application testing. The application assumes it is meant for students with existing accounts so it does not let student screate accounts.

| Role | Email | Password |
| --- | --- | --- |
| Student 1 | student@ncirl.ie | 123456789 |
| Student 2 | student2@ncirl.ie | 123456789 |
| IT Agent | agent@ncirl.ie | 123456789 |