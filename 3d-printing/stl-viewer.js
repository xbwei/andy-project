/**
 * Simple, reusable 3D STL viewer (zero external dependencies).
 * Loads a binary or ASCII .stl file and supports drag rotation, wheel/pinch/button zoom, and reset.
 */
(function (global) {
  "use strict";

  const MIN_ZOOM = 0.5;
  const MAX_ZOOM = 3.5;
  const MIN_PITCH = -1.35;
  const MAX_PITCH = 1.5;

  function clamp(v, lo, hi) {
    return Math.max(lo, Math.min(hi, v));
  }

  function faceNormal(ax, ay, az, bx, by, bz, cx, cy, cz) {
    const ux = bx - ax, uy = by - ay, uz = bz - az;
    const vx = cx - ax, vy = cy - ay, vz = cz - az;
    const nx = uy * vz - uz * vy;
    const ny = uz * vx - ux * vz;
    const nz = ux * vy - uy * vx;
    const len = Math.hypot(nx, ny, nz) || 1;
    return [nx / len, ny / len, nz / len];
  }

  function parseStl(buffer) {
    const view = new DataView(buffer);
    const isBinary =
      buffer.byteLength >= 84 &&
      view.getUint32(80, true) > 0 &&
      84 + view.getUint32(80, true) * 50 === buffer.byteLength;

    let positions;
    let triangleCount;

    if (isBinary) {
      triangleCount = view.getUint32(80, true);
      positions = new Float32Array(triangleCount * 9);
      let off = 84;
      for (let t = 0; t < triangleCount; t++) {
        off += 12; // skip stored normal
        const p = t * 9;
        for (let i = 0; i < 9; i++) {
          positions[p + i] = view.getFloat32(off + i * 4, true);
        }
        off += 38; // 36 bytes vertices + 2 bytes attribute count
      }
    } else {
      const text = new TextDecoder("utf-8").decode(buffer);
      const re = /vertex\s+([+-]?\d*\.?\d+(?:[eE][+-]?\d+)?)\s+([+-]?\d*\.?\d+(?:[eE][+-]?\d+)?)\s+([+-]?\d*\.?\d+(?:[eE][+-]?\d+)?)/g;
      const raw = [];
      let m;
      while ((m = re.exec(text)) !== null) {
        raw.push(parseFloat(m[1]), parseFloat(m[2]), parseFloat(m[3]));
      }
      triangleCount = Math.floor(raw.length / 9);
      positions = new Float32Array(raw.slice(0, triangleCount * 9));
    }

    if (triangleCount === 0) {
      throw new Error("STL file contains no triangles.");
    }

    const normals = new Float32Array(triangleCount * 9);
    let minX = Infinity, minY = Infinity, minZ = Infinity;
    let maxX = -Infinity, maxY = -Infinity, maxZ = -Infinity;

    for (let t = 0; t < triangleCount; t++) {
      const p = t * 9;
      const n = faceNormal(
        positions[p], positions[p + 1], positions[p + 2],
        positions[p + 3], positions[p + 4], positions[p + 5],
        positions[p + 6], positions[p + 7], positions[p + 8]
      );
      for (let v = 0; v < 3; v++) {
        const i = p + v * 3;
        normals[i] = n[0];
        normals[i + 1] = n[1];
        normals[i + 2] = n[2];
        if (positions[i] < minX) minX = positions[i];
        if (positions[i] > maxX) maxX = positions[i];
        if (positions[i + 1] < minY) minY = positions[i + 1];
        if (positions[i + 1] > maxY) maxY = positions[i + 1];
        if (positions[i + 2] < minZ) minZ = positions[i + 2];
        if (positions[i + 2] > maxZ) maxZ = positions[i + 2];
      }
    }

    // Center model around origin
    const cx = (minX + maxX) / 2;
    const cy = (minY + maxY) / 2;
    const cz = (minZ + maxZ) / 2;
    for (let i = 0; i < positions.length; i += 3) {
      positions[i] -= cx;
      positions[i + 1] -= cy;
      positions[i + 2] -= cz;
    }

    return {
      triangleCount,
      positions,
      normals,
      sizeX: maxX - minX,
      sizeY: maxY - minY,
      sizeZ: maxZ - minZ
    };
  }

  function mat4Mul(a, b) {
    const o = new Float32Array(16);
    for (let c = 0; c < 4; c++) {
      for (let r = 0; r < 4; r++) {
        o[c * 4 + r] =
          a[r] * b[c * 4] + a[4 + r] * b[c * 4 + 1] +
          a[8 + r] * b[c * 4 + 2] + a[12 + r] * b[c * 4 + 3];
      }
    }
    return o;
  }

  function mat4Perspective(fov, aspect, near, far) {
    const f = 1 / Math.tan(fov / 2);
    const nf = 1 / (near - far);
    const o = new Float32Array(16);
    o[0] = f / aspect;
    o[5] = f;
    o[10] = (far + near) * nf;
    o[11] = -1;
    o[14] = 2 * far * near * nf;
    return o;
  }

  function mat4LookAt(eye, up) {
    let zx = eye[0], zy = eye[1], zz = eye[2];
    const zl = Math.hypot(zx, zy, zz) || 1;
    zx /= zl; zy /= zl; zz /= zl;

    let xx = up[1] * zz - up[2] * zy;
    let xy = up[2] * zx - up[0] * zz;
    let xz = up[0] * zy - up[1] * zx;
    const xl = Math.hypot(xx, xy, xz) || 1;
    xx /= xl; xy /= xl; xz /= xl;

    const yx = zy * xz - zz * xy;
    const yy = zz * xx - zx * xz;
    const yz = zx * xy - zy * xx;

    const o = new Float32Array(16);
    o[0] = xx; o[1] = yx; o[2] = zx;
    o[4] = xy; o[5] = yy; o[6] = zy;
    o[8] = xz; o[9] = yz; o[10] = zz;
    o[12] = -(xx * eye[0] + xy * eye[1] + xz * eye[2]);
    o[13] = -(yx * eye[0] + yy * eye[1] + yz * eye[2]);
    o[14] = -(zx * eye[0] + zy * eye[1] + zz * eye[2]);
    o[15] = 1;
    return o;
  }

  function createWebGlRenderer(canvas, color) {
    const gl = canvas.getContext("webgl", { antialias: true, alpha: true }) ||
      canvas.getContext("experimental-webgl", { antialias: true, alpha: true });
    if (!gl) return null;

    function compile(type, src) {
      const s = gl.createShader(type);
      gl.shaderSource(s, src);
      gl.compileShader(s);
      if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) {
        throw new Error(gl.getShaderInfoLog(s));
      }
      return s;
    }

    const vs = compile(gl.VERTEX_SHADER, `
      attribute vec3 aPos;
      attribute vec3 aNorm;
      uniform mat4 uMvp;
      varying vec3 vNorm;
      void main() {
        vNorm = aNorm;
        gl_Position = uMvp * vec4(aPos, 1.0);
      }
    `);
    const fs = compile(gl.FRAGMENT_SHADER, `
      precision mediump float;
      uniform vec3 uColor;
      varying vec3 vNorm;
      void main() {
        vec3 n = normalize(vNorm);
        vec3 key = normalize(vec3(0.5, -0.7, 0.8));
        vec3 fill = normalize(vec3(-0.6, 0.5, 0.4));
        float lit = 0.36 + 0.44 * max(dot(n, key), 0.0)
                  + 0.18 * max(dot(n, fill), 0.0)
                  + 0.16 * max(dot(-n, key), 0.0);
        gl_FragColor = vec4(clamp(uColor * lit, 0.0, 1.0), 1.0);
      }
    `);

    const prog = gl.createProgram();
    gl.attachShader(prog, vs);
    gl.attachShader(prog, fs);
    gl.linkProgram(prog);
    gl.deleteShader(vs);
    gl.deleteShader(fs);
    if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) {
      throw new Error(gl.getProgramInfoLog(prog));
    }

    const locPos = gl.getAttribLocation(prog, "aPos");
    const locNorm = gl.getAttribLocation(prog, "aNorm");
    const locMvp = gl.getUniformLocation(prog, "uMvp");
    const locColor = gl.getUniformLocation(prog, "uColor");

    let posBuf = null;
    let normBuf = null;
    let vertexCount = 0;

    return {
      upload(positions, normals) {
        posBuf = gl.createBuffer();
        gl.bindBuffer(gl.ARRAY_BUFFER, posBuf);
        gl.bufferData(gl.ARRAY_BUFFER, positions, gl.STATIC_DRAW);

        normBuf = gl.createBuffer();
        gl.bindBuffer(gl.ARRAY_BUFFER, normBuf);
        gl.bufferData(gl.ARRAY_BUFFER, normals, gl.STATIC_DRAW);
        vertexCount = positions.length / 3;
      },
      render(state) {
        const dpr = window.devicePixelRatio || 1;
        const rect = canvas.getBoundingClientRect();
        const w = Math.max(240, Math.round(rect.width * dpr));
        const h = Math.max(200, Math.round(rect.height * dpr));
        if (canvas.width !== w || canvas.height !== h) {
          canvas.width = w;
          canvas.height = h;
        }
        gl.viewport(0, 0, w, h);
        gl.clearColor(0, 0, 0, 0);
        gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
        if (!vertexCount) return;

        gl.enable(gl.DEPTH_TEST);
        gl.useProgram(prog);

        const dist = (state.radius * 3.1) / state.zoom;
        const cp = Math.cos(state.pitch);
        const eye = [
          dist * cp * Math.sin(state.yaw),
          -dist * cp * Math.cos(state.yaw),
          dist * Math.sin(state.pitch)
        ];
        const proj = mat4Perspective((38 * Math.PI) / 180, w / h, Math.max(0.5, dist * 0.02), dist * 10);
        const mvp = mat4Mul(proj, mat4LookAt(eye, [0, 0, 1]));

        gl.uniformMatrix4fv(locMvp, false, mvp);
        gl.uniform3f(locColor, color[0], color[1], color[2]);

        gl.bindBuffer(gl.ARRAY_BUFFER, posBuf);
        gl.enableVertexAttribArray(locPos);
        gl.vertexAttribPointer(locPos, 3, gl.FLOAT, false, 0, 0);

        gl.bindBuffer(gl.ARRAY_BUFFER, normBuf);
        gl.enableVertexAttribArray(locNorm);
        gl.vertexAttribPointer(locNorm, 3, gl.FLOAT, false, 0, 0);

        gl.drawArrays(gl.TRIANGLES, 0, vertexCount);
      },
      destroy() {
        if (posBuf) gl.deleteBuffer(posBuf);
        if (normBuf) gl.deleteBuffer(normBuf);
        gl.deleteProgram(prog);
      }
    };
  }

  function createCanvas2dRenderer(canvas, color) {
    const ctx = canvas.getContext("2d");
    let pos = null;
    let norm = null;

    return {
      upload(positions, normals) {
        pos = positions;
        norm = normals;
      },
      render(state) {
        const dpr = window.devicePixelRatio || 1;
        const rect = canvas.getBoundingClientRect();
        const cssW = Math.max(240, Math.round(rect.width));
        const cssH = Math.max(200, Math.round(rect.height));
        const tw = Math.round(cssW * dpr);
        const th = Math.round(cssH * dpr);
        if (canvas.width !== tw || canvas.height !== th) {
          canvas.width = tw;
          canvas.height = th;
        }
        ctx.save();
        ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
        ctx.clearRect(0, 0, cssW, cssH);
        if (!pos) {
          ctx.restore();
          return;
        }

        const cy = Math.cos(state.yaw), sy = Math.sin(state.yaw);
        const cp = Math.cos(state.pitch), sp = Math.sin(state.pitch);
        const camDist = state.radius * 4.2;
        const scale = (Math.min(cssW, cssH) * 0.72 * state.zoom) / (state.radius * 2);

        function proj(x, y, z) {
          const x1 = x * cy - y * sy;
          const y1 = x * sy + y * cy;
          const y2 = y1 * cp - z * sp;
          const z2 = y1 * sp + z * cp;
          const f = (camDist / Math.max(state.radius * 0.5, camDist + y2)) * scale;
          return { x: cssW / 2 + x1 * f, y: cssH / 2 - z2 * f, d: y2 };
        }

        const n = pos.length / 9;
        const tris = new Array(n);
        for (let t = 0; t < n; t++) {
          const i = t * 9;
          const p0 = proj(pos[i], pos[i + 1], pos[i + 2]);
          const p1 = proj(pos[i + 3], pos[i + 4], pos[i + 5]);
          const p2 = proj(pos[i + 6], pos[i + 7], pos[i + 8]);
          const shade = clamp(0.42 + Math.abs(norm[i] * 0.45 - norm[i + 1] * 0.6 + norm[i + 2] * 0.66) * 0.52, 0.35, 1);
          tris[t] = {
            p0, p1, p2,
            d: (p0.d + p1.d + p2.d) / 3,
            c: `rgb(${Math.round(color[0] * 255 * shade)},${Math.round(color[1] * 255 * shade)},${Math.round(color[2] * 255 * shade)})`
          };
        }
        tris.sort((a, b) => b.d - a.d);
        for (let i = 0; i < tris.length; i++) {
          const tr = tris[i];
          ctx.beginPath();
          ctx.moveTo(tr.p0.x, tr.p0.y);
          ctx.lineTo(tr.p1.x, tr.p1.y);
          ctx.lineTo(tr.p2.x, tr.p2.y);
          ctx.closePath();
          ctx.fillStyle = tr.c;
          ctx.fill();
        }
        ctx.restore();
      },
      destroy() {
        pos = null;
        norm = null;
      }
    };
  }

  function createStlViewer(options) {
    const canvas = typeof options.canvas === "string"
      ? document.querySelector(options.canvas)
      : options.canvas;
    if (!canvas) throw new Error("StlViewer requires a canvas element.");
    if (!options.stlUrl) throw new Error("StlViewer requires an stlUrl.");

    const color = options.modelColor || [0.94, 0.96, 0.99];
    const defaults = {
      yaw: options.initialYaw !== undefined ? options.initialYaw : -0.62,
      pitch: options.initialPitch !== undefined ? options.initialPitch : 0.45,
      zoom: options.initialZoom !== undefined ? options.initialZoom : 1.0
    };
    const state = {
      yaw: defaults.yaw,
      pitch: defaults.pitch,
      zoom: defaults.zoom,
      radius: 100
    };

    const renderer = createWebGlRenderer(canvas, color) || createCanvas2dRenderer(canvas, color);
    const pointers = new Map();
    let pinchDist = 0;
    let rafId = 0;
    let destroyed = false;

    function draw() {
      if (destroyed || rafId) return;
      rafId = requestAnimationFrame(function () {
        rafId = 0;
        if (!destroyed) renderer.render(state);
      });
    }

    function onPointerDown(e) {
      canvas.setPointerCapture(e.pointerId);
      pointers.set(e.pointerId, { x: e.clientX, y: e.clientY });
      if (pointers.size === 2) {
        const pts = Array.from(pointers.values());
        pinchDist = Math.hypot(pts[0].x - pts[1].x, pts[0].y - pts[1].y);
      }
    }

    function onPointerMove(e) {
      const prev = pointers.get(e.pointerId);
      if (!prev) return;
      if (pointers.size === 1) {
        state.yaw += (e.clientX - prev.x) * 0.01;
        state.pitch = clamp(state.pitch + (e.clientY - prev.y) * 0.01, MIN_PITCH, MAX_PITCH);
        prev.x = e.clientX;
        prev.y = e.clientY;
        draw();
      } else if (pointers.size === 2) {
        prev.x = e.clientX;
        prev.y = e.clientY;
        const pts = Array.from(pointers.values());
        const d = Math.hypot(pts[0].x - pts[1].x, pts[0].y - pts[1].y);
        if (pinchDist > 0 && d > 0) {
          state.zoom = clamp(state.zoom * (d / pinchDist), MIN_ZOOM, MAX_ZOOM);
          draw();
        }
        pinchDist = d;
      }
    }

    function onPointerUp(e) {
      pointers.delete(e.pointerId);
      if (pointers.size < 2) pinchDist = 0;
      if (canvas.hasPointerCapture && canvas.hasPointerCapture(e.pointerId)) {
        canvas.releasePointerCapture(e.pointerId);
      }
    }

    function onWheel(e) {
      e.preventDefault();
      state.zoom = clamp(state.zoom * (e.deltaY < 0 ? 1.1 : 1 / 1.1), MIN_ZOOM, MAX_ZOOM);
      draw();
    }

    function resetView() {
      state.yaw = defaults.yaw;
      state.pitch = defaults.pitch;
      state.zoom = defaults.zoom;
      draw();
    }

    function zoomBy(factor) {
      state.zoom = clamp(state.zoom * factor, MIN_ZOOM, MAX_ZOOM);
      draw();
    }

    canvas.addEventListener("pointerdown", onPointerDown);
    canvas.addEventListener("pointermove", onPointerMove);
    canvas.addEventListener("pointerup", onPointerUp);
    canvas.addEventListener("pointercancel", onPointerUp);
    canvas.addEventListener("wheel", onWheel, { passive: false });
    canvas.addEventListener("dblclick", resetView);
    window.addEventListener("resize", draw);

    fetch(options.stlUrl)
      .then(function (res) {
        if (!res.ok) throw new Error("HTTP " + res.status);
        return res.arrayBuffer();
      })
      .then(function (buf) {
        if (destroyed) return;
        const mesh = parseStl(buf);
        state.radius = Math.max(Math.hypot(mesh.sizeX, mesh.sizeY, mesh.sizeZ) / 2, 10);
        renderer.upload(mesh.positions, mesh.normals);
        draw();
        if (typeof options.onLoad === "function") options.onLoad(mesh);
      })
      .catch(function (err) {
        if (!destroyed && typeof options.onError === "function") options.onError(err);
      });

    return {
      zoomBy,
      resetView,
      destroy: function () {
        destroyed = true;
        if (rafId) cancelAnimationFrame(rafId);
        canvas.removeEventListener("pointerdown", onPointerDown);
        canvas.removeEventListener("pointermove", onPointerMove);
        canvas.removeEventListener("pointerup", onPointerUp);
        canvas.removeEventListener("pointercancel", onPointerUp);
        canvas.removeEventListener("wheel", onWheel);
        canvas.removeEventListener("dblclick", resetView);
        window.removeEventListener("resize", draw);
        renderer.destroy();
      }
    };
  }

  global.StlViewer = { create: createStlViewer };
})(window);
