# Insurance Lineage & Reconciliation Data Pipeline (保险数据血缘与自动化对账系统)

![Python Version](https://img.shields.io/badge/Python-3.10+-blue.svg)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED.svg)
![OpenMetadata](https://img.shields.io/badge/OpenMetadata-1.3.0-purple.svg)
![Apache SeaTunnel](https://img.shields.io/badge/Apache%20SeaTunnel-HOCON-000000.svg)
![Apache Airflow](https://img.shields.io/badge/Apache%20Airflow-DAG-017CEE.svg)
![CI SQL Gate](https://img.shields.io/badge/CI%2FCD-GitHub%20Actions-brightgreen.svg)

本项目为一个专门针对保险核心业务场景设计的轻量级**数据管道、字段级血缘提取、自动对账与 Airflow 工作流调度系统**（`insurance-lineage-recon`）。系统实现了从**保单核心系统 (PAS)** 到 **计费系统 (Billing)** 等环节的数据提取、SQL静态规范检查、字段级血缘解析推送至 OpenMetadata，以及基于配置驱动的自动化财务对账与 Airflow 工作流编排。

---

## 🌟 核心特性与业务价值

1. **保险核心领域数据模型设计**：
   - 涵盖保单 (`pas_prod`), 计费发票 (`billing_db`), 副明细账 (`subledger_db`), 总账 (`gl_db`) 多 Schema 架构设计。
2. **基于 AST 的自动化字段级血缘提取 (Column-Level Lineage)**：
   - 解析 Apache SeaTunnel HOCON 任务配置文件中的 SQL 转换逻辑。
   - 使用 `sqlglot` 语法树解析器，提取源端与目标端字段的对应映射关系，并通过 REST API 自动推送给 **OpenMetadata** 元数据平台。
3. **配置驱动的动态数据对账引擎 (Configuration-Driven Reconciliation)**：
   - 引入 [recon_config.json](file:///d:/workspace/datapipeline/insurance-lineage-recon/scripts/recon_config.json)（Configuration-as-Code），支持声明式配置源/目标表、聚合计算表达式、维度过滤与对比容差 (`tolerance`)。
   - 实现计算下推 (Push-down Computation)，按记账日期自动比对 PAS 保单折后金额与 Billing 发票金额，自动输出 `BALANCED` 或 `DISCREPANCY`。
4. **Airflow 工作流自动化编排 (DAG Orchestration)**：
   - 包含 [insurance_pipeline.py](file:///d:/workspace/datapipeline/insurance-lineage-recon/dags/insurance_pipeline.py) 工作流，按顺序自动调度：`SQL Linter 校验` -> `推送血缘` -> `执行数据对账`，具备重试与任务依赖管理能力。
5. **CI/CD SQL 静态门禁 (SQL Linter Gate)**：
   - 规则卡点：严格禁止 `SELECT *`、限制 SQL 语句行数（不超过 150 行）、强制 AST 语法合法性校验。
   - 集成 GitHub Actions 流水线，阻止不符合规范的 ETL 脚本合并入主分支。

---

## 🏗️ 架构设计与数据流

```mermaid
flowchart TD
    subgraph Data_Layer ["数据层 (PostgreSQL)"]
        PAS[("pas_prod.t_policy<br/>保单主表")]
        Billing[("billing_db.t_invoice<br/>计费发票表")]
        Subledger[("subledger_db.t_journal_line<br/>副明细账")]
    end

    subgraph Orchestration ["工作流编排层"]
        Airflow["Apache Airflow DAG<br/>insurance_pipeline.py"]
    end

    subgraph ETL_Governance ["数据处理与治理引擎"]
        SeaTunnel["Apache SeaTunnel Jobs<br/>HOCON 配置 & SQL"]
        Linter["SQL Linter 静态门禁<br/>sqlglot AST 分析"]
        LineagePy["Lineage Extractor<br/>push_lineage.py"]
        ReconConfig["配置中心<br/>recon_config.json"]
        ReconPy["Reconciliation Engine<br/>run_reconciliation.py"]
    end

    subgraph Platform_Monitoring ["元数据与监控平台"]
        OpenMetadata["OpenMetadata Server<br/>http://localhost:8585"]
        CI["GitHub Actions CI<br/>ci_sql_gate.yml"]
    end

    Airflow -->|1. 调度校验| Linter
    Airflow -->|2. 调度血缘| LineagePy
    Airflow -->|3. 调度对账| ReconPy

    PAS -->|Extract| SeaTunnel
    SeaTunnel -->|Transform & Sink| Billing
    Linter -->|静态校验| SeaTunnel
    CI -->|调用| Linter
    SeaTunnel -->|解析 SQL| LineagePy
    LineagePy -->|推送血缘 API| OpenMetadata
    ReconConfig -->|声明式规则| ReconPy
    PAS -->|计算下推比对| ReconPy
    Billing -->|计算下推比对| ReconPy
```

---

## 📁 目录结构

```text
datapipeline/
└── insurance-lineage-recon/
    ├── .github/
    │   └── workflows/
    │       └── ci_sql_gate.yml       # GitHub Actions 静态代码门禁检查工作流
    ├── dags/
    │   └── insurance_pipeline.py     # Apache Airflow 数据管道调度与依赖编排 DAG
    ├── scripts/
    │   ├── recon_config.json         # 动态对账引擎配置文件 (Configuration-as-Code 回退支持)
    │   ├── sql_linter.py             # 基于 AST 的 SQL 规范检查器 (支持 .hocon/.sql 及目录扫描)
    │   ├── push_lineage.py           # 从 HOCON 解析字段级血缘并推送至 OpenMetadata
    │   └── run_reconciliation.py     # Ad-Hoc 零配置自动发现与动态对账执行引擎
    ├── seatunnel/
    │   └── jobs/
    │       └── pas_to_billing.hocon  # SeaTunnel ETL 抽取与转换配置文件 (HOCON)
    ├── sql/
    │   ├── reconciliation/
    │   │   └── pas_to_billing_daily.sql # 标准对账 SQL 声明式脚本 (自动发现机制)
    │   ├── 01_init_db_schemas.sql    # 初始化 PostgreSQL Schema 与模拟测试数据
    │   └── 02_setup_postgres_fdw.sql # PostgreSQL 跨库 FDW 扩展预留
    ├── docker-compose.yml            # PostgreSQL 15 & OpenMetadata 本地一键启动配置
    └── requirements.txt              # Python 依赖清单 (sqlglot, pyhocon, psycopg2, etc.)
```

---

## 🛠️ 技术栈

| 领域 | 选型 / 工具 | 用途 |
| :--- | :--- | :--- |
| **数据库** | PostgreSQL 15 (Alpine) | 数据仓库及业务多 Schema (`insurance_dw`) 存储 |
| **元数据中心** | OpenMetadata Server 1.3.0 | 字段级数据血缘展示与元数据治理 |
| **工作流编排** | Apache Airflow (DAGs) | 数据管道全链路调度、依赖管理与容错重试 |
| **ETL 引擎规范** | Apache SeaTunnel (HOCON) | 保险核心数据清洗、转换与落库任务配置 |
| **SQL AST 解析** | `sqlglot` / `pyhocon` | HOCON 解析与 SQL 抽象语法树（AST）分析 |
| **对账与脚本** | Python 3.10+ (`psycopg2`) | 配置驱动对账计算、血缘 HTTP API 推送 |
| **持续集成** | GitHub Actions | 自动化代码门禁与静态 SQL 规范检查 |

---

## 🏗️ 架构演进与企业级就绪 (Enterprise Readiness)

为了打造稳定可靠且泛用度高的“企业级数据管道与治理瑞士军刀”，系统在架构上进行了以下关键升级：

1. **配置驱动设计 (Configuration as Code)**:
   引入 [recon_config.json](file:///d:/workspace/datapipeline/insurance-lineage-recon/scripts/recon_config.json) 将对账规则抽象化。核心对账引擎 ([run_reconciliation.py](file:///d:/workspace/datapipeline/insurance-lineage-recon/scripts/run_reconciliation.py)) 不再硬编码表名或字段名，而是通过读取配置动态生成下推 SQL 至 PostgreSQL 执行，提升扩展性。
2. **工作流编排与调度 (Workflow Orchestration)**:
   引入 Apache Airflow [insurance_pipeline.py](file:///d:/workspace/datapipeline/insurance-lineage-recon/dags/insurance_pipeline.py)。接管零散脚本调用，提供链路依赖管理 (`Linter` -> `Lineage` -> `Recon`)、失败重试、断点续跑等企业级特性。
3. **计算下推 (Push-down Computation)**:
   为避免海量数据对比导致的内存溢出 (OOM)，系统采用计算下推策略。聚合与差异比对逻辑完全在数据库引擎层完成，Python 仅获取比对结果摘要。

---

## 🚀 快速开始

### 1. 环境准备

确保本地已安装：
- [Docker](https://www.docker.com/) 及 Docker Compose
- [Python 3.10+](https://www.python.org/)

### 2. 安装 Python 依赖

```bash
cd insurance-lineage-recon
pip install -r requirements.txt
```

### 3. 启动容器服务 (PostgreSQL & OpenMetadata)

在 `insurance-lineage-recon` 目录下执行：

```bash
docker-compose up -d
```

- **PostgreSQL 数据库**：运行在 `localhost:5432`，自动执行 `sql/01_init_db_schemas.sql` 初始化表及测试数据。
  - 用户名：`admin`
  - 密码：`adminpassword`
  - 数据库：`insurance_dw`
- **OpenMetadata 控制台**：运行在 `http://localhost:8585`。

### 4. 运行 SQL 静态规范卡点检查 (Linter)

检查 SeaTunnel ETL 任务中的 SQL 规范（包括不能有 `SELECT *`、代码不得超过 150 行等）：

```bash
python scripts/sql_linter.py seatunnel/jobs/pas_to_billing.hocon
```

### 5. 执行配置驱动的数据对账校验 (Reconciliation)

系统加载 `scripts/recon_config.json` 规则进行自动化对账：

```bash
python scripts/run_reconciliation.py
```

*输出示例*：
```text
📊 对账结果 [pas_to_billing_recon] [2026-07-24]: 源端=2800.00, 目标端=2800.00, 差异=0.00, 状态=BALANCED
```

### 6. 提取并推送字段级血缘至 OpenMetadata

解析 HOCON 脚本中的转换 SQL，提取字段映射关系并推送至 OpenMetadata：

```bash
python scripts/push_lineage.py
```

*输出示例*：
```text
🚀 成功将字段级血缘推送至 OpenMetadata！
```

### 7. 运行 Airflow 调度工作流 (可选)

将 `dags/insurance_pipeline.py` 放入 Airflow `dags/` 目录，并在 Airflow UI 中启用 `insurance_lineage_recon_pipeline` 任务即可实现每日全自动化触发。

---

## 🚦 CI/CD 静态卡点检查

针对数据管道配置与 SQL 的质量管控，项目配备了 GitHub Actions 自动化门禁 `.github/workflows/ci_sql_gate.yml`：
- 在提交（Push）或拉取请求（Pull Request）到 `main` 分支时自动触发。
- 自动运行 `sql_linter.py` 对 `seatunnel/jobs/*.hocon` 中的 SQL 进行规范检查，校验失败将阻断合并。

---

## 📝 规范要求

1. **SQL 编写规范**：
   - **禁止全表字段扫描**：显式列出所有目标字段，禁止使用 `SELECT *`。
   - **限制单脚本长度**：SQL 转换脚本行数控制在 150 行以内，超过需模块化拆分。
   - **支持规范 CTE 表达式**：建议使用 `WITH ... AS (...)` 拆解多阶段计算逻辑。
2. **血缘与对账配置规范**：
   - 在 SeaTunnel `transform.Sql.query` 中保证表名与字段名拼写准确，以便 `push_lineage.py` 生成解析。
   - 新增对账需求时，直接在 `scripts/recon_config.json` 中配置新的 `job_id` 节点，无需修改 Python 核心代码。