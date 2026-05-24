#!/usr/bin/env node
const sharp = require("sharp");
const fs = require("fs");
const path = require("path");

const [input, output, maxMB = 1.5] = process.argv.slice(2);

if (!input) {
  console.log("用法: node compress.js <输入图片> [输出图片] [目标MB=1.5]");
  console.log("示例: node compress.js image.png compressed.png 1.5");
  process.exit(1);
}

const outputPath = output || input.replace(/(\.\w+)$/, "压缩$1");
const targetBytes = parseFloat(maxMB) * 1024 * 1024;

async function compress() {
  const original = fs.statSync(input).size;
  const meta = await sharp(input).metadata();
  console.log(`  原图: ${path.basename(input)} (${meta.width}x${meta.height}, ${(original / 1024 / 1024).toFixed(1)} MB)`);
  console.log(`  目标: ≤${maxMB} MB`);

  let buffer;
  let method = "";

  // 策略一：无损压缩（保颜色，不降分辨率）
  buffer = await sharp(input).png({ compressionLevel: 9, palette: false }).toBuffer();
  if (buffer.length <= targetBytes) {
    method = "无损压缩";
  }

  // 策略二：降分辨率（保颜色，缩放优先于调色板）
  if (!method) {
    for (let scale = 0.85; scale >= 0.3; scale -= 0.1) {
      const w = Math.floor(meta.width * scale);
      buffer = await sharp(input).resize(w).png({ compressionLevel: 9, palette: false }).toBuffer();
      if (buffer.length <= targetBytes) {
        method = `分辨率缩至 ${w}x${Math.floor(meta.height * scale)}（全色）`;
        break;
      }
    }
  }

  // 策略三：调色板模式（最后手段，颜色可能损失）
  if (!method) {
    const w = Math.floor(meta.width * 0.7);
    buffer = await sharp(input).resize(w).png({ compressionLevel: 9, palette: true, colors: 256 }).toBuffer();
    method = `分辨率缩至 ${w} + 256色调色板（颜色有轻微损失）`;
  }

  fs.writeFileSync(outputPath, buffer);
  const compressed = fs.statSync(outputPath).size;
  const ratio = (100 - (compressed / original) * 100).toFixed(1);
  console.log(`  策略: ${method}`);
  console.log(`  结果: ${path.basename(outputPath)} (${(compressed / 1024 / 1024).toFixed(1)} MB, 压缩${ratio}%)`);
}

compress().catch((e) => {
  console.error("压缩失败:", e.message);
  process.exit(1);
});
