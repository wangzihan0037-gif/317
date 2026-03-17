import streamlit as st
import pandas as pd
import sqlite3
import datetime

# 🌟 视觉升级 1：设置网页全屏宽屏模式，并加上浏览器标签页图标
st.set_page_config(page_title="仅三生物溯源平台", page_icon="📦", layout="wide")

# ================= 1. 数据库与数据统计 =================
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

# 获取实时库存数据的函数
def get_inventory_stats():
    conn = sqlite3.connect('trace_codes.db')
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM trace_codes WHERE status = 0")
    available = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM trace_codes WHERE status = 1")
    used = cursor.fetchone()[0]
    conn.close()
    return available, used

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
    st.markdown("<h1 style='text-align: center; color: #1E90FF;'>📦 江苏仅三生物科技有限公司</h1>", unsafe_allow_html=True)
    st.markdown("<h3 style='text-align: center;'>溯源码库存分配管理系统</h3>", unsafe_allow_html=True)
    st.markdown("---")
    
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        username = st.text_input("用户名")
        password = st.text_input("密码", type="password")
        if st.button("登录系统", use_container_width=True):
            if username in USER_CREDENTIALS and USER_CREDENTIALS[username]["password"] == password:
                st.session_state['logged_in'] = True
                st.session_state['current_user_name'] = USER_CREDENTIALS[username]["name"]
                st.rerun()
            else:
                st.error("❌ 账号或密码错误，请重试！")
else:
    # ================= 3. 主界面 =================
    # 🌟 视觉升级 2：左侧加入高大上的数据看板
    st.sidebar.title(f"👋 欢迎, {st.session_state['current_user_name']}")
    st.sidebar.markdown("---")
    
    avail, used = get_inventory_stats()
    st.sidebar.metric(label="🟢 当前可用可用库存 (个)", value=f"{avail:,}")
    st.sidebar.metric(label="🔴 已分配流出总数 (个)", value=f"{used:,}")
    st.sidebar.markdown("---")
    
    menu = st.sidebar.radio("📌 请选择业务功能", ["📤 码包入库 (系统查重)", "📥 申请分配溯源码", "🔍 异常追溯查询"])
    
    st.sidebar.markdown("---")
    if st.sidebar.button("登出系统", use_container_width=True):
        st.session_state['logged_in'] = False
        st.rerun()

    # --- 功能 1：入库与查重 ---
    if menu == "📤 码包入库 (系统查重)":
        st.header("📤 批量入库与自动查重")
        st.info("💡 提示：支持上传数十万级别的 TXT 或 CSV 码包文件，系统会自动剔除重复码。")
        uploaded_file = st.file_uploader("请拖拽或点击上传供应商源文件", type=['txt', 'csv'])
        
        if uploaded_file is not None:
            if st.button("🚀 开始暴力解析并入库", type="primary"):
                with st.spinner('服务器正在飞速解码并写入数据库，这可能需要十几秒钟，请耐心稍候...'):
                    try:
                        raw_data = uploaded_file.getvalue()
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
                                
                                st.success(f"🎉 解析成功！文件中包含 {total_lines:,} 条有效数据。")
                                st.info(f"✅ 成功为您存入 **{success_count:,}** 个全新溯源码！\n⚠️ 系统拦截了 {total_lines - success_count:,} 个重复码。")
                                # 强制刷新页面以更新左侧数据看板
                                st.rerun()
                            except Exception as e:
                                st.error(f"数据库写入失败：{e}")
                            finally:
                                conn.close()
                    except Exception as e:
                        st.error(f"系统错误：{e}")

    # --- 功能 2：申请与分配出库 ---
    elif menu == "📥 申请分配溯源码":
        st.header("📥 按需申请并提取溯源码")
        st.write("系统将自动为您从数据库中匹配最早入库且【未被使用】的溯源码。")
        
        col1, col2 = st.columns(2)
        with col1:
            order_no = st.text_input("📝 请输入用途或订单号", placeholder="如：发往新加坡工厂的EGT原料...")
        with col2:
            apply_count = st.number_input("🔢 请输入需要的溯源码数量", min_value=1, step=100)
        
        if st.button("⚡ 立即分配并生成打包文件", type="primary"):
            if not order_no:
                st.warning("⚠️ 请必须填写申请用途或订单号！")
            else:
                conn = sqlite3.connect('trace_codes.db')
                cursor = conn.cursor()
                try:
                    cursor.execute("BEGIN TRANSACTION")
                    cursor.execute(f"SELECT code_id, url FROM trace_codes WHERE status = 0 LIMIT {apply_count}")
                    assigned_codes = cursor.fetchall()
                    
                    if len(assigned_codes) < apply_count:
                        st.error(f"❌ 库存告急！您申请了 {apply_count} 个，但当前仓库仅剩 {len(assigned_codes)} 个。")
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
                        st.success(f"✅ 成功为您分配 {apply_count:,} 个溯源码！请点击下方按钮下载您的码包。")
                        st.download_button(label="📦 点击下载 TXT 码包", data=txt_content, file_name=f"{order_no}_{current_user}.txt", mime="text/plain")
                        
                except Exception as e:
                    conn.rollback()
                    st.error(f"分配失败：{e}")
                finally:
                    conn.close()

    # --- 功能 3：问题溯源查询 ---
    elif menu == "🔍 异常追溯查询":
        st.header("🔍 溯源码流转状态反查")
        search_id = st.text_input("🔎 请输入产品包装上的溯源码 ID 进行反查：")
        if st.button("立即查询"):
            if search_id:
                conn = sqlite3.connect('trace_codes.db')
                df_search = pd.read_sql_query(f"SELECT * FROM trace_codes WHERE code_id = '{search_id}'", conn)
                conn.close()
                if df_search.empty:
                    st.warning("⚠️ 数据库中未找到该码，可能是尚未录入或为假冒伪劣产品。")
                else:
                    record = df_search.iloc[0]
                    if record['status'] == 0:
                        st.success("🟢 该码目前为【尚未使用】状态，仍在我们的库房中。")
                    else:
                        st.error("🔴 警报：该码已正式流出！详细信息如下：")
                        st.markdown(f"> **流转用途 / 订单**：{record['order_no']}")
                        st.markdown(f"> **领用责任人**：{record['applicant']}")
                        st.markdown(f"> **领用时间**：{record['apply_time']}")
