#!/usr/bin/env python3
"""
Wave-Haven Web UI - Streamlit 控制台
Version: 1.0.0
"""

import streamlit as st
import json
from datetime import datetime, timedelta
from pathlib import Path
import sys

# 添加 wave-haven-cli 路径
sys.path.insert(0, str(Path(__file__).parent.parent / "wave-haven-cli"))
from wave_model import WaveManager, WaveStatus, WavePriority

# 页面配置
st.set_page_config(
    page_title="Wave-Haven 控制台",
    page_icon="🌊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# 初始化
@st.cache_resource
def get_wave_manager():
    return WaveManager()

wave_manager = get_wave_manager()

# 侧边栏
with st.sidebar:
    st.title("🌊 Wave-Haven")
    st.caption("多Agent任务编排与知识管理系统")
    
    st.divider()
    
    # 导航
    page = st.radio("导航", [
        "📊 总览",
        "🌊 Wave 管理",
        "🏝️ Haven 知识",
        "🤖 Agent 状态",
        "⚙️ 系统设置"
    ])
    
    st.divider()
    
    # 快速操作
    st.subheader("快速操作")
    if st.button("➕ 新建 Wave", use_container_width=True):
        st.session_state.show_new_wave = True
    if st.button("📝 今日笔记", use_container_width=True):
        st.session_state.show_daily_note = True

# 总览页面
if page == "📊 总览":
    st.title("📊 系统总览")
    
    # 统计卡片
    stats = wave_manager.get_stats()
    
    cols = st.columns(5)
    with cols[0]:
        st.metric("总 Waves", stats["total"])
    with cols[1]:
        st.metric("进行中", stats["running"], delta_color="off")
    with cols[2]:
        st.metric("待处理", stats["pending"])
    with cols[3]:
        st.metric("已完成", stats["completed"])
    with cols[4]:
        st.metric("带子任务", stats.get("with_subtasks", 0))
    
    st.divider()
    
    # 活跃 Waves
    st.subheader("🌊 活跃 Waves")
    
    running_waves = wave_manager.list_waves(status=WaveStatus.RUNNING)
    pending_waves = wave_manager.list_waves(status=WaveStatus.PENDING)
    
    if running_waves:
        for wave in running_waves:
            with st.container():
                col1, col2, col3 = st.columns([3, 1, 1])
                with col1:
                    st.write(f"**{wave.name}**")
                    st.caption(f"{wave.id} | Agents: {', '.join(wave.agents)}")
                with col2:
                    st.progress(wave.progress / 100, text=f"{wave.progress:.0f}%")
                with col3:
                    if wave.is_overdue():
                        st.error("⏰ 逾期")
                    else:
                        st.success("🟢 正常")
    else:
        st.info("暂无进行中的 Wave")
    
    # 待处理 Waves
    if pending_waves:
        st.subheader("🟡 待处理")
        for wave in pending_waves[:5]:
            st.write(f"- {wave.get_status_icon()} {wave.name} ({', '.join(wave.agents)})")

# Wave 管理页面
elif page == "🌊 Wave 管理":
    st.title("🌊 Wave 管理")
    
    # 新建 Wave 对话框
    if st.session_state.get("show_new_wave"):
        with st.form("new_wave"):
            st.subheader("➕ 新建 Wave")
            name = st.text_input("名称")
            description = st.text_area("描述")
            agents = st.multiselect("选择 Agents", ["nova", "luna", "kiki", "coco", "dreamnova"])
            priority = st.selectbox("优先级", ["low", "medium", "high", "urgent"])
            
            col1, col2 = st.columns(2)
            with col1:
                if st.form_submit_button("创建", use_container_width=True):
                    if name and agents:
                        wave = wave_manager.create_wave(
                            name=name,
                            description=description,
                            agents=agents,
                            priority=priority
                        )
                        st.success(f"Wave 创建成功: {wave.id}")
                        st.session_state.show_new_wave = False
                        st.rerun()
            with col2:
                if st.form_submit_button("取消", use_container_width=True):
                    st.session_state.show_new_wave = False
                    st.rerun()
    
    # Wave 列表
    st.subheader("所有 Waves")
    
    # 过滤
    filter_col1, filter_col2 = st.columns(2)
    with filter_col1:
        status_filter = st.selectbox("状态过滤", ["全部", "pending", "running", "completed", "failed"])
    with filter_col2:
        agent_filter = st.selectbox("Agent 过滤", ["全部", "nova", "luna", "kiki", "coco", "dreamnova"])
    
    waves = wave_manager.list_waves()
    
    # 应用过滤
    if status_filter != "全部":
        waves = [w for w in waves if w.status.value == status_filter]
    if agent_filter != "全部":
        waves = [w for w in waves if agent_filter in w.agents]
    
    # 显示
    for wave in waves:
        with st.expander(f"{wave.get_status_icon()} {wave.name} ({wave.progress:.0f}%)"):
            col1, col2 = st.columns(2)
            with col1:
                st.write(f"**ID:** {wave.id}")
                st.write(f"**描述:** {wave.description or '无'}")
                st.write(f"**Agents:** {', '.join(wave.agents)}")
                st.write(f"**优先级:** {wave.get_priority_icon()} {wave.priority.value}")
            with col2:
                st.write(f"**状态:** {wave.status.value}")
                st.write(f"**创建:** {wave.created_at.strftime('%Y-%m-%d %H:%M')}")
                if wave.deadline:
                    st.write(f"**截止:** {wave.deadline.strftime('%Y-%m-%d %H:%M')}")
                
                # 操作按钮
                btn_col1, btn_col2 = st.columns(2)
                with btn_col1:
                    if wave.status == WaveStatus.PENDING and st.button("开始", key=f"start_{wave.id}"):
                        wave.start()
                        wave_manager.update_wave(wave)
                        st.rerun()
                with btn_col2:
                    if wave.status == WaveStatus.RUNNING and st.button("完成", key=f"complete_{wave.id}"):
                        wave.complete()
                        wave_manager.update_wave(wave)
                        st.rerun()
            
            # 子任务
            if wave.subtasks:
                st.divider()
                st.write("**📝 子任务:**")
                for stask in wave.subtasks:
                    cols = st.columns([4, 1, 1])
                    with cols[0]:
                        status_icon = {"todo": "⬜", "in_progress": "🟡", "done": "✅", "blocked": "⛔"}
                        icon = status_icon.get(stask.status.value, "❓")
                        st.write(f"{icon} {stask.title}" + (f" @{stask.assignee}" if stask.assignee else ""))
                    with cols[1]:
                        if stask.status.value != "done":
                            if st.button("完成", key=f"st_done_{stask.id}"):
                                stask.complete()
                                wave._update_progress_from_subtasks()
                                wave_manager.update_wave(wave)
                                st.rerun()

# Haven 知识页面
elif page == "🏝️ Haven 知识":
    st.title("🏝️ Haven 知识库")
    
    # 搜索
    query = st.text_input("🔍 搜索知识", placeholder="输入关键词...")
    
    if query:
        st.info(f"搜索: {query}")
        # 这里可以集成 TagMemo 查询
    
    # 统计
    st.subheader("📊 知识统计")
    
    # 最近知识
    st.subheader("📚 最近更新")
    
    # 标签云
    st.subheader("🏷️ 热门标签")
    tags = ["#浪潮系统", "#API", "#架构", "#测试", "#优化", "#部署"]
    cols = st.columns(len(tags))
    for i, tag in enumerate(tags):
        with cols[i]:
            st.button(tag, use_container_width=True)

# Agent 状态页面
elif page == "🤖 Agent 状态":
    st.title("🤖 Agent 状态监控")
    
    agents = [
        {"name": "Nova", "role": "Coordinator", "status": "🟢 在线", "tasks": 2},
        {"name": "Luna", "role": "Memory Keeper", "status": "🟢 在线", "tasks": 0},
        {"name": "Kiki", "role": "Optimizer", "status": "🟢 在线", "tasks": 1},
        {"name": "Coco", "role": "Executor", "status": "🟢 在线", "tasks": 1},
        {"name": "DreamNova", "role": "Explorer", "status": "⚪ 待机", "tasks": 0},
    ]
    
    for agent in agents:
        with st.container():
            col1, col2, col3, col4 = st.columns([2, 2, 1, 1])
            with col1:
                st.write(f"**{agent['name']}**")
            with col2:
                st.caption(agent['role'])
            with col3:
                st.write(agent['status'])
            with col4:
                st.write(f"{agent['tasks']} tasks")
            st.divider()

# 系统设置页面
elif page == "⚙️ 系统设置":
    st.title("⚙️ 系统设置")
    
    st.subheader("通知设置")
    st.toggle("启用桌面通知", value=True)
    st.toggle("启用静默时段", value=True)
    st.time_input("静默开始", value=datetime.strptime("23:00", "%H:%M"))
    st.time_input("静默结束", value=datetime.strptime("08:00", "%H:%M"))
    
    st.subheader("自动规则")
    st.toggle("Wave逾期提醒", value=True)
    st.toggle("Wave停滞检测", value=True)
    st.toggle("DailyNote缺失提醒", value=True)

# 页脚
st.divider()
st.caption("Wave-Haven v2.0 | Built with Streamlit")
