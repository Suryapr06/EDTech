import os

def escape_sql(text):
    return text.replace("'", "''")

def chunk_text(text, size=2000):
    for i in range(0, len(text), size):
        yield text[i:i+size]

def generate_plsql_block(code, name, file_path):
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    escaped_content = escape_sql(content)
    chunks = list(chunk_text(escaped_content, 2000))
    
    plsql = []
    plsql.append("DECLARE")
    plsql.append("  v_html CLOB;")
    plsql.append("BEGIN")
    plsql.append("  DBMS_LOB.CREATETEMPORARY(v_html, TRUE);")
    
    for chunk in chunks:
        # We append each chunk using DBMS_LOB.WRITEAPPEND
        # chunk is already escaped for SQL single quotes
        plsql.append(f"  DBMS_LOB.APPEND(v_html, TO_CLOB('{chunk}'));")
        
    plsql.append(f"  DELETE FROM PPY_REPORT_TEMPLATES WHERE TEMPLATE_CODE = '{code}';")
    plsql.append(f"  INSERT INTO PPY_REPORT_TEMPLATES (TEMPLATE_CODE, TEMPLATE_NAME, TEMPLATE_HTML)")
    plsql.append(f"  VALUES ('{code}', '{name}', v_html);")
    plsql.append("  DBMS_LOB.FREETEMPORARY(v_html);")
    plsql.append("END;")
    plsql.append("/")
    plsql.append("")
    
    return "\n".join(plsql)

def main():
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    chcl_template = os.path.join(base_dir, "chcl_injury_report_template.html")
    ppy_template = os.path.join(base_dir, "ppy_injury_form_gn197_79_template.html")
    output_sql = os.path.join(os.path.dirname(os.path.abspath(__file__)), "insert_templates.sql")
    
    sql_content = []
    sql_content.append("-- =====================================================================")
    sql_content.append("-- Automatically generated SQL to insert HTML templates as CLOBs")
    sql_content.append("-- Bypasses ORA-01704 by chunking the text inside PL/SQL blocks")
    sql_content.append("-- =====================================================================")
    sql_content.append("")
    
    sql_content.append(generate_plsql_block("CHCL_INJURY", "CHCL Industrial Injury Report Form", chcl_template))
    sql_content.append(generate_plsql_block("GN_197_79", "Particulars of Industrial Injury GN 197/79", ppy_template))
    sql_content.append("COMMIT;")
    sql_content.append("")
    
    with open(output_sql, 'w', encoding='utf-8') as f:
        f.write("\n".join(sql_content))
    
    print(f"Successfully generated {output_sql}")

if __name__ == "__main__":
    main()
