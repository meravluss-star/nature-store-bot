// Packaging for the invented products. No photos of real goods: some shapes use a generated
// picture with a blank label (the name is written over it here), the rest are drawn.
const PHOTOS = { dropper: "/static/products/dropper.jpg", bottle: "/static/products/bottle.jpg", tube: "/static/products/tube.jpg" };
const SVG = "http://www.w3.org/2000/svg";
const PALETTES = [
  ["#1F7A55", "#12402F"], ["#8A5A2B", "#4F3015"], ["#2F6F73", "#173F42"],
  ["#7A3E62", "#48213A"], ["#3D5A99", "#22345C"], ["#B0603A", "#6C351C"],
];
let artId = 0;

function node(name, attrs, parent) {
  const n = document.createElementNS(SVG, name);
  for (const [key, value] of Object.entries(attrs)) n.setAttribute(key, value);
  if (parent) parent.append(n);
  return n;
}

function shapeOf(product) {
  const name = product.name_en.toLowerCase();
  if (product.type === "oil" || name.includes("drops")) return "dropper";
  if (name.includes("soap")) return "soap";
  if (name.includes("powder")) return "tub";
  if (name.includes("wash")) return "pump";
  if (name.includes("balm")) return "jar";
  if (product.type === "cosmetic") return "tube";
  return "bottle";
}

// A side-lit fill: dark edges and a light stripe make a flat outline look round.
function shine(defs, light, dark) {
  const id = `shine${++artId}`;
  const gradient = node("linearGradient", { id, x1: 0, x2: 1, y1: 0, y2: 0 }, defs);
  for (const [offset, color] of [[0, dark], [0.28, light], [0.42, "#FFFFFF"], [0.52, light], [1, dark]]) {
    node("stop", { offset, "stop-color": color }, gradient);
  }
  return `url(#${id})`;
}

// Up to two short lines, so the name fits on the label.
function wrap(text) {
  const lines = [""];
  for (const word of text.split(" ")) {
    const last = lines[lines.length - 1];
    if (last && `${last} ${word}`.length > 13 && lines.length < 2) lines.push(word);
    else lines[lines.length - 1] = last ? `${last} ${word}` : word;
  }
  return lines;
}

function productPhoto(shape, name, brand) {
  const box = document.createElement("div");
  box.className = `photo ${shape}`;
  const img = document.createElement("img");
  img.src = PHOTOS[shape];
  img.alt = name;
  const label = document.createElement("span");
  label.className = "label";
  label.setAttribute("aria-hidden", "true");
  for (const [tag, text] of [["small", brand], ["b", name]]) {
    const line = document.createElement(tag);
    line.textContent = text;
    label.append(line);
  }
  box.append(img, label);
  return box;
}

function productArt(product, name, brand) {
  if (PHOTOS[shapeOf(product)]) return productPhoto(shapeOf(product), name, brand);
  const [light, dark] = PALETTES[product.id % PALETTES.length];
  const svg = node("svg", { viewBox: "0 0 100 140", role: "img", "aria-label": name });
  const defs = node("defs", {}, svg);
  const body = shine(defs, light, dark);
  const cap = shine(defs, "#C9CFCB", "#6F7A74");
  const wood = shine(defs, "#D9B98A", "#8C6B43");
  const rect = (x, y, width, height, rx, fill) => node("rect", { x, y, width, height, rx, fill }, svg);
  node("ellipse", { cx: 50, cy: 134, rx: 34, ry: 5, fill: "#000", opacity: 0.14 }, svg);

  let label = { x: 22, y: 68, width: 56, height: 46 };
  switch (shapeOf(product)) {
    case "dropper":
      rect(42, 6, 16, 22, 8, "#2B2F2D"); rect(37, 26, 26, 14, 3, wood); rect(40, 38, 20, 10, 2, body);
      rect(24, 46, 52, 86, 16, body); label = { x: 27, y: 68, width: 46, height: 46 };
      break;
    case "bottle":
      rect(30, 20, 40, 18, 4, wood); rect(36, 36, 28, 10, 2, body); rect(20, 44, 60, 88, 14, body);
      break;
    case "tub":
      rect(18, 34, 64, 16, 5, cap); rect(14, 48, 72, 84, 10, body); label = { x: 18, y: 66, width: 64, height: 50 };
      break;
    case "jar":
      rect(16, 66, 68, 20, 6, wood); rect(20, 84, 60, 48, 12, body); label = { x: 24, y: 92, width: 52, height: 32 };
      break;
    case "pump":
      rect(44, 8, 30, 8, 3, cap); rect(45, 12, 10, 24, 2, cap); rect(36, 34, 28, 12, 3, cap); rect(22, 44, 56, 88, 18, body);
      break;
    case "tube":
      node("path", { d: "M22 24 H78 L70 112 H30 Z", fill: body }, svg);
      rect(20, 18, 60, 8, 2, dark); rect(32, 112, 36, 20, 4, cap); label = { x: 29, y: 46, width: 42, height: 48 };
      break;
    case "soap":
      rect(10, 78, 80, 54, 16, shine(defs, "#C9D69A", "#7D8B4B")); label = { x: 20, y: 88, width: 60, height: 36 };
      break;
  }

  rect(label.x, label.y, label.width, label.height, 4, "#FFFDF7");
  const write = (text, y, size, weight, fill) => {
    const t = node("text", { x: 50, y, "text-anchor": "middle", "font-size": size, "font-weight": weight, fill, direction: "auto" }, svg);
    if (text.length * size * 0.55 > label.width - 4) { t.setAttribute("textLength", label.width - 6); t.setAttribute("lengthAdjust", "spacingAndGlyphs"); }
    t.textContent = text;
  };
  const middle = label.y + label.height / 2;
  write(brand, label.y + 8, 4.5, 500, "#1F7A55");
  wrap(name).forEach((line, i, all) => write(line, middle + 4 + (i - (all.length - 1) / 2) * 9, 8, 700, dark));
  return svg;
}
