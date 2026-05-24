#!/usr/bin/env python3
"""使用 API易 gpt-image-2-vip 模型生成图片。

API文档: https://docs.apiyi.com
模型: gpt-image-2-vip ($0.03/张, 30档size, 含4K)
出图速度: 约90-150秒, 超时设定300秒

用法:
    python generate_image.py "一只穿宇航服的暹罗猫" --size 2048x2048
    python generate_image.py "产品图" --size 3840x2160 --output my_image.png
    python generate_image.py "风景画" --size 2048x1152 --format b64_json
"""

import os
import sys
import json
import time
import base64
import argparse
import requests
from pathlib import Path

# ── 配置 ──────────────────────────────────────────────
API_BASE = os.environ.get("YI_API_BASE", "https://api.apiyi.com/v1")
API_KEY = os.environ.get("YI_API_KEY", "")
IMAGE_ENDPOINT = f"{API_BASE}/images/generations"
DEFAULT_MODEL = "gpt-image-2-vip"
REQUEST_TIMEOUT = 300  # 保守值，典型90-150秒，4K+高峰长尾需更长

# ── 30档 size 预设 ─────────────────────────────────────
SIZE_PRESETS = {
    # 1K Fast — 草稿/缩略图
    "1k_1:1":   "1280x1280",
    "1k_2:3":   "848x1280",
    "1k_3:2":   "1280x848",
    "1k_3:4":   "960x1280",
    "1k_4:3":   "1280x960",
    "1k_4:5":   "1024x1280",
    "1k_5:4":   "1280x1024",
    "1k_9:16":  "720x1280",
    "1k_16:9":  "1280x720",
    "1k_21:9":  "1280x544",
    # 2K Recommended — 默认终稿档
    "2k_1:1":   "2048x2048",
    "2k_2:3":   "1360x2048",
    "2k_3:2":   "2048x1360",
    "2k_3:4":   "1536x2048",
    "2k_4:3":   "2048x1536",
    "2k_4:5":   "1632x2048",
    "2k_5:4":   "2048x1632",
    "2k_9:16":  "1152x2048",
    "2k_16:9":  "2048x1152",
    "2k_21:9":  "2048x864",
    # 4K Detail — 大尺寸交付
    "4k_1:1":   "2880x2880",
    "4k_2:3":   "2336x3520",
    "4k_3:2":   "3520x2336",
    "4k_3:4":   "2480x3312",
    "4k_4:3":   "3312x2480",
    "4k_4:5":   "2560x3216",
    "4k_5:4":   "3216x2560",
    "4k_9:16":  "2160x3840",
    "4k_16:9":  "3840x2160",
    "4k_21:9":  "3840x1632",
}


def build_payload(prompt: str, size: str, response_format: str = "url") -> dict:
    """构建请求体。不传 quality 和 n 参数。"""
    if size not in SIZE_PRESETS.values():
        # 检查是否为预设别名
        size = SIZE_PRESETS.get(size, size)

    return {
        "model": DEFAULT_MODEL,
        "prompt": prompt,
        "size": size,
        "response_format": response_format,
    }


def generate_image(prompt: str, size: str = "2048x2048",
                   response_format: str = "url") -> dict:
    """调用 gpt-image-2-vip 生成图片，返回响应 JSON。

    Raises:
        requests.RequestException: 网络/API 错误
    """
    if not API_KEY:
        raise RuntimeError(
            "未设置 YI_API_KEY 环境变量。请在 .env 文件中设置或 export YI_API_KEY=..."
        )

    payload = build_payload(prompt, size, response_format)

    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {API_KEY}",
    }

    print(f"  [请求] model={DEFAULT_MODEL}, size={size}, "
          f"format={response_format}")
    print(f"  [等待] 正在生成图片（预计 90-150 秒，超时 {REQUEST_TIMEOUT}s）...")

    start = time.time()
    resp = requests.post(
        IMAGE_ENDPOINT,
        headers=headers,
        json=payload,
        timeout=REQUEST_TIMEOUT,
    )
    elapsed = time.time() - start

    print(f"  [耗时] {elapsed:.1f}s")
    print(f"  [状态] HTTP {resp.status_code}")

    if not resp.ok:
        print(f"  [错误] {resp.text[:500]}")
        resp.raise_for_status()

    return resp.json()


def save_from_url(url: str, output_path: str) -> None:
    """从 URL 下载图片并保存到本地。"""
    print(f"  [下载] {url}")
    resp = requests.get(url, timeout=60)
    resp.raise_for_status()
    Path(output_path).write_bytes(resp.content)
    file_size = len(resp.content)
    print(f"  [保存] {output_path} ({file_size:,} bytes)")


def save_from_b64(data: str, output_path: str) -> None:
    """将 b64_json 数据解码保存为图片。"""
    # API易 返回的 b64_json 已包含 data:image/png;base64, 前缀
    if data.startswith("data:"):
        header, b64 = data.split(",", 1)
    else:
        b64 = data
    raw = base64.b64decode(b64)
    Path(output_path).write_bytes(raw)
    print(f"  [保存] {output_path} ({len(raw):,} bytes)")


def list_sizes() -> None:
    """打印所有支持的 size 预设。"""
    print("\n支持的 size 预设 (30档):\n")
    categories = [
        ("1K Fast (草稿/缩略图)", [k for k in SIZE_PRESETS if k.startswith("1k_")]),
        ("2K Recommended (默认终稿)", [k for k in SIZE_PRESETS if k.startswith("2k_")]),
        ("4K Detail (大尺寸/印刷)", [k for k in SIZE_PRESETS if k.startswith("4k_")]),
    ]
    for title, keys in categories:
        print(f"  {title}:")
        for k in keys:
            print(f"    {k:12s} → {SIZE_PRESETS[k]}")
        print()


def main():
    parser = argparse.ArgumentParser(
        description="API易 gpt-image-2-vip 图片生成工具 ($0.03/张)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python generate_image.py "一只猫" --size 2048x2048
  python generate_image.py "海报" --size 4k_16:9 -o poster.png
  python generate_image.py "头像" --size 1k_1:1 --format b64_json
  python generate_image.py --list-sizes
        """,
    )
    parser.add_argument("prompt", nargs="?", help="图片描述提示词（中文友好）")
    parser.add_argument("--size", "-s", default="2048x2048",
                        help="输出尺寸，支持预设别名(如 2k_16:9)或原始值(如 2048x1152)")
    parser.add_argument("--output", "-o", default=None,
                        help="输出文件路径（默认自动生成）")
    parser.add_argument("--format", "-f", default="url",
                        choices=["url", "b64_json"],
                        help="响应格式: url=CDN链接下载, b64_json=base64直接解码 (默认 url)")
    parser.add_argument("--list-sizes", action="store_true",
                        help="列出所有30档size预设")
    parser.add_argument("--raw", action="store_true",
                        help="输出原始 JSON 而非保存图片")

    args = parser.parse_args()

    if args.list_sizes:
        list_sizes()
        return

    if not args.prompt:
        parser.print_help()
        print("\n错误: 请提供 prompt 参数")
        sys.exit(1)

    # 解析 size
    size = SIZE_PRESETS.get(args.size, args.size)

    try:
        result = generate_image(args.prompt, size, args.format)
    except requests.Timeout:
        print("[失败] 请求超时（300秒），建议降档重试")
        sys.exit(1)
    except requests.RequestException as e:
        print(f"[失败] {e}")
        sys.exit(1)
    except RuntimeError as e:
        print(f"[配置错误] {e}")
        sys.exit(1)

    if args.raw:
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return

    # 保存图片
    output = args.output
    if output is None:
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        output = f"generated_{timestamp}.png"

    data = result.get("data", [{}])
    if not data:
        print("[失败] 响应中无 data 字段")
        sys.exit(1)

    item = data[0]

    if args.format == "b64_json":
        b64_data = item.get("b64_json", "")
        if not b64_data:
            print("[失败] 响应中无 b64_json")
            sys.exit(1)
        save_from_b64(b64_data, output)
    else:
        url = item.get("url", "")
        if not url:
            print("[失败] 响应中无 url")
            sys.exit(1)
        print(f"  [URL] {url}")
        print("  [提示] URL 有效期约24小时，请及时转存")
        try:
            save_from_url(url, output)
        except requests.RequestException as e:
            print(f"[下载失败] {e}")
            print(f"[手动下载] {url}")
            sys.exit(1)

    print(f"\n✓ 完成: {output}")


if __name__ == "__main__":
    main()
