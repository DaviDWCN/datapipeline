-- 创建四个业务领域的 Schema
CREATE SCHEMA IF NOT EXISTS pas_prod;
CREATE SCHEMA IF NOT EXISTS billing_db;
CREATE SCHEMA IF NOT EXISTS subledger_db;
CREATE SCHEMA IF NOT EXISTS gl_db;

-- 1. PAS 保单主表
CREATE TABLE IF NOT EXISTS pas_prod.t_policy (
    policy_id VARCHAR(64) PRIMARY KEY,
    premium NUMERIC(18,2) NOT NULL,
    discount_rate NUMERIC(4,2) DEFAULT 0.00,
    policy_status VARCHAR(20) NOT NULL,
    accounting_date DATE NOT NULL
);

-- 2. Billing 计费发票表
CREATE TABLE IF NOT EXISTS billing_db.t_invoice (
    invoice_id VARCHAR(64) PRIMARY KEY,
    amount NUMERIC(18,2) NOT NULL,
    invoice_status VARCHAR(20) NOT NULL,
    accounting_date DATE NOT NULL
);

-- 3. Sub-Ledger 副明细账表
CREATE TABLE IF NOT EXISTS subledger_db.t_journal_line (
    line_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    policy_id VARCHAR(64) NOT NULL,
    dr_amount NUMERIC(18,2) NOT NULL,
    accounting_date DATE NOT NULL
);

-- 插入模拟测试数据 (主键冲突忽略)
INSERT INTO pas_prod.t_policy (policy_id, premium, discount_rate, policy_status, accounting_date) VALUES
('POL_2026_001', 1000.00, 0.10, 'ISSUED', '2026-07-24'),
('POL_2026_002', 2000.00, 0.05, 'ISSUED', '2026-07-24'),
('POL_2026_003', 1500.00, 0.00, 'DRAFT',  '2026-07-24')
ON CONFLICT (policy_id) DO NOTHING;
