// Limited, explicit SVG fill-path subset: one linear subpath only.
// Supports repeated numeric operands, compact signs, relative commands,
// and implicit line-to after move-to. Curves and multiple subpaths are
// rejected rather than partially interpreted as incorrect plot geometry.
function tokenizePath(text) {
  const tokens = [];
  const token = /[A-Za-z]|[+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?/y;
  const separators = /[\s,]+/y;
  let index = 0;
  while (index < text.length) {
    separators.lastIndex = index;
    const gap = separators.exec(text);
    if (gap) index = separators.lastIndex;
    if (index === text.length) break;
    token.lastIndex = index;
    const match = token.exec(text);
    if (!match) throw new Error("Malformed SVG linear path");
    const s = match[0];
    const value = /^[A-Za-z]$/.test(s) ? s : Number(s);
    if (typeof value === "number" && !Number.isFinite(value)) throw new Error("Invalid SVG path coordinate");
    tokens.push(value);
    index = token.lastIndex;
  }
  return tokens;
}

export function parseLinearSvgPath(text) {
  const tokens = tokenizePath(text);
  if (!["M", "m"].includes(tokens[0])) throw new Error("SVG linear path must begin with move-to");
  let cursor = 0, command = null, x = 0, y = 0;
  const points = [];
  while (cursor < tokens.length) {
    if (typeof tokens[cursor] === "string") {
      command = tokens[cursor++];
      if (!"MmLlHhVvZz".includes(command)) throw new Error("Unsupported SVG path command: " + command);
      if (command === "Z" || command === "z") {
        if (cursor !== tokens.length) throw new Error("Multiple SVG subpaths are not supported");
        break;
      }
      if ((command === "M" || command === "m") && points.length) {
        throw new Error("Multiple SVG subpaths are not supported");
      }
    }
    const relative = command === command.toLowerCase();
    const type = command.toUpperCase();
    const width = type === "H" || type === "V" ? 1 : 2;
    if (cursor + width > tokens.length ||
        tokens.slice(cursor, cursor + width).some(v => typeof v !== "number")) {
      throw new Error("Incomplete SVG path coordinates");
    }
    const a = tokens[cursor++], b = width === 2 ? tokens[cursor++] : null;
    if (type !== "V") x = (relative ? x : 0) + a;
    if (type !== "H") y = (relative ? y : 0) + (type === "V" ? a : b);
    if (!Number.isFinite(x) || !Number.isFinite(y)) throw new Error("Invalid SVG path coordinate");
    points.push([x, y]);
    // Additional coordinate pairs in a move-to are implicit line-to.
    if (type === "M") command = relative ? "l" : "L";
  }
  if (new Set(points.map(p => p.join(","))).size < 3) throw new Error("SVG path needs three distinct vertices");
  const first = points[0], last = points[points.length - 1];
  if (first[0] !== last[0] || first[1] !== last[1]) points.push([...first]);
  return points;
}
