(function () {
  const TRAFFIC_COLORS = {
    free: '#16a34a',
    moderate: '#eab308',
    heavy: '#f97316',
    severe: '#dc2626',
    closed: '#64748b'
  };

  function formatDurationMinutes(minutes) {
    if (!Number.isFinite(minutes) || minutes < 0) return 'N/A';
    const totalSec = Math.round(minutes * 60);
    const hrs = Math.floor(totalSec / 3600);
    const rem = totalSec % 3600;
    const mins = Math.floor(rem / 60);
    const secs = rem % 60;
    const mm = String(mins).padStart(2, '0');
    if (secs > 0) {
      const ss = String(secs).padStart(2, '0');
      return `${hrs} hr ${mm} min ${ss} sec`;
    }
    return `${hrs} hr ${mm} min`;
  }

  class KhargharMap {
    constructor(svgEl, viewportEl, tooltipEl, callbacks) {
      this.svg = svgEl;
      this.viewport = viewportEl;
      this.tooltip = tooltipEl;
      this.callbacks = callbacks || {};

      this.network = null;
      this.activeRoute = null;
      this.selectedType = null;
      this.selectedId = null;

      this.viewBox = { x: 0, y: 0, w: 1020, h: 620 };
      this.defaultViewBox = { x: 0, y: 0, w: 1020, h: 620 };
      this.isPanning = false;
      this.panMoved = false;
      this.panStart = { clientX: 0, clientY: 0, vx: 0, vy: 0 };

      this.signalState = new Map();
      this.bindPanZoom();
      this.startSignalSimulation();
    }

    bindPanZoom() {
      this.viewport.addEventListener('pointerdown', (e) => {
        if (e.target.closest('[data-interactive="true"]')) return;
        this.isPanning = true;
        this.panMoved = false;
        this.panStart = {
          clientX: e.clientX,
          clientY: e.clientY,
          vx: this.viewBox.x,
          vy: this.viewBox.y
        };
      });

      window.addEventListener('pointermove', (e) => {
        if (!this.isPanning) return;
        const rect = this.viewport.getBoundingClientRect();
        const dx = ((e.clientX - this.panStart.clientX) / Math.max(1, rect.width)) * this.viewBox.w;
        const dy = ((e.clientY - this.panStart.clientY) / Math.max(1, rect.height)) * this.viewBox.h;
        if (Math.abs(dx) > 2 || Math.abs(dy) > 2) this.panMoved = true;
        this.viewBox.x = this.panStart.vx - dx;
        this.viewBox.y = this.panStart.vy - dy;
        this.applyViewBox();
      });

      window.addEventListener('pointerup', () => {
        this.isPanning = false;
      });

      this.viewport.addEventListener('wheel', (e) => {
        e.preventDefault();
        const factor = e.deltaY < 0 ? 0.88 : 1.14;
        this.zoomAt(factor, e.clientX, e.clientY);
      }, { passive: false });
    }

    startSignalSimulation() {
      const cycle = ['green', 'yellow', 'red'];
      setInterval(() => {
        if (!this.network || !this.network.intersections) return;
        for (const node of this.network.intersections) {
          if (!node.hasSignal) continue;
          const cur = this.signalState.get(node.id) || node.initialSignal || 'green';
          const next = cycle[(cycle.indexOf(cur) + 1) % cycle.length];
          this.signalState.set(node.id, next);
        }
        this.updateSignalDots();
      }, 4500);
    }

    updateSignalDots() {
      const dots = this.svg.querySelectorAll('[data-signal-node]');
      const colorMap = { green: '#16a34a', yellow: '#eab308', red: '#dc2626' };
      dots.forEach((el) => {
        const id = Number(el.getAttribute('data-signal-node'));
        const st = this.signalState.get(id) || 'green';
        el.setAttribute('fill', colorMap[st] || '#16a34a');
      });
    }

    applyViewBox() {
      this.svg.setAttribute(
        'viewBox',
        `${this.viewBox.x.toFixed(1)} ${this.viewBox.y.toFixed(1)} ${this.viewBox.w.toFixed(1)} ${this.viewBox.h.toFixed(1)}`
      );
    }

    zoomAt(factor, clientX, clientY) {
      const rect = this.viewport.getBoundingClientRect();
      const relX = clientX !== undefined ? (clientX - rect.left) / Math.max(1, rect.width) : 0.5;
      const relY = clientY !== undefined ? (clientY - rect.top) / Math.max(1, rect.height) : 0.5;

      const newW = Math.min(1800, Math.max(260, this.viewBox.w * factor));
      const newH = Math.min(1200, Math.max(160, this.viewBox.h * factor));
      this.viewBox.x += (this.viewBox.w - newW) * relX;
      this.viewBox.y += (this.viewBox.h - newH) * relY;
      this.viewBox.w = newW;
      this.viewBox.h = newH;
      this.applyViewBox();
    }

    zoomIn() {
      this.zoomAt(0.82);
    }

    zoomOut() {
      this.zoomAt(1.22);
    }

    resetView() {
      this.viewBox = { ...this.defaultViewBox };
      this.applyViewBox();
    }

    fitNetwork() {
      if (!this.network || !this.network.intersections.length) {
        this.resetView();
        return;
      }
      const xs = this.network.intersections.map((n) => n.x);
      const ys = this.network.intersections.map((n) => n.y);
      const minX = Math.min(...xs) - 90;
      const maxX = Math.max(...xs) + 95;
      const minY = Math.min(...ys) - 65;
      const maxY = Math.max(...ys) + 75;
      const w = Math.max(300, maxX - minX);
      const h = Math.max(220, maxY - minY);
      const aspect = 1020 / 620;
      let finalW = w;
      let finalH = h;
      if (w / h > aspect) {
        finalH = w / aspect;
      } else {
        finalW = h * aspect;
      }
      this.viewBox = {
        x: minX - (finalW - w) / 2,
        y: minY - (finalH - h) / 2,
        w: finalW,
        h: finalH
      };
      this.applyViewBox();
    }

    setData(network) {
      this.network = network;
      if (network && network.intersections) {
        for (const n of network.intersections) {
          if (!this.signalState.has(n.id)) {
            this.signalState.set(n.id, n.initialSignal || 'green');
          }
        }
      }
      this.render();
    }

    setRoute(routeResult) {
      this.activeRoute = routeResult;
      this.render();
    }

    setSelection(type, id) {
      this.selectedType = type;
      this.selectedId = id;
      this.render();
    }

    showTooltip(html, evt) {
      const rect = this.viewport.getBoundingClientRect();
      this.tooltip.innerHTML = html;
      this.tooltip.style.display = 'block';
      const x = Math.min(rect.width - 220, Math.max(8, evt.clientX - rect.left + 12));
      const y = Math.min(rect.height - 90, Math.max(8, evt.clientY - rect.top + 12));
      this.tooltip.style.left = `${x}px`;
      this.tooltip.style.top = `${y}px`;
    }

    hideTooltip() {
      this.tooltip.style.display = 'none';
    }

    render() {
      if (!this.network) return;
      const svg = this.svg;
      svg.innerHTML = '';

      const ns = 'http://www.w3.org/2000/svg';
      const el = (tag, attrs = {}, text = null) => {
        const node = document.createElementNS(ns, tag);
        for (const [k, v] of Object.entries(attrs)) {
          node.setAttribute(k, String(v));
        }
        if (text !== null) node.textContent = text;
        return node;
      };

      // Defs: arrow markers
      const defs = el('defs');
      const addMarker = (id, color) => {
        const m = el('marker', {
          id,
          viewBox: '0 0 10 10',
          refX: '9',
          refY: '5',
          markerUnits: 'userSpaceOnUse',
          markerWidth: '11',
          markerHeight: '11',
          orient: 'auto-start-reverse'
        });
        m.appendChild(el('path', { d: 'M 0 1.5 L 9 5 L 0 8.5 z', fill: color }));
        defs.appendChild(m);
      };
      addMarker('arrow-free', TRAFFIC_COLORS.free);
      addMarker('arrow-moderate', TRAFFIC_COLORS.moderate);
      addMarker('arrow-heavy', TRAFFIC_COLORS.heavy);
      addMarker('arrow-severe', TRAFFIC_COLORS.severe);
      addMarker('arrow-closed', TRAFFIC_COLORS.closed);
      addMarker('arrow-route', '#022225');
      svg.appendChild(defs);

      // Schematic geographic background layers
      const bgLayer = el('g', { id: 'layer-bg' });
      // Subtle grid
      for (let gx = 40; gx < 1020; gx += 80) {
        bgLayer.appendChild(el('line', {
          x1: gx, y1: 0, x2: gx, y2: 620, stroke: '#daf5e4', 'stroke-width': 1
        }));
      }
      for (let gy = 40; gy < 620; gy += 80) {
        bgLayer.appendChild(el('line', {
          x1: 0, y1: gy, x2: 1020, y2: gy, stroke: '#daf5e4', 'stroke-width': 1
        }));
      }

      // Thane / Panvel Creek water contour on W/SW
      bgLayer.appendChild(el('path', {
        d: 'M 0 0 L 58 0 Q 72 150 52 290 Q 100 440 165 565 L 360 620 L 0 620 Z',
        fill: '#d8f6fb',
        opacity: 0.65
      }));
      bgLayer.appendChild(el('text', {
        x: 24, y: 475, fill: '#238689', 'font-size': 11, 'font-weight': 700,
        transform: 'rotate(-70 24 475)', opacity: 0.7
      }, 'THANE / PANVEL CREEK'));

      // Kharghar Hills contour (NE)
      bgLayer.appendChild(el('ellipse', {
        cx: 600, cy: 95, rx: 115, ry: 52,
        fill: '#CAFFDE', opacity: 0.55, stroke: '#8fd4b0', 'stroke-dasharray': '4 4'
      }));
      bgLayer.appendChild(el('text', {
        x: 600, y: 65, 'text-anchor': 'middle', fill: '#238689', 'font-size': 10.5, 'font-weight': 700
      }, 'KHARGHAR HILLS & CENTRAL PARK ZONE'));

      // Compass & Simulated Note
      const compass = el('g', { transform: 'translate(965, 52)' });
      compass.appendChild(el('circle', { cx: 0, cy: 0, r: 22, fill: '#ffffff', stroke: '#238689', 'stroke-width': 1.4 }));
      compass.appendChild(el('path', { d: 'M 0 -15 L 5 3 L 0 0 L -5 3 Z', fill: '#022225' }));
      compass.appendChild(el('text', { x: 0, y: 15, 'text-anchor': 'middle', fill: '#238689', 'font-size': 9, 'font-weight': 800 }, 'N'));
      bgLayer.appendChild(compass);

      bgLayer.appendChild(el('text', {
        x: 520, y: 605, 'text-anchor': 'middle', fill: '#456669', 'font-size': 11, 'font-weight': 600
      }, 'NAVI MUMBAI / KHARGHAR SCHEMATIC GRAPH MODEL • LEFT-HAND TRAFFIC • WEIGHTS IN MINUTES'));
      svg.appendChild(bgLayer);

      const nodeMap = new Map();
      for (const n of this.network.intersections) {
        nodeMap.set(n.id, n);
      }

      // Build active route road set & directed segments
      const routeRoadSet = new Set();
      const routeSegmentDir = new Map();
      if (this.activeRoute && this.activeRoute.reachable && Array.isArray(this.activeRoute.segments)) {
        for (const seg of this.activeRoute.segments) {
          routeRoadSet.add(seg.roadId);
          routeSegmentDir.set(seg.roadId, { fromId: seg.fromId, toId: seg.toId });
        }
      }

      // Group roads between same pair of nodes for offset curvature
      const pairBuckets = new Map();
      for (const r of this.network.roads) {
        const a = Math.min(r.u, r.v);
        const b = Math.max(r.u, r.v);
        const key = `${a}-${b}`;
        if (!pairBuckets.has(key)) pairBuckets.set(key, []);
        pairBuckets.get(key).push(r);
      }

      const roadLayer = el('g', { id: 'layer-roads' });
      const labelLayer = el('g', { id: 'layer-labels' });

      for (const r of this.network.roads) {
        const nu = nodeMap.get(r.u);
        const nv = nodeMap.get(r.v);
        if (!nu || !nv) continue;

        const key = `${Math.min(r.u, r.v)}-${Math.max(r.u, r.v)}`;
        const siblings = pairBuckets.get(key) || [r];
        const idxInPair = siblings.findIndex((x) => x.id === r.id);
        const count = siblings.length;

        const dx = nv.x - nu.x;
        const dy = nv.y - nu.y;
        const len = Math.max(1, Math.hypot(dx, dy));
        const ux = dx / len;
        const uy = dy / len;
        const nx = -uy;
        const ny = ux;

        // Trim endpoints slightly from node radius
        const trim = 18;
        const sx = nu.x + ux * trim;
        const sy = nu.y + uy * trim;
        const ex = nv.x - ux * trim;
        const ey = nv.y - uy * trim;

        let offset = 0;
        if (count > 1) {
          const step = 22;
          offset = (idxInPair - (count - 1) / 2) * step;
          // Ensure consistent side regardless of u/v ordering
          if (r.u > r.v) offset = -offset;
        } else if (r.directed) {
          // Slight Indian left-hand offset hint on standalone one-way roads
          offset = 0;
        }

        const mx = (sx + ex) / 2 + nx * offset;
        const my = (sy + ey) / 2 + ny * offset;
        const pathD = Math.abs(offset) < 0.5
          ? `M ${sx.toFixed(1)} ${sy.toFixed(1)} L ${ex.toFixed(1)} ${ey.toFixed(1)}`
          : `M ${sx.toFixed(1)} ${sy.toFixed(1)} Q ${mx.toFixed(1)} ${my.toFixed(1)} ${ex.toFixed(1)} ${ey.toFixed(1)}`;

        // Curve midpoint for label placement (t=0.5 on quadratic Bezier)
        const lx = Math.abs(offset) < 0.5 ? (sx + ex) / 2 : 0.25 * sx + 0.5 * mx + 0.25 * ex;
        const ly = Math.abs(offset) < 0.5 ? (sy + ey) / 2 : 0.25 * sy + 0.5 * my + 0.25 * ey;

        const isRoute = routeRoadSet.has(r.id);
        const isSelected = this.selectedType === 'road' && this.selectedId === r.id;
        const cong = r.isClosed ? 'closed' : (r.congestion || 'free');
        const strokeColor = isRoute ? '#25C5E9' : (TRAFFIC_COLORS[cong] || TRAFFIC_COLORS.free);
        const strokeWidth = isRoute ? 6.5 : (r.roadType === 'highway' ? 5.0 : (r.roadType === 'main' ? 3.8 : 2.8));

        // Halo for selected route or inspected road
        if (isRoute || isSelected) {
          roadLayer.appendChild(el('path', {
            d: pathD,
            fill: 'none',
            stroke: isSelected ? '#022225' : '#ffffff',
            'stroke-width': strokeWidth + 4.5,
            'stroke-linecap': 'round',
            opacity: 0.9
          }));
        }

        const roadAttrs = {
          d: pathD,
          fill: 'none',
          stroke: strokeColor,
          'stroke-width': strokeWidth,
          'stroke-linecap': 'round',
          'data-interactive': 'true',
          style: 'cursor:pointer;'
        };
        if (r.isClosed) {
          roadAttrs['stroke-dasharray'] = '7 6';
        }
        if (r.directed && !r.isClosed) {
          roadAttrs['marker-end'] = isRoute ? 'url(#arrow-route)' : `url(#arrow-${cong})`;
        } else if (isRoute) {
          const dir = routeSegmentDir.get(r.id);
          if (dir && dir.fromId === r.v) {
            roadAttrs['marker-start'] = 'url(#arrow-route)';
          } else {
            roadAttrs['marker-end'] = 'url(#arrow-route)';
          }
        }
        roadLayer.appendChild(el('path', roadAttrs));

        // Invisible wide hit target for easy clicking
        const hitPath = el('path', {
          d: pathD,
          fill: 'none',
          stroke: 'transparent',
          'stroke-width': 16,
          'data-interactive': 'true',
          style: 'cursor:pointer;'
        });
        hitPath.addEventListener('click', (e) => {
          e.stopPropagation();
          this.setSelection('road', r.id);
          if (this.callbacks.onSelectRoad) this.callbacks.onSelectRoad(r);
        });
        hitPath.addEventListener('mousemove', (e) => {
          const dirLabel = r.directed ? 'One-Way' : 'Two-Way';
          const status = r.isClosed ? 'CLOSED' : cong.toUpperCase();
          this.showTooltip(
            `<strong>${r.name}</strong><br/>` +
            `${nu.shortName} ${r.directed ? '&rarr;' : '&harr;'} ${nv.shortName}<br/>` +
            `Travel Time: <strong>${formatDurationMinutes(r.travelTime)}</strong><br/>` +
            `Type: ${r.roadType} (${dirLabel}) • Status: ${status}`,
            e
          );
        });
        hitPath.addEventListener('mouseleave', () => this.hideTooltip());
        roadLayer.appendChild(hitPath);

        // Travel-time pill label
        const labelText = r.isClosed ? 'CLOSED' : formatDurationMinutes(r.travelTime);
        const pillW = Math.max(46, labelText.length * 4.2 + 8);
        const pill = el('g', {
          transform: `translate(${lx.toFixed(1)}, ${ly.toFixed(1)})`,
          'data-interactive': 'true',
          style: 'cursor:pointer;'
        });
        pill.appendChild(el('rect', {
          x: -pillW / 2,
          y: -7.5,
          width: pillW,
          height: 15,
          rx: 4,
          fill: isRoute ? '#022225' : (r.isClosed ? '#e2e8f0' : '#ffffff'),
          stroke: isRoute ? '#25C5E9' : strokeColor,
          'stroke-width': isRoute ? 1.4 : 0.9
        }));
        pill.appendChild(el('text', {
          x: 0,
          y: 2.6,
          'text-anchor': 'middle',
          fill: isRoute ? '#F2FFF6' : '#022225',
          'font-size': 7.3,
          'font-weight': 700
        }, labelText));
        pill.addEventListener('click', (e) => {
          e.stopPropagation();
          this.setSelection('road', r.id);
          if (this.callbacks.onSelectRoad) this.callbacks.onSelectRoad(r);
        });
        labelLayer.appendChild(pill);
      }

      svg.appendChild(roadLayer);
      svg.appendChild(labelLayer);

      // Route endpoints set
      const routeNodeSet = new Set(
        this.activeRoute && this.activeRoute.reachable ? this.activeRoute.pathIds : []
      );
      const srcId = this.activeRoute ? this.activeRoute.sourceId : null;
      const dstId = this.activeRoute ? this.activeRoute.destinationId : null;

      // Intersection nodes
      const nodeLayer = el('g', { id: 'layer-nodes' });
      for (const n of this.network.intersections) {
        const isOnRoute = routeNodeSet.has(n.id);
        const isSrc = n.id === srcId && this.activeRoute && this.activeRoute.reachable;
        const isDst = n.id === dstId && this.activeRoute && this.activeRoute.reachable;
        const isSelected = this.selectedType === 'intersection' && this.selectedId === n.id;

        const g = el('g', {
          transform: `translate(${n.x}, ${n.y})`,
          'data-interactive': 'true',
          style: 'cursor:pointer;'
        });

        if (isSelected || isSrc || isDst) {
          g.appendChild(el('circle', {
            cx: 0, cy: 0, r: 19,
            fill: 'none',
            stroke: isSrc ? '#16a34a' : (isDst ? '#dc2626' : '#022225'),
            'stroke-width': 2.5,
            'stroke-dasharray': isSelected ? '3 2' : 'none'
          }));
        }

        const fillColor = isOnRoute ? '#25C5E9' : (n.type === 'flyover_hub' ? '#238689' : '#022225');
        const textColor = isOnRoute ? '#022225' : '#F2FFF6';

        g.appendChild(el('circle', {
          cx: 0, cy: 0, r: 13.5,
          fill: fillColor,
          stroke: '#ffffff',
          'stroke-width': 2.2
        }));
        g.appendChild(el('text', {
          x: 0, y: 4,
          'text-anchor': 'middle',
          fill: textColor,
          'font-size': 10.5,
          'font-weight': 800
        }, String(n.id)));

        // Simulated traffic signal light indicator
        if (n.hasSignal) {
          const st = this.signalState.get(n.id) || n.initialSignal || 'green';
          const colorMap = { green: '#16a34a', yellow: '#eab308', red: '#dc2626' };
          g.appendChild(el('circle', {
            cx: 12, cy: -11, r: 4.3,
            fill: colorMap[st] || '#16a34a',
            stroke: '#ffffff',
            'stroke-width': 1.2,
            'data-signal-node': n.id
          }));
        }

        // Intersection Name Pill below node
        const nameText = n.shortName || n.name;
        const nameW = Math.max(58, nameText.length * 6.0 + 10);
        g.appendChild(el('rect', {
          x: -nameW / 2, y: 17, width: nameW, height: 16, rx: 4,
          fill: isOnRoute ? '#CAFFDE' : 'rgba(255,255,255,0.92)',
          stroke: isOnRoute ? '#238689' : '#bde8ce',
          'stroke-width': 1
        }));
        g.appendChild(el('text', {
          x: 0, y: 28,
          'text-anchor': 'middle',
          fill: '#022225',
          'font-size': 9.8,
          'font-weight': 700
        }, nameText));

        g.addEventListener('click', (e) => {
          e.stopPropagation();
          this.setSelection('intersection', n.id);
          if (this.callbacks.onSelectIntersection) this.callbacks.onSelectIntersection(n);
        });
        g.addEventListener('mousemove', (e) => {
          const sig = n.hasSignal ? (this.signalState.get(n.id) || n.initialSignal) : 'Unsignalized';
          this.showTooltip(
            `<strong>[${n.id}] ${n.name}</strong><br/>` +
            `Zone: ${n.zone} • Type: ${n.type}<br/>` +
            `Simulated Signal: ${String(sig).toUpperCase()}`,
            e
          );
        });
        g.addEventListener('mouseleave', () => this.hideTooltip());

        nodeLayer.appendChild(g);
      }

      svg.appendChild(nodeLayer);
      this.applyViewBox();
    }
  }

  window.KhargharMap = KhargharMap;
  window.formatDurationMinutes = formatDurationMinutes;
})();
