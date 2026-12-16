// Prepare the supplied 4x4 RGBA dragon sheet for the game's right-facing renderer.
// Run from the game folder: node tools/install_dragon_walk.js
const fs = require('node:fs');
const zlib = require('node:zlib');
const path = require('node:path');

const dir = path.join(__dirname, '..', 'assets', 'enemies');
const input = path.join(dir, '_dragon_walk_source.png');
const png = fs.readFileSync(input);
const signature = Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]);
if (!png.subarray(0, 8).equals(signature)) throw new Error('Source is not a PNG');
let width, height, bitDepth, colorType, interlace;
const compressed = [];
for (let i = 8; i < png.length;) {
  const len = png.readUInt32BE(i), type = png.toString('ascii', i + 4, i + 8);
  const data = png.subarray(i + 8, i + 8 + len);
  if (type === 'IHDR') {
    width = data.readUInt32BE(0); height = data.readUInt32BE(4);
    bitDepth = data[8]; colorType = data[9]; interlace = data[12];
  }
  if (type === 'IDAT') compressed.push(data);
  i += len + 12;
}
if (width !== 1024 || height !== 1024 || bitDepth !== 8 || colorType !== 6 || interlace !== 0)
  throw new Error('Expected a non-interlaced 1024x1024 RGBA sheet');
const stride = width * 4, raw = zlib.inflateSync(Buffer.concat(compressed));
const pixels = Buffer.alloc(height * stride), paeth = (a, b, c) => {
  const p = a + b - c, x = Math.abs(p - a), y = Math.abs(p - b), z = Math.abs(p - c);
  return x <= y && x <= z ? a : y <= z ? b : c;
};
for (let y = 0; y < height; y++) {
  const f = raw[y * (stride + 1)], from = y * (stride + 1) + 1, to = y * stride;
  for (let x = 0; x < stride; x++) {
    const a = x >= 4 ? pixels[to + x - 4] : 0, b = y ? pixels[to + x - stride] : 0;
    const c = y && x >= 4 ? pixels[to + x - stride - 4] : 0;
    const v = raw[from + x];
    pixels[to + x] = (v + (f === 1 ? a : f === 2 ? b : f === 3 ? Math.floor((a + b) / 2) : f === 4 ? paeth(a, b, c) : 0)) & 255;
  }
}
const crcTable = Array.from({ length: 256 }, (_, n) => {
  for (let k = 0; k < 8; k++) n = n & 1 ? 0xedb88320 ^ (n >>> 1) : n >>> 1;
  return n >>> 0;
});
function chunk(type, data) {
  const name = Buffer.from(type), out = Buffer.alloc(data.length + 12);
  out.writeUInt32BE(data.length, 0); name.copy(out, 4); data.copy(out, 8);
  let crc = 0xffffffff;
  for (const b of out.subarray(4, 8 + data.length)) crc = crcTable[(crc ^ b) & 255] ^ (crc >>> 8);
  out.writeUInt32BE((crc ^ 0xffffffff) >>> 0, 8 + data.length);
  return out;
}
function encode(w, h, rgba) {
  const ihdr = Buffer.alloc(13); ihdr.writeUInt32BE(w, 0); ihdr.writeUInt32BE(h, 4);
  ihdr[8] = 8; ihdr[9] = 6;
  const scan = Buffer.alloc(h * (1 + w * 4));
  for (let y = 0; y < h; y++) rgba.copy(scan, y * (1 + w * 4) + 1, y * w * 4, (y + 1) * w * 4);
  return Buffer.concat([signature, chunk('IHDR', ihdr), chunk('IDAT', zlib.deflateSync(scan)), chunk('IEND', Buffer.alloc(0))]);
}
const walk = Buffer.alloc(width * height * 4);
for (let y = 0; y < height; y++) for (let x = 0; x < width; x++) {
  const cellX = Math.floor(x / 256) * 256, src = (y * width + x) * 4;
  const dst = (y * width + cellX + 255 - (x - cellX)) * 4;
  pixels.copy(walk, dst, src, src + 4);
}
fs.writeFileSync(path.join(dir, 'dragon_walk.png'), encode(width, height, walk));
// Use the first supplied pose for the static bestiary/corpse illustration too.
const x0 = 24, y0 = 18, x1 = 241, y1 = 246, w = x1 - x0, h = y1 - y0, crop = Buffer.alloc(w * h * 4);
for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
  const src = ((y0 + y) * width + x0 + x) * 4, dst = (y * w + (w - 1 - x)) * 4;
  pixels.copy(crop, dst, src, src + 4);
}
fs.writeFileSync(path.join(dir, 'hires', 'boss.png'), encode(w, h, crop));
const metadataPath = path.join(dir, 'dragon_sheet.json');
const metadata = JSON.parse(fs.readFileSync(metadataPath, 'utf8'));
metadata.note = 'Dragon boss. The supplied 4x4 walking sheet is mirrored to face RIGHT; the game mirrors it for facing left. Rebuild with tools/install_dragon_walk.js.';
metadata.groundY = 245;
metadata.frameH = 256;
metadata.walk = { file: 'dragon_walk.png', frameW: 256, frames: 16, columns: 4, rows: 4 };
fs.writeFileSync(metadataPath, JSON.stringify(metadata, null, 1) + '\n');
console.log('Prepared the 16-frame dragon walk sheet and static boss art.');
