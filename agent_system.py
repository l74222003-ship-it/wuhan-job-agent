import streamlit as st
import pandas as pd
from datetime import datetime
import gspread
from google.oauth2.service_account import Credentials

# --- 页面配置 ---
st.set_page_config(page_title="武汉小代理-云端版", layout="wide")

# --- 核心：连接 Google Sheets ---
@st.cache_resource
def get_connection():
    try:
        # 兼容两种 Secrets 格式
        if "gcp_service_account" in st.secrets:
            creds_dict = st.secrets["gcp_service_account"]
        else:
            creds_dict = dict(st.secrets)
            
        # 🟢 修正点：同时请求"表格"和"网盘"两个权限，这样才能按名字找文件
        scopes = [
            "https://www.googleapis.com/auth/spreadsheets",
            "https://www.googleapis.com/auth/drive"
        ]
        
        creds = Credentials.from_service_account_info(creds_dict, scopes=scopes)
        client = gspread.authorize(creds)
        return client
    except Exception as e:
        st.error(f"⚠️ 连接失败！请检查 Secrets。\n错误: {e}")
        return None

# --- 核心：读写功能 ---
def load_data(sheet_name):
    client = get_connection()
    if not client: return pd.DataFrame()
    
    try:
        # 尝试按名字打开表格
        sh = client.open("武汉劳务系统数据库") 
        try:
            ws = sh.worksheet(sheet_name)
        except:
            # 如果没这个分页，就新建一个
            ws = sh.add_worksheet(title=sheet_name, rows=100, cols=10)
            if sheet_name == "工友表": ws.append_row(["姓名", "电话", "状态", "备注", "信任等级"])
            elif sheet_name == "工厂表": ws.append_row(["工厂名称", "区域", "工价", "结算", "返费"])
            elif sheet_name == "记录表": ws.append_row(["日期", "工友", "工厂", "利润", "是否在职"])
            
        data = ws.get_all_records()
        return pd.DataFrame(data)
    except Exception as e:
        st.error(f"⚠️ 找不到表格！\n1. 请确认 Google Sheet 名字完全叫 '武汉劳务系统数据库' (不要有空格)\n2. 确认已点 Share 分享给机器人邮箱。\n详细错误: {e}")
        return pd.DataFrame()

def save_data(sheet_name, row_list):
    client = get_connection()
    if not client: return False
    try:
        sh = client.open("武汉劳务系统数据库")
        ws = sh.worksheet(sheet_name)
        ws.append_row(row_list)
        return True
    except Exception as e:
        st.error(f"写入失败: {e}")
        return False

# --- 界面逻辑 ---
st.title("☁️ 武汉劳务 - 云端数据库版")
menu = st.sidebar.radio("导航", ["👥 工友录入", "🏭 工厂发布", "💰 派单记账"])

if menu == "👥 工友录入":
    st.header("工友资源库 (数据直通 Google)")
    with st.form("add_worker"):
        c1, c2 = st.columns(2)
        name = c1.text_input("姓名")
        phone = c2.text_input("电话")
        trust = st.selectbox("信任度", ["⭐⭐⭐", "⭐⭐", "⭐"])
        note = st.text_input("备注")
        if st.form_submit_button("保存"):
            if name:
                if save_data("工友表", [name, phone, "待业", note, trust]):
                    st.success(f"✅ 已将 {name} 写入云端！")
                    st.rerun()

    st.subheader("最新名单")
    df = load_data("工友表")
    if not df.empty: st.dataframe(df)

elif menu == "🏭 工厂发布":
    st.header("工厂信息库")
    with st.form("add_job"):
        c1, c2 = st.columns(2)
        j_name = c1.text_input("工厂名称")
        j_area = c2.selectbox("区域", ["经开", "光谷", "东西湖", "江夏"])
        j_price = c1.text_input("工价")
        j_settle = c2.selectbox("结算", ["日结", "周结", "月结"])
        if st.form_submit_button("发布"):
            if j_name:
                save_data("工厂表", [j_name, j_area, j_price, j_settle, "无"])
                st.success("✅ 工厂发布成功！")
                st.rerun()
    
    df = load_data("工厂表")
    if not df.empty: st.dataframe(df)

elif menu == "💰 派单记账":
    st.header("生意流水")
    df_w = load_data("工友表")
    df_j = load_data("工厂表")
    
    with st.form("deal"):
        c1, c2 = st.columns(2)
        w_list = df_w["姓名"].tolist() if not df_w.empty else []
        j_list = df_j["工厂名称"].tolist() if not df_j.empty else []
        
        who = c1.selectbox("工友", w_list) if w_list else c1.text_input("工友(暂无数据)")
        where = c2.selectbox("去向", j_list) if j_list else c2.text_input("工厂(暂无数据)")
        profit = st.number_input("预估利润", value=500)
        
        if st.form_submit_button("确认成交"):
            today = datetime.now().strftime("%Y-%m-%d")
            save_data("记录表", [today, who, where, profit, "在职"])
            st.success("✅ 这一单记下来了！")
            st.rerun()

    st.subheader("账本")
    df_r = load_data("记录表")
    if not df_r.empty:
        st.dataframe(df_r)
        try:
            total = pd.to_numeric(df_r["利润"], errors='coerce').sum()
            st.metric("累计毛利", f"¥ {total}")
        except: pass
