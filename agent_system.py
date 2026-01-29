import streamlit as st
import pandas as pd
import os
from datetime import datetime

# --- 配置与初始化 ---
st.set_page_config(page_title="武汉小代理-劳务操盘手", layout="wide")
DATA_FILE_WORKERS = "workers.csv"
DATA_FILE_JOBS = "jobs.csv"
DATA_FILE_RECORDS = "records.csv"

# --- 核心函数：数据读写 ---
def load_data(file_name, columns):
    if not os.path.exists(file_name):
        return pd.DataFrame(columns=columns)
    return pd.read_csv(file_name)

def save_data(df, file_name):
    df.to_csv(file_name, index=False)

# --- 页面布局 ---
st.title("🏭 武汉劳务小代理 - 核心操盘系统")
st.sidebar.header("功能导航")
menu = st.sidebar.radio("选择操作", ["👥 工友资源库 (流量)", "🏭 严选工厂库 (供应链)", "💰 派单与记账 (变现)"])

# --- 模块一：工友资源库 ---
if menu == "👥 工友资源库 (流量)":
    st.header("👥 私域工友管理")
    st.info("💡 这里的重点是：标记谁是'靠谱'的，谁是'刺头'。")

    df_workers = load_data(DATA_FILE_WORKERS, ["姓名", "电话", "状态", "备注", "信任等级"])

    with st.expander("➕ 添加新工友"):
        col1, col2, col3 = st.columns(3)
        with col1:
            name = st.text_input("工友姓名")
        with col2:
            phone = st.text_input("电话/微信")
        with col3:
            trust_level = st.selectbox("信任/靠谱等级", ["⭐⭐⭐ (老铁/熟人)", "⭐⭐ (普通)", "⭐ (有跑路风险)"])
        
        status = "待业"
        note = st.text_input("备注 (例如：想去电子厂，不能上夜班)")
        
        if st.button("保存工友信息"):
            if name:
                new_worker = pd.DataFrame({"姓名": [name], "电话": [phone], "状态": [status], "备注": [note], "信任等级": [trust_level]})
                df_workers = pd.concat([df_workers, new_worker], ignore_index=True)
                save_data(df_workers, DATA_FILE_WORKERS)
                st.success(f"工友 {name} 已入库！")
            else:
                st.error("姓名不能为空")

    st.dataframe(df_workers, use_container_width=True)

# --- 模块二：严选工厂库 ---
if menu == "🏭 严选工厂库 (供应链)":
    st.header("🏭 合作工厂/大包渠道")
    st.warning("⚠️ 选品逻辑：优先'结算快'，其次才是'工价高'。")

    df_jobs = load_data(DATA_FILE_JOBS, ["工厂名称", "区域", "工价(元/时)", "结算方式", "返费政策"])

    with st.expander("➕ 录入新招募单"):
        j_name = st.text_input("工厂/项目名称 (如：光谷联想、京东物流)")
        col1, col2 = st.columns(2)
        with col1:
            j_area = st.selectbox("区域", ["武汉经开", "光谷东", "东西湖", "江夏", "其他"])
            j_price = st.number_input("工价 (元/小时)", value=18.0)
        with col2:
            j_settle = st.selectbox("结算速度 (关键!)", ["日结 (最稳)", "周结", "月结 (压工资)", "工期结束结"])
            j_rebate = st.text_input("返费政策 (如：打卡30天返1500)")

        if st.button("发布招募单"):
            if j_name:
                new_job = pd.DataFrame({"工厂名称": [j_name], "区域": [j_area], "工价(元/时)": [j_price], "结算方式": [j_settle], "返费政策": [j_rebate]})
                df_jobs = pd.concat([df_jobs, new_job], ignore_index=True)
                save_data(df_jobs, DATA_FILE_JOBS)
                st.success("新单子已上架！")
            else:
                st.error("工厂名称不能为空")

    st.dataframe(df_jobs, use_container_width=True)

# --- 模块三：派单与记账 ---
if menu == "💰 派单与记账 (变现)":
    st.header("💰 派单记录 & 利润预估")
    
    df_workers = load_data(DATA_FILE_WORKERS, ["姓名", "电话"])
    df_jobs = load_data(DATA_FILE_JOBS, ["工厂名称"])
    df_records = load_data(DATA_FILE_RECORDS, ["日期", "工友", "去向工厂", "预估利润", "是否在职"])

    with st.form("dispatch_form"):
        st.subheader("🚌 送人上车")
        col1, col2 = st.columns(2)
        with col1:
            worker_list = df_workers["姓名"].tolist() if not df_workers.empty else ["无数据"]
            selected_worker = st.selectbox("选择工友", worker_list)
        with col2:
            job_list = df_jobs["工厂名称"].tolist() if not df_jobs.empty else ["无数据"]
            selected_job = st.selectbox("选择去向", job_list)
        
        profit_estimate = st.number_input("预计人头费/利润 (元)", value=500)
        submit = st.form_submit_button("确认送厂")

        if submit:
            if selected_worker != "无数据" and selected_job != "无数据":
                new_record = pd.DataFrame({
                    "日期": [datetime.now().strftime("%Y-%m-%d")],
                    "工友": [selected_worker],
                    "去向工厂": [selected_job],
                    "预估利润": [profit_estimate],
                    "是否在职": ["是"]
                })
                df_records = pd.concat([df_records, new_record], ignore_index=True)
                save_data(df_records, DATA_FILE_RECORDS)
                st.success(f"{selected_worker} 已送往 {selected_job}！记得3天后回访。")
            else:
                st.error("请先录入工友和工厂信息")

    st.divider()
    if not df_records.empty:
        st.subheader("📊 财务看板")
        total_profit = df_records[df_records["是否在职"]=="是"]["预估利润"].sum()
        st.metric(label="当前在职预估总收益 (元)", value=f"¥ {total_profit}")
        st.dataframe(df_records, use_container_width=True)
    else:
        st.info("暂无派单记录，快去招人吧！")