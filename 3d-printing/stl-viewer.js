/**
 * Reusable zero-dependency 3D STL viewer for Andy's 3D Printing projects.
 *
 * Loads binary or ASCII .stl files directly via fetch(), renders with WebGL 1.0
 * (with automatic Canvas 2D fallback), and supports drag rotation, wheel/pinch/button
 * zoom, camera presets, wireframe mode, and an optional printer build-plate grid.
 */
(function (global) {
  "use strict";

  const MIN_ZOOM = 0.45;
  const MAX_ZOOM = 4.0;
  const MIN_PITCH = -1.35;
  const MAX_PITCH = 1.52;

  function clamp(value, min, max) {
    return Math.max(min, Math.min(max, value));
  }

  function computeNormal(ax, ay, az, bx, by, bz, cx, cy, cz) {
    const ux = bx - ax;
    const uy = by - ay;
    const uz = bz - az;
    const vx = cx - ax;
    const vy = cy - ay;
    const vz = cz - az;
    const nx = uy * vz - uz * vy;
    const ny = uz * vx - ux * vz;
    const nz = ux * vy - uy * vx;
    const len = Math.hypot(nx, ny, nz);
    if (len > 1e-8) {
      return [nx / len, ny / len, nz / len];
    }
    return [0, 0, 1];
  }

  function isBinaryStl(buffer) {
    if (buffer.byteLength < 84) {
      return false;
    }
    const view = new DataView(buffer);
    const triCount = view.getUint32(80, true);
    return triCount > 0 && 84 + triCount * 50 === buffer.byteLength;
  }

  function parseBinaryStl(buffer) {
    const view = new DataView(buffer);
    const triangleCount = view.getUint32(80, true);
    const positions = new Float32Array(triangleCount * 9);
    const normals = new Float32Array(triangleCount * 9);

    let minX = Infinity;
    let minY = Infinity;
    let minZ = Infinity;
    let maxX = -Infinity;
    let maxY = -Infinity;
    let maxZ = -Infinity;

    let offset = 84;
    for (let t = 0; t < triangleCount; t++) {
      // Skip stored header normal (12 bytes) and compute crisp unit normal from vertices
      offset += 12;

      const ax = view.getFloat32(offset, true);
      const ay = view.getFloat32(offset + 4, true);
      const az = view.getFloat32(offset + 8, true);
      const bx = view.getFloat32(offset + 12, true);
      const by = view.getFloat32(offset + 16, true);
      const bz = view.getFloat32(offset + 20, true);
      const cx = view.getFloat32(offset + 24, true);
      const cy = view.getFloat32(offset + 28, true);
      const cz = view.getFloat32(offset + 32, true);
      offset += 38; // 36 bytes vertices + 2 bytes attribute byte count

      const pIdx = t * 9;
      positions[pIdx] = ax;
      positions[pIdx + 1] = ay;
      positions[pIdx + 2] = az;
      positions[pIdx + 3] = bx;
      positions[pIdx + 4] = by;
      positions[pIdx + 5] = bz;
      positions[pIdx + 6] = cx;
      positions[pIdx + 7] = cy;
      positions[pIdx + 8] = cz;

      const n = computeNormal(ax, ay, az, bx, by, bz, cx, cy, cz);
      for (let v = 0; v < 3; v++) {
        normals[pIdx + v * 3] = n[0];
        normals[pIdx + v * 3 + 1] = n[1];
        normals[pIdx + v * 3 + 2] = n[2];
      }

      if (ax < minX) minX = ax;
      if (bx < minX) minX = bx;
      if (cx < minX) minX = cx;
      if (ax > maxX) maxX = ax;
      if (bx > maxX) maxX = bx;
      if (cx > maxX) maxX = cx;

      if (ay < minY) minY = ay;
      if (by < minY) minY = by;
      if (cy < minY) minY = cy;
      if (ay > maxY) maxY = ay;
      if (by > maxY) maxY = by;
      if (cy > maxY) maxY = cy;

      if (az < minZ) minZ = az;
      if (bz < minZ) minZ = bz;
      if (cz < minZ) minZ = cz;
      if (az > maxZ) maxZ = az;
      if (bz > maxZ) maxZ = bz;
      if (cz > maxZ) maxZ = cz;
    }

    return {
      format: "Binary STL",
      triangleCount,
      positions,
      normals,
      bounds: {
        minX,
        maxX,
        minY,
        maxY,
        minZ,
        maxZ,
        sizeX: maxX - minX,
        sizeY: maxY - minY,
        sizeZ: maxZ - minZ
      }
    };
  }

  function parseAsciiStl(buffer) {
    const text = new TextDecoder("utf-8").decode(buffer);
    const vertexRegex = /vertex\s+([+-]?\d*\.?\d+(?:[eE][+-]?\d+)?)\s+([+-]?\d*\.?\d+(?:[eE][+-]?\d+)?)\s+([+-]?\d*\.?\d+(?:[eE][+-]?\d+)?)/g;
    const raw = [];
    let match;
    while ((match = vertexRegex.exec(text)) !== null) {
      raw.push(parseFloat(match[1]), parseFloat(match[2]), parseFloat(match[3]));
    }

    const triangleCount = Math.floor(raw.length / 9);
    if (triangleCount === 0) {
      throw new Error("STL file contains no valid triangles.");
    }

    const positions = new Float32Array(triangleCount * 9);
    const normals = new Float32Array(triangleCount * 9);

    let minX = Infinity;
    let minY = Infinity;
    let minZ = Infinity;
    let maxX = -Infinity;
    let maxY = -Infinity;
    let maxZ = -Infinity;

    for (let t = 0; t < triangleCount; t++) {
      const idx = t * 9;
      const ax = raw[idx];
      const ay = raw[idx + 1];
      const az = raw[idx + 2];
      const bx = raw[idx + 3];
      const by = raw[idx + 4];
      const bz = raw[idx + 5];
      const cx = raw[idx + 6];
      const cy = raw[idx + 7];
      const cz = raw[idx + 8];

      positions[idx] = ax;
      positions[idx + 1] = ay;
      positions[idx + 2] = az;
      positions[idx + 3] = bx;
      positions[idx + 4] = by;
      positions[idx + 5] = bz;
      positions[idx + 6] = cx;
      positions[idx + 7] = cy;
      positions[idx + 8] = cz;

      const n = computeNormal(ax, ay, az, bx, by, bz, cx, cy, cz);
      for (let v = 0; v < 3; v++) {
        normals[idx + v * 3] = n[0];
        normals[idx + v * 3 + 1] = n[1];
        normals[idx + v * 3 + 2] = n[2];
      }

      minX = Math.min(minX, ax, bx, cx);
      maxX = Math.max(maxX, ax, bx, cx);
      minY = Math.min(minY, ay, by, cy);
      maxY = Math.max(maxY, ay, by, cy);
      minZ = Math.min(minZ, az, bz, cz);
      maxZ = Math.max(maxZ, az, bz, cz);
    }

    return {
      format: "ASCII STL",
      triangleCount,
      positions,
      normals,
      bounds: {
        minX,
        maxX,
        minY,
        maxY,
        minZ,
        maxZ,
        sizeX: maxX - minX,
        sizeY: maxY - minY,
        sizeZ: maxZ - minZ
      }
    };
  }

  function parseStl(buffer) {
    const parsed = isBinaryStl(buffer) ? parseBinaryStl(buffer) : parseAsciiStl(buffer);
    if (!Number.isFinite(parsed.bounds.sizeX) || parsed.triangleCount === 0) {
      throw new Error("Unable to parse STL geometry.");
    }
    return parsed;
  }

  function buildWireframeLines(positions) {
    const triCount = positions.length / 9;
    const lines = new Float32Array(triCount * 18);
    for (let t = 0; t < triCount; t++) {
      const p = t * 9;
      const l = t * 18;
      // Edge 0-1
      lines[l] = positions[p];
      lines[l + 1] = positions[p + 1];
      lines[l + 2] = positions[p + 2];
      lines[l + 3] = positions[p + 3];
      lines[l + 4] = positions[p + 4];
      lines[l + 5] = positions[p + 5];
      // Edge 1-2
      lines[l + 6] = positions[p + 3];
      lines[l + 7] = positions[p + 4];
      lines[l + 8] = positions[p + 5];
      lines[l + 9] = positions[p + 6];
      lines[l + 10] = positions[p + 7];
      lines[l + 11] = positions[p + 8];
      // Edge 2-0
      lines[l + 12] = positions[p + 6];
      lines[l + 13] = positions[p + 7];
      lines[l + 14] = positions[p + 8];
      lines[l + 15] = positions[p];
      lines[l + 16] = positions[p + 1];
      lines[l + 17] = positions[p + 2];
    }
    return lines;
  }

  function buildPlateGridLines(plateSizeMm, stepMm) {
    const half = plateSizeMm / 2;
    const coords = [];
    for (let v = -half; v <= half + 1e-4; v += stepMm) {
      const clamped = clamp(v, -half, half);
      coords.push(clamped, -half, 0, clamped, half, 0);
      coords.push(-half, clamped, 0, half, clamped, 0);
    }
    const border = [
      -half, -half, 0, half, -half, 0,
      half, -half, 0, half, half, 0,
      half, half, 0, -half, half, 0,
      -half, half, 0, -half, -half, 0
    ];
    return {
      grid: new Float32Array(coords),
      border: new Float32Array(border)
    };
  }

  // Minimal 4x4 column-major matrix math for WebGL
  function mat4Multiply(a, b) {
    const out = new Float32Array(16);
    for (let col = 0; col < 4; col++) {
      for (let row = 0; row < 4; row++) {
        out[col * 4 + row] =
          a[row] * b[col * 4] +
          a[4 + row] * b[col * 4 + 1] +
          a[8 + row] * b[col * 4 + 2] +
          a[12 + row] * b[col * 4 + 3];
      }
    }
    return out;
  }

  function mat4Perspective(fovRad, aspect, near, far) {
    const f = 1.0 / Math.tan(fovRad / 2);
    const nf = 1.0 / (near - far);
    const out = new Float32Array(16);
    out[0] = f / aspect;
    out[5] = f;
    out[10] = (far + near) * nf;
    out[11] = -1;
    out[14] = 2 * far * near * nf;
    return out;
  }

  function mat4LookAt(eye, target, up) {
    let zx = eye[0] - target[0];
    let zy = eye[1] - target[1];
    let zz = eye[2] - target[2];
    const zLen = Math.hypot(zx, zy, zz) || 1;
    zx /= zLen;
    zy /= zLen;
    zz /= zLen;

    let xx = up[1] * zz - up[2] * zy;
    let xy = up[2] * zx - up[0] * zz;
    let xz = up[0] * zy - up[1] * zx;
    const xLen = Math.hypot(xx, xy, xz) || 1;
    xx /= xLen;
    xy /= xLen;
    xz /= xLen;

    const yx = zy * xz - zz * xy;
    const yy = zz * xx - zx * xz;
    const yz = zx * xy - zy * xx;

    const out = new Float32Array(16);
    out[0] = xx;
    out[1] = yx;
    out[2] = zx;
    out[4] = xy;
    out[5] = yy;
    out[6] = zy;
    out[8] = xz;
    out[9] = yz;
    out[10] = zz;
    out[12] = -(xx * eye[0] + xy * eye[1] + xz * eye[2]);
    out[13] = -(yx * eye[0] + yy * eye[1] + yz * eye[2]);
    out[14] = -(zx * eye[0] + zy * eye[1] + zz * eye[2]);
    out[15] = 1;
    return out;
  }

  function compileShader(gl, type, source) {
    const shader = gl.createShader(type);
    gl.shaderSource(shader, source);
    gl.compileShader(shader);
    if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) {
      const log = gl.getShaderInfoLog(shader);
      gl.deleteShader(shader);
      throw new Error("WebGL shader compile error: " + log);
    }
    return shader;
  }

  function createProgram(gl, vsSource, fsSource) {
    const vs = compileShader(gl, gl.VERTEX_SHADER, vsSource);
    const fs = compileShader(gl, gl.FRAGMENT_SHADER, fsSource);
    const program = gl.createProgram();
    gl.attachShader(program, vs);
    gl.attachShader(program, fs);
    gl.linkProgram(program);
    gl.deleteShader(vs);
    gl.deleteShader(fs);
    if (!gl.getProgramParameter(program, gl.LINK_STATUS)) {
      const log = gl.getProgramInfoLog(program);
      gl.deleteProgram(program);
      throw new Error("WebGL program link error: " + log);
    }
    return program;
  }

  function createWebGlBackend(canvas, modelColor) {
    const gl = canvas.getContext("webgl", { antialias: true, alpha: true }) ||
      canvas.getContext("experimental-webgl", { antialias: true, alpha: true });
    if (!gl) {
      return null;
    }

    const meshVs = `
      attribute vec3 aPosition;
      attribute vec3 aNormal;
      uniform mat4 uMvp;
      varying vec3 vNormal;
      void main() {
        vNormal = aNormal;
        gl_Position = uMvp * vec4(aPosition, 1.0);
      }
    `;

    const meshFs = `
      precision mediump float;
      uniform vec3 uBaseColor;
      varying vec3 vNormal;
      void main() {
        vec3 n = normalize(vNormal);
        vec3 keyDir = normalize(vec3(0.52, -0.68, 0.78));
        vec3 fillDir = normalize(vec3(-0.65, 0.55, 0.35));
        float keyLight = max(dot(n, keyDir), 0.0);
        float fillLight = max(dot(n, fillDir), 0.0);
        float backLight = max(dot(-n, keyDir), 0.0) * 0.45;
        float hemi = 0.5 + 0.5 * n.z;
        float shade = 0.34 + 0.14 * hemi + 0.44 * keyLight + 0.18 * fillLight + backLight * 0.35;
        vec3 color = clamp(uBaseColor * shade, 0.0, 1.0);
        gl_FragColor = vec4(color, 1.0);
      }
    `;

    const lineVs = `
      attribute vec3 aPosition;
      uniform mat4 uMvp;
      void main() {
        gl_Position = uMvp * vec4(aPosition, 1.0);
      }
    `;

    const lineFs = `
      precision mediump float;
      uniform vec4 uColor;
      void main() {
        gl_FragColor = uColor;
      }
    `;

    const meshProg = createProgram(gl, meshVs, meshFs);
    const lineProg = createProgram(gl, lineVs, lineFs);

    const meshLoc = {
      pos: gl.getAttribLocation(meshProg, "aPosition"),
      norm: gl.getAttribLocation(meshProg, "aNormal"),
      mvp: gl.getUniformLocation(meshProg, "uMvp"),
      baseColor: gl.getUniformLocation(meshProg, "uBaseColor")
    };

    const lineLoc = {
      pos: gl.getAttribLocation(lineProg, "aPosition"),
      mvp: gl.getUniformLocation(lineProg, "uMvp"),
      color: gl.getUniformLocation(lineProg, "uColor")
    };

    const buffers = {
      pos: null,
      norm: null,
      wire: null,
      grid: null,
      border: null,
      vertexCount: 0,
      wireVertexCount: 0,
      gridVertexCount: 0,
      borderVertexCount: 0
    };

    function uploadBuffer(existing, data) {
      const buf = existing || gl.createBuffer();
      gl.bindBuffer(gl.ARRAY_BUFFER, buf);
      gl.bufferData(gl.ARRAY_BUFFER, data, gl.STATIC_DRAW);
      return buf;
    }

    return {
      kind: "webgl",
      uploadMesh(centeredPositions, normals, buildPlateMm) {
        buffers.pos = uploadBuffer(buffers.pos, centeredPositions);
        buffers.norm = uploadBuffer(buffers.norm, normals);
        buffers.vertexCount = centeredPositions.length / 3;

        const wireData = buildWireframeLines(centeredPositions);
        buffers.wire = uploadBuffer(buffers.wire, wireData);
        buffers.wireVertexCount = wireData.length / 3;

        if (buildPlateMm && buildPlateMm > 0) {
          const step = buildPlateMm >= 180 ? 30 : Math.max(10, Math.round(buildPlateMm / 6));
          const plate = buildPlateGridLines(buildPlateMm, step);
          buffers.grid = uploadBuffer(buffers.grid, plate.grid);
          buffers.gridVertexCount = plate.grid.length / 3;
          buffers.border = uploadBuffer(buffers.border, plate.border);
          buffers.borderVertexCount = plate.border.length / 3;
        }
      },
      render(viewState) {
        const dpr = window.devicePixelRatio || 1;
        const rect = canvas.getBoundingClientRect();
        const w = Math.max(260, Math.round(rect.width * dpr));
        const h = Math.max(220, Math.round(rect.height * dpr));
        if (canvas.width !== w || canvas.height !== h) {
          canvas.width = w;
          canvas.height = h;
        }

        gl.viewport(0, 0, w, h);
        gl.clearColor(0, 0, 0, 0);
        gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
        gl.enable(gl.DEPTH_TEST);
        gl.depthFunc(gl.LEQUAL);
        gl.enable(gl.BLEND);
        gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);

        const radius = viewState.radius;
        const dist = (radius * 2.85) / viewState.zoom;
        const cp = Math.cos(viewState.pitch);
        const sp = Math.sin(viewState.pitch);
        const cy = Math.cos(viewState.yaw);
        const sy = Math.sin(viewState.yaw);

        const target = [0, 0, viewState.centerZ];
        const eye = [
          target[0] + dist * cp * sy,
          target[1] - dist * cp * cy,
          target[2] + dist * sp
        ];

        const aspect = w / h;
        const proj = mat4Perspective((38 * Math.PI) / 180, aspect, Math.max(0.5, dist * 0.02), dist * 12);
        const view = mat4LookAt(eye, target, [0, 0, 1]);
        const mvp = mat4Multiply(proj, view);

        // 1. Build plate grid on Z = 0
        if (buffers.grid && buffers.gridVertexCount > 0) {
          gl.useProgram(lineProg);
          gl.uniformMatrix4fv(lineLoc.mvp, false, mvp);
          gl.enableVertexAttribArray(lineLoc.pos);

          gl.bindBuffer(gl.ARRAY_BUFFER, buffers.grid);
          gl.vertexAttribPointer(lineLoc.pos, 3, gl.FLOAT, false, 0, 0);
          gl.uniform4f(lineLoc.color, 0.216, 0.922, 0.953, 0.16);
          gl.drawArrays(gl.LINES, 0, buffers.gridVertexCount);

          gl.bindBuffer(gl.ARRAY_BUFFER, buffers.border);
          gl.vertexAttribPointer(lineLoc.pos, 3, gl.FLOAT, false, 0, 0);
          gl.uniform4f(lineLoc.color, 0.216, 0.922, 0.953, 0.48);
          gl.drawArrays(gl.LINES, 0, buffers.borderVertexCount);
          gl.disableVertexAttribArray(lineLoc.pos);
        }

        if (!buffers.pos || buffers.vertexCount === 0) {
          return;
        }

        // 2. Solid STL triangles
        if (!viewState.wireframe) {
          gl.useProgram(meshProg);
          gl.uniformMatrix4fv(meshLoc.mvp, false, mvp);
          gl.uniform3f(meshLoc.baseColor, modelColor[0], modelColor[1], modelColor[2]);

          gl.enable(gl.POLYGON_OFFSET_FILL);
          gl.polygonOffset(1.0, 1.0);

          gl.bindBuffer(gl.ARRAY_BUFFER, buffers.pos);
          gl.enableVertexAttribArray(meshLoc.pos);
          gl.vertexAttribPointer(meshLoc.pos, 3, gl.FLOAT, false, 0, 0);

          gl.bindBuffer(gl.ARRAY_BUFFER, buffers.norm);
          gl.enableVertexAttribArray(meshLoc.norm);
          gl.vertexAttribPointer(meshLoc.norm, 3, gl.FLOAT, false, 0, 0);

          gl.drawArrays(gl.TRIANGLES, 0, buffers.vertexCount);

          gl.disable(gl.POLYGON_OFFSET_FILL);
          gl.disableVertexAttribArray(meshLoc.pos);
          gl.disableVertexAttribArray(meshLoc.norm);
        }

        // 3. Wireframe overlay or standalone wireframe mode
        if (viewState.wireframe && buffers.wire && buffers.wireVertexCount > 0) {
          gl.useProgram(lineProg);
          gl.uniformMatrix4fv(lineLoc.mvp, false, mvp);
          gl.bindBuffer(gl.ARRAY_BUFFER, buffers.wire);
          gl.enableVertexAttribArray(lineLoc.pos);
          gl.vertexAttribPointer(lineLoc.pos, 3, gl.FLOAT, false, 0, 0);
          gl.uniform4f(lineLoc.color, 0.216, 0.922, 0.953, 0.72);
          gl.drawArrays(gl.LINES, 0, buffers.wireVertexCount);
          gl.disableVertexAttribArray(lineLoc.pos);
        }
      },
      destroy() {
        for (const key of ["pos", "norm", "wire", "grid", "border"]) {
          if (buffers[key]) {
            gl.deleteBuffer(buffers[key]);
            buffers[key] = null;
          }
        }
        gl.deleteProgram(meshProg);
        gl.deleteProgram(lineProg);
      }
    };
  }

  function createCanvas2dFallback(canvas, modelColor) {
    const ctx = canvas.getContext("2d");
    let meshPositions = null;
    let meshNormals = null;
    let plateSize = 0;

    return {
      kind: "canvas2d",
      uploadMesh(centeredPositions, normals, buildPlateMm) {
        meshPositions = centeredPositions;
        meshNormals = normals;
        plateSize = buildPlateMm || 0;
      },
      render(viewState) {
        const dpr = window.devicePixelRatio || 1;
        const rect = canvas.getBoundingClientRect();
        const cssW = Math.max(260, Math.round(rect.width));
        const cssH = Math.max(220, Math.round(rect.height));
        const targetW = Math.round(cssW * dpr);
        const targetH = Math.round(cssH * dpr);
        if (canvas.width !== targetW || canvas.height !== targetH) {
          canvas.width = targetW;
          canvas.height = targetH;
        }

        ctx.save();
        ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
        ctx.clearRect(0, 0, cssW, cssH);

        const cy = Math.cos(viewState.yaw);
        const sy = Math.sin(viewState.yaw);
        const cp = Math.cos(viewState.pitch);
        const sp = Math.sin(viewState.pitch);
        const camDist = viewState.radius * 4.2;
        const scale = (Math.min(cssW, cssH) * 0.72 * viewState.zoom) / (viewState.radius * 2);

        function projectPoint(x, y, z) {
          const zc = z - viewState.centerZ;
          const x1 = x * cy - y * sy;
          const y1 = x * sy + y * cy;
          const y2 = y1 * cp - zc * sp;
          const z2 = y1 * sp + zc * cp;
          const denom = Math.max(viewState.radius * 0.5, camDist + y2);
          const factor = (camDist / denom) * scale;
          return {
            x: cssW / 2 + x1 * factor,
            y: cssH / 2 - z2 * factor,
            depth: y2
          };
        }

        if (plateSize > 0) {
          const half = plateSize / 2;
          const step = plateSize >= 180 ? 30 : Math.max(10, Math.round(plateSize / 6));
          ctx.strokeStyle = "rgba(55, 235, 243, 0.16)";
          ctx.lineWidth = 1;
          for (let v = -half; v <= half + 1e-4; v += step) {
            const a = projectPoint(v, -half, 0);
            const b = projectPoint(v, half, 0);
            ctx.beginPath();
            ctx.moveTo(a.x, a.y);
            ctx.lineTo(b.x, b.y);
            ctx.stroke();

            const c = projectPoint(-half, v, 0);
            const d = projectPoint(half, v, 0);
            ctx.beginPath();
            ctx.moveTo(c.x, c.y);
            ctx.lineTo(d.x, d.y);
            ctx.stroke();
          }
        }

        if (!meshPositions) {
          ctx.restore();
          return;
        }

        const triCount = meshPositions.length / 9;
        const tris = new Array(triCount);
        for (let t = 0; t < triCount; t++) {
          const idx = t * 9;
          const p0 = projectPoint(meshPositions[idx], meshPositions[idx + 1], meshPositions[idx + 2]);
          const p1 = projectPoint(meshPositions[idx + 3], meshPositions[idx + 4], meshPositions[idx + 5]);
          const p2 = projectPoint(meshPositions[idx + 6], meshPositions[idx + 7], meshPositions[idx + 8]);
          const nx = meshNormals[idx];
          const ny = meshNormals[idx + 1];
          const nz = meshNormals[idx + 2];
          const dot = Math.abs(nx * 0.45 - ny * 0.58 + nz * 0.68);
          const shade = clamp(0.42 + dot * 0.52, 0.35, 1.0);
          tris[t] = {
            p0,
            p1,
            p2,
            depth: (p0.depth + p1.depth + p2.depth) / 3,
            color: `rgb(${Math.round(modelColor[0] * 255 * shade)}, ${Math.round(modelColor[1] * 255 * shade)}, ${Math.round(modelColor[2] * 255 * shade)})`
          };
        }

        tris.sort((a, b) => b.depth - a.depth);
        for (let i = 0; i < tris.length; i++) {
          const tr = tris[i];
          ctx.beginPath();
          ctx.moveTo(tr.p0.x, tr.p0.y);
          ctx.lineTo(tr.p1.x, tr.p1.y);
          ctx.lineTo(tr.p2.x, tr.p2.y);
          ctx.closePath();
          if (viewState.wireframe) {
            ctx.strokeStyle = "rgba(55, 235, 243, 0.65)";
            ctx.lineWidth = 0.8;
            ctx.stroke();
          } else {
            ctx.fillStyle = tr.color;
            ctx.fill();
          }
        }

        ctx.restore();
      },
      destroy() {
        meshPositions = null;
        meshNormals = null;
      }
    };
  }

  function createStlViewer(options) {
    const canvas =
      typeof options.canvas === "string"
        ? document.querySelector(options.canvas)
        : options.canvas;

    if (!canvas) {
      throw new Error("StlViewer requires a valid canvas element.");
    }

    const stlUrl = options.stlUrl;
    if (!stlUrl) {
      throw new Error("StlViewer requires an stlUrl option.");
    }

    const buildPlateMm = options.buildPlateMm === undefined ? 180 : options.buildPlateMm;
    const modelColor = options.modelColor || [0.94, 0.96, 0.99];
    const defaults = {
      yaw: options.initialYaw !== undefined ? options.initialYaw : -0.64,
      pitch: options.initialPitch !== undefined ? options.initialPitch : 0.48,
      zoom: options.initialZoom !== undefined ? options.initialZoom : 1.0
    };

    const state = {
      yaw: defaults.yaw,
      pitch: defaults.pitch,
      zoom: defaults.zoom,
      wireframe: false,
      radius: 100,
      centerZ: 45,
      loaded: false
    };

    const backend = createWebGlBackend(canvas, modelColor) || createCanvas2dFallback(canvas, modelColor);
    let destroyed = false;
    let rafId = 0;

    function scheduleRender() {
      if (destroyed || rafId) {
        return;
      }
      rafId = requestAnimationFrame(function () {
        rafId = 0;
        if (!destroyed) {
          backend.render(state);
        }
      });
    }

    // Pointer drag + two-finger pinch zoom
    const pointers = new Map();
    let lastPinchDist = 0;

    function notifyInteraction() {
      if (typeof options.onInteract === "function") {
        options.onInteract(getState());
      }
    }

    function onPointerDown(e) {
      canvas.setPointerCapture(e.pointerId);
      pointers.set(e.pointerId, { x: e.clientX, y: e.clientY });
      if (pointers.size === 2) {
        const pts = Array.from(pointers.values());
        lastPinchDist = Math.hypot(pts[0].x - pts[1].x, pts[0].y - pts[1].y);
      }
    }

    function onPointerMove(e) {
      const prev = pointers.get(e.pointerId);
      if (!prev) {
        return;
      }

      if (pointers.size === 1) {
        const dx = e.clientX - prev.x;
        const dy = e.clientY - prev.y;
        prev.x = e.clientX;
        prev.y = e.clientY;
        state.yaw += dx * 0.01;
        state.pitch = clamp(state.pitch + dy * 0.01, MIN_PITCH, MAX_PITCH);
        notifyInteraction();
        scheduleRender();
      } else if (pointers.size === 2) {
        prev.x = e.clientX;
        prev.y = e.clientY;
        const pts = Array.from(pointers.values());
        const dist = Math.hypot(pts[0].x - pts[1].x, pts[0].y - pts[1].y);
        if (lastPinchDist > 0 && dist > 0) {
          state.zoom = clamp(state.zoom * (dist / lastPinchDist), MIN_ZOOM, MAX_ZOOM);
          notifyInteraction();
          scheduleRender();
        }
        lastPinchDist = dist;
      }
    }

    function onPointerUp(e) {
      pointers.delete(e.pointerId);
      if (pointers.size < 2) {
        lastPinchDist = 0;
      }
      if (canvas.hasPointerCapture && canvas.hasPointerCapture(e.pointerId)) {
        canvas.releasePointerCapture(e.pointerId);
      }
    }

    function onWheel(e) {
      e.preventDefault();
      const factor = e.deltaY < 0 ? 1.1 : 1 / 1.1;
      state.zoom = clamp(state.zoom * factor, MIN_ZOOM, MAX_ZOOM);
      notifyInteraction();
      scheduleRender();
    }

    function onDoubleClick() {
      resetView();
    }

    function onResize() {
      scheduleRender();
    }

    canvas.addEventListener("pointerdown", onPointerDown);
    canvas.addEventListener("pointermove", onPointerMove);
    canvas.addEventListener("pointerup", onPointerUp);
    canvas.addEventListener("pointercancel", onPointerUp);
    canvas.addEventListener("wheel", onWheel, { passive: false });
    canvas.addEventListener("dblclick", onDoubleClick);
    window.addEventListener("resize", onResize);

    function setView(yaw, pitch, zoom) {
      state.yaw = yaw;
      state.pitch = clamp(pitch, MIN_PITCH, MAX_PITCH);
      if (zoom !== undefined) {
        state.zoom = clamp(zoom, MIN_ZOOM, MAX_ZOOM);
      }
      scheduleRender();
    }

    function resetView() {
      state.yaw = defaults.yaw;
      state.pitch = defaults.pitch;
      state.zoom = defaults.zoom;
      scheduleRender();
    }

    function zoomBy(factor) {
      state.zoom = clamp(state.zoom * factor, MIN_ZOOM, MAX_ZOOM);
      scheduleRender();
    }

    function setWireframe(enabled) {
      state.wireframe = Boolean(enabled);
      scheduleRender();
    }

    function getState() {
      return {
        yaw: state.yaw,
        pitch: state.pitch,
        zoom: state.zoom,
        wireframe: state.wireframe,
        renderer: backend.kind,
        loaded: state.loaded
      };
    }

    function destroy() {
      destroyed = true;
      if (rafId) {
        cancelAnimationFrame(rafId);
        rafId = 0;
      }
      canvas.removeEventListener("pointerdown", onPointerDown);
      canvas.removeEventListener("pointermove", onPointerMove);
      canvas.removeEventListener("pointerup", onPointerUp);
      canvas.removeEventListener("pointercancel", onPointerUp);
      canvas.removeEventListener("wheel", onWheel);
      canvas.removeEventListener("dblclick", onDoubleClick);
      window.removeEventListener("resize", onResize);
      backend.destroy();
    }

    // Fetch and parse the real STL file
    fetch(stlUrl)
      .then(function (response) {
        if (!response.ok) {
          throw new Error("HTTP " + response.status + " while loading " + stlUrl);
        }
        return response.arrayBuffer();
      })
      .then(function (buffer) {
        if (destroyed) {
          return;
        }
        const parsed = parseStl(buffer);
        const b = parsed.bounds;
        const cx = (b.minX + b.maxX) / 2;
        const cy = (b.minY + b.maxY) / 2;
        const zShift = b.minZ;

        // Center horizontally and seat base flat at Z = 0
        const centered = new Float32Array(parsed.positions.length);
        for (let i = 0; i < parsed.positions.length; i += 3) {
          centered[i] = parsed.positions[i] - cx;
          centered[i + 1] = parsed.positions[i + 1] - cy;
          centered[i + 2] = parsed.positions[i + 2] - zShift;
        }

        const spanRadius = Math.hypot(b.sizeX, b.sizeY, b.sizeZ) / 2;
        const plateRadius = buildPlateMm ? (buildPlateMm * Math.SQRT2) / 2 : 0;
        state.radius = Math.max(spanRadius, plateRadius * 0.72, 10);
        state.centerZ = b.sizeZ * 0.48;
        state.loaded = true;

        backend.uploadMesh(centered, parsed.normals, buildPlateMm);
        scheduleRender();

        if (typeof options.onLoad === "function") {
          options.onLoad({
            format: parsed.format,
            triangleCount: parsed.triangleCount,
            byteLength: buffer.byteLength,
            renderer: backend.kind,
            bounds: b
          });
        }
      })
      .catch(function (err) {
        if (destroyed) {
          return;
        }
        if (typeof options.onError === "function") {
          options.onError(err);
        }
      });

    return {
      setView,
      resetView,
      zoomBy,
      setWireframe,
      getState,
      destroy
    };
  }

  global.StlViewer = {
    create: createStlViewer,
    parseStl
  };
})(window);
