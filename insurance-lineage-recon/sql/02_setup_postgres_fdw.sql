-- PostgreSQL Foreign Data Wrapper (FDW) 预留配置模板
-- 用于跨数据库实例/外部源物理比对与跨库对账

CREATE EXTENSION IF NOT EXISTS postgres_fdw;

-- 示例: 配置远程业务 DB 物理 Server 映射
-- CREATE SERVER IF NOT EXISTS remote_pas_db
-- FOREIGN DATA WRAPPER postgres_fdw
-- OPTIONS (host 'remote-pas-host', dbname 'pas_db', port '5432');

-- CREATE USER MAPPING IF NOT EXISTS FOR admin
-- SERVER remote_pas_db
-- OPTIONS (user 'pas_user', password 'pas_password');

-- IMPORT FOREIGN SCHEMA public FROM SERVER remote_pas_db INTO pas_prod;
