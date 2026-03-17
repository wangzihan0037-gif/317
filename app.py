import streamlit as st
import pandas as pd
import sqlite3
import datetime

# ================= 1. 数据库初始化 =================
def init_db():
    conn = sqlite3.connect('trace_codes.db')
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS trace_codes (
            code_id TEXT PRIMARY KEY,
            url TEXT,
            status INTEGER DEFAULT 0,
            order_no TEXT,
            applicant TEXT,
            apply_time TEXT
        )
    ''')
    conn.commit()
    conn.close()

init_db()

# ================= 2. 账号与登录模块 =================
USER_CREDENTIALS = {
    "admin": {"password": "123", "name": "系统管理员"},
    "user1": {"password": "111", "name": "供应链同事A"},
    "user2": {"password": "222", "name": "供应链同事B"},
    "user3": {"password": "333", "name": "供应链同事C"},
    "user4": {"password": "444", "name": "供应链同事D"}
}

if 'logged_in' not in st.session_state:
    st.session_state['logged_in'] = False
    st.session_state['current_user_name'] = ""

if not st.session_state['logged_in']:
    st.title("📦 江苏仅三生物科技有限公司 - 溯源码管理平台")
    username = st.text_input("用户名")
    password = st.text_input("密码", type="password")
    if st.button("登录系统"):
        if username in USER_CREDENTIALS and USER_CREDENTIALS[username]["password"] == password:
            st.session_state['logged_in'] = True
            st.session_state['current_user_name'] = USER_CREDENTIALS[username]["name"]
            st.rerun()
        else:
            st.error("账号或密码错误，请重试！")
else:
    # ================= 3. 主界面 =================
    st.sidebar.title(f"欢迎, {st.session_state['current_user_name']}")
    menu = st.sidebar.radio("请选择功能", ["📤 码包入库 (查重)", "📥 申请溯源码", "🔍 异常追溯查询"])
    
    if st.sidebar.button("退出登录"):
        st.session_state['logged_in'] = False
        st.rerun()

    # --- 功能 1：入库与查重 (纯网页终极解码版) ---
    if menu == "📤 码包入库 (查重)":
        st.header("批量入库与自动查重")
        uploaded_file = st.file_uploader("请在此上传供应商发来的源文件", type=['txt', 'csv'])
        
        if uploaded_file is not None:
            if st.button("开始处理并入库"):
                with st.spinner('正在暴力解码并写入数据库，请耐心稍候...'):
                    try:
                        raw_data = uploaded_file.getvalue()
                        # 三重防乱码暴力解码
                        try:
                            content = raw_data.decode('utf-8')
                        except Exception:
                            try:
                                content = raw_data.decode('gb18030')
                            except Exception:
                                content = raw_data.decode('utf-8', errors='ignore')
                                
                        lines = content.splitlines()
                        records = []
                        
                        for line in lines:
                            line = line.strip()
                            if not line:
                                continue
                            
                            if ',' in line:
                                parts = line.split(',', 1)
                            elif '\t' in line:
                                parts = line.split('\t', 1)
                            else:
                                parts = line.split(maxsplit=1)
                                
                            if len(parts) >= 2:
                                code_id = parts[0].strip()
                                url = parts[1].strip()
                                # 强效过滤：只要网址里有 http 且不是表头，就认为是有效数据
                                if "http" in url and "溯源" not in code_id:
                                    records.append((code_id, url))
                        
                        total_lines = len(records)
                        
                        if total_lines == 0:
                            st.warning("解码成功，但未提取到有效数据，请检查文件内容！")
                        else:
                            conn = sqlite3.connect('trace_codes.db')
                            cursor = conn.cursor()
                            success_count = 0
                            try:
                                cursor.executemany('''
                                    INSERT OR IGNORE INTO trace_codes (code_id, url) 
                                    VALUES (?, ?)
                                ''', records)
                                success_count = cursor.rowcount
                                conn.commit()
                                
                                st.success(f"🎉 解析成功！文件中包含 {total_lines} 条有效数据。")
                                st.info(f"✅ 成功录入 {success_count} 个全新溯源码。\n⚠️ 拦截重复码 {total_lines - success_count} 个。")
                            except Exception as e:
                                st.error(f"数据库写入失败：{e}")
                            finally:
                                conn.close()
                    except Exception as e:
                        st.error(f"系统错误：{e}")

    # --- 功能 2：申请与分配出库 ---
    elif menu == "📥 申请溯源码":
        st.header("按需申请并提取")
        order_no = st.text_input("请输入用途或订单号", placeholder="如：发往新加坡的原料...")
        apply_count = st.number_input("请输入需要的数量", min_value=1, step=100)
        
        if st.button("分配并下载"):
            if not order_no:
                st.warning("请填写用途！")
            else:
                conn = sqlite3.connect('trace_codes.db')
                cursor = conn.cursor()
                try:
                    cursor.execute("BEGIN TRANSACTION")
                    cursor.execute(f"SELECT code_id, url FROM trace_codes WHERE status = 0 LIMIT {apply_count}")
                    assigned_codes = cursor.fetchall()
                    
                    if len(assigned_codes) < apply_count:
                        st.error(f"库存告急！当前仓库仅剩 {len(assigned_codes)} 个。")
                    else:
                        code_ids = [row[0] for row in assigned_codes]
                        placeholders = ','.join('?' * len(code_ids))
                        current_time = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        current_user = st.session_state['current_user_name']
                        
                        cursor.execute(f"""
                            UPDATE trace_codes 
                            SET status = 1, order_no = ?, applicant = ?, apply_time = ?
                            WHERE code_id IN ({placeholders})
                        """, [order_no, current_user, current_time] + code_ids)
                        conn.commit()
                        
                        txt_content = "\n".join([f"{cid},{curl}" for cid, curl in assigned_codes])
                        st.success(f"成功分配 {apply_count} 个！")
                        st.download_button(label="📥 下载 TXT 码包", data=txt_content, file_name=f"{order_no}_{current_user}.txt", mime="text/plain")
                except Exception as e:
                    conn.rollback()
                    st.error(f"分配失败：{e}")
                finally:
                    conn.close()

    # --- 功能 3：问题溯源查询 ---
    elif menu == "🔍 异常追溯查询":
        st.header("溯源码流转查询")
        search_id = st.text_input("请输入溯源码 ID：")
        if st.button("查询"):
            if search_id:
                conn = sqlite3.connect('trace_codes.db')
                df_search = pd.read_sql_query(f"SELECT * FROM trace_codes WHERE code_id = '{search_id}'", conn)
                conn.close()
                if df_search.empty:
                    st.warning("未找到该码。")
                else:
                    record = df_search.iloc[0]
                    if record['status'] == 0:
                        st.info("【尚未使用】，仍在库存中。")
                    else:
                        st.error("已流出！")
                        st.write(f"用途：{record['order_no']} | 领用人：{record['applicant']} | 时间：{record['apply_time']}")