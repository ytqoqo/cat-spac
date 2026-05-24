#!/usr/bin/env python3
"""使用 API易 Vision 模型识别/分析图片内容。

调用 /v1/chat/completions 端点，传入图片 URL 或本地文件（转 base64），
由视觉模型返回图片描述、文字提取、场景分析等。

用法:
    python recognize_image.py image.png
    python recognize_image.py image.png --question "这张图里有什么文字？"
    python recognize_image.py image.png --model gpt-4o --detail high
"""

import os
import sys
import json
import base64
import argparse
import requests
from pathlib import Path

# ── 配置 ──────────────────────────────────────────────
API_BASE = os.environ.get("YI_API_BASE", "https://api.apiyi.com/v1")
API_KEY = os.environ.get("YI_API_KEY", "")
CHAT_ENDPOINT = f"{API_BASE}/chat/completions"
DEFAULT_MODEL = "gpt-4o"
REQUEST_TIMEOUT = 120


def image_to_base64(path: str) -> str:
    """将本地图片转为 base64 data URL。"""
    raw = Path(path).read_bytes()
    suffix = Path(path).suffix.lower().lstrip(".")
    mime_map = {"png": "image/png", "jpg": "image/jpeg",
                "jpeg": "image/jpeg", "webp": "image/webp",
                "gif": "image/gif"}
    mime = mime_map.get(suffix, "image/png")
    b64 = base64.b64encode(raw).decode("ascii")
    return f"data:{mime};base64,{b64}"


def build_messages(prompt: str, image_source: str,
                   detail: str = "auto") -> list[dict]:
    """构建包含图片的 messages 列表。"""
    # 判断是 URL 还是本地文件
    if image_source.startswith(("http://", "https://")):
        image_content = {
            "type": "image_url",
            "image_url": {
                "url": image_source,
                "detail": detail,
            },
        }
    else:
        data_url = image_to_base64(image_source)
        image_content = {
            "type": "image_url",
            "image_url": {
                "url": data_url,
                "detail": detail,
            },
        }

    return [
        {
            "role": "user",
            "content": [
                {"type": "text", "text": prompt},
                image_content,
            ],
        }
    ]


def recognize(image_source: str, prompt: str = "请详细描述这张图片的内容",
              model: str = DEFAULT_MODEL,
              detail: str = "auto") -> str:
    """发送图片到 vision 模型并返回分析结果。

    Args:
        image_source: 图片路径或在线 URL
        prompt: 分析问题/指令
        model: 视觉模型名称
        detail: 图片精度 (auto/low/high)

    Returns:
        模型的文字回复
    """
    if not API_KEY:
        raise RuntimeError(
            "未设置 YI_API_KEY 环境变量。请在 .env 文件中设置或 export YI_API_KEY=..."
        )

    messages = build_messages(prompt, image_source, detail)

    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {API_KEY}",
    }

    payload = {
        "model": model,
        "messages": messages,
        "max_tokens": 4096,
    }

    print(f"  [模型] {model}")
    print(f"  [精度] {detail}")
    print(f"  [问题] {prompt[:80]}{'...' if len(prompt) > 80 else ''}")
    print(f"  [等待] 正在分析图片...")

    resp = requests.post(
        CHAT_ENDPOINT,
        headers=headers,
        json=payload,
        timeout=REQUEST_TIMEOUT,
    )

    if not resp.ok:
        print(f"  [错误] HTTP {resp.status_code}: {resp.text[:500]}")
        resp.raise_for_status()

    result = resp.json()
    usage = result.get("usage", {})
    print(f"  [用量] prompt={usage.get('prompt_tokens', '?')}, "
          f"completion={usage.get('completion_tokens', '?')}, "
          f"total={usage.get('total_tokens', '?')}")

    content = result["choices"][0]["message"]["content"]
    return content


def main():
    parser = argparse.ArgumentParser(
        description="API易 Vision 图片识别/分析工具",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python recognize_image.py photo.png
  python recognize_image.py photo.png --question "图里有几只猫？"
  python recognize_image.py https://example.com/img.jpg --detail high
  python recognize_image.py scan.png -q "提取图中的所有文字"
        """,
    )
    parser.add_argument("image", help="图片路径或在线URL")
    parser.add_argument("--question", "-q",
                        default="请详细描述这张图片的内容",
                        help="分析问题/指令（中文友好）")
    parser.add_argument("--model", "-m", default=DEFAULT_MODEL,
                        help=f"视觉模型名称 (默认 {DEFAULT_MODEL})")
    parser.add_argument("--detail", "-d", default="auto",
                        choices=["auto", "low", "high"],
                        help="图片分析精度 (默认 auto)")
    parser.add_argument("--output", "-o", default=None,
                        help="将结果保存到文件")

    args = parser.parse_args()

    try:
        result = recognize(args.image, args.question, args.model, args.detail)
    except requests.Timeout:
        print("[失败] 请求超时")
        sys.exit(1)
    except requests.RequestException as e:
        print(f"[失败] {e}")
        sys.exit(1)
    except FileNotFoundError as e:
        print(f"[失败] 文件不存在: {e}")
        sys.exit(1)
    except RuntimeError as e:
        print(f"[配置错误] {e}")
        sys.exit(1)

    print(f"\n{'─' * 60}")
    print(result)
    print(f"{'─' * 60}")

    if args.output:
        Path(args.output).write_text(result, encoding="utf-8")
        print(f"\n结果已保存至: {args.output}")


if __name__ == "__main__":
    main()
