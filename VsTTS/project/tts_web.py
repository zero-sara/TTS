import asyncio
import edge_tts
import gradio as gr
from datetime import datetime
import re

# ========== 有效音色列表（已根据本地筛查结果筛选） ==========
VOICES = {
    "1": ("zh-CN-XiaoxiaoNeural", "温柔女声"),
    "2": ("zh-CN-XiaoyiNeural", "活泼女声"),
    "3": ("zh-CN-XiaoxuanNeural", "清晰女声"),
    "4": ("zh-CN-YunxiNeural", "年轻男声"),
    "5": ("zh-CN-YunjianNeural", "浑厚男声"),
    "6": ("zh-CN-YunyangNeural", "新闻男声"),
    "7": ("zh-CN-YunxiaNeural", "少年男声"),
    "8": ("zh-CN-liaoning-XiaobeiNeural", "东北话女声"),
    "9": ("zh-CN-shaanxi-XiaoniNeural", "陕西话女声"),
    "10": ("zh-TW-HsiaoChenNeural", "台湾女声"),
    "11": ("zh-TW-YunJheNeural", "台湾男声"),
}

def clean_filename(text, max_len=20):
    """移除文件名非法字符，并截断长度"""
    illegal_chars = r'[\\/*?:"<>|]'
    cleaned = re.sub(illegal_chars, "", text)
    return cleaned[:max_len].strip()

def generate_tts(choice, text, rate_val, pitch_val, volume_val):
    """生成语音，带自动回退机制"""
    if not text or not text.strip():
        return None, "❌ 文字内容不能为空！"

    voice, desc = VOICES[choice]

    def format_rate(rate_val):
        if rate_val > 1.0:
            return f"+{int((rate_val - 1) * 100)}%"
        elif rate_val < 1.0:
            return f"-{int((1 - rate_val) * 100)}%"
        else:
            return "+0%"

    def format_pitch(pitch_val):
        return f"+{int(pitch_val)}Hz" if pitch_val >= 0 else f"{int(pitch_val)}Hz"

    def format_volume(volume_val):
        return f"+{int(volume_val)}%" if volume_val >= 0 else f"{int(volume_val)}%"

    time_str = datetime.now().strftime("%Y%m%d_%H%M%S")
    short_text = clean_filename(text)
    filename = f"{time_str}_{desc}_{short_text}.mp3"

    async def run(voice_to_use, rate, pitch, volume):
        communicate = edge_tts.Communicate(
            text,
            voice=voice_to_use,
            rate=rate,
            pitch=pitch,
            volume=volume
        )
        await communicate.save(filename)

    rate = format_rate(rate_val)
    pitch = format_pitch(pitch_val)
    volume = format_volume(volume_val)

    try:
        asyncio.run(run(voice, rate, pitch, volume))
        return filename, f"✅ 生成成功！音色：{desc}，文件：{filename}"
    except Exception as e:
        # 万一失败，自动使用温柔女声重试
        fallback_voice = "zh-CN-XiaoxiaoNeural"
        fallback_desc = "温柔女声（自动回退）"
        fallback_filename = f"{time_str}_{fallback_desc}_{short_text}.mp3"
        try:
            async def fallback_run():
                communicate = edge_tts.Communicate(
                    text,
                    voice=fallback_voice,
                    rate="+0%",
                    pitch="+0Hz",
                    volume="+0%"
                )
                await communicate.save(fallback_filename)
            asyncio.run(fallback_run())
            return fallback_filename, f"⚠️ 所选音色失败，已自动使用默认音色。原音色：{desc}，错误：{str(e)}"
        except Exception as e2:
            return None, f"❌ 生成失败：{str(e2)}"

# ========== Gradio 界面（兼容旧版，去掉 flagging_mode） ==========
with gr.Blocks(title="AI 多音色语音生成器") as demo:
    gr.Markdown("# 🎙️ AI 多音色语音生成器")
    gr.Markdown("选择音色、调整参数，输入文字，点击生成，即可得到 AI 语音。")

    with gr.Row():
        with gr.Column(scale=1):
            choice = gr.Dropdown(
                choices=[(f"{k}. {v[1]}", k) for k, v in VOICES.items()],
                value="1",
                label="🎤 音色"
            )
            text = gr.Textbox(
                label="📝 要合成的文字",
                placeholder="在这里输入你想让 AI 说的话...",
                lines=3
            )
            rate = gr.Slider(0.5, 2.0, value=1.0, step=0.1, label="⏩ 语速倍率")
            pitch = gr.Slider(-50, 50, value=0, step=1, label="🎵 音调偏移 (Hz)")
            volume = gr.Slider(-50, 50, value=0, step=1, label="🔊 音量偏移 (%)")
            btn = gr.Button("🚀 生成语音", variant="primary")

        with gr.Column(scale=1):
            # 音频输出（旧版可能不支持 editable 参数，先不加）
            audio = gr.Audio(label="🎧 生成的音频", type="filepath")
            status = gr.Textbox(label="📋 状态信息", interactive=False)

    btn.click(
        fn=generate_tts,
        inputs=[choice, text, rate, pitch, volume],
        outputs=[audio, status]
    )

if __name__ == "__main__":
    # share=True 每次运行都会生成公共访问链接
    demo.launch(share=True)