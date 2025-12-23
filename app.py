import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import random
from datetime import datetime
import numpy as np

# ==========================================
# 1. 模拟数据生成
# ==========================================
@st.cache_data
def load_mock_data():
    data = []
    communities = ['幸福里社区', '阳光花园', '老街坊家园', '和谐社区', '温馨家园']
    app_preferences = ['短视频', '新闻资讯', '棋牌游戏', '健康养生', '社交聊天', '未知/无']
    
    np.random.seed(42)
    for i in range(1000):
        age = random.randint(45, 85)
        terminal_price = random.randint(500, 8000)
        dou_m = random.uniform(0, 30) if age < 60 else random.uniform(0, 5)
        is_5g_device = True if terminal_price > 2000 else random.choice([True, False])
        is_5g_package = True if (is_5g_device and dou_m > 10) else False
        is_digital_divide = True if (age > 60 and terminal_price > 1000 and dou_m < 1) else False
        
        user = {
            'user_id': f'User_{i:04d}',
            'community': random.choice(communities),
            'age': age,
            'terminal_price': terminal_price,
            'is_5g_device': is_5g_device,
            'is_5g_package': is_5g_package,
            'dou_m': round(dou_m, 2),
            'app_pref': random.choice(app_preferences) if dou_m > 0.5 else '无网络行为',
            'is_digital_divide': is_digital_divide
        }
        data.append(user)
    return pd.DataFrame(data)
# ==========================================
# 新增：加载用户地理位置数据
# ==========================================
@st.cache_data(ttl=3600)  # 缓存1小时
def load_location_data(sample_size=50000):
    """
    从HDFS读取用户驻留地数据
    返回包含 user_id, night_county_name, day_county_name 等字段的DataFrame
    """
    import subprocess
    from io import StringIO
    
    hdfs_path = "hdfs://cxq-ns1/srv/multi-tenant/defteant/dev/user/p5_wtcup/AI_Application/wtss_user_day_night_jz_mon.txt"
    cmd = f"hadoop fs -cat {hdfs_path} | head -{sample_size + 1}"
    
    try:
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=45)
        if result.returncode == 0:
            df = pd.read_csv(StringIO(result.stdout))
            
            # 简化数据，只保留关键字段（减少内存占用）
            useful_cols = ['user_id', 'night_county_name', 'night_city_name', 
                          'day_county_name', 'day_city_name', 'p_mon']
            
            # 确保这些列存在
            available_cols = [col for col in useful_cols if col in df.columns]
            df_simplified = df[available_cols].copy()
            
            return df_simplified
        else:
            st.error(f"读取位置数据失败: {result.stderr}")
            return None
    except Exception as e:
        st.warning(f"位置数据读取异常，使用空数据框: {e}")
        return pd.DataFrame()

# ==========================================
# 修改主数据加载函数，关联位置数据
# ==========================================
@st.cache_data
def load_all_data():
    """
    加载并整合所有数据：模拟数据 + 地理位置数据
    """
    # 1. 加载您原来的用户数据（模拟数据或真实数据）
    df_users = load_mock_data()  # 这是您原来的函数
    
    # 2. 加载地理位置数据
    df_location = load_location_data(sample_size=50000)
    
    # 3. 如果两者都有user_id字段，进行关联
    if df_location is not None and not df_location.empty and 'user_id' in df_users.columns:
        # 确保user_id类型一致（这里假设原始数据user_id是字符串，如'User_0001'）
        # 您可能需要根据实际情况调整
        if df_users['user_id'].dtype == object and 'User_' in df_users['user_id'].iloc[0]:
            # 如果是模拟数据，创建一个数字ID用于匹配
            df_users['user_id_num'] = df_users['user_id'].str.extract('(\d+)').astype(int)
            merge_on = 'user_id_num'
        else:
            merge_on = 'user_id'
        
        # 关联数据
        df_enriched = pd.merge(df_users, df_location, 
                               left_on=merge_on, 
                               right_on='user_id', 
                               how='left')
        
        # 记录关联成功率
        matched_count = df_enriched['night_county_name'].notna().sum()
        st.session_state['location_match_rate'] = matched_count / len(df_enriched) * 100
        
        return df_enriched
    else:
        st.warning("无法关联位置数据，返回原始用户数据")
        return df_users

# ==========================================
# 2. 自定义样式 - B端数据大屏风格 + 海盐菠萝冰配色
# ==========================================
st.markdown("""
<style>
    /* 全局样式 - 浅色B端风格 */
    .main {
        background: #FFFFFF;
    }
    
    /* 标题区域 - 海盐菠萝冰配色 */
    .main-header {
        background: linear-gradient(135deg, #C3E7FF 0%, #74A8FF 50%, #FFCB74 100%);
        padding: 2rem;
        border-radius: 12px;
        color: #1a1a1a;
        text-align: center;
        margin-bottom: 2rem;
        box-shadow: 0 2px 12px rgba(116, 168, 255, 0.15);
        position: relative;
        overflow: hidden;
        border: 1px solid rgba(116, 168, 255, 0.2);
    }
    
    .main-header::before {
        content: '';
        position: absolute;
        top: -50%;
        left: -50%;
        width: 200%;
        height: 200%;
        background: radial-gradient(circle, rgba(255,255,255,0.3) 0%, transparent 70%);
        animation: pulse 4s ease-in-out infinite;
    }
    
    @keyframes pulse {
        0%, 100% { transform: scale(1); opacity: 0.3; }
        50% { transform: scale(1.1); opacity: 0.5; }
    }
    
    .main-header h1 {
        font-size: 2.5rem;
        font-weight: 700;
        margin: 0;
        color: #1a1a1a;
        position: relative;
        z-index: 1;
        letter-spacing: -0.5px;
    }
    
    .main-header p {
        font-size: 1.1rem;
        margin-top: 0.5rem;
        color: #4a4a4a;
        position: relative;
        z-index: 1;
    }
    
    /* 指标卡片 - B端卡片风格 */
    .metric-card {
        background: #FFFFFF;
        padding: 1.5rem;
        border-radius: 12px;
        border-left: 4px solid #74A8FF;
        box-shadow: 0 1px 8px rgba(0,0,0,0.08);
        transition: transform 0.18s ease, box-shadow 0.18s ease;
    }
    
    .metric-card:hover {
        transform: translateY(-6px) scale(1.01);
        box-shadow: 0 10px 30px rgba(116, 168, 255, 0.22);
    }
    
    /* Metric指标 */
    div[data-testid="stMetric"] {
        transition: transform 0.18s ease, box-shadow 0.18s ease;
    }
    
    div[data-testid="stMetric"]:hover {
        transform: translateY(-4px);
    }
    
    /* 侧边栏样式 - 海盐菠萝冰配色 */
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #C3E7FF 0%, #FFFFFF 100%);
    }
    
    [data-testid="stSidebar"] .css-1d391kg {
        padding-top: 2rem;
    }
    
    /* 图表容器 - 浅色卡片 */
    .chart-container {
        background: #FFFFFF;
        padding: 1.5rem;
        border-radius: 12px;
        box-shadow: 0 1px 8px rgba(0,0,0,0.08);
        margin-bottom: 1.5rem;
        border: 1px solid rgba(116, 168, 255, 0.1);
    }
    
    /* 数据表格 */
    .dataframe {
        border-radius: 8px;
        overflow: hidden;
        box-shadow: 0 1px 4px rgba(0,0,0,0.08);
    }
    
    /* 表格行悬浮效果 */
    .dataframe table tbody tr {
        transition: background-color 0.12s ease;
    }
    
    .dataframe table tbody tr:hover {
        background-color: rgba(116, 168, 255, 0.08) !important;
    }
    
    /* 按钮样式 - 海盐菠萝冰配色 */
    .stButton>button {
        background: linear-gradient(135deg, #74A8FF 0%, #C3E7FF 100%);
        color: #1a1a1a;
        border: none;
        border-radius: 8px;
        padding: 0.5rem 1.5rem;
        font-weight: 600;
        transition: all 0.2s ease;
        box-shadow: 0 2px 8px rgba(116, 168, 255, 0.2);
    }
    
    .stButton>button {
        transition: all 0.18s ease;
    }
    
    .stButton>button:hover {
        transform: translateY(-2px);
        box-shadow: 0 6px 16px rgba(116, 168, 255, 0.35);
        background: linear-gradient(135deg, #FFCB74 0%, #FFE5A6 100%);
    }
    
    /* 社区友好元素 */
    .community-badge {
        display: inline-block;
        background: linear-gradient(135deg, #FFCB74 0%, #FFE5A6 100%);
        color: #1a1a1a;
        padding: 0.3rem 1rem;
        border-radius: 20px;
        font-size: 0.9rem;
        font-weight: 600;
        margin: 0.2rem;
        box-shadow: 0 2px 6px rgba(255, 203, 116, 0.3);
        transition: transform 0.18s ease, box-shadow 0.18s ease;
    }
    
    .community-badge:hover {
        transform: translateY(-3px) scale(1.05);
        box-shadow: 0 6px 14px rgba(255, 203, 116, 0.4);
    }
    
    /* 分隔线美化 */
    hr {
        border: none;
        height: 1px;
        background: linear-gradient(90deg, transparent, #C3E7FF, transparent);
        margin: 2rem 0;
    }
    
    /* 标签页样式 - B端风格 */
    .stTabs [data-baseweb="tab-list"] {
        gap: 4px;
        background: #F8F9FA;
        padding: 4px;
        border-radius: 8px;
    }
    
    .stTabs [data-baseweb="tab"] {
        border-radius: 6px;
        padding: 10px 20px;
        background: transparent;
        transition: all 0.18s ease;
        color: #666;
        cursor: pointer;
    }
    
    .stTabs [data-baseweb="tab"]:hover {
        background: rgba(116, 168, 255, 0.1);
        color: #1a1a1a;
    }
    
    .stTabs [aria-selected="true"] {
        background: linear-gradient(135deg, #74A8FF 0%, #C3E7FF 100%);
        color: #1a1a1a;
        font-weight: 600;
        box-shadow: 0 2px 8px rgba(116, 168, 255, 0.25);
    }
    
    /* Expander悬浮效果 */
    .streamlit-expanderHeader {
        transition: all 0.18s ease;
    }
    
    .streamlit-expanderHeader:hover {
        background-color: rgba(116, 168, 255, 0.08);
    }
    
    /* 成功/警告信息框美化 */
    .stSuccess {
        background: linear-gradient(135deg, #C3E7FF 0%, #E8F4FF 100%);
        border-radius: 8px;
        padding: 1rem;
        border-left: 4px solid #74A8FF;
        color: #1a1a1a;
    }
    
    .stInfo {
        background: linear-gradient(135deg, #E8F4FF 0%, #FFFFFF 100%);
        border-radius: 8px;
        padding: 1rem;
        border-left: 4px solid #74A8FF;
        color: #1a1a1a;
    }
    
    .stWarning {
        background: linear-gradient(135deg, #FFE5A6 0%, #FFF4D6 100%);
        border-radius: 8px;
        padding: 1rem;
        border-left: 4px solid #FFCB74;
        color: #1a1a1a;
    }
    
    /* B端数据大屏风格优化 */
    .element-container {
        margin-bottom: 1.5rem;
        transition: all 0.18s ease;
    }
    
    /* Metric样式优化 */
    [data-testid="stMetricValue"] {
        color: #1a1a1a;
        font-weight: 700;
    }
    
    [data-testid="stMetricLabel"] {
        color: #666;
        font-weight: 500;
    }
    
    [data-testid="stMetricDelta"] {
        font-weight: 600;
    }
    
    /* 容器边框悬浮效果 */
    [data-testid="stVerticalBlock"] > [data-testid="stVerticalBlockBorderWrapper"] {
        transition: border-color 0.18s ease, box-shadow 0.18s ease;
    }
    
    [data-testid="stVerticalBlock"] > [data-testid="stVerticalBlockBorderWrapper"]:hover {
        border-color: rgba(116, 168, 255, 0.3) !important;
        box-shadow: 0 2px 12px rgba(116, 168, 255, 0.12) !important;
    }
    
    /* 下载按钮悬浮增强 */
    .stDownloadButton>button {
        transition: all 0.18s ease;
    }
    
    .stDownloadButton>button:hover {
        transform: translateY(-2px);
        box-shadow: 0 6px 16px rgba(116, 168, 255, 0.35) !important;
    }
</style>
""", unsafe_allow_html=True)

# ==========================================
# 3. 页面配置
# ==========================================
st.set_page_config(
    page_title="5G智慧邻里 - 社区数字治理平台",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ==========================================
# 4. 主标题区域
# ==========================================
st.markdown("""
<div class="main-header">
    <h1> 5G智慧邻里</h1>
    <p>社区数字鸿沟分析与精准服务推荐平台</p>
</div>
""", unsafe_allow_html=True)

# 加载数据
df = load_mock_data()

# ==========================================
# 5. 侧边栏 - 控制面板
# ==========================================
with st.sidebar:
    st.markdown("###  分析控制中心")
    st.markdown("---")
    
    selected_community = st.selectbox(
        "选择社区",
        options=sorted(df['community'].unique()),
        index=0,
        help="选择要分析的社区"
    )
    
    # 高级筛选
    with st.expander("🔍高级筛选", expanded=False):
        age_range = st.slider(
            "年龄范围",
            min_value=int(df['age'].min()),
            max_value=int(df['age'].max()),
            value=(45, 85)
        )
        
        flow_threshold = st.slider(
            "流量阈值 (GB)",
            min_value=0.0,
            max_value=30.0,
            value=5.0,
            step=0.5
        )
        
        device_type = st.multiselect(
            "设备类型",
            options=["5G设备", "非5G设备"],
            default=["5G设备", "非5G设备"]
        )
    
    st.markdown("---")
    st.markdown("###  数据概览")
    st.metric("总用户数", f"{len(df):,}")
    st.metric("社区数量", len(df['community'].unique()))
    st.metric("数据时间", datetime.now().strftime("%Y-%m-%d"))

# 数据筛选
df_comm = df[df['community'] == selected_community].copy()
df_comm = df_comm[(df_comm['age'] >= age_range[0]) & (df_comm['age'] <= age_range[1])]
df_comm = df_comm[df_comm['dou_m'] <= flow_threshold]

if "5G设备" in device_type and "非5G设备" not in device_type:
    df_comm = df_comm[df_comm['is_5g_device'] == True]
elif "非5G设备" in device_type and "5G设备" not in device_type:
    df_comm = df_comm[df_comm['is_5g_device'] == False]
with st.sidebar:
    st.markdown("###  分析控制中心")
    st.markdown("---")
     # 您现有的社区选择器等代码...
     
    selected_community = st.selectbox(
    "选择社区",
    options=sorted(df['community'].unique()),
    index=0,
    help="选择要分析的社区",
    key="unique_community_selector"  # ← 添加这行
)

    
    # ==========================================
    # ★★★ 在这里插入：地理位置筛选器 ★★★
    # ==========================================
    st.markdown("---")
    with st.expander("📍 地理位置筛选", expanded=False):
        
        # 检查数据中是否有位置信息
        if 'night_county_name' in df.columns:
            # 获取可选的区县列表（去除空值，排序）
            available_counties = sorted(df['night_county_name'].dropna().unique())
            
            if available_counties:
                selected_counties = st.multiselect(
                    "按夜间驻留区县筛选",
                    options=available_counties,
                    default=[],
                    help="只显示在这些区县夜间驻留的用户"
                )
                
                # 日夜间位置一致性筛选
                location_type = st.radio(
                    "用户流动类型",
                    options=["全部用户", "常住用户（日夜间同区）", "流动用户（日夜间不同区）"],
                    index=0,
                    help="常住用户：白天晚上在同一区县；流动用户：白天晚上在不同区县"
                )
                
                # 将这些筛选条件保存到session_state，供后续使用
                st.session_state['selected_counties'] = selected_counties
                st.session_state['location_type'] = location_type
                
                # 显示统计信息
                if selected_counties:
                    user_count = len(df[df['night_county_name'].isin(selected_counties)])
                    st.caption(f"📊 匹配用户数: {user_count:,}")
            else:
                st.info("位置数据中没有区县信息")
        else:
            st.info("暂无地理位置数据")
    
    # ==========================================
    # 您现有的高级筛选器等后续代码...
    # ==========================================
    with st.expander("🔍高级筛选", expanded=False):
    # 修复第2行：完整的slider代码
     age_range = st.slider(
        "年龄范围",
        min_value=int(df['age'].min()) if 'age' in df.columns else 45,
        max_value=int(df['age'].max()) if 'age' in df.columns else 85,
        value=(45, 85),
        step=1,
        help="选择要分析的年龄范围"
    )
    
    # 这里应该还有您原来的其他筛选器，如流量阈值等
    # flow_threshold = st.slider(...)
    # device_type = st.multiselect(...)

# 您现有的数据筛选代码（根据社区、年龄等筛选）
df_comm = df[df['community'] == selected_community].copy()
df_comm = df_comm[(df_comm['age'] >= age_range[0]) & (df_comm['age'] <= age_range[1])]  # 修复第6行

# ... 其他现有筛选（如流量筛选、设备类型筛选等）

# ==========================================
# 应用位置筛选
# ==========================================
if 'selected_counties' in st.session_state and st.session_state['selected_counties']:
    df_comm = df_comm[df_comm['night_county_name'].isin(st.session_state['selected_counties'])]

if 'location_type' in st.session_state:
    if st.session_state['location_type'] == "常住用户（日夜间同区）":
        df_comm = df_comm[df_comm['day_county_name'] == df_comm['night_county_name']]
    elif st.session_state['location_type'] == "流动用户（日夜间不同区）":
        df_comm = df_comm[df_comm['day_county_name'] != df_comm['night_county_name']]
# ==========================================
# 6. 核心指标展示 - 美化版
# ==========================================
st.markdown("##  核心指标总览")

# 计算指标
total_users = len(df_comm)
divide_count = len(df_comm[df_comm['is_digital_divide'] == True])
potential_5g = len(df_comm[(df_comm['is_5g_device']==True) & (df_comm['is_5g_package']==False)])
avg_flow = df_comm['dou_m'].mean() if total_users > 0 else 0
avg_age = df_comm['age'].mean() if total_users > 0 else 0
avg_device_price = df_comm['terminal_price'].mean() if total_users > 0 else 0

# 第一行指标
col1, col2, col3, col4 = st.columns(4)

with col1:
    st.metric(
        " 社区总人数",
        f"{total_users:,}",
        f"占比 {(total_users/len(df[df['community']==selected_community]))*100:.1f}%",
        help="当前筛选条件下的用户总数"
    )

with col2:
    st.metric(
        " 需数字帮扶",
        f"{divide_count}",
        f"{(divide_count/total_users*100):.1f}%" if total_users > 0 else "0%",
        delta_color="inverse",
        help="60岁以上 + 拥有智能手机+ 月流量<1GB"
    )

with col3:
    st.metric(
        " 5G潜力用户",
        f"{potential_5g}",
        f"{(potential_5g/total_users*100):.1f}%" if total_users > 0 else "0%",
        help="拥有5G设备但未办理5G套餐的用户"
    )

with col4:
    st.metric(
        " 平均月流量",
        f"{avg_flow:.1f} GB",
        f"最高 {df_comm['dou_m'].max():.1f}GB" if total_users > 0 else "",
        help="用户平均月流量使用情况"
    )

# 第二行指标
col5, col6, col7, col8 = st.columns(4)

with col5:
    st.metric(
        " 平均年龄",
        f"{avg_age:.1f} 岁",
        f"{len(df_comm[df_comm['age']>60])}人>60岁" if total_users > 0 else ""
    )

with col6:
    st.metric(
        " 平均设备价值",
        f"¥{avg_device_price:.0f}",
        f"最高¥{df_comm['terminal_price'].max()}" if total_users > 0 else ""
    )

with col7:
    g5_device_count = len(df_comm[df_comm['is_5g_device'] == True])
    st.metric(
        " 5G设备用户",
        f"{g5_device_count}",
        f"{(g5_device_count/total_users*100):.1f}%" if total_users > 0 else "0%"
    )

with col8:
    g5_package_count = len(df_comm[df_comm['is_5g_package'] == True])
    st.metric(
        " 5G套餐用户",
        f"{g5_package_count}",
        f"{(g5_package_count/total_users*100):.1f}%" if total_users > 0 else "0%"
    )

st.markdown("---")

# ==========================================
# 7. 主要分析区域 - 使用标签页
# ==========================================
tab1, tab2, tab3, tab4 = st.tabs([" 数据可视化", " 数字鸿沟分析", " 5G推广机会", "📋 详细数据"])

with tab1:
    st.markdown(f"### {selected_community} - 数据可视化分析")
    
    col_chart1, col_chart2 = st.columns(2)
    
    with col_chart1:
        # 年龄分布直方图
        fig_age = px.histogram(
            df_comm,
            x='age',
            nbins=20,
            title=" 年龄分布",
            labels={'age': '年龄', 'count': '人数'},
            color_discrete_sequence=['#74A8FF']
        )
        fig_age.update_layout(
            plot_bgcolor='#FFFFFF',
            paper_bgcolor='#FFFFFF',
            font=dict(size=12, color='#1a1a1a'),
            height=350,
            xaxis=dict(gridcolor='#E8F4FF'),
            yaxis=dict(gridcolor='#E8F4FF'),
            hovermode='closest'
        )
        fig_age.update_traces(
            hovertemplate='<b>年龄段</b><br>年龄: %{x}<br>人数: %{y}<extra></extra>'
        )
        st.plotly_chart(fig_age, use_container_width=True)
        
        # 5G用户分布饼图
        g5_dist = df_comm['is_5g_device'].value_counts()
        fig_g5 = go.Figure(data=[go.Pie(
            labels=['5G设备', '非5G设备'],
            values=[g5_dist.get(True, 0), g5_dist.get(False, 0)],
            hole=0.4,
            marker_colors=['#74A8FF', '#FFCB74'],
            textinfo='label+percent',
            textfont_size=14,
            textfont_color='#1a1a1a'
        )])
        fig_g5.update_layout(
            title=" 5G设备分布",
            height=350,
            showlegend=True,
            paper_bgcolor='#FFFFFF',
            font=dict(color='#1a1a1a'),
            hovermode='closest'
        )
        fig_g5.update_traces(
            hovertemplate='<b>%{label}</b><br>数量: %{value} 人<br>占比: %{percent}<extra></extra>'
        )
        st.plotly_chart(fig_g5, use_container_width=True)
    
    with col_chart2:
        # 流量分布箱线图
        fig_box = px.box(
            df_comm,
            y='dou_m',
            title=" 月流量分布",
            labels={'dou_m': '月流量 (GB)'},
            color_discrete_sequence=['#C3E7FF']
        )
        fig_box.update_layout(
            plot_bgcolor='#FFFFFF',
            paper_bgcolor='#FFFFFF',
            font=dict(size=12, color='#1a1a1a'),
            height=350,
            yaxis=dict(gridcolor='#E8F4FF'),
            hovermode='closest'
        )
        fig_box.update_traces(
            hovertemplate='<b>流量统计</b><br>月流量: %{y:.1f} GB<extra></extra>'
        )
        st.plotly_chart(fig_box, use_container_width=True)
        
        # 应用偏好分布
        app_dist = df_comm['app_pref'].value_counts().head(6)
        fig_app = px.bar(
            x=app_dist.index,
            y=app_dist.values,
            title=" 应用偏好分布",
            labels={'x': '应用类型', 'y': '用户数'},
            color=app_dist.values,
            color_continuous_scale=['#C3E7FF', '#74A8FF', '#FFCB74']
        )
        fig_app.update_layout(
            plot_bgcolor='#FFFFFF',
            paper_bgcolor='#FFFFFF',
            font=dict(size=12, color='#1a1a1a'),
            height=350,
            showlegend=False,
            yaxis=dict(gridcolor='#E8F4FF'),
            hovermode='closest'
        )
        fig_app.update_traces(
            hovertemplate='<b>%{x}</b><br>用户数: %{y} 人<extra></extra>'
        )
        st.plotly_chart(fig_app, use_container_width=True)
    
    # 散点图 - 年龄vs流量
    st.markdown("####  年龄与流量使用关系分析")
    fig_scatter = px.scatter(
        df_comm,
        x='age',
        y='dou_m',
        color='is_digital_divide',
        size='terminal_price',
        hover_name='user_id',
        hover_data=['app_pref', 'is_5g_device'],
        title="年龄 vs 月流量使用情况",
        labels={
            'age': '年龄',
            'dou_m': '月流量 (GB)',
            'is_digital_divide': '需帮扶',
            'terminal_price': '设备价格'
        },
        color_discrete_map={True: '#FF6B6B', False: '#74A8FF'}
    )
    fig_scatter.update_layout(
        plot_bgcolor='#FFFFFF',
        paper_bgcolor='#FFFFFF',
        font=dict(color='#1a1a1a'),
        height=500,
        xaxis=dict(gridcolor='#E8F4FF'),
        yaxis=dict(gridcolor='#E8F4FF'),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1
        ),
        hovermode='closest'
    )
    fig_scatter.update_traces(
        hovertemplate='<b>%{hovertext}</b><br>年龄: %{x} 岁<br>月流量: %{y:.1f} GB<br>应用偏好: %{customdata[0]}<br>5G设备: %{customdata[1]}<extra></extra>',
        marker=dict(line=dict(width=0.5, color='rgba(26,26,26,0.3)'), opacity=0.8)
    )
    st.plotly_chart(fig_scatter, use_container_width=True)

with tab2:
    st.markdown("###  数字鸿沟深度分析")
    
    if divide_count > 0:
        col_divide1, col_divide2 = st.columns([2, 1])
        
        with col_divide1:
            # 数字鸿沟人群特征分析
            divide_df = df_comm[df_comm['is_digital_divide'] == True].copy()
            
            # 网龄与流量关系
            fig_divide = px.scatter(
                divide_df,
                x='age',
                y='dou_m',
                size='terminal_price',
                color='terminal_price',
                hover_name='user_id',
                title=" 数字鸿沟人群特征分布",
                labels={
                    'age': '年龄',
                    'dou_m': '月流量 (GB)',
                    'terminal_price': '设备价值 (元)'
                },
                color_continuous_scale=['#FFE5A6', '#FFCB74', '#FF6B6B']
            )
            fig_divide.update_layout(
                plot_bgcolor='#FFFFFF',
                paper_bgcolor='#FFFFFF',
                font=dict(color='#1a1a1a'),
                height=400,
                xaxis=dict(gridcolor='#E8F4FF'),
                yaxis=dict(gridcolor='#E8F4FF'),
                hovermode='closest'
            )
            fig_divide.update_traces(
                hovertemplate='<b>%{hovertext}</b><br>年龄: %{x} 岁<br>月流量: %{y:.2f} GB<br>设备价值: ¥%{marker.color:.0f}<extra></extra>',
                marker=dict(line=dict(width=0.5, color='rgba(26,26,26,0.3)'), opacity=0.8)
            )
            st.plotly_chart(fig_divide, use_container_width=True)
        
        with col_divide2:
            st.markdown("####  帮扶名单生成")
            
            with st.container(border=True):
                st.markdown("**筛选条件**：60岁以上 + 拥有智能手机 + 月流量<1GB")
                
                # 生成优先级排序的帮扶名单
                divide_df['帮扶优先级'] = divide_df.apply(
                    lambda row: row['age'] * 0.5 + (100 - row['dou_m'] * 100) * 0.3,
                    axis=1
                )
                divide_df = divide_df.sort_values('帮扶优先级', ascending=False)
                
                # 显示名单
                st.dataframe(
                    divide_df[['user_id', 'age', 'terminal_price', 'dou_m', 'app_pref']].head(10),
                    use_container_width=True,
                    column_config={
                        'user_id': '用户ID',
                        'age': '年龄',
                        'terminal_price': '设备价格',
                        'dou_m': '月流量(GB)',
                        'app_pref': '应用偏好'
                    }
                )
                
                st.success(f" 已识别 {len(divide_df)} 位需帮扶老人")
                
                # 导出功能
                if len(divide_df) > 0:
                    csv_data = divide_df[['user_id', 'age', 'terminal_price', 'dou_m', 'app_pref']].to_csv(index=False)
                    st.download_button(
                        label=" 下载帮扶名单",
                        data=csv_data,
                        file_name=f"{selected_community}_帮扶名单.csv",
                        mime="text/csv",
                        use_container_width=True
                    )
        
        # 帮扶建议
        st.markdown("####  精准帮扶建议")
        col_advice1, col_advice2, col_advice3 = st.columns(3)
        
        with col_advice1:
            with st.container(border=True):
                st.markdown(" 设备适配")
                st.info("""
                - 推荐操作简化的智能设备
                - 提供大字体、大图标模式
                - 一键求助功能设置
                - 语音助手集成
                """)
        
        with col_advice2:
            with st.container(border=True):
                st.markdown(" 套餐优化")
                st.info("""
                - 低流量基础保障套餐
                - 亲情号码免费通话
                - 流量使用提醒服务
                - 线下服务优先通道
                """)
        
        with col_advice3:
            with st.container(border=True):
                st.markdown(" 培训支持")
                st.info("""
                - 社区定点服务支持
                - 子女远程协助功能
                - 定期使用情况回访
                - 紧急情况快速响应
                """)
    else:
        st.success(" 当前筛选条件下未发现数字鸿沟人群，社区数字普及情况良好！")

with tab3:
    st.markdown("###  5G业务推广机会")
    
    if potential_5g > 0:
        col_5g1, col_5g2 = st.columns(2)
        
        with col_5g1:
            # 5G潜力用户特征
            potential_df = df_comm[(df_comm['is_5g_device']==True) & (df_comm['is_5g_package']==False)]
            
            # 流量使用分布
            fig_potential = px.histogram(
                potential_df,
                x='dou_m',
                nbins=15,
                title=" 5G潜力用户流量分布",
                labels={'dou_m': '月流量 (GB)', 'count': '用户数'},
                color_discrete_sequence=['#FFCB74']
            )
            fig_potential.update_layout(
                plot_bgcolor='#FFFFFF',
                paper_bgcolor='#FFFFFF',
                font=dict(color='#1a1a1a'),
                height=400,
                xaxis=dict(gridcolor='#E8F4FF'),
                yaxis=dict(gridcolor='#E8F4FF'),
                hovermode='closest'
            )
            fig_potential.update_traces(
                hovertemplate='<b>流量区间</b><br>月流量: %{x:.1f} GB<br>用户数: %{y} 人<extra></extra>'
            )
            st.plotly_chart(fig_potential, use_container_width=True)
        
        with col_5g2:
            st.markdown("#### 🎯 推广策略建议")
            
            with st.container(border=True):
                avg_flow_potential = potential_df['dou_m'].mean()
                
                if avg_flow_potential > 20:
                    st.success("""
                    **高流量用户群体**
                    - 推荐：云游戏、4K视频等5G特色应用
                    - 套餐：高速流量套餐
                    - 营销：5G体验日活动
                    """)
                elif avg_flow_potential > 10:
                    st.info("""
                    **中流量用户群体**
                    - 推荐：智能家居、远程医疗应用
                    - 套餐：家庭共享套餐
                    - 营销：应用场景展示
                    """)
                else:
                    st.warning("""
                    **基础用户群体**
                    - 推荐：入门级5G套餐
                    - 套餐：基础流量包
                    - 营销：价格优惠活动
                    """)
                
                # 推广方案
                st.markdown("#### 📋 推荐方案")
                st.write("1. **体验套餐**: 首月免费体验5G网络")
                st.write("2. **家庭套餐**: 多人共享优惠")
                st.write("3. **定向套餐**: 按应用类型定制")
        
        # 潜力用户列表
        st.markdown("#### 📊 5G潜力用户详情")
        with st.container(border=True):
            potential_df_sorted = potential_df.sort_values('dou_m', ascending=False)
            st.dataframe(
                potential_df_sorted[['user_id', 'age', 'dou_m', 'terminal_price', 'app_pref']].head(15),
                use_container_width=True,
                column_config={
                    'user_id': '用户ID',
                    'age': '年龄',
                    'dou_m': '月流量(GB)',
                    'terminal_price': '设备价格',
                    'app_pref': '应用偏好'
                }
            )
    else:
        st.info("当前筛选条件下暂无5G潜力用户")

with tab4:
    st.markdown("###  详细数据浏览")
    
    # 数据预览
    st.dataframe(
        df_comm.head(50),
        use_container_width=True,
        column_config={
            'user_id': '用户ID',
            'community': '社区',
            'age': '年龄',
            'terminal_price': st.column_config.NumberColumn('设备价格', format='¥%d'),
            'dou_m': st.column_config.NumberColumn('月流量', format='%.2f GB'),
            'is_5g_device': st.column_config.CheckboxColumn('5G设备'),
            'is_5g_package': st.column_config.CheckboxColumn('5G套餐'),
            'is_digital_divide': st.column_config.CheckboxColumn('数字鸿沟')
        }
    )
    
    # 数据导出
    if len(df_comm) > 0:
        csv_data = df_comm.to_csv(index=False)
        st.download_button(
            label=" 下载完整数据 (CSV)",
            data=csv_data,
            file_name=f"{selected_community}_完整数据.csv",
            mime="text/csv",
            use_container_width=True
        )

# ==========================================
# 8. 页脚
# ==========================================
st.markdown("---")
st.markdown(f"""
<div style='text-align: center; color: #666; padding: 2rem 0;'>
    <p style='font-size: 1.1rem; margin-bottom: 0.5rem;'>
        <strong>5G智慧邻里平台</strong> | 社区数字治理智能助手
    </p>
    <p style='font-size: 0.9rem; color: #999;'>
        基于运营商数据分析 | 精准识别数字鸿沟 | 智能推荐服务方案
    </p>
    <p style='font-size: 0.85rem; color: #bbb; margin-top: 0.5rem;'>
        数据时间：{datetime.now().strftime('%Y年%m月%d日')} | 版本 v2.0
    </p>
</div>
""", unsafe_allow_html=True)
