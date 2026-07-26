import sys
import os
import re
import glob
import pyhocon
import sqlglot
from sqlglot import exp

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

MAX_LINES = int(os.getenv("MAX_SQL_LINES", "150"))

def lint_sql_content(sql_query: str, script_name: str) -> bool:
    # 1. 检查行数
    lines = sql_query.strip().split('\n')
    if len(lines) > MAX_LINES:
        print(f"❌ ERROR [{script_name}]: SQL 超过 {MAX_LINES} 行限制（当前 {len(lines)} 行）！")
        return False

    # 动态替换任何 {placeholder} 占位符方便语法解析
    eval_sql = re.sub(r'\{[a-zA-Z0-9_]+\}', "'2026-01-01'", sql_query)

    # 2. 解析 AST 检查强规范
    try:
        parsed = sqlglot.parse_one(eval_sql, read="postgres")
    except Exception as e:
        print(f"❌ ERROR [{script_name}]: SQL 语法解析失败: {e}")
        return False

    # 检查 SELECT *
    for select in parsed.find_all(exp.Select):
        for expr in select.expressions:
            if isinstance(expr, exp.Star):
                print(f"❌ ERROR [{script_name}]: 严禁使用 'SELECT *'，必须显式列出所有字段！")
                return False

    # 3. 对对账 SQL 进行契约校验 (如果包含 status 和 diff 关键词)
    if 'status' in sql_query.lower() and 'diff' in sql_query.lower():
        if not any(k in sql_query.lower() for k in ['accounting_date', 'created_at', 'biz_date', 'where']):
            print(f"⚠️ WARNING [{script_name}]: 对账 SQL 建议显式引入时间或条件过滤以防止全表扫描。")

    print(f"✅ SQL 静态检查通过: {script_name}")
    return True

def lint_file(file_path: str) -> bool:
    print(f"🔍 正在校验脚本: {file_path}")
    if not os.path.exists(file_path):
        print(f"❌ ERROR: 文件不存在: {file_path}")
        return False

    if file_path.endswith('.hocon'):
        conf = pyhocon.ConfigFactory.parse_file(file_path)
        sql_query = conf.get("transform.Sql.query", None)
        if not sql_query:
            print(f"⚠️ [{file_path}] 未找到 transform.Sql.query 段落，跳过 SQL 语法校验。")
            return True
        return lint_sql_content(sql_query, file_path)

    elif file_path.endswith('.sql'):
        with open(file_path, 'r', encoding='utf-8') as f:
            sql_query = f.read()
        return lint_sql_content(sql_query, file_path)
    else:
        print(f"⚠️ 跳过不支持的文件类型: {file_path}")
        return True

def lint_target(path: str) -> bool:
    if os.path.isdir(path):
        all_passed = True
        for root, _, files in os.walk(path):
            for file in files:
                if file.endswith('.sql') or file.endswith('.hocon'):
                    full_path = os.path.join(root, file)
                    if not lint_file(full_path):
                        all_passed = False
        return all_passed
    else:
        return lint_file(path)

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python sql_linter.py <path_to_file_or_dir>")
        sys.exit(1)

    success = lint_target(sys.argv[1])
    sys.exit(0 if success else 1)
