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
) as dag:

    # 1. SQL Linter Gate (Scan both jobs and reconciliation dir)
    lint_sql_task = BashOperator(
        task_id='lint_sql',
        bash_command='python {{ var.value.get("insurance_repo_path", "/opt/airflow/insurance-lineage-recon") }}/scripts/sql_linter.py {{ var.value.get("insurance_repo_path", "/opt/airflow/insurance-lineage-recon") }}/sql/reconciliation',
    )

    # 2. Extract and Push Lineage
    push_lineage_task = BashOperator(
        task_id='push_lineage',
        bash_command='python {{ var.value.get("insurance_repo_path", "/opt/airflow/insurance-lineage-recon") }}/scripts/push_lineage.py',
    )

    # 3. Data Reconciliation (Auto-discovery mode)
    run_recon_task = BashOperator(
        task_id='run_reconciliation',
        bash_command='python {{ var.value.get("insurance_repo_path", "/opt/airflow/insurance-lineage-recon") }}/scripts/run_reconciliation.py --dir {{ var.value.get("insurance_repo_path", "/opt/airflow/insurance-lineage-recon") }}/sql/reconciliation --date {{ ds }}',
    )

    # Define Workflow Dependencies
    lint_sql_task >> push_lineage_task >> run_recon_task
