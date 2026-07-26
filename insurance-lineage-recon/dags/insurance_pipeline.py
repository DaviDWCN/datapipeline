from datetime import datetime, timedelta
from airflow import DAG
from airflow.operators.bash import BashOperator

default_args = {
    'owner': 'data_engineering',
    'depends_on_past': False,
    'start_date': datetime(2026, 7, 24),
    'email_on_failure': True,
    'email_on_retry': False,
    'retries': 1,
    'retry_delay': timedelta(minutes=5),
}

with DAG(
    'insurance_lineage_recon_pipeline',
    default_args=default_args,
    description='A DAG to manage Insurance Pipeline (Lint -> Lineage -> Recon)',
    schedule_interval=timedelta(days=1),
    catchup=False,
    tags=['insurance', 'lineage', 'reconciliation'],
) as dag:

    PYTHON_BIN = '{{ var.value.get("python_bin", "python3") }}'
    REPO_PATH = '{{ var.value.get("insurance_repo_path", "/opt/airflow/insurance-lineage-recon") }}'

    # 1. SQL Linter Gate (Scan reconciliation & job directories)
    lint_sql_task = BashOperator(
        task_id='lint_sql',
        bash_command=f'{PYTHON_BIN} {REPO_PATH}/scripts/sql_linter.py {REPO_PATH}/sql/reconciliation',
    )

    # 2. Extract and Push Lineage
    push_lineage_task = BashOperator(
        task_id='push_lineage',
        bash_command=f'{PYTHON_BIN} {REPO_PATH}/scripts/push_lineage.py',
    )

    # 3. Data Reconciliation (Auto-discovery mode with fail-on-discrepancy pipeline gate)
    run_recon_task = BashOperator(
        task_id='run_reconciliation',
        bash_command=f'{PYTHON_BIN} {REPO_PATH}/scripts/run_reconciliation.py --dir {REPO_PATH}/sql/reconciliation --date {{{{ ds }}}} --fail-on-discrepancy',
    )

    # Define Workflow Dependencies
    lint_sql_task >> push_lineage_task >> run_recon_task
