import sys
import pyhocon
import sqlglot
from sqlglot import exp

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

MAX_LINES = 150

def lint_hocon_file(file_path: str):
    print(f"🔍 正在校验脚本: {file_path}")
    conf = pyhocon.ConfigFactory.parse_file(file_path)
    sql_query = conf.get("transform.Sql.query", None)

    if not sql_query:
        print("⚠️ 未找到 transform.Sql.query 段落，跳过 SQL 语法校验。")
        return True

    # 1. 检查行数
    lines = sql_query.strip().split('\n')
    if len(lines) > MAX_LINES:
        print(f"❌ ERROR: SQL 超过 {MAX_LINES} 行限制（当前 {len(lines)} 行）！")
        return False

    # 2. 解析 AST 检查强规范
    try:
        parsed = sqlglot.parse_one(sql_query, read="postgres")
    except Exception as e:
        print(f"❌ ERROR: SQL 语法解析失败: {e}")
        return False

    # 检查 SELECT *
    for select in parsed.find_all(exp.Select):
        for expr in select.expressions:
            if isinstance(expr, exp.Star):
                print("❌ ERROR: 严禁使用 'SELECT *'，必须显式列出所有字段！")
                return False

    print("✅ SQL 静态检查全部通过！")
    return True

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python sql_linter.py <path_to_hocon>")
        sys.exit(1)

    success = lint_hocon_file(sys.argv[1])
    sys.exit(0 if success else 1)
