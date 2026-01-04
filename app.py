import streamlit as st
import pdfplumber
import google.generativeai as genai
import os

# --- 页面配置 ---
st.set_page_config(page_title="Gemini 综述生成器(自动检测版)", page_icon="🤖", layout="wide")

# --- 侧边栏 ---
with st.sidebar:
    st.header("⚙️ 设置")
    
    # 1. 输入 Key
    api_key = st.text_input("第一步: 输入 Google API Key", type="password")
    
    # 2. 自动获取模型列表
    valid_models = []
    if api_key:
        try:
            genai.configure(api_key=api_key)
            # 获取所有支持生成内容的模型
            for m in genai.list_models():
                if 'generateContent' in m.supported_generation_methods:
                    # 只显示 gemini 系列
                    if 'gemini' in m.name:
                        valid_models.append(m.name)
            
            st.success(f"✅ 连接成功! 检测到 {len(valid_models)} 个可用模型")
        except Exception as e:
            st.error(f"❌ Key 可能无效或网络不通: {e}")

    # 3. 让用户选择（如果没有检测到，就提供一个默认列表）
    if not valid_models:
        valid_models = ["models/gemini-1.5-flash", "models/gemini-pro"]
        
    model_name = st.selectbox("第二步: 选择模型", valid_models)
    st.caption(f"当前使用模型: {model_name}")

# --- 提取文本 ---
def extract_text(uploaded_files):
    combined_text = ""
    for file in uploaded_files:
        with pdfplumber.open(file) as pdf:
            for page in pdf.pages:
                combined_text += page.extract_text() or ""
    return combined_text

# --- Gemini 生成函数 ---
def generate_review(text, key, model):
    try:
        genai.configure(api_key=key)
        # 使用用户选择的准确模型名称
        model_instance = genai.GenerativeModel(model)
        
        prompt = f"""
        你是一位机器人领域的专家。基于以下论文内容撰写“工业机器人轨迹插补技术”综述。
        
        【论文内容】
        {text[:30000]} 
        
        【结构要求】
        1. 研究背景
        2. 研究脉络(1980s-2024)
        3. 方法分类(对比优缺点)
        4. 研究空白
        5. 未来方向

        【要求】
        - Markdown格式
        - 必须引用(Author, Year)
        - 学术语言
        """
        
        response = model_instance.generate_content(prompt, stream=True)
        return response
    except Exception as e:
        return str(e)

# --- 主界面 ---
st.title("🤖 工业机器人综述生成器 (Gemini 自动检测版)")
st.markdown("会自动根据你的 API Key 检测可用模型，杜绝 404 错误。")

files = st.file_uploader("拖入PDF文件 (支持多选)", type="pdf", accept_multiple_files=True)

# 只有当 Key 存在且文件存在时才显示按钮
if files and api_key:
    if st.button("🚀 开始生成综述", type="primary"):
        with st.spinner("正在读取文件并思考..."):
            text = extract_text(files)
            
            placeholder = st.empty()
            full_text = ""
            
            #流式输出
            response = generate_review(text, api_key, model_name)
            
            # 错误处理
            if isinstance(response, str): 
                st.error(f"生成过程中出错: {response}")
            else:
                try:
                    for chunk in response:
                        if chunk.text:
                            full_text += chunk.text
                            placeholder.markdown(full_text + "▌")
                    placeholder.markdown(full_text)
                    
                    st.download_button("📥 下载综述 .md", full_text, "review.md")
                except Exception as e:
                     st.error(f"输出中断 (可能是触发了安全限制): {e}")
