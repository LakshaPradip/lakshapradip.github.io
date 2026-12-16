/* =====================================================================
   space.js  (the night landscape behind the sidebar)
   =====================================================================
   Draws a starry sky with the Milky Way sweeping over layered hills and
   a pine treeline, a warm glow along the horizon, a small campfire on
   the nearest hill with sparks drifting up, and now and then a
   shooting star. It appears behind the sidebar on every page.

   It is purely decorative, so you never need to edit this file.
   * Colours come from style.css: --space (the sky), --background (the
     nearest hill), --accent (the campfire and horizon glow) and
     --starlight (stars and Milky Way).
   * To remove the scene from every page: delete space.js, or set
     every option below to false. (The sidebar itself is made by
     sidebar.js.)
   * Visitors who switched on "reduce motion" in their computer's
     settings see a still picture.
   ===================================================================== */
{
  // You MAY change these if you are curious.
  const SETTINGS = {
    stars: 1,               // how many stars (0.5 = half, 2 = double)
    milkyWay: true,         // the soft band of the Milky Way (true or false)
    trees: true,            // pine trees along the hills
    campfire: true,         // the little campfire with sparks
    campfirePosition: 0.8,  // where the fire sits, from 0 (left) to 1 (right)
    shootingStars: true,
    shootingStarEvery: 9,   // average seconds between shooting stars
    seed: 7                 // change to get differently shaped hills and trees
  };

  const canvas = document.querySelector('canvas.space');      // made by sidebar.js
  const intro  = canvas && canvas.parentElement;

  if (intro && canvas && canvas.getContext) {
    const ctx = canvas.getContext('2d');
    const backdrop = document.createElement('canvas');       // everything that doesn't move
    const still = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    let W = 0, H = 0, dpr = 1, colours, ridges, fire;
    let twinklers = [], sparks = [], shooting = null;
    let onScreen = true, last = 0, nextShooting = 4;

    // ---- small helpers ----------------------------------------------
    const seeded = (seed) => () => {                          // repeatable random numbers
      seed = (seed + 0x6D2B79F5) | 0;
      let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
    const rgba = (c, a) => `rgba(${c[0]},${c[1]},${c[2]},${a})`;
    const mix = (c1, c2, t) => c1.map((v, i) => Math.round(v + (c2[i] - v) * t));
    const readColour = (name, fallback) => {
      const probe = document.createElement('span');
      probe.style.color = `var(${name}, rgb(${fallback.join(',')}))`;
      document.body.appendChild(probe);
      const nums = getComputedStyle(probe).color.match(/[\d.]+/g);
      probe.remove();
      return nums && nums.length >= 3 ? nums.slice(0, 3).map(Number) : fallback;
    };

    // A wavy hill line: height above the bottom edge at position x.
    const makeRidge = (rand, base, amplitude) => {
      const waves = [1.1, 2.7, 6.3].map((f, i) => ({
        f: f * (0.8 + rand() * 0.4), p: rand() * Math.PI * 2, a: [1, 0.45, 0.18][i]
      }));
      return (x) => base + amplitude * waves.reduce(
        (sum, w) => sum + w.a * Math.sin((x / W) * w.f * Math.PI * 2 + w.p), 0) / 1.63;
    };

    // ---- everything that only changes when the page is resized -------
    const setup = () => {
      dpr = Math.min(window.devicePixelRatio || 1, 2);
      W = intro.clientWidth;
      H = intro.clientHeight;
      for (const c of [canvas, backdrop]) {
        c.width = Math.max(1, Math.round(W * dpr));
        c.height = Math.max(1, Math.round(H * dpr));
      }
      colours = {
        sky:    readColour('--space', [13, 10, 16]),
        ground: readColour('--background', [20, 16, 12]),
        glow:   readColour('--accent', [242, 180, 90]),
        star:   readColour('--starlight', [207, 211, 255])
      };
      const rand = seeded(SETTINGS.seed);
      const k = Math.max(0.72, Math.min(1, W / 1100));          // smaller hills on phones
      ridges = {
        far:  makeRidge(rand, 128 * k, 30 * k),
        mid:  makeRidge(rand, 88 * k, 20 * k),
        near: makeRidge(rand, 48 * k, 13 * k)
      };
      const horizonY = H - 128 * k;

      const b = backdrop.getContext('2d');
      b.setTransform(dpr, 0, 0, dpr, 0, 0);

      // 1. the sky, darkest at the top and warming towards the horizon
      let g = b.createLinearGradient(0, 0, 0, H);
      g.addColorStop(0, rgba(colours.sky, 1));
      g.addColorStop(Math.max(0, (horizonY - 60) / H), rgba(mix(colours.sky, colours.ground, 0.6), 1));
      g.addColorStop(1, rgba(mix(colours.ground, colours.glow, 0.12), 1));
      b.fillStyle = g;
      b.fillRect(0, 0, W, H);
      g = b.createRadialGradient(W * 0.62, horizonY + 40 * k, 0, W * 0.62, horizonY + 40 * k, W * 0.6);
      g.addColorStop(0, rgba(colours.glow, 0.16));
      g.addColorStop(1, rgba(colours.glow, 0));
      b.fillStyle = g;
      b.fillRect(0, 0, W, H);

      // 2. the Milky Way: a soft curved band of light with a darker dust lane,
      //    sweeping from the lower left to the upper right
      const p0 = [-0.15 * W, H * 0.78], p1 = [W * 0.35, H * 0.22], p2 = [W * 1.15, H * 0.04];
      const onArch = (t, offset) => {                             // t from 0 (start) to 1 (end)
        const u = 1 - t;
        const x = u * u * p0[0] + 2 * u * t * p1[0] + t * t * p2[0];
        const y = u * u * p0[1] + 2 * u * t * p1[1] + t * t * p2[1];
        const dx = 2 * u * (p1[0] - p0[0]) + 2 * t * (p2[0] - p1[0]);
        const dy = 2 * u * (p1[1] - p0[1]) + 2 * t * (p2[1] - p1[1]);
        const n = Math.hypot(dx, dy) || 1;
        return [x - (dy / n) * offset, y + (dx / n) * offset];   // step sideways by "offset"
      };
      const band = Math.min(W, H);
      if (SETTINGS.milkyWay) {
        for (let t = 0; t <= 1; t += 0.008) {
          const [x, y] = onArch(t, 0);
          const strength = Math.sin(Math.PI * t) ** 0.7;
          const radius = band * (0.16 + 0.12 * strength);
          g = b.createRadialGradient(x, y, 0, x, y, radius);
          g.addColorStop(0, rgba(mix(colours.star, colours.glow, 0.25 * (1 - t)), 0.03 * strength));
          g.addColorStop(1, rgba(colours.star, 0));
          b.fillStyle = g;
          b.fillRect(x - radius, y - radius, radius * 2, radius * 2);
        }
        for (let t = 0.15; t <= 0.7; t += 0.003) {               // dust lane
          const [x, y] = onArch(t, band * 0.03);
          const radius = band * 0.08 * Math.sin(Math.PI * (t - 0.15) / 0.55);
          g = b.createRadialGradient(x, y, 0, x, y, Math.max(1, radius));
          g.addColorStop(0, rgba(colours.sky, 0.05));
          g.addColorStop(1, rgba(colours.sky, 0));
          b.fillStyle = g;
          b.fillRect(x - radius, y - radius, radius * 2, radius * 2);
        }
      }

      // 3. stars: many faint ones, crowded along the Milky Way
      const skyAt = (x, y) => y < H - ridges.far(x) - 6;
      const faint = Math.round(W * H / 520 * SETTINGS.stars);
      for (let i = 0; i < faint; i++) {
        let x, y;
        if (SETTINGS.milkyWay && i % 3 === 0) {
          const t = rand();
          const spread = (rand() + rand() + rand() - 1.5) * band * 0.22;
          [x, y] = onArch(t, spread);
        } else {
          x = rand() * W;
          y = rand() * H;
        }
        if (x < 0 || x > W || y < 0 || !skyAt(x, y)) continue;
        const fade = Math.min(1, (H - ridges.far(x) - y) / 120);    // dimmer near the horizon haze
        b.fillStyle = rgba(colours.star, (0.15 + rand() * 0.45) * fade);
        const size = 0.5 + rand() * 0.8;
        b.fillRect(x, y, size, size);
      }

      // 4. the hills, far to near, each a little darker
      const hill = (ridge, colour) => {
        b.fillStyle = rgba(colour, 1);
        b.beginPath();
        b.moveTo(0, H);
        for (let x = 0; x <= W + 4; x += 4) b.lineTo(x, H - ridge(x));
        b.lineTo(W, H);
        b.closePath();
        b.fill();
      };
      const farColour = mix(mix(colours.ground, colours.star, 0.07), colours.glow, 0.06);
      const midColour = mix(mix(colours.ground, colours.star, 0.035), colours.glow, 0.02);
      hill(ridges.far, farColour);

      // a pine tree: three stacked triangles on a short trunk
      const pine = (x, baseY, height, colour) => {
        const w = height * 0.42;
        b.fillStyle = rgba(colour, 1);
        b.fillRect(x - height * 0.035, baseY - height * 0.18, height * 0.07, height * 0.2);
        for (let tier = 0; tier < 3; tier++) {
          const top = baseY - height + tier * height * 0.22;
          const bottom = baseY - height * 0.12 - (2 - tier) * height * 0.2;
          const half = w * (0.55 + tier * 0.22);
          b.beginPath();
          b.moveTo(x, top);
          b.lineTo(x - half, bottom);
          b.lineTo(x + half, bottom);
          b.closePath();
          b.fill();
        }
      };
      hill(ridges.mid, midColour);
      if (SETTINGS.trees) {
        for (let x = -10; x < W + 10; x += 5 + rand() * 9) {
          const grove = Math.sin(x / W * 9.3 + 1.7) + Math.sin(x / W * 23 + 0.4) * 0.6;   // groves and clearings
          if (grove < 0.15 || rand() < 0.25) continue;
          pine(x, H - ridges.mid(x) + 3, (14 + rand() * 16) * k * (0.8 + grove * 0.25), midColour);
        }
      }
      hill(ridges.near, colours.ground);
      if (SETTINGS.trees) {                                      // a few big trees close by, on the left
        for (const at of [0.03, 0.07, 0.115, 0.95]) {
          const x = at * W;
          pine(x, H - ridges.near(x) + 4, (34 + rand() * 18) * k, colours.ground);
        }
      }

      // 5. where the campfire sits
      const fx = SETTINGS.campfirePosition * W;
      fire = { x: fx, y: H - ridges.near(fx) + 1, k };
      if (SETTINGS.campfire) {                                   // the logs
        b.strokeStyle = rgba(mix(colours.ground, colours.glow, 0.25), 1);
        b.lineWidth = 2.2 * k;
        b.lineCap = 'round';
        b.beginPath();
        b.moveTo(fx - 8 * k, fire.y + 1); b.lineTo(fx + 6 * k, fire.y - 3 * k);
        b.moveTo(fx + 8 * k, fire.y + 1); b.lineTo(fx - 6 * k, fire.y - 3 * k);
        b.stroke();
      }

      // the few bright stars that twinkle
      twinklers = [];
      const bright = Math.round(W * H / 6000 * SETTINGS.stars);
      for (let i = 0; i < bright; i++) {
        const x = rand() * W, y = rand() * (H - 150 * k);
        if (!skyAt(x, y + 20)) continue;
        twinklers.push({ x, y, r: rand() < 0.15 ? 1.4 + rand() * 0.5 : 0.7 + rand() * 0.5,
                         a: 0.5 + rand() * 0.5, speed: 0.5 + rand() * 1.8, phase: rand() * 6.3,
                         warm: rand() < 0.2 });
      }
      sparks = [];
      shooting = null;
    };

    // ---- things that move -------------------------------------------
    const update = (t, dt) => {
      if (SETTINGS.campfire && !still) {
        if (Math.random() < dt * 2.2 && sparks.length < 6) {
          sparks.push({ x: fire.x + (Math.random() - 0.5) * 6, y: fire.y - 8 * fire.k,
                        vx: (Math.random() - 0.5) * 10, vy: -(22 + Math.random() * 26),
                        born: t, life: 1.2 + Math.random() * 1.4, wobble: Math.random() * 6 });
        }
        for (const s of sparks) {
          s.x += (s.vx + Math.sin((t - s.born) * 5 + s.wobble) * 6) * dt;
          s.y += s.vy * dt;
        }
        sparks = sparks.filter((s) => t - s.born < s.life);
      }
      if (SETTINGS.shootingStars && !still) {
        if (!shooting && t > nextShooting) {
          const leftward = Math.random() < 0.5;
          shooting = { x: W * (0.15 + Math.random() * 0.7), y: H * (0.05 + Math.random() * 0.25),
                       dx: leftward ? -0.86 : 0.86, dy: 0.5, born: t, life: 0.7 + Math.random() * 0.4 };
          nextShooting = t + SETTINGS.shootingStarEvery * (0.5 + Math.random());
        }
        if (shooting && t - shooting.born > shooting.life) shooting = null;
      }
    };

    const draw = (t) => {
      ctx.setTransform(1, 0, 0, 1, 0, 0);
      ctx.drawImage(backdrop, 0, 0);
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

      for (const s of twinklers) {
        const a = still ? s.a : s.a * (0.55 + 0.45 * Math.sin(t * s.speed + s.phase));
        const c = s.warm ? mix(colours.star, colours.glow, 0.5) : colours.star;
        ctx.fillStyle = rgba(c, a);
        ctx.beginPath();
        ctx.arc(s.x, s.y, s.r, 0, Math.PI * 2);
        ctx.fill();
        if (s.r > 1.3) {
          ctx.fillStyle = rgba(c, a * 0.25);
          ctx.fillRect(s.x - s.r * 3.5, s.y - 0.35, s.r * 7, 0.7);
          ctx.fillRect(s.x - 0.35, s.y - s.r * 3.5, 0.7, s.r * 7);
        }
      }

      if (shooting) {
        const age = (t - shooting.born) / shooting.life;
        const travel = 520 * age, length = 110;
        const hx = shooting.x + shooting.dx * travel, hy = shooting.y + shooting.dy * travel;
        const g = ctx.createLinearGradient(hx - shooting.dx * length, hy - shooting.dy * length, hx, hy);
        const fade = Math.sin(Math.PI * age);
        g.addColorStop(0, rgba(colours.star, 0));
        g.addColorStop(1, rgba(mix(colours.star, [255, 255, 255], 0.5), 0.85 * fade));
        ctx.strokeStyle = g;
        ctx.lineWidth = 1.3;
        ctx.beginPath();
        ctx.moveTo(hx - shooting.dx * length, hy - shooting.dy * length);
        ctx.lineTo(hx, hy);
        ctx.stroke();
      }

      if (SETTINGS.campfire) {
        const k = fire.k;
        const flicker = still ? 0.85 : 0.75 + 0.15 * Math.sin(t * 9.1) + 0.1 * Math.sin(t * 23.7 + 1.3);
        // warm light on the hillside: a flat oval that stays inside the picture
        const r = 64 * k * (0.92 + flicker * 0.16);
        ctx.save();
        ctx.translate(fire.x, fire.y - 6 * k);
        ctx.scale(1, 0.5);
        let g = ctx.createRadialGradient(0, 0, 0, 0, 0, r);
        g.addColorStop(0, rgba(colours.glow, 0.45 * flicker));
        g.addColorStop(0.3, rgba(colours.glow, 0.14 * flicker));
        g.addColorStop(1, rgba(colours.glow, 0));
        ctx.fillStyle = g;
        ctx.fillRect(-r, -r, 2 * r, 2 * r);
        ctx.restore();
        // the flames: a few soft teardrops
        const flames = [[0, 1], [-3, 0.7], [3.2, 0.62]];
        flames.forEach(([dx, size], i) => {
          const h = (11 + 3 * Math.sin(t * (7 + i * 2.3) + i)) * size * k * (still ? 0.95 : 1);
          const w = 4.2 * size * k;
          const x = fire.x + dx * k, y = fire.y - 2 * k;
          g = ctx.createLinearGradient(x, y, x, y - h);
          g.addColorStop(0, rgba(mix(colours.glow, [255, 236, 190], 0.6), 0.95));
          g.addColorStop(0.6, rgba(colours.glow, 0.85));
          g.addColorStop(1, rgba(mix(colours.glow, [255, 110, 60], 0.5), 0));
          ctx.fillStyle = g;
          ctx.beginPath();
          ctx.moveTo(x - w, y);
          ctx.quadraticCurveTo(x - w * 0.9, y - h * 0.55, x, y - h);
          ctx.quadraticCurveTo(x + w * 0.9, y - h * 0.55, x + w, y);
          ctx.closePath();
          ctx.fill();
        });
        // sparks
        for (const s of sparks) {
          const age = (t - s.born) / s.life;
          ctx.fillStyle = rgba(mix(colours.glow, [255, 230, 170], 0.5), 0.9 * (1 - age));
          ctx.fillRect(s.x, s.y, 1.4, 1.4);
        }
      }
    };

    // ---- start -------------------------------------------------------
    let drawn = 0;
    const loop = (ms) => {
      const t = ms / 1000;
      if (onScreen && t - drawn >= 1 / 30) {                    // 30 frames a second is plenty
        update(t, Math.min(0.05, t - last));
        draw(t);
        drawn = t;
        last = t;
      }
      requestAnimationFrame(loop);
    };

    setup();
    draw(0);
    const resizeWatcher = new ResizeObserver(() => { setup(); draw(last); });
    resizeWatcher.observe(intro);

    if (!still) {
      const viewWatcher = new IntersectionObserver((entries) => { onScreen = entries[0].isIntersecting; });
      viewWatcher.observe(intro);
      requestAnimationFrame(loop);
    }
  }
}
